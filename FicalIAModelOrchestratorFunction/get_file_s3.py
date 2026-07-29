import boto3
import os
import re

# Cliente de S3
s3_client = boto3.client("s3", region_name=os.environ["REGION"])
bucket_name = os.environ["BUCKET_CONTEXT_DOCUMENTS"]

def get_file_from_s3(file_name):
    try:
        # Obtener archivo de S3
        response = s3_client.get_object(Bucket=bucket_name, Key=file_name)
        file_bytes = response['Body'].read()

        # Extraer el nombre limpio
        file_clean_name = os.path.basename(file_name)
        file_clean_name = file_clean_name.replace("_", " ")
        file_clean_name = os.path.splitext(file_clean_name)[0]
        file_clean_name = " ".join(file_clean_name.split())

        # Validación del nombre del archivo
        if not re.match(r"^[a-zA-Z0-9\s\-\(\)\[\]]+$", file_clean_name):
            raise ValueError(f"El nombre del archivo '{file_clean_name}' contiene caracteres no permitidos.")

        print(f"[INFO] Archivo {file_clean_name} descargado correctamente desde S3.")
        return file_bytes, file_clean_name, file_name

    except Exception as e:
        print(f"[ERROR] Error descargando el archivo desde S3: {e}")
        raise