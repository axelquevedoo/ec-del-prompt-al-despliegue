"""Formulario de acceso con mensajes claros y límite de intentos fallidos."""
import hashlib

from django.contrib.auth.forms import AuthenticationForm
from django.core.cache import cache
from django.core.exceptions import ValidationError

MAX_INTENTOS = 5
VENTANA_SEGUNDOS = 15 * 60


def _clave_intentos(usuario, ip):
    # Se guarda un hash: el nombre de usuario no queda en texto plano en la caché.
    base = f"{(usuario or '').strip().lower()}|{ip}".encode()
    return "login_fallidos:" + hashlib.sha256(base).hexdigest()


class FormularioAcceso(AuthenticationForm):
    error_messages = {
        # Mismo mensaje si falla el usuario o la contraseña: no revela qué usuarios existen.
        "invalid_login": "Usuario o contraseña incorrectos. Verifica tus datos e inténtalo de nuevo.",
        "inactive": "Esta cuenta está desactivada.",
        "bloqueado": "Demasiados intentos fallidos. Espera 15 minutos antes de volver a intentarlo.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Usuario"
        self.fields["password"].label = "Contraseña"

    def clean(self):
        ip = self.request.META.get("REMOTE_ADDR", "") if self.request else ""
        clave = _clave_intentos(self.data.get("username"), ip)
        if cache.get(clave, 0) >= MAX_INTENTOS:
            # Bloqueo temporal: ni siquiera se verifica la contraseña (frena la fuerza bruta).
            raise ValidationError(self.error_messages["bloqueado"], code="bloqueado")
        try:
            datos = super().clean()
        except ValidationError:
            cache.set(clave, cache.get(clave, 0) + 1, VENTANA_SEGUNDOS)
            raise
        cache.delete(clave)
        return datos
