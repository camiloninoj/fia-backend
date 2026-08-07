import boto3
from botocore.exceptions import ClientError
import urllib.parse
import uuid
import json
import os

# Region y nombres de bucket desde el entorno (no fijados en el codigo).
# os.environ[...] y no .get(...) para que falle explicito si falta la variable,
# igual que en FIADocuments y el orquestador.
REGION = os.environ["REGION"]
BUCKET_DOCUMENTS = os.environ["BUCKET_DOCUMENTS"]
BUCKET_CONTEXT_DOCUMENTS = os.environ["BUCKET_CONTEXT_DOCUMENTS"]

# El cliente debe fijar la region: un presigned POST/URL firmado por un cliente
# que resuelve a otra region produce firmas invalidas contra el bucket regional.
s3_client = boto3.client('s3', region_name=REGION)

def lambda_handler(event, context):
    try:
        action = event.get("action")

        if action == "UploadFiscaliaDocuments":
            company = event.get('company')
            user_name = event.get('user_name')

            document_id = str(uuid.uuid4())

            object_key = f'input/{company}/{document_id}'
            metadata_key = f'input/{company}/{document_id}.metadata.json'

            #crear metada.json
            metadata_content = {
                "metadataAttributes": {
                    "tenantid": company
                }
            }

            # Subir el archivo de metadatos a S3
            upload_metadata_to_s3(BUCKET_DOCUMENTS, metadata_key, metadata_content)

            # Definir condiciones que permitan los metadatos personalizados
            conditions = [
                ["eq", "$x-amz-meta-username", user_name],
                ["eq", "$x-amz-meta-company", company]
            ]

            presigned_post = create_presigned_post(
                bucket_name=BUCKET_DOCUMENTS,
                object_key=object_key, 
                fields={
                    "x-amz-meta-username": user_name,
                    "x-amz-meta-company": company
                },
                conditions=conditions
            )
            
            if presigned_post is None:
                return {'statusCode': 500, 'body': "Error generating presigned URL for upload"}

            base_url = presigned_post['url']
            fields = presigned_post['fields']

            upload_url = f"{base_url}, fields: {fields}"

            return {
                'upload_url':upload_url
                }  
            
        elif action == "UploadContextDocument":
            company = event.get('company')
            document_name =  event.get('document_name')

            object_key = f'input/{company}/{document_name}'

            presigned_post = create_presigned_post(bucket_name=BUCKET_CONTEXT_DOCUMENTS, object_key=object_key)
            
            if presigned_post is None:
                return {'statusCode': 500, 'body': "Error generating presigned URL for upload"}

            base_url = presigned_post['url']
            fields = presigned_post['fields']

            upload_url = f"{base_url}, fields: {fields}"

            return {
                'upload_url':upload_url
                } 

        elif action == "DownloadFiscaliaDocuments":
            s3_key = event.get('s3_key')

            object_key = f'input/{s3_key}'

            download_url = create_presigned_url(bucket_name=BUCKET_DOCUMENTS, object_key=object_key)
            if download_url is None:
                return {'statusCode': 500, 'body': "Error generating presigned URL for download"}
            
            return {
                'download_url': download_url 
                }

        elif action == "DownloadContextDocuments":
            s3_key = event.get('s3_key')

            download_url = create_presigned_url(bucket_name=BUCKET_CONTEXT_DOCUMENTS, object_key=s3_key)
            if download_url is None:
                return {'statusCode': 500, 'body': "Error generating presigned URL for download"}
            
            return {
                'download_url': download_url 
                }

        else:
            return {'statusCode': 400, 'body': "Invalid action. Use 'UploadFiscaliaDocuments' or 'DownloadFiscaliaDocuments'."}

    except KeyError as e:
        print(f"KeyError: {e} - Check the event structure")
        return {'statusCode': 400, 'body': f"Missing key: {str(e)}"}

def create_presigned_post(bucket_name: str, object_key: str, fields=None, conditions=None, expiration=3600):
    try:
        response = s3_client.generate_presigned_post(
            bucket_name, 
            object_key, 
            Fields=fields, 
            Conditions=conditions, 
            ExpiresIn=expiration,
        )
    except ClientError as ex:
        print(ex)
        return None

    return response

def create_presigned_url(bucket_name: str, object_key: str, expiration=3600):
    try:
        # Generar la URL presignada para descarga
        response = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': bucket_name, 'Key': object_key},
            ExpiresIn=expiration
        )
    except ClientError as ex:
        print(ex)
        return None

    return response

def upload_metadata_to_s3(bucket_name: str, metadata_key: str, metadata_content: dict):
    try:
        s3_client.put_object(
            Bucket=bucket_name,
            Key=metadata_key,
            Body=json.dumps(metadata_content),
            ContentType='application/json'
        )
    except ClientError as ex:
        print(f"Error uploading metadata: {ex}")