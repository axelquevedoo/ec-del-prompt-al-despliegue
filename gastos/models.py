"""
Capa de persistencia: modelo Gasto.

Cada gasto pertenece a un usuario (propietario). Las reglas de negocio se aplican
en tres niveles: formulario (forms.py), modelo (clean) y base de datos
(CheckConstraint), para que no puedan saltarse aunque se omita la interfaz.
"""
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinLengthValidator, MinValueValidator
from django.db import models
from django.utils import timezone

MONTO_MINIMO = Decimal("0.01")
MONTO_MAXIMO = Decimal("1000000.00")
FECHA_MINIMA = date(2000, 1, 1)


class Categoria(models.TextChoices):
    ALIMENTACION = "ALI", "Alimentación"
    TRANSPORTE = "TRA", "Transporte"
    HOGAR = "HOG", "Hogar"
    SALUD = "SAL", "Salud"
    EDUCACION = "EDU", "Educación"
    ENTRETENIMIENTO = "ENT", "Entretenimiento"
    OTROS = "OTR", "Otros"


class GastoQuerySet(models.QuerySet):
    def de(self, usuario):
        """Único punto de acceso a los gastos: siempre filtrados por propietario."""
        return self.filter(propietario=usuario)


class Gasto(models.Model):
    propietario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="gastos",
        editable=False,  # nunca se expone en formularios
    )
    concepto = models.CharField("concepto", max_length=120, validators=[MinLengthValidator(2)])
    monto = models.DecimalField(
        "monto (MXN)", max_digits=10, decimal_places=2,
        validators=[MinValueValidator(MONTO_MINIMO), MaxValueValidator(MONTO_MAXIMO)],
    )
    fecha = models.DateField("fecha")
    categoria = models.CharField("categoría", max_length=3, choices=Categoria.choices,
                                 default=Categoria.OTROS)
    nota = models.TextField("nota", max_length=500, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    objects = GastoQuerySet.as_manager()

    class Meta:
        ordering = ["-fecha", "-id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(monto__gt=0), name="gasto_monto_positivo"),
        ]
        indexes = [models.Index(fields=["propietario", "-fecha"])]

    def __str__(self):
        return f"{self.concepto} (${self.monto})"

    def clean(self):
        super().clean()
        if self.concepto is not None:
            self.concepto = self.concepto.strip()
            if len(self.concepto) < 2:
                raise ValidationError({"concepto": "Escribe un concepto de al menos 2 caracteres."})
        if self.fecha:
            if self.fecha > timezone.localdate():
                raise ValidationError({"fecha": "La fecha no puede estar en el futuro."})
            if self.fecha < FECHA_MINIMA:
                raise ValidationError({"fecha": "La fecha no puede ser anterior al 1 de enero de 2000."})
