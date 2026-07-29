import boto3
import os
import uuid
from datetime import datetime
from langchain.memory import ConversationBufferMemory
from langchain.prompts import PromptTemplate

# Configuracion del cliente de Bedrock.
#
# La region y los identificadores se reciben del entorno en lugar de fijarse
# en el codigo. De ese modo el mismo paquete opera en cualquier region: los
# valores los inyecta Terraform al declarar la funcion.
bedrock_client_agent = boto3.client(
    "bedrock-agent-runtime",
    region_name=os.environ["REGION"],
)

agent_id = os.environ["AGENT_MAIN_ID"]

# Dos alias del mismo agente, uno por cada camino: consulta a la base de
# conocimiento cuando no hay documento, y atencion exclusiva al archivo
# cuando lo hay.
agent_alias_id_default  = os.environ["AGENT_MAIN_ALIAS_ID"]
agent_alias_id_document = os.environ["AGENT_MAIN_ALIAS_ID_DOCUMENT"]

knowledge_base_id = os.environ["KNOWLEDGE_BASE_ID"]
bucket_name       = os.environ["BUCKET_CONTEXT_DOCUMENTS"]

# Memoria para la conversación
memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)

# Template del prompt
prompt_template = PromptTemplate(
    input_variables=["chat_history", "user_message"],
    template="Contexto de conversación:\n{chat_history}\nMensaje del usuario: {user_message}\nRespuesta:"
)

def generate_bot_response_with_kb(user_message_body, session_id, company, doc_name=None, doc_format=None, file_path=None):
    try:  
        if not user_message_body:
            raise ValueError("El mensaje del usuario no puede estar vacío.")

        # Filtro para la KB
        tenant_filter = {"equals": {"key": "tenantid", "value": company}}

        # URI del documento en S3 si está presente
        document_s3_uri = f"s3://{bucket_name}/{file_path}" if file_path else None

        # Si el mensaje contiene un documento
        if doc_name and doc_format and file_path:
            prompt = f"""
            Analiza el contenido del siguiente documento adjunto: '{doc_name}'.
            Extrae el texto completo del documento y responde de acuerdo con su contenido.

            Usuario: {user_message_body}
            Responde solo en base a la información contenida en el documento.
            """

            session_state = {
                "files": [
                    {
                        "name": doc_name,
                        "source": {
                            "s3Location": {
                                "uri": document_s3_uri  
                            },
                            "sourceType": "S3" 
                        },
                        "useCase": "CHAT"
                    }
                ]
            }
            agent_alias_id = agent_alias_id_document  # Alias específico para documento

        else:  # Sin documento, usamos el filtro con Knowledge Base
            prompt = prompt_template.format(user_message=user_message_body, chat_history=memory.buffer)

            session_state = {
                "files": [],
                "knowledgeBaseConfigurations": [
                    {   
                        "knowledgeBaseId": knowledge_base_id,
                        "retrievalConfiguration": {
                            "vectorSearchConfiguration": {
                                "filter": tenant_filter
                            }
                        }
                    }
                ]
            }
            agent_alias_id = agent_alias_id_default  # Alias por defecto

        # Parámetros de invocación
        invoke_params = {
            "agentId": agent_id,
            "agentAliasId": agent_alias_id,
            "sessionId": session_id,
            "inputText": prompt,
            "sessionState": session_state,  
            "enableTrace": True
        }

        # Llamar al agente de Bedrock
        response = bedrock_client_agent.invoke_agent(**invoke_params)

        # Procesamiento de la respuesta
        bot_response = ""
        for event in response.get("completion", []):
            if "chunk" in event:
                bot_response += event["chunk"]["bytes"].decode('utf-8')

        # Guardar en memoria si no es un documento
        if not file_path:
            memory.buffer.append({"role": "assistant", "content": bot_response})

        return {
            "messageId": str(uuid.uuid4()),
            "response": bot_response,
            "createdAt": datetime.utcnow().isoformat()
        }

    except Exception as e: 
        print(f"[ERROR] Error generando la respuesta del bot con KB: {e}")
        return {
            "response": "Hubo un error al generar la respuesta.",
            "createdAt": datetime.utcnow().isoformat()
        }
