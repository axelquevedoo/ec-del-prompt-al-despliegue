"""Validación de entradas en el servidor (los atributos HTML son sólo ayuda visual)."""
from django import forms

from .models import Gasto, MONTO_MAXIMO, MONTO_MINIMO


class GastoForm(forms.ModelForm):
    class Meta:
        model = Gasto
        # El propietario NO está en la lista: lo asigna la vista con request.user.
        fields = ["concepto", "monto", "fecha", "categoria", "nota"]
        widgets = {
            "concepto": forms.TextInput(attrs={"placeholder": "Ej. Comida en la cafetería", "autofocus": True}),
            "monto": forms.NumberInput(attrs={"step": "0.01", "min": str(MONTO_MINIMO), "max": str(MONTO_MAXIMO)}),
            "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "nota": forms.Textarea(attrs={"rows": 3, "maxlength": 500,
                                          "placeholder": "Opcional"}),
        }
        error_messages = {
            "concepto": {"required": "El concepto es obligatorio.",
                         "max_length": "El concepto debe tener máximo 120 caracteres."},
            "monto": {"required": "El monto es obligatorio.",
                      "invalid": "Escribe un monto válido, por ejemplo 125.50.",
                      "min_value": "El monto debe ser mayor que 0.",
                      "max_value": "El monto no puede ser mayor que 1,000,000.",
                      "max_decimal_places": "El monto admite máximo 2 decimales."},
            "fecha": {"required": "La fecha es obligatoria.",
                      "invalid": "Escribe una fecha válida."},
            "categoria": {"invalid_choice": "Elige una categoría de la lista."},
            "nota": {"max_length": "La nota debe tener máximo 500 caracteres."},
        }


class FiltroForm(forms.Form):
    categoria = forms.ChoiceField(
        required=False, label="Categoría",
        choices=[("", "Todas")] + list(Gasto._meta.get_field("categoria").choices),
    )
