# Evidencia de pruebas

Todas las pruebas se ejecutaron el 10 de diciembre de 2026 en Windows 11, Python 3.11.9,
Django 5.2.20, con usuarios y datos **ficticios**. Ninguna salida contiene contraseñas,
la clave secreta ni cookies válidas.

Hay dos tipos de prueba y ambos hacen **solicitudes directas al servidor** (sin pasar
por la validación del navegador):

1. **Automatizadas** (`python manage.py test -v 2`): 39 pruebas con el cliente HTTP de Django.
   Salida completa: [evidencias/pruebas_ronda2_final.txt](evidencias/pruebas_ronda2_final.txt).
2. **Extremo a extremo** (`python scripts/prueba_e2e.py`): 21 casos contra el servidor
   real (`runserver`), incluido **detener y reiniciar el servidor** y esperar a que la
   **sesión expire de verdad**. Tabla generada: [evidencias/e2e_resultados.md](evidencias/e2e_resultados.md).

## Casos mínimos de aceptación (sección 8 de la actividad)

| Caso | Resultado esperado | Prueba automatizada | Prueba E2E (servidor real) | Resultado |
|---|---|---|---|---|
| Credenciales correctas e incorrectas | Acceso válido; rechazo claro | `CP1_Credenciales` (4 pruebas, incluye hash Argon2id) | Correctas: 302 → `/gastos/`; incorrectas: 200 con "Usuario o contraseña incorrectos" | ✅ |
| Acceso sin sesión | El servidor rechaza y no entrega datos | `CP2_SinSesion` (listado, crear, editar, eliminar por GET y POST) | 302 → `/acceso/?next=…` | ✅ |
| Crear, leer, editar y eliminar | Las cuatro operaciones funcionan | `CP3_CRUD` (6 pruebas, incluye estado vacío y `propietario` falso ignorado) | Crear 302 + aparece; editar 302 + valores nuevos; eliminar con confirmación + POST | ✅ |
| Recargar y reiniciar | Los registros permanecen | `CP4_Persistencia` (BD + otra sesión) | Servidor detenido y reiniciado: el listado conserva los gastos | ✅ |
| Campos inválidos | El servidor rechaza aunque se omita la interfaz | `CP5_CamposInvalidos` (11: monto negativo, cero, excesivo, texto, 3 decimales; concepto vacío y largo; fecha futura y antigua; categoría inventada; nota larga) | 5 casos por POST directo: HTTP 200 con error, nada guardado | ✅ |
| Dos usuarios | B no ve registros de A ni puede accederlos cambiando el ID | `CP6_DosUsuarios` (5 pruebas) | Listado de B sin datos de A; GET editar = 404, POST editar = 404, POST eliminar = 404; el gasto de A queda intacto | ✅ |
| Logout y sesión anterior | La sesión cerrada se rechaza; Atrás/recargar no restablece | `CP7_Logout` (sesión borrada en BD, reuso de cookie, GET = 405, `no-store`) | Logout 302 → `/acceso/` y cookie eliminada; cookie vieja → 302 al login; `Cache-Control: no-store` | ✅ |
| Sesión expirada | El servidor pide autenticarse de nuevo | `CP8_SesionExpirada` (+ cookie `HttpOnly` y `SameSite=Lax`) | Con `SESSION_MINUTOS=0.1`, tras 8 s sin actividad → 302 al login | ✅ |

## Pruebas adicionales de seguridad

| Caso | Resultado |
|---|---|
| XSS: concepto `<script>alert(1)</script>` se muestra escapado como texto | ✅ |
| Inyección SQL en el filtro (`ALI' OR '1'='1`) no altera la consulta | ✅ |
| POST sin token CSRF (crear y logout) → 403 | ✅ |
| 5 intentos fallidos bloquean el acceso aunque la 6.ª contraseña sea correcta | ✅ |
| ID ajeno y ID inexistente responden igual (404): no se revela si el registro existe | ✅ |

## Historial: fallas encontradas y corregidas

| Ronda | Resultado | Qué se encontró | Corrección |
|---|---|---|---|
| 1 ([salida](evidencias/pruebas_ronda1_antes_de_corregir.txt)) | 37/39 | Faltaba `Cache-Control: no-store` (Atrás tras logout podía mostrar datos en caché); no había límite de intentos de login | `@never_cache` en todas las vistas privadas; bloqueo por usuario + IP en `forms_auth.py` |
| 2 | 37/39 | Las pruebas de XSS e inyección SQL fallaban con 302: el contador de intentos fallidos de una prueba seguía en la caché y bloqueaba el login de las siguientes | `cache.clear()` en `setUp` de las pruebas |
| 3 ([salida](evidencias/pruebas_ronda2_final.txt)) | **39/39** | — | — |
| E2E 1 | Se detuvo en el caso 12 | Errores del propio script: buscaba el texto del concepto después de eliminar (aparecía en el mensaje "Gasto … eliminado") y pasaba `concepto` dos veces | Verificar por el enlace del registro; construir los datos sin duplicar el argumento |
| E2E 2 ([tabla](evidencias/e2e_resultados.md)) | **21/21** | — | — |

## Verificaciones pendientes o manuales

- **Demostración visual en el navegador**: se hace en vivo (ver [GUION_DEMO.md](GUION_DEMO.md)); las pruebas de este documento verifican el servidor por HTTP, no el aspecto visual.
- **HTTPS / cookie `Secure`**: configurado con `DJANGO_HTTPS=True`, pero no probado porque la aplicación sólo se ejecutó localmente por HTTP.
