import json
import boto3
import time


# Inicializa el cliente de Bedrock
bedrock = boto3.client('bedrock-agent', region_name='us-east-1')

# Parámetros para StartIngestionJob
data_source_id = "QTNCSLV1R6"  
knowledge_base_id = "H19O41WB2O"  # ID de la base de conocimientos
description = "Sincronización de base de conocimientos"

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