import boto3
import os

# Recurso de DynamoDB. Región y nombre de tabla desde el entorno.
dynamodb = boto3.resource("dynamodb", region_name=os.environ["REGION"])
messages_table = dynamodb.Table(os.environ["TABLE_FIA_MESSAGES"])


def store_message_dynamo_db(conversation_uk, created_at, sender, text, file=None):
    """
    Guarda un mensaje en la tabla fia-messages.

    Claves de la tabla: conversation_uk (partición) + created_at (ordenación).
    Los atributos sender, text y file son los que la aplicación lee al mostrar
    la conversación (tipo GetMessages del esquema GraphQL).

    El campo file es opcional: solo se guarda cuando el mensaje lleva un
    documento adjunto.
    """
    try:
        item = {
            "conversation_uk": conversation_uk,
            "created_at": created_at,
            "sender": sender,
            "text": text,
        }
        if file:
            item["file"] = file

        messages_table.put_item(Item=item)
        print(f"Mensaje guardado: {conversation_uk} @ {created_at} ({sender})")
        return {"status": "success"}

    except Exception as e:
        print(f"Error guardando mensaje {conversation_uk} @ {created_at}: {e}")
        raise
