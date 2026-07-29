import json
import boto3
from sincronizated_knowledge_base import sincronizated_knowledge_base

def lambda_handler(event, context):
    
    action = event.get("action")
        
    if action == "syncKnowledgeBase":
        try:
            print("[DEBUG] Iniciando sincronización de la base de conocimientos...") 
            result = sincronizated_knowledge_base()
            print("[DEBUG] Resultado de la sincronización:", result) 
            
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
            print(f"[ERROR] Error en la función Lambda: {str(e)}")  
            return {
                "status": 500, 
                "message": f"Error en la función Lambda: {str(e)}"
            }
    else:
        print("[ERROR] Acción no válida:", action)  
        return {
            "status": 400, 
            "message": "Acción no válida."
        }