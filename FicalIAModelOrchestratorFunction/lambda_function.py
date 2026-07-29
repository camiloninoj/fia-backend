import json
import uuid
import time
import os
from datetime import datetime
import hashlib

# Obtener datos del documento desde S3
from get_file_s3 import get_file_from_s3

# Funciones de generación de respuesta
from response_no_kb import generate_bot_response_without_kb
from response_with_kb import generate_bot_response_with_kb

# Función para enviar mensajes a SQS
from send_to_sqs_messages import send_messages_to_sqs

user_sessions = {}

def lambda_handler(event, context):
    print(f"event: {event}")
    try:
        action = event.get("action")
        
        if action == "createMessage":
            user_message_body = event.get("body")
            created_conversation = event.get("created_at_conversation")
            user_company = event.get("company")
            bot_version = event.get("botVersion")
            file_name = event.get("file")

            if not user_company or not created_conversation:
                return {
                    "statusCode": 400,
                    "body": json.dumps({"error": "Los atributos 'company' y 'created_at_conversation' son requeridos."})
                }
            
            raw_session_id = f"{user_company}_{created_conversation}"
            session_id = hashlib.sha256(raw_session_id.encode('utf-8')).hexdigest()
            return create_message(user_message_body, session_id, user_company, created_conversation, bot_version, file_name)
        
        else:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "Acción inválida."})
            }

    except Exception as e:
        print(f"[ERROR] Error en lambda_handler: {e}")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "Hubo un problema procesando la solicitud."})
        }

def create_message(body, session_id, user_company, created_conversation, bot_version, file_name=None):
    print(f"create_message called with body: {body}, session_id: {session_id}, file_name: {file_name}, bot_version: {bot_version}")
    try:
        channel = "default_channel"

        if session_id not in user_sessions or created_conversation is not None:
            user_sessions[session_id] = {"is_first_message": False, "created_conversation": created_conversation}
        else:
            created_conversation = user_sessions[session_id]["created_conversation"]
        
        user_created_at = datetime.utcnow().isoformat()
        print(f"user_created_at: {user_created_at}")

        if file_name:
            send_messages_to_sqs(body, user_created_at, sender="human", company=user_company, created_conversation=created_conversation, file=file_name)
        else:
            send_messages_to_sqs(body, user_created_at, sender="human", company=user_company, created_conversation=created_conversation)

        doc_name_clean = None
        doc_format = None
        file_path = None

        if file_name:
            try:
                _, doc_name_clean, file_path = get_file_from_s3(file_name)
                file_extension = os.path.splitext(file_name)[1].lower()
                extension_to_format = {".pdf": "pdf", ".docx": "word", ".txt": "txt", ".xlsx": "excel", ".csv": "csv"}
                doc_format = extension_to_format.get(file_extension, None)
            except Exception as e:
                print(f"[ERROR] No se pudo obtener el archivo de S3: {e}")
                doc_name_clean = None  
                file_path = None

        # Seleccionar la función de respuesta según `bot_version`
        if bot_version:
            print("[INFO] Usando agente con KB")
            bot_message = generate_bot_response_with_kb(
                body, session_id, user_company,
                doc_name=doc_name_clean,  
                doc_format=doc_format if file_name else None,
                file_path=file_path
            )
        else:
            print("[INFO] Usando agente sin KB")
            bot_message = generate_bot_response_without_kb(
                body, session_id, 
                doc_name=doc_name_clean,  
                doc_format=doc_format if file_name else None,
                file_path=file_path
            )

        time.sleep(2)
        bot_created_at = datetime.utcnow().isoformat()
        print(f"bot_date: {bot_created_at}")

        send_messages_to_sqs(bot_message["response"], bot_created_at, sender="server", company=user_company, created_conversation=created_conversation)

        return {
            "channel": channel,
            "createdAt": bot_created_at,  
            "response": bot_message["response"]
        }

    except Exception as e:
        print(f"[ERROR] Error creando el mensaje: {e}")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "Error creando el mensaje."})
        }
