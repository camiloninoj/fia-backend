import time
import os
import boto3
import uuid
import json
from datetime import datetime
from dynamo_utils import store_question_responses_dynamodb


# AWS clients
bedrock_client_model = boto3.client("bedrock-runtime", region_name="us-east-1")
ssm = boto3.client('ssm')

# Load model parameters from SSM
model_id = "anthropic.claude-3-5-sonnet-20240620-v1:0"
system = ssm.get_parameter(Name='/fiscalia/model/system', WithDecryption=True)['Parameter']['Value']
max_tokens = int(ssm.get_parameter(Name='/fiscalia/model/max_tokens', WithDecryption=True)['Parameter']['Value'])
temperature = float(ssm.get_parameter(Name='/fiscalia/model/temperature', WithDecryption=True)['Parameter']['Value'])

def get_model_response(prompt):
    """Obtiene respuesta del modelo con manejo de reintentos."""
    print(f"Iniciando solicitud al modelo para: {prompt[:50]}...")
    max_retries = 5
    retry_delay = 30  # Retardo inicial aumentado a 30 segundos

    for attempt in range(max_retries):
        try:
            conversation = [{"role": "user", "content": [{"text": prompt}]}]
            system_message_config = [{"text": system}]

            print(f"Enviando solicitud a Bedrock (Intento {attempt + 1})...")
            response = bedrock_client_model.converse(
                modelId=model_id,
                system=system_message_config,
                messages=conversation,
                inferenceConfig={
                    "maxTokens": max_tokens,
                    "stopSequences": ["\n\nHuman:"],
                    "temperature": temperature,
                    "topP": 1
                },
                additionalModelRequestFields={"top_k": 250}
            )
            print("Respuesta recibida de Bedrock.")
            text_response = response['output']['message']['content'][0]['text']
            print(f"Texto extraído: {text_response[:50]}...")
            return text_response  # RETORNA la respuesta si es exitosa

        except bedrock_client_model.exceptions.ThrottlingException as e:
            print(f"ThrottlingException (Intento {attempt + 1}) para '{prompt[:50]}...': {e}")
            if attempt < max_retries - 1:
                time.sleep(retry_delay) #Espera aqui
                retry_delay *= 2  # Backoff exponencial más agresivo
                print(f"Reintentando en {retry_delay} segundos...")
            else:
                print(f"Máximos reintentos alcanzados para '{prompt[:50]}...'.")
                raise  # Relanza la excepción después de agotar los reintentos
        except Exception as e:
            print(f"Error en get_model_response para '{prompt[:50]}...': {e}")
            if os.environ.get('DEBUG_MODE') == 'TRUE':
                print(f"Detalles del error: {json.dumps(response, indent=2) if 'response' in locals() else 'No response object available'}")
            raise  # Relanza cualquier otra excepción
        finally:
            print(f"Finalizada la solicitud al modelo para: {prompt[:50]}...")

def lambda_handler(event, context):
    try:
        if isinstance(event.get('body'), str):
            body = json.loads(event.get('body'))
        else:
            body = event

        prompts_data = body.get('prompts', [])

        if not prompts_data:
            return {'statusCode': 400, 'body': json.dumps({'error': 'No prompts provided'})}

        responses = []
        for prompt_item in prompts_data: #bucle para procesar cada prompt
            prompt = prompt_item.get('prompt')
            metadata = prompt_item.get('metadata', {})
            try:
                print(f"Procesando prompt en lambda_handler: {prompt[:50]}...")
                response = get_model_response(prompt) #llama a la funcion
                print(f"Respuesta obtenida en lambda_handler: {response[:50]}...")

                timestamp = datetime.utcnow().isoformat()
                uuid_value = str(uuid.uuid4())
                store_question_responses_dynamodb(timestamp, uuid_value, prompt, response, "response_register")

                responses.append({
                    'prompt': prompt, 'response': response, 'uuid': uuid_value, 'timestamp': timestamp, 'metadata': metadata
                })
                print("Esperando 30 segundos entre prompts")
                time.sleep(30) #Espera aqui entre prompts
            except Exception as e:
                print(f"Error procesando prompt '{prompt[:50]}...' en lambda_handler: {e}")
                responses.append({'prompt': prompt, 'error': str(e), 'metadata': metadata})

        return {'statusCode': 200, 'body': json.dumps({'message': 'Procesamiento completado', 'results': responses})}

    except Exception as e:
        print(f"Error general en lambda_handler: {e}")
        return {'statusCode': 500, 'body': json.dumps({'error': 'Error interno'})}