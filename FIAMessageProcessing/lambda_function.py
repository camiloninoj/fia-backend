import json
import ast 

from dynamo_messages import store_message_dynamo_db
from dynamo_conversation import update_last_update

# SQS utils
from send_to_sqs_conversation import send_messages_to_conversation


def lambda_handler(event, context):
    print(f"event: {event}")
    try:
        record = event['Records'][0]  

        raw_body = record.get('body')

        # Convertir la cadena a un diccionario de manera segura
        try:
            message_body = json.loads(raw_body)  # Intentar cargar JSON normalmente
        except json.JSONDecodeError:
            message_body = ast.literal_eval(raw_body)  # Si falla, usar literal_eval

        text = message_body.get('text')  
        sender = message_body.get('sender')
        created_at_message = message_body.get('created_at')

        print(f"created_at_message:{created_at_message}")
        company = message_body.get('company')
        created_conversation =  message_body.get('created_conversation')
        file = message_body.get('file')
        print(f"created_conversation:{created_conversation}")
        print(f"file:{file}")

        print(f"Mensaje procesado: {message_body}")

        conversation_uk= f"{company}:{created_conversation}"
        
        # Guardar el mensaje en DynamoDB
        store_message_dynamo_db(
            conversation_uk = conversation_uk,
            created_at=created_at_message,
            sender=sender,
            text=text,
            file=file  

        )

        last_update_time = created_at_message

        update_last_update(company, created_conversation, last_update_time)

        if sender == "server":
            send_messages_to_conversation(company, created_conversation)
            print(f"Mensaje enviado a SQS para {company}:{created_conversation}")

        print(f"Updated lastUpdate for {company}:{created_conversation} to {last_update_time}")

        return {
            "statusCode": 200,
            "body": json.dumps({"message": "Mensaje procesado y lastUpdate actualizado correctamente."})
        }

    except Exception as e:
        print(f"Error procesando los mensajes: {e}")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "Error procesando los mensajes."})
        }
