import boto3
import os
from boto3.dynamodb.conditions import Key

# Recurso de DynamoDB. Región y nombre de tabla desde el entorno.
dynamodb = boto3.resource("dynamodb", region_name=os.environ["REGION"])
documents_table = dynamodb.Table(os.environ["TABLE_FIA_DOCUMENTS"])


def get_documents_by_company(company):
    """
    Devuelve los documentos de una empresa.

    La tabla fia-documents tiene company como clave de partición y s3_key como
    clave de ordenación, de modo que todos los documentos de una empresa se
    obtienen con una Query por company.

    Retorna una lista de items (formato limpio, vía resource). Cada item
    incluye al menos path_folder, document_name y s3_key, que es lo que el
    manejador lee para transformar la respuesta. Ante un error devuelve
    {"error": <detalle>}, que el manejador comprueba antes de continuar.
    """
    try:
        response = documents_table.query(
            KeyConditionExpression=Key("company").eq(company)
        )
        return response.get("Items", [])

    except Exception as e:
        print(f"Error consultando documentos de {company}: {e}")
        return {"error": str(e)}
