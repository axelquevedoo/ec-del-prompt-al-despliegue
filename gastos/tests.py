"""
Pruebas de aceptación de MisGastos (casos de la sección 8 de la actividad + extras
de seguridad). Ejecutar con:  python manage.py test -v 2

Cada prueba hace solicitudes HTTP directas al servidor con el cliente de pruebas de
Django (sin pasar por la interfaz), para comprobar que las reglas se cumplen en el
servidor y no sólo en el navegador.
"""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Categoria, Gasto

CLAVE_A = "Clave-de-prueba-A-123"
CLAVE_B = "Clave-de-prueba-B-456"


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.ana = User.objects.create_user("ana", password=CLAVE_A)
        cls.beto = User.objects.create_user("beto", password=CLAVE_B)
        hoy = timezone.localdate()
        cls.gasto_ana = Gasto.objects.create(propietario=cls.ana, concepto="Despensa de Ana",
                                             monto=Decimal("500.00"), fecha=hoy,
                                             categoria=Categoria.ALIMENTACION)

    def setUp(self):
        # El contador de intentos fallidos vive en la caché: se limpia entre pruebas.
        cache.clear()

    def entrar(self, usuario="ana", clave=CLAVE_A, cliente=None):
        c = cliente or self.client
        return c.post(reverse("login"), {"username": usuario, "password": clave})

    def datos_validos(self, **cambios):
        d = {"concepto": "Taxi al aeropuerto", "monto": "350.50",
             "fecha": timezone.localdate().isoformat(), "categoria": "TRA", "nota": ""}
        d.update(cambios)
        return d


class CP1_Credenciales(Base):
    def test_credenciales_correctas_entran(self):
        r = self.entrar()
        self.assertRedirects(r, reverse("gastos:lista"))
        self.assertContains(self.client.get(reverse("gastos:lista")), "Despensa de Ana")

    def test_credenciales_incorrectas_se_rechazan_con_mensaje(self):
        r = self.entrar(clave="contraseña-equivocada")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Usuario o contraseña incorrectos")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_usuario_inexistente_mismo_mensaje(self):
        r = self.entrar(usuario="no_existe", clave="loquesea12345")
        self.assertContains(r, "Usuario o contraseña incorrectos")

    def test_contrasena_guardada_con_argon2id(self):
        self.ana.refresh_from_db()
        self.assertTrue(self.ana.password.startswith("argon2$argon2id$"))
        self.assertNotIn(CLAVE_A, self.ana.password)


class CP2_SinSesion(Base):
    def test_rutas_privadas_redirigen_al_login_sin_datos(self):
        pk = self.gasto_ana.pk
        for url in [reverse("gastos:lista"), reverse("gastos:crear"),
                    reverse("gastos:editar", args=[pk]), reverse("gastos:eliminar", args=[pk])]:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertTrue(r["Location"].startswith(reverse("login")), url)
            self.assertNotContains(r, "Despensa de Ana", status_code=302)

    def test_post_sin_sesion_no_crea_ni_borra(self):
        self.client.post(reverse("gastos:crear"), self.datos_validos())
        self.client.post(reverse("gastos:eliminar", args=[self.gasto_ana.pk]))
        self.assertEqual(Gasto.objects.count(), 1)
        self.assertTrue(Gasto.objects.filter(pk=self.gasto_ana.pk).exists())


class CP3_CRUD(Base):
    def setUp(self):
        super().setUp()
        self.entrar()

    def test_crear(self):
        r = self.client.post(reverse("gastos:crear"), self.datos_validos())
        self.assertRedirects(r, reverse("gastos:lista"))
        g = Gasto.objects.get(concepto="Taxi al aeropuerto")
        self.assertEqual(g.propietario, self.ana)
        self.assertEqual(g.monto, Decimal("350.50"))

    def test_leer_listado_con_total(self):
        r = self.client.get(reverse("gastos:lista"))
        self.assertContains(r, "Despensa de Ana")
        self.assertContains(r, "$500.00")

    def test_editar(self):
        r = self.client.post(reverse("gastos:editar", args=[self.gasto_ana.pk]),
                             self.datos_validos(concepto="Despensa corregida", monto="612.40"))
        self.assertRedirects(r, reverse("gastos:lista"))
        self.gasto_ana.refresh_from_db()
        self.assertEqual(self.gasto_ana.concepto, "Despensa corregida")
        self.assertEqual(self.gasto_ana.monto, Decimal("612.40"))

    def test_eliminar_pide_confirmacion_y_borra_con_post(self):
        url = reverse("gastos:eliminar", args=[self.gasto_ana.pk])
        r = self.client.get(url)
        self.assertContains(r, "¿Eliminar este gasto?")
        self.assertTrue(Gasto.objects.filter(pk=self.gasto_ana.pk).exists())  # GET no borra
        self.assertRedirects(self.client.post(url), reverse("gastos:lista"))
        self.assertFalse(Gasto.objects.filter(pk=self.gasto_ana.pk).exists())

    def test_estado_vacio(self):
        Gasto.objects.all().delete()
        self.assertContains(self.client.get(reverse("gastos:lista")),
                            "Todavía no tienes gastos registrados")

    def test_propietario_enviado_en_formulario_se_ignora(self):
        self.client.post(reverse("gastos:crear"),
                         self.datos_validos(concepto="Intento suplantar", propietario=self.beto.pk))
        self.assertEqual(Gasto.objects.get(concepto="Intento suplantar").propietario, self.ana)


class CP4_Persistencia(Base):
    def test_datos_en_base_de_datos_con_fechas(self):
        self.entrar()
        self.client.post(reverse("gastos:crear"), self.datos_validos(concepto="Persistente"))
        g = Gasto.objects.get(concepto="Persistente")   # lectura directa de la BD
        self.assertIsNotNone(g.fecha_creacion)
        self.assertIsNotNone(g.fecha_actualizacion)
        # Una sesión nueva (otro cliente) sigue viendo el registro
        otro = Client()
        self.entrar(cliente=otro)
        self.assertContains(otro.get(reverse("gastos:lista")), "Persistente")
        # El reinicio real del servidor se prueba en scripts/prueba_e2e.py


class CP5_CamposInvalidos(Base):
    def setUp(self):
        super().setUp()
        self.entrar()

    def assertRechazado(self, campo, valor, mensaje):
        antes = Gasto.objects.count()
        r = self.client.post(reverse("gastos:crear"), self.datos_validos(**{campo: valor}))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, mensaje)
        self.assertEqual(Gasto.objects.count(), antes)

    def test_monto_negativo(self):
        self.assertRechazado("monto", "-50", "El monto debe ser mayor que 0.")

    def test_monto_cero(self):
        self.assertRechazado("monto", "0", "El monto debe ser mayor que 0.")

    def test_monto_excesivo(self):
        self.assertRechazado("monto", "1000000.01", "no puede ser mayor que 1,000,000")

    def test_monto_texto(self):
        self.assertRechazado("monto", "abc", "Escribe un monto válido")

    def test_monto_tres_decimales(self):
        self.assertRechazado("monto", "10.123", "máximo 2 decimales")

    def test_concepto_vacio(self):
        self.assertRechazado("concepto", "   ", "El concepto es obligatorio.")

    def test_concepto_muy_largo(self):
        self.assertRechazado("concepto", "x" * 121, "máximo 120 caracteres")

    def test_fecha_futura(self):
        manana = (timezone.localdate() + timedelta(days=1)).isoformat()
        self.assertRechazado("fecha", manana, "no puede estar en el futuro")

    def test_fecha_antigua(self):
        self.assertRechazado("fecha", "1999-12-31", "anterior al 1 de enero de 2000")

    def test_categoria_inexistente(self):
        self.assertRechazado("categoria", "XXX", "Elige una categoría de la lista.")

    def test_nota_muy_larga(self):
        self.assertRechazado("nota", "n" * 501, "máximo 500 caracteres")


class CP6_DosUsuarios(Base):
    def setUp(self):
        super().setUp()
        self.entrar("beto", CLAVE_B)
        self.url_editar = reverse("gastos:editar", args=[self.gasto_ana.pk])
        self.url_eliminar = reverse("gastos:eliminar", args=[self.gasto_ana.pk])

    def test_b_no_ve_registros_de_a_en_listado(self):
        r = self.client.get(reverse("gastos:lista"))
        self.assertNotContains(r, "Despensa de Ana")

    def test_b_no_puede_consultar_por_id(self):
        self.assertEqual(self.client.get(self.url_editar).status_code, 404)
        self.assertEqual(self.client.get(self.url_eliminar).status_code, 404)

    def test_b_no_puede_modificar_por_id(self):
        r = self.client.post(self.url_editar, self.datos_validos(concepto="Hackeado"))
        self.assertEqual(r.status_code, 404)
        self.gasto_ana.refresh_from_db()
        self.assertEqual(self.gasto_ana.concepto, "Despensa de Ana")

    def test_b_no_puede_eliminar_por_id(self):
        self.assertEqual(self.client.post(self.url_eliminar).status_code, 404)
        self.assertTrue(Gasto.objects.filter(pk=self.gasto_ana.pk).exists())

    def test_id_ajeno_y_id_inexistente_responden_igual(self):
        r_ajeno = self.client.get(self.url_editar)
        r_inexistente = self.client.get(reverse("gastos:editar", args=[999999]))
        self.assertEqual(r_ajeno.status_code, r_inexistente.status_code)


class CP7_Logout(Base):
    def test_logout_invalida_sesion_en_servidor(self):
        self.entrar()
        clave_sesion = self.client.session.session_key
        self.assertTrue(Session.objects.filter(session_key=clave_sesion).exists())
        r = self.client.post(reverse("logout"))
        self.assertRedirects(r, reverse("login"))
        self.assertFalse(Session.objects.filter(session_key=clave_sesion).exists())

    def test_reusar_cookie_anterior_es_rechazado(self):
        self.entrar()
        cookie_vieja = self.client.cookies["misgastos_sesion"].value
        self.client.post(reverse("logout"))
        atacante = Client()
        atacante.cookies["misgastos_sesion"] = cookie_vieja      # "volver atrás" / replay
        r = atacante.get(reverse("gastos:lista"))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith(reverse("login")))

    def test_logout_por_get_no_permitido(self):
        self.entrar()
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertEqual(self.client.get(reverse("gastos:lista")).status_code, 200)

    def test_paginas_privadas_no_se_guardan_en_cache(self):
        """Tras cerrar sesión, el botón Atrás no debe mostrar datos guardados en caché."""
        self.entrar()
        r = self.client.get(reverse("gastos:lista"))
        self.assertIn("no-store", r.get("Cache-Control", ""))


class CP8_SesionExpirada(Base):
    def test_sesion_expirada_se_rechaza(self):
        self.entrar()
        Session.objects.update(expire_date=timezone.now() - timedelta(seconds=1))
        r = self.client.get(reverse("gastos:lista"))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith(reverse("login")))

    def test_cookie_configurada(self):
        r = self.entrar()
        cookie = r.cookies["misgastos_sesion"]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")


class Extra_Seguridad(Base):
    def test_xss_se_muestra_como_texto(self):
        self.entrar()
        self.client.post(reverse("gastos:crear"),
                         self.datos_validos(concepto="<script>alert(1)</script>"))
        r = self.client.get(reverse("gastos:lista"))
        self.assertNotContains(r, "<script>alert(1)</script>")
        self.assertContains(r, "&lt;script&gt;alert(1)&lt;/script&gt;")

    def test_inyeccion_sql_en_filtro_no_afecta(self):
        self.entrar()
        r = self.client.get(reverse("gastos:lista"), {"categoria": "ALI' OR '1'='1"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Gasto.objects.count(), 1)

    def test_csrf_obligatorio(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.ana)
        r = c.post(reverse("gastos:crear"), self.datos_validos(concepto="Sin token"))
        self.assertEqual(r.status_code, 403)
        self.assertFalse(Gasto.objects.filter(concepto="Sin token").exists())
        self.assertEqual(c.post(reverse("logout")).status_code, 403)

    def test_bloqueo_tras_intentos_fallidos(self):
        for _ in range(5):
            self.entrar(clave="incorrecta-000")
        r = self.entrar()  # ahora con la contraseña correcta
        self.assertContains(r, "Demasiados intentos")
        self.assertNotIn("_auth_user_id", self.client.session)
