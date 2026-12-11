"""Formulario de acceso con mensajes de error claros en español."""
from django.contrib.auth.forms import AuthenticationForm


class FormularioAcceso(AuthenticationForm):
    error_messages = {
        # Mismo mensaje si falla el usuario o la contraseña: no revela qué usuarios existen.
        "invalid_login": "Usuario o contraseña incorrectos. Verifica tus datos e inténtalo de nuevo.",
        "inactive": "Esta cuenta está desactivada.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Usuario"
        self.fields["password"].label = "Contraseña"
