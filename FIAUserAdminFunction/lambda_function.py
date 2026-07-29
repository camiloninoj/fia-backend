from create_user import create_cognito_user
from delete_user import delete_cognito_user

def lambda_handler(event, context):
    action = event.get("action")
    arguments = event.get("arguments", {})

    if action == "FiaCreateSubsidiary":
        email = arguments.get("email")
        company = arguments.get("company")
        return create_cognito_user(email, company)

    elif action == "FiaDeleteSubsidiary":
        username = arguments.get("username")
        return delete_cognito_user(username)

    else:
        return {
            "success": False,
            "message": "Acción no reconocida. Use 'FiaCreateSubsidiary' o 'FiaDeleteSubsidiary'."
        }
