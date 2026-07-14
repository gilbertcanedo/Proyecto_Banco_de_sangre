"""
Lógica de creación de Usuario + PersonalResponsable en un solo paso, y
generación de contraseña inicial temporal.
"""
import secrets
import string

from django.contrib.auth.models import User
from django.db import transaction


def generar_password_temporal(longitud=10):
    """
    Genera una contraseña aleatoria legible (letras + dígitos, sin
    caracteres ambiguos como 0/O/1/l) para mostrarla una sola vez al crear
    un usuario nuevo.
    """
    alfabeto = "".join(
        c for c in string.ascii_letters + string.digits if c not in "0O1lI"
    )
    return "".join(secrets.choice(alfabeto) for _ in range(longitud))


@transaction.atomic
def crear_usuario_para_personal(username, email, first_name, last_name):
    """
    Crea un auth.User nuevo con una contraseña temporal aleatoria.
    Devuelve (user, password_en_texto_plano) -- la contraseña en texto
    plano NUNCA se persiste en ningún lado más que en este valor de retorno,
    que la vista muestra una sola vez y descarta.
    """
    password = generar_password_temporal()

    user = User.objects.create_user(
        username=username,
        email=email or "",
        password=password,
        first_name=first_name or "",
        last_name=last_name or "",
    )

    return user, password
