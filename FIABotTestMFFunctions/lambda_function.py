import json
from get_s3_document import get_file_from_s3
from agent_v1 import generate_bot_response_v1
from agent_v2 import generate_bot_response_v2
from agent_v3 import generate_bot_response_v3
from invoke_model import generated_bot_message  

def lambda_handler(event, context):
    try:
        action = event.get('action')  # Obtener la acción desde el evento
        
        if not action:
            raise ValueError("No 'action' proporcionada en el evento.")

        user_message = event.get('message') 
        file_key = event.get('s3_key') 
        
        if not file_key:
            raise ValueError("No se proporcionó una clave de archivo S3 en el evento.")
        
        # Descargar el archivo desde S3
        file_bytes, file_clean_name, file_path = get_file_from_s3(file_key)
        
        # Ajustamos el formato a uno válido para Bedrock
        file_format = "pdf" if file_key.endswith(".pdf") else "txt"  # Ahora se usa 'pdf' o 'txt'

        # Definir los parámetros correctos para la invocación del modelo
        doc_bytes = file_bytes  # bytes del documento
        doc_name = file_clean_name  # nombre limpio del archivo
        doc_format = file_format  # formato del archivo

        # Verificar la acción y llamar a la función correspondiente
        if action == 'useV1':
            bot_response = generate_bot_response_v1(user_message, doc_name, doc_bytes, doc_format, file_path)
        
        elif action == 'useV2':  
            bot_response = generate_bot_response_v2(user_message, doc_name, doc_bytes, doc_format, file_path)
        
        elif action == 'useV3':  
            bot_response = generate_bot_response_v3(user_message, doc_name, doc_bytes, doc_format, file_path)
        
        elif action == 'useModel':  
            # Aquí usamos la función del modelo con los parámetros correctos
            bot_response = generated_bot_message(user_message, doc_bytes, doc_name, doc_format)
        
        else:
            raise ValueError(f"Acción '{action}' no válida.")
        
        return bot_response

    except Exception as e:
        # Retornar una respuesta de error estructurada para mejor depuración
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e), 'action': event.get('action'), 'message': event.get('message')})
        }
