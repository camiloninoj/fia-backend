import json
import boto3
import time
import os


# Region y recursos desde el entorno (no fijados en el codigo).
# os.environ[...] y no .get(...) para que falle explicito si falta la variable,
# igual que en el orquestador y FIADocuments. El codigo heredado apuntaba a
# us-east-1 con la KB y el data source de Virginia: al pulsar "Actualizar" en
# Frankfurt lanzaba la ingesta en la region equivocada y el documento nunca se
# indexaba en la KB real.
REGION = os.environ["REGION"]
data_source_id = os.environ["KNOWLEDGE_BASE_DATA_SOURCE_ID"]
knowledge_base_id = os.environ["KNOWLEDGE_BASE_ID"]
description = "Sincronización de base de conocimientos"

# Inicializa el cliente de Bedrock en la region correcta.
bedrock = boto3.client('bedrock-agent', region_name=REGION)

def sincronizated_knowledge_base():
    try:
        print("[DEBUG] Iniciando trabajo de ingesta en Bedrock...")  
        response = bedrock.start_ingestion_job(
            dataSourceId=data_source_id,
            knowledgeBaseId=knowledge_base_id,
            description=description
        )
        print("[DEBUG] Respuesta de Bedrock:", response)  

        ingestion_job_id = response['ingestionJob']['ingestionJobId']
        status = response['ingestionJob']['status']

        print(f"[DEBUG] Trabajo de ingesta iniciado. ID: {ingestion_job_id}, Estado: {status}")  

        # Devuelve el formato esperado por el resolver
        return {
            "status": "success",  # Cambia esto a "success" si la operación fue exitosa
            "message": f"Trabajo de ingesta iniciado. ID: {ingestion_job_id}, Estado: {status}"
        }
    except Exception as e:
        print(f"[ERROR] Error al iniciar el trabajo de ingesta: {str(e)}")  
        return {
            "status": "error",  # Cambia esto a "error" si ocurrió un error
            "message": f"Error al iniciar el trabajo de ingesta: {str(e)}"
        }