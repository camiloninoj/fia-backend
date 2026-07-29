import boto3
import os
import uuid
import json

# Cliente de SQS
sqs = boto3.client('sqs', region_name=os.environ["REGION"])

# URL de la cola
queue_url = os.environ["QUEUE_MESSAGES_URL"]


def send_messages_to_sqs(text, created_at, sender, company,created_conversation,file=None):
    try:
        message_body = {
            "created_at": created_at, 
            "text": text,
            "sender": sender,
            "company" : company,
            "created_conversation":created_conversation,

        }
         # Agregar el archivo si existe
        if file:
            message_body["file"] = file

        # Enviar el mensaje a la cola SQS
        response_sqs = sqs.send_message(
            QueueUrl=queue_url,
            DelaySeconds=10,
            MessageBody=str(message_body)
        )

        print(f"Mensaje enviado a SQS: {response_sqs}")
        return {
            "status": "success",
            "messageId": response_sqs.get("MessageId"),
            "responseMetadata": response_sqs.get("ResponseMetadata")
        }

    except Exception as e:
        print(f"Error enviando mensaje a SQS: {e}")
        return {
            "status": "error",
            "error": str(e)
        }
