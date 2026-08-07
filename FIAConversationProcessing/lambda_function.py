import json
import os
import boto3
import conversation_dynamodb
from datetime import datetime, timedelta
from generate_summary import generate_bot_summary
from boto3.dynamodb.types import TypeDeserializer

# System message bot
ssm = boto3.client('ssm')
min_processing = ssm.get_parameter(Name='/fiscalia/conversation/summary/minimum_processing_seconds', WithDecryption=True)['Parameter']['Value']
last_n_records = ssm.get_parameter(Name='/fiscalia/conversation/summary/last_n_records', WithDecryption=True)['Parameter']['Value']

# Cola de resúmenes: se usa para RE-ENCOLAR la conversación cuando todavía no ha
# pasado min_processing desde el último mensaje. El disparo original (INSERT del
# stream) llega en el instante de crear la conversación, cuando aún no ha pasado
# el minuto; sin este re-encolado diferido la conversación se quedaba sin resumen
# para siempre (los MODIFY de mensajes no re-disparan el resumen).
sqs = boto3.client("sqs", region_name=os.environ["REGION"])
queue_url = os.environ["QUEUE_CONVERSATION_SUMMARY_URL"]

# Tope de espera de SQS al re-encolar (máximo admitido: 900 s).
MAX_SQS_DELAY = 900

def lambda_handler(event, context):
    raw_body = event['Records'][0]['body']
    # El emisor (sqs_conversation.send_message) serializa con json.dumps.
    # El fallback con literal_eval solo cubre mensajes antiguos con comillas
    # simples que pudieran quedar en vuelo durante un despliegue.
    try:
        conversation_body = json.loads(raw_body)
    except json.JSONDecodeError:
        import ast
        conversation_body = ast.literal_eval(raw_body)

    company = conversation_body.get('conv_company')
    created_at = conversation_body.get('conv_createat')
    print(f"Conversation id: {company}+{created_at}")

    # Consultando ultima fecha de actualización
    last_update = conversation_dynamodb.get_lastupdate(company,created_at)
    print(f"Fecha ultimo mensaje: {last_update}")

    if not last_update:
        print("Borrando conversacion")
        conversation_dynamodb.delete_conversation(company,created_at)
        return {
            "statusCode": 200,
            "body": json.dumps({"message": "Processing completed"})
        }

    # Obtener la fecha y hora actual
    current_time = datetime.now()

    # Validar si ha pasado el tiempo mínimo desde el último mensaje
    time_difference = current_time - datetime.fromisoformat(last_update["last_update"]["S"])
    if time_difference > timedelta(seconds=int(min_processing)):
        print("El mensaje supera el límite de tiempo. Procesando funciones adicionales...")

        # Idempotencia: cuando hay actividad rápida se encolan varios mensajes
        # para la misma conversación y todos superan el umbral casi a la vez. Sin
        # esta guarda, cada uno invocaría al modelo y generaría el resumen por su
        # cuenta (mismo resultado, coste multiplicado). Si la conversación YA
        # tiene un título real (distinto del marcador "Sin Título"), el resumen ya
        # se generó: no se vuelve a generar.
        existing_title = last_update.get("title", {}).get("S")
        if existing_title and existing_title != "Sin Título":
            print(f"La conversación ya tiene resumen ('{existing_title}'). "
                  f"Se omite la regeneración (idempotencia).")
            return {
                "statusCode": 200,
                "body": json.dumps({"message": "Summary already exists, skipped"})
            }

        messages = conversation_dynamodb.query_last_n_messages(company,created_at,int(last_n_records))
        print(f"Ultimo n mensajes: {messages}")

        # Generar resumen usando `generate_bot_summary`
        messages.reverse()
        print("Generando resumen")
        conversation_data = generate_bot_summary(messages)

        # Actualizar en DynamoDB si no hay errores en la respuesta del modelo
        if 'response' not in conversation_data:
            conversation_dynamodb.update_summary(
                company=company,
                created_conversation=created_at,
                summary=conversation_data['summary'],
                title=conversation_data['title'],
            )
    else:
        # Aún no ha pasado min_processing desde el último mensaje. En vez de
        # descartar (lo que dejaba la conversación sin resumen para siempre,
        # porque los MODIFY posteriores no re-disparan), se re-encola con un
        # retraso igual al tiempo que falta, de modo que al reprocesarse ya se
        # cumpla la condición y se genere el resumen. Si mientras tanto llega un
        # mensaje nuevo, last_update avanza y el siguiente intento vuelve a
        # esperar: el resumen se genera cuando la conversación queda inactiva.
        remaining = int(min_processing) - int(time_difference.total_seconds())
        delay = max(1, min(remaining, MAX_SQS_DELAY))
        print(f"Aún no se cumple min_processing (faltan ~{remaining}s). "
              f"Re-encolando con delay de {delay}s.")
        sqs.send_message(
            QueueUrl=queue_url,
            MessageBody=json.dumps({
                "conv_company": company,
                "conv_createat": created_at,
            }),
            DelaySeconds=delay,
        )

    return {
        "statusCode": 200,
        "body": json.dumps({"message": "Processing completed"})
    }