import boto3
import os

# Cliente de Cognito. Región e identificador del grupo de usuarios desde el
# entorno, como el resto de funciones.
cognito = boto3.client("cognito-idp", region_name=os.environ["REGION"])
user_pool_id = os.environ["COGNITO_USER_POOL_ID"]


def delete_cognito_user(username):
    """
    Elimina un usuario del grupo de usuarios de Cognito por su nombre de
    usuario (que es el correo con el que se creó).
    """
    if not username:
        return {
            "success": False,
            "message": "Falta el parámetro 'username'.",
        }

    try:
        cognito.admin_delete_user(
            UserPoolId=user_pool_id,
            Username=username,
        )

        print(f"Usuario eliminado de Cognito: {username}")
        return {
            "success": True,
            "message": f"Usuario {username} eliminado correctamente.",
        }

    except cognito.exceptions.UserNotFoundException:
        print(f"El usuario {username} no existe en Cognito.")
        return {
            "success": False,
            "message": f"El usuario {username} no existe.",
        }

    except Exception as e:
        print(f"Error eliminando el usuario {username}: {e}")
        return {
            "success": False,
            "message": f"Error eliminando el usuario: {str(e)}",
        }
