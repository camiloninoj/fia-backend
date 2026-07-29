import boto3
import os
import uuid
import json
from datetime import datetime
from langchain.memory import ConversationBufferMemory
from langchain.prompts import PromptTemplate

# Inicializacion del cliente de Bedrock.
#
# La region y los identificadores se reciben del entorno en lugar de fijarse
# en el codigo. De ese modo el mismo paquete opera en cualquier region: los
# valores los inyecta Terraform al declarar la funcion.
bedrock_client_agent = boto3.client(
    "bedrock-agent-runtime",
    region_name=os.environ["REGION"],
)

agent_id       = os.environ["AGENT_CHAT_ID"]
agent_alias_id = os.environ["AGENT_CHAT_ALIAS_ID"]
bucket_name    = os.environ["BUCKET_CONTEXT_DOCUMENTS"]

# Configuración de memoria para el historial de conversación
memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)

prompt_template = PromptTemplate(
    input_variables=["chat_history", "user_message"],
    template="Contexto de conversación:\n{chat_history}\nMensaje del usuario: {user_message}\nRespuesta:"
)

def generate_bot_response_without_kb(user_message_body, session_id, doc_name=None, doc_format=None, file_path=None):
    try:
        if not user_message_body:
            raise ValueError("El mensaje del usuario no puede estar vacío.")

        if doc_name and doc_format and file_path:
            document_s3_uri = f"s3://{bucket_name}/{file_path}"
            print(f"[DEBUG] Documento adjunto: {doc_name} ({doc_format}) en {document_s3_uri}")

            prompt = f"""
            Analiza el contenido del siguiente documento adjunto: '{doc_name}'.
            Extrae el texto completo del documento y responde de acuerdo con su contenido.

            Usuario: {user_message_body}
            Responde solo en base a la información contenida en el documento.
            """

            invoke_params = {
                "agentId": agent_id,
                "agentAliasId": agent_alias_id,
                "sessionId": str(uuid.uuid4()), 
                "enableTrace": True,
                "inputText": prompt,
                "sessionState": {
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
            }

        else:
            prompt = prompt_template.format(user_message=user_message_body, chat_history=memory.buffer)

            invoke_params = {
                "agentId": agent_id,
                "agentAliasId": agent_alias_id,
                "sessionId": session_id,
                "enableTrace": True,
                "inputText": prompt,
                "sessionState": {}
            }

        # Debug: Verificar parámetros antes de enviar
        print(f"[DEBUG] Parámetros enviados a Bedrock: {json.dumps(invoke_params, indent=2)}")

        # Llamar al agente de Bedrock
        response = bedrock_client_agent.invoke_agent(**invoke_params)

        # Procesar la respuesta del agente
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
        print(f"[ERROR] Error generando la respuesta del bot: {e}")
        return {
            "response": "Hubo un error al generar la respuesta.",
            "createdAt": datetime.utcnow().isoformat()
        }
