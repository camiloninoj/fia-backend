import json
import os
import boto3

s3 = boto3.client('s3', region_name=os.environ["REGION"])

# Nombres de recurso desde el entorno (no fijados en el código).
DOCUMENTS_TABLE = os.environ["TABLE_FIA_DOCUMENTS"]
DOCUMENTS_BUCKET = os.environ["BUCKET_DOCUMENTS"]

#utils lambda
from deleted_documents import delete_documents_from_dynamo_and_s3
from query_dynamo import get_documents_by_company 
from process_zip_file import process_zip_document, save_documents_and_metadata

def lambda_handler(event, context):
    action = event.get("action")
    
    if action == "GetFiscalIADocuments":
        company_value = event.get("company")

        if not company_value:
            print("Missing 'client' parameter in event.")
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "Missing 'client' parameter"})
            }

        try:
            # Obtener documentos del cliente
            print(f"Fetching documents for client: {company_value}")
            documents = get_documents_by_company(company_value)

            if "error" in documents:
                print(f"Error fetching documents: {documents['error']}")
                return {
                    "statusCode": 500,
                    "body": json.dumps({"error": documents["error"]})
                }

            # Transformar documentos
            transformed_documents = []
            for doc in documents:
                document_name = doc.get('document_name', '')
                file_extension = os.path.splitext(document_name)[1][1:]
                s3_key = doc.get('s3_key', '')

                transformed_doc = {
                    "path": doc.get('path_folder', ''),
                    "document_name": doc.get('document_name', ''),
                    "extension": file_extension,
                    "key": s3_key
                }
                transformed_documents.append(transformed_doc)
                
            return transformed_documents

        except Exception as e:
            print(f"Unhandled error: {e}")
            return {
                "statusCode": 500,
                "body": json.dumps({"error": str(e)})
            }

    elif action == "DeleteDocument":
        key_value = event.get("s3_key")
        company_value = event.get("company")   

        if not key_value:
            print("Missing 's3_key' parameter in event.")
            return {
                "status": 400,  
                "message": json.dumps({"error": "Missing 's3_key' parameter"})  
            } 

        try:
            print(f"Deleting document from DynamoDB and S3: Key={key_value}")
            result = delete_documents_from_dynamo_and_s3(
                    table_name = DOCUMENTS_TABLE,
                    bucket_name = DOCUMENTS_BUCKET,
                    key_value = key_value,
                    company_value = company_value
                    )

            if result["status"] == "success":
                return {
                    "status": 200,  
                    "message": result["message"]
                }
            else:
                return {
                    "status": 500,  
                    "message": result["message"] 
                }

        except Exception as e:
            print(f"Unhandled error: {e}")
            return {
                "status": 500,  
                "message": str(e)
            }

    elif action == 'ProcessZipFile':

        s3_key = event.get('s3_key')
        user_name = event.get('user_name')
        company = event.get('company')

        if not s3_key or not user_name or not company:
            return {
                "status": 400,
                "message": "Missing 's3_key', 'user_name', or 'company' parameter"
            }

        try:
            result = process_zip_document(s3_key)

            if result["status"] != "success":
                return {
                    "status": 500,
                    "message": f"Error processing ZIP: {result['message']}"
                }

            # Guardar archivos extraídos en DynamoDB y S3
            save_result = save_documents_and_metadata(company, result["extracted_files"], user_name)

            if save_result["status"] != "success":
                return {
                    "status": 500,
                    "message": f"Error saving documents: {save_result['message']}"
                }

            # Eliminar el ZIP original después de procesarlo
            s3.delete_object(Bucket=DOCUMENTS_BUCKET, Key=s3_key)

            total_files = len(result["extracted_files"])
            folder_structure = result["folder_structure"]

            return {
                "status": 200,
                "message": f"ZIP processed successfully. {total_files} documents saved. {folder_structure}"
            }

        except Exception as e:
            print(f"Unhandled error while processing ZIP: {e}")
            return {
                "status": 500,
                "message": f"Internal error: {str(e)}"
            }




