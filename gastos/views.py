"""
Capa de servidor: sesión, permisos y orquestación del CRUD.

Reglas que se cumplen en TODAS las vistas:
  * @login_required: sin sesión válida se redirige al login y no se entregan datos.
  * Gasto.objects.de(request.user): toda consulta se filtra por el propietario.
    Si el ID pertenece a otro usuario se responde 404 (no se revela que existe).
  * Las operaciones que cambian datos sólo aceptan POST con token CSRF.
  * @never_cache (Cache-Control: no-store): tras cerrar sesión, el botón Atrás del
    navegador no puede mostrar datos privados guardados en caché.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .forms import FiltroForm, GastoForm
from .models import Gasto


def _gasto_del_usuario(request, pk):
    return get_object_or_404(Gasto.objects.de(request.user), pk=pk)


@never_cache
@login_required
@require_http_methods(["GET"])
def lista(request):
    gastos = Gasto.objects.de(request.user)
    filtro = FiltroForm(request.GET or None)
    if filtro.is_valid() and filtro.cleaned_data["categoria"]:
        gastos = gastos.filter(categoria=filtro.cleaned_data["categoria"])
    resumen = gastos.aggregate(total=Sum("monto"), cantidad=Count("id"))
    return render(request, "gastos/lista.html", {
        "gastos": gastos, "filtro": filtro,
        "total": resumen["total"] or 0, "cantidad": resumen["cantidad"],
        "hay_gastos": Gasto.objects.de(request.user).exists(),
    })


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def crear(request):
    form = GastoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        gasto = form.save(commit=False)
        gasto.propietario = request.user          # identidad tomada de la sesión
        gasto.save()
        messages.success(request, f"Gasto «{gasto.concepto}» registrado.")
        return redirect("gastos:lista")
    return render(request, "gastos/formulario.html", {"form": form, "titulo": "Nuevo gasto"})


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def editar(request, pk):
    gasto = _gasto_del_usuario(request, pk)
    form = GastoForm(request.POST or None, instance=gasto)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Gasto «{gasto.concepto}» actualizado.")
        return redirect("gastos:lista")
    return render(request, "gastos/formulario.html", {"form": form, "titulo": "Editar gasto", "gasto": gasto})


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def eliminar(request, pk):
    gasto = _gasto_del_usuario(request, pk)
    if request.method == "POST":
        concepto = gasto.concepto
        gasto.delete()
        messages.success(request, f"Gasto «{concepto}» eliminado.")
        return redirect("gastos:lista")
    return render(request, "gastos/confirmar_eliminar.html", {"gasto": gasto})
