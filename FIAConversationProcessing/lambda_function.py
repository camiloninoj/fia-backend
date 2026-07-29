import json
import boto3
import conversation_dynamodb
from datetime import datetime, timedelta
from generate_summary import generate_bot_summary
from boto3.dynamodb.types import TypeDeserializer

# System message bot
ssm = boto3.client('ssm')
min_processing = ssm.get_parameter(Name='/fiscalia/conversation/summary/minimum_processing_seconds', WithDecryption=True)['Parameter']['Value']
last_n_records = ssm.get_parameter(Name='/fiscalia/conversation/summary/last_n_records', WithDecryption=True)['Parameter']['Value']

def lambda_handler(event, context):
    raw_body = event['Records'][0]['body']
    conversation_body = json.loads(raw_body.replace("'", '"'))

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

    # Validar si ha pasado más de un minuto
    time_difference = current_time - datetime.fromisoformat(last_update["last_update"]["S"])
    if time_difference > timedelta(seconds=int(min_processing)):
        print("El mensaje supera el límite de tiempo de 1 minuto. Procesando funciones adicionales...")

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

    return {
        "statusCode": 200,
        "body": json.dumps({"message": "Processing completed"})
    }