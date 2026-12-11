"""Rutas de MisGastos.

/acceso/       login (vista de Django: AuthenticationForm, protección CSRF)
/salir/        logout (sólo POST con CSRF; borra la sesión del servidor y la cookie)
/gastos/...    CRUD protegido
"""
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import RedirectView

from gastos.forms_auth import FormularioAcceso

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="gastos:lista", permanent=False)),
    path("acceso/", auth_views.LoginView.as_view(
        authentication_form=FormularioAcceso, redirect_authenticated_user=True), name="login"),
    path("salir/", auth_views.LogoutView.as_view(), name="logout"),
    path("gastos/", include("gastos.urls")),
]
