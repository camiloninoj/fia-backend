import boto3
import os

# Cliente de Cognito. Región e identificador del grupo de usuarios desde el
# entorno, como el resto de funciones.
cognito = boto3.client("cognito-idp", region_name=os.environ["REGION"])
user_pool_id = os.environ["COGNITO_USER_POOL_ID"]


def create_cognito_user(email, company):
    """
    Crea un usuario en el grupo de usuarios de Cognito.

    El nombre de usuario es el propio correo. La empresa se guarda en el
    atributo personalizado 'custom:company', que es el que la aplicación lee
    para aislar los datos por empresa.

    Cognito envía al usuario un correo con su contraseña temporal; queda en
    estado FORCE_CHANGE_PASSWORD hasta que la restablece en el primer acceso.
    Este es el mismo procedimiento con el que se dieron de alta los usuarios
    corporativos durante la migración.
    """
    if not email or not company:
        return {
            "success": False,
            "message": "Faltan parámetros: se requieren 'email' y 'company'.",
        }

    try:
        cognito.admin_create_user(
            UserPoolId=user_pool_id,
            Username=email,
            UserAttributes=[
                {"Name": "email", "Value": email},
                {"Name": "email_verified", "Value": "true"},
                {"Name": "custom:company", "Value": company},
            ],
            DesiredDeliveryMediums=["EMAIL"],
        )

        print(f"Usuario creado en Cognito: {email} (empresa: {company})")
        return {
            "success": True,
            "message": f"Usuario {email} creado correctamente.",
        }

    except cognito.exceptions.UsernameExistsException:
        print(f"El usuario {email} ya existe en Cognito.")
        return {
            "success": False,
            "message": f"El usuario {email} ya existe.",
        }

    except Exception as e:
        print(f"Error creando el usuario {email}: {e}")
        return {
            "success": False,
            "message": f"Error creando el usuario: {str(e)}",
        }
