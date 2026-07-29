import json
from sqs_conversation import send_message

def lambda_handler(event, context):
    for r in event["Records"]:
        if r["eventName"] == "INSERT":
            keys = r["dynamodb"]["Keys"]
            send_message(keys["company"]["S"], keys["created_at"]["S"])
    
    return {
        'statusCode': 200,
        'body': json.dumps('Process complete')
    }
