import boto3
import os

# Recurso de DynamoDB. Región y nombre de tabla desde el entorno.
dynamodb = boto3.resource("dynamodb", region_name=os.environ["REGION"])
conversation_table = dynamodb.Table(os.environ["TABLE_FIA_CONVERSATION"])


def update_last_update(company, created_conversation, last_update_time):
    """
    Actualiza la marca de última actividad de una conversación.

    Claves de la tabla fia-conversation: company (partición) +
    created_at (ordenación). El identificador de la conversación es su
    created_at, que aquí llega como 'created_conversation'.

    El atributo se llama 'last_update' (exactamente): es el nombre que lee
    FIAConversationProcessing para decidir si la conversación tiene actividad
    reciente. Si no coincidiera, esa función interpretaría la conversación
    como vacía y la borraría.
    """
    try:
        conversation_table.update_item(
            Key={
                "company": company,
                "created_at": created_conversation,
            },
            UpdateExpression="SET last_update = :lu",
            ExpressionAttributeValues={":lu": last_update_time},
        )
        print(f"last_update actualizado: {company}:{created_conversation} -> {last_update_time}")
        return {"status": "success"}

    except Exception as e:
        print(f"Error actualizando last_update de {company}:{created_conversation}: {e}")
        raise
