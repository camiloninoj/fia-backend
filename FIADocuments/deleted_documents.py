import boto3
import os

# Recurso de DynamoDB y cliente de S3. Región desde el entorno.
dynamodb = boto3.resource("dynamodb", region_name=os.environ["REGION"])
s3 = boto3.client("s3", region_name=os.environ["REGION"])


def delete_documents_from_dynamo_and_s3(table_name, bucket_name, key_value, company_value):
    """
    Elimina un documento de la tabla fia-documents y del bucket de S3.

    El registro en DynamoDB se identifica por company (partición) + s3_key
    (ordenación); en S3, el objeto se identifica por su clave, que coincide con
    s3_key. Se recibe el nombre de tabla y de bucket como parámetros (los pasa
    el manejador desde las variables de entorno).

    Retorna {"status": "success"|"error", "message": ...}; el manejador
    comprueba result["status"] para decidir el código de respuesta.
    """
    try:
        table = dynamodb.Table(table_name)
        table.delete_item(
            Key={
                "company": company_value,
                "s3_key": key_value,
            }
        )

        s3.delete_object(Bucket=bucket_name, Key=key_value)

        print(f"Documento borrado: {company_value} / {key_value}")
        return {
            "status": "success",
            "message": f"Documento {key_value} eliminado correctamente.",
        }

    except Exception as e:
        print(f"Error borrando documento {key_value} de {company_value}: {e}")
        return {
            "status": "error",
            "message": f"Error eliminando el documento: {str(e)}",
        }
