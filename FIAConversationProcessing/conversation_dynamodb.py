import boto3
import os

# Cliente de DynamoDB en formato crudo (con tipos: {"S": ...}).
# Se usa el cliente y no el recurso porque el manejador consume la respuesta
# de get_lastupdate como last_update["last_update"]["S"], es decir, espera el
# formato con tipos de DynamoDB.
dynamodb = boto3.client("dynamodb", region_name=os.environ["REGION"])

conversation_table = os.environ["TABLE_FIA_CONVERSATION"]
messages_table = os.environ["TABLE_FIA_MESSAGES"]


def get_lastupdate(company, created_at):
    """
    Devuelve el registro de la conversación con su atributo last_update.

    Claves: company (partición) + created_at (ordenación).
    Retorna el item en formato crudo (con tipos), o None si no existe o si la
    conversación aún no tiene marca de actividad. El manejador lo lee como
    resultado["last_update"]["S"].
    """
    try:
        response = dynamodb.get_item(
            TableName=conversation_table,
            Key={
                "company": {"S": company},
                "created_at": {"S": created_at},
            },
        )
        item = response.get("Item")
        if not item or "last_update" not in item:
            return None
        return item

    except Exception as e:
        print(f"Error consultando last_update de {company}:{created_at}: {e}")
        raise


def delete_conversation(company, created_at):
    """
    Elimina una conversación sin actividad (sin last_update).

    Claves: company (partición) + created_at (ordenación).
    """
    try:
        dynamodb.delete_item(
            TableName=conversation_table,
            Key={
                "company": {"S": company},
                "created_at": {"S": created_at},
            },
        )
        print(f"Conversación borrada: {company}:{created_at}")
        return {"status": "success"}

    except Exception as e:
        print(f"Error borrando conversación {company}:{created_at}: {e}")
        raise


def query_last_n_messages(company, created_at, n):
    """
    Devuelve los últimos n mensajes de la conversación.

    Los mensajes viven en fia-messages con clave de partición conversation_uk,
    que se compone como "company:created_at" (mismo formato que arma
    FIAMessageProcessing al guardarlos). Se consultan en orden descendente por
    created_at (los más recientes primero) y se limita a n. El manejador
    invierte luego la lista para presentarlos en orden cronológico.

    Retorna una lista de items en formato crudo (con tipos).
    """
    try:
        conversation_uk = f"{company}:{created_at}"
        response = dynamodb.query(
            TableName=messages_table,
            KeyConditionExpression="conversation_uk = :uk",
            ExpressionAttributeValues={":uk": {"S": conversation_uk}},
            ScanIndexForward=False,
            Limit=int(n),
        )
        return response.get("Items", [])

    except Exception as e:
        print(f"Error consultando mensajes de {company}:{created_at}: {e}")
        raise


def update_summary(company, created_conversation, summary, title):
    """
    Escribe el título y el resumen generados en la conversación.

    Claves: company (partición) + created_at (ordenación). Estos son los
    atributos 'title' y 'summary' que la aplicación muestra en el historial,
    y que sustituyen a los marcadores "Sin Título" / "Sin Resumen" que se
    insertan al crear la conversación.
    """
    try:
        dynamodb.update_item(
            TableName=conversation_table,
            Key={
                "company": {"S": company},
                "created_at": {"S": created_conversation},
            },
            UpdateExpression="SET title = :t, summary = :s",
            ExpressionAttributeValues={
                ":t": {"S": title},
                ":s": {"S": summary},
            },
        )
        print(f"Resumen actualizado: {company}:{created_conversation} -> {title}")
        return {"status": "success"}

    except Exception as e:
        print(f"Error actualizando resumen de {company}:{created_conversation}: {e}")
        raise
