import boto3
import os
import json

# Cliente de Bedrock y de SSM. Región desde el entorno.
bedrock = boto3.client("bedrock-runtime", region_name=os.environ["REGION"])
ssm = boto3.client("ssm")

# Modelo de generación del resumen. Se recibe del entorno (no se fija en el
# código), igual que el resto de identificadores. Requiere la variable
# SUMMARY_MODEL_ID inyectada por Terraform en el módulo compute.
model_id = os.environ["SUMMARY_MODEL_ID"]

# Configuración del resumen desde la parametría (SSM), como en el manejador.
summary_prompt = ssm.get_parameter(
    Name="/fiscalia/conversation/summary/prompt", WithDecryption=True
)["Parameter"]["Value"]
max_tokens = int(
    ssm.get_parameter(Name="/fiscalia/model/max_tokens", WithDecryption=True)["Parameter"]["Value"]
)
temperature = float(
    ssm.get_parameter(Name="/fiscalia/model/temperature", WithDecryption=True)["Parameter"]["Value"]
)


def _format_messages(messages):
    """
    Convierte los mensajes en formato crudo de DynamoDB a un texto legible
    para el modelo. Cada mensaje trae 'sender' y 'text' con tipo {"S": ...}.
    """
    lines = []
    for m in messages:
        sender = m.get("sender", {}).get("S", "")
        text = m.get("text", {}).get("S", "")
        if text:
            lines.append(f"{sender}: {text}")
    return "\n".join(lines)


def generate_bot_summary(messages):
    """
    Genera un título y un resumen para la conversación a partir de sus últimos
    mensajes.

    Retorna:
      - {"title": ..., "summary": ...} si el modelo respondió correctamente.
      - {"response": <detalle>} si hubo un error. El manejador comprueba
        justamente la ausencia de la clave 'response' antes de guardar, de modo
        que ante un error no se escribe nada y se conserva el marcador previo.
    """
    try:
        conversation_text = _format_messages(messages)

        instruction = (
            f"{summary_prompt}\n\n"
            "Devuelve tu respuesta únicamente como un objeto JSON con dos "
            "campos: \"title\" (un título breve para la conversación) y "
            "\"summary\" (un resumen conciso). No añadas texto fuera del JSON.\n\n"
            f"Conversación:\n{conversation_text}"
        )

        response = bedrock.converse(
            modelId=model_id,
            messages=[{"role": "user", "content": [{"text": instruction}]}],
            inferenceConfig={
                "maxTokens": max_tokens,
                "temperature": temperature,
            },
        )

        text_response = response["output"]["message"]["content"][0]["text"].strip()

        # El modelo puede envolver el JSON en texto o vallas de código; se
        # extrae el objeto entre la primera llave y la última.
        start = text_response.find("{")
        end = text_response.rfind("}")
        if start == -1 or end == -1:
            print(f"El modelo no devolvió JSON reconocible: {text_response[:120]}")
            return {"response": "El modelo no devolvió un JSON válido."}

        parsed = json.loads(text_response[start:end + 1])

        title = parsed.get("title")
        summary = parsed.get("summary")
        if not title or not summary:
            print(f"JSON sin title/summary: {parsed}")
            return {"response": "El modelo no devolvió title y summary."}

        return {"title": title, "summary": summary}

    except Exception as e:
        print(f"Error generando el resumen: {e}")
        return {"response": str(e)}
