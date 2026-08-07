import boto3
import os
import json

# Cliente de SQS. Región y URL de la cola desde el entorno.
sqs = boto3.client("sqs", region_name=os.environ["REGION"])

# Cola de resúmenes de conversación. La consume FIAConversationProcessing.
queue_url = os.environ["QUEUE_CONVERSATION_SUMMARY_URL"]


def send_messages_to_conversation(company, created_conversation):
    """
    Encola una conversación para que se le (re)genere el resumen.

    Se invoca cuando el emisor del mensaje es el servidor (sender == "server"),
    es decir, tras cada respuesta del asistente.

    Emite el mismo formato que FIAConversationBatchFunction.sqs_conversation:
    claves 'conv_company' y 'conv_createat' (esta sin la 'e', deliberadamente),
    serializado con json.dumps. El receptor FIAConversationProcessing lo lee
    directamente. Mantener ambos emisores idénticos evita divergencias en la
    misma cola.
    """
    try:
        message_body = {
            "conv_company": company,
            "conv_createat": created_conversation,
        }

        response = sqs.send_message(
            QueueUrl=queue_url,
            MessageBody=json.dumps(message_body),
        )

        print(f"Conversación encolada para resumen: {company}:{created_conversation}")
        return {
            "status": "success",
            "messageId": response.get("MessageId"),
        }

    except Exception as e:
        print(f"Error encolando conversación {company}:{created_conversation}: {e}")
        raise
