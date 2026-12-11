"""
Procedimiento de inicialización: crea los dos usuarios de demostración con datos
ficticios. Las contraseñas NO están en el código: se leen de las variables de
entorno DEMO_PASSWORD_A y DEMO_PASSWORD_B (archivo .env).

Uso:  python manage.py crear_demo
"""
import os
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from gastos.models import Categoria, Gasto

USUARIOS = [
    ("ana_demo", "DEMO_PASSWORD_A", [
        ("Despensa semanal", "845.30", 1, Categoria.ALIMENTACION, "Supermercado"),
        ("Recarga tarjeta de transporte", "200.00", 2, Categoria.TRANSPORTE, ""),
        ("Libro de estadística", "420.00", 5, Categoria.EDUCACION, "Usado, en buen estado"),
    ]),
    ("beto_demo", "DEMO_PASSWORD_B", [
        ("Consulta médica", "550.00", 3, Categoria.SALUD, ""),
    ]),
]


class Command(BaseCommand):
    help = "Crea (o actualiza) los usuarios de demostración ana_demo y beto_demo con gastos ficticios."

    @transaction.atomic
    def handle(self, *args, **opciones):
        User = get_user_model()
        hoy = timezone.localdate()
        for usuario, var, gastos in USUARIOS:
            clave = os.environ.get(var)
            if not clave:
                raise CommandError(f"Falta la variable de entorno {var} (defínela en .env).")
            try:
                validate_password(clave)
            except ValidationError as e:
                raise CommandError(f"{var} no cumple la política de contraseñas: {' '.join(e.messages)}")
            u, creado = User.objects.get_or_create(username=usuario)
            u.set_password(clave)          # se guarda con Argon2id
            u.save()
            if creado:
                for concepto, monto, dias, cat, nota in gastos:
                    Gasto.objects.create(propietario=u, concepto=concepto, monto=Decimal(monto),
                                         fecha=hoy - timedelta(days=dias), categoria=cat, nota=nota)
            self.stdout.write(self.style.SUCCESS(
                f"{'Creado' if creado else 'Actualizado'}: {usuario} "
                f"({Gasto.objects.filter(propietario=u).count()} gastos)"))
