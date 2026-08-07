import boto3
import os

# Recurso de DynamoDB. Región desde el entorno, como el resto de funciones.
dynamodb = boto3.resource("dynamodb", region_name=os.environ["REGION"])


def store_question_responses_dynamodb(timestamp, uuid_value, prompt, response, table_name):
    """
    Guarda un par pregunta-respuesta en la tabla de evaluación.

    Función interna de evaluación de respuestas del modelo por lotes.

    Nota sobre la clave: la clave de partición de la tabla se llama 'timestap'
    (sin la 'm' final), por una errata en la definición original de la tabla.
    El valor 'timestamp' que llega como argumento se escribe en ese atributo.
    Debe mantenerse así mientras la tabla no se recree; en caso contrario el
    PutItem fallaría por no coincidir con el esquema de clave.
    """
    try:
        table = dynamodb.Table(table_name)
        table.put_item(
            Item={
                "timestap": timestamp,   # clave de partición (errata deliberada)
                "uuid": uuid_value,      # clave de ordenación
                "prompt": prompt,
                "response": response,
            }
        )
        print(f"Registro guardado en {table_name}: uuid={uuid_value}")
        return {"status": "success", "uuid": uuid_value}

    except Exception as e:
        print(f"Error guardando en {table_name} (uuid={uuid_value}): {e}")
        raise
