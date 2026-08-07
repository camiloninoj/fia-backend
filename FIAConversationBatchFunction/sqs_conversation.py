import boto3
import os
import json

# Cliente de SQS. Región tomada del entorno, como el resto de funciones.
sqs = boto3.client("sqs", region_name=os.environ["REGION"])

# Cola de resúmenes de conversación. La consume FIAConversationProcessing.
queue_url = os.environ["QUEUE_CONVERSATION_SUMMARY_URL"]


def send_message(company, created_at):
    """
    Encola una conversación recién insertada para que se le genere el resumen.

    Se invoca desde el manejador por cada registro INSERT del flujo de cambios
    de la tabla fia-conversation.

    El cuerpo del mensaje usa las claves 'conv_company' y 'conv_createat'
    (esta última sin la 'e', deliberadamente) porque así las lee el receptor
    FIAConversationProcessing. Se serializa con json.dumps para producir JSON
    válido; el receptor se ajustó en consecuencia para leerlo directamente.
    """
    try:
        message_body = {
            "conv_company": company,
            "conv_createat": created_at,
        }

        response = sqs.send_message(
            QueueUrl=queue_url,
            MessageBody=json.dumps(message_body),
        )

        print(f"Conversación encolada para resumen: {company}:{created_at}")
        return {
            "status": "success",
            "messageId": response.get("MessageId"),
        }

    except Exception as e:
        print(f"Error encolando conversación {company}:{created_at}: {e}")
        raise
