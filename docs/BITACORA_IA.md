# Bitácora de trabajo con agentes de IA

**Alumno:** Quevedo Barrios Axel Miguel
**Agente:** Claude Code (modelo Claude, de Anthropic), ejecutado en la terminal sobre la carpeta del proyecto.
**Fecha:** 10 de diciembre de 2026

## Cómo se trabajó

El alumno entregó al agente las instrucciones completas de la actividad y fijó las
condiciones: trabajo individual, nombre del alumno y nombre del entregable ("EC. Del
Prompt al Despliegue"). El agente trabajó por incrementos pequeños
(**definir → diseñar → implementar → ejecutar → revisar → corregir**) y fue tomando los
roles que propone la actividad. Cada incremento quedó en un commit de Git, así que el
historial del repositorio (`git log`) también es evidencia del proceso.

**Sobre los prompts:** el único prompt escrito literalmente por el alumno es el de la
interacción 1 (junto con el texto completo de la actividad). Los "prompts de la etapa"
de las interacciones 2 a 6 son las instrucciones con las que el agente ejecutó cada rol,
basadas en los prompts sugeridos de la sección 7 de la actividad; se registran para
que cada decisión sea rastreable.

Regla aplicada en todo el proceso: **distinguir lo probado de lo pendiente**. Todo lo
que aparece como "probado" tiene una salida guardada en `docs/evidencias/`.

---

## Interacción 1 — Analista: delimitar la idea y el mínimo viable

| | |
|---|---|
| **Objetivo** | Convertir la consigna en un proyecto concreto con requisitos verificables. |
| **Prompt (del alumno)** | "y ya solo faltaría este otro trabajo, te doy el link y también te copio el texto que viene con las instrucciones […] avísame de este igual del enlace del entregable, soy yo solo, no pongas a nadie más, mi nombre es Quevedo Barrios Axel Miguel, y este entregable se llama EC. Del Prompt al Despliegue" (+ texto completo de la actividad). |
| **Propuesta de la IA** | Tema "Registro de gastos" → **MisGastos**, entidad **Gasto** (concepto, monto, fecha, categoría, nota). Tres acciones: registrar, consultar con total y filtro, corregir/eliminar. Reglas: monto > 0 y ≤ 1 000 000, fecha no futura, concepto de 2 a 120 caracteres. |
| **Decisión** | Aceptada. Se eligió "gastos" porque tiene reglas de negocio claras (montos negativos, fechas futuras) que permiten demostrar la validación en el servidor, como pide la sección 4. |
| **Resultado** | [docs/01_DEFINICION.md](01_DEFINICION.md) escrito **antes de programar** (commit `fa6ed4a`). |

## Interacción 2 — Arquitecto: stack, sesiones y contraseñas

| | |
|---|---|
| **Objetivo** | Elegir una arquitectura sencilla y explicable que cumpla la sección 5 sin "inventar" seguridad. |
| **Prompt de la etapa** | "Diseña la arquitectura para MisGastos: monolito por responsabilidades, una entidad que pertenece al usuario, login/logout con sesión que se invalide en el servidor, contraseñas con Argon2id, CSRF y consultas parametrizadas. Justifica el stack." |
| **Propuesta de la IA** | Se compararon **Flask** y **Django**. Con Flask, la sesión por defecto vive en una cookie firmada del lado del cliente: al hacer logout se borra la cookie, pero una copia robada seguiría siendo válida hasta expirar, lo que **no cumple** "el logout debe invalidar la sesión en el servidor", y habría que añadir varias extensiones (login, CSRF, sesiones en servidor). **Django** trae autenticación, sesiones guardadas en la BD, CSRF, ORM y escape de plantillas mantenidos por el framework. |
| **Decisión** | Django 5.2 + `Argon2PasswordHasher` (argon2-cffi) + SQLite. Sesión de 30 min por **inactividad** (`SESSION_SAVE_EVERY_REQUEST`). El propietario se asigna con `request.user`, nunca desde el formulario (`editable=False`). Todas las consultas pasan por un único método `Gasto.objects.de(usuario)`, para que sea difícil olvidar el filtro. Un ID ajeno responde **404** (no 403), así no se revela si el registro existe. |
| **Resultado** | `config/settings.py`, `gastos/models.py`, `gastos/views.py`. `python manage.py check` sin problemas. |

## Interacción 3 — Desarrollador: login, logout y CRUD

| | |
|---|---|
| **Objetivo** | Implementar autenticación y el CRUD completo con la interfaz mínima. |
| **Prompt de la etapa** | "Implementa login con mensaje de error comprensible, logout con botón visible que use POST con CSRF, y el CRUD de Gasto: listado con estado vacío, formulario de creación/edición y confirmación de eliminación. Las eliminaciones no pueden ser enlaces GET. Contraseñas de los usuarios demo desde variables de entorno." |
| **Propuesta de la IA** | `LoginView` con un formulario propio cuyo mensaje es **igual** para usuario inexistente y contraseña incorrecta; `LogoutView` (en Django 5 sólo acepta POST); cuatro vistas con `@login_required` y `@require_http_methods`; plantillas con etiquetas, mensajes de error por campo y estado vacío. Comando `crear_demo` que lee `DEMO_PASSWORD_A/B` de `.env` y valida la política de contraseñas. |
| **Ajuste por requisito de la actividad** | La sección 5 exige que **ningún secreto** quede en el código: la `SECRET_KEY` también se lee del entorno y la app **se niega a arrancar** si falta (en lugar de usar una clave por defecto insegura). |
| **Resultado** | `migrate` + `crear_demo` → "Creado: ana_demo (3 gastos)", "Creado: beto_demo (1 gastos)". Commit `fa6ed4a`. |

## Interacción 4 — Revisor de seguridad + responsable de pruebas

| | |
|---|---|
| **Objetivo** | Buscar errores de lógica, permisos y sesión, y comprobarlos con pruebas que hagan solicitudes directas al servidor. |
| **Prompt de la etapa** | "Revisa el código como revisor de seguridad: sesión, logout, permisos por propietario, validación, CSRF, XSS, inyección SQL. Escribe pruebas para los 8 casos de aceptación de la sección 8 y para cada riesgo; ejecútalas y reporta cuáles fallan antes de corregir." |
| **Propuesta de la IA** | 39 pruebas. Además de los casos mínimos, el revisor señaló dos riesgos que **no** cubría el código inicial y escribió pruebas para ellos **antes** de corregir: (1) después de cerrar sesión, el botón **Atrás** del navegador podría mostrar la lista de gastos guardada en caché; (2) el login **no limitaba los intentos**, así que permitía fuerza bruta. |
| **Resultado de la prueba** | Ronda 1: **37/39**, fallaron exactamente esas dos ([salida](evidencias/pruebas_ronda1_antes_de_corregir.txt)). |
| **Cambio aceptado** | `@never_cache` (`Cache-Control: no-store`) en todas las vistas privadas; bloqueo de 15 min tras 5 intentos fallidos por usuario + IP (la clave de la caché es un hash, así el usuario no queda en texto plano). |

## Interacción 5 — Corregir un efecto secundario de la corrección

| | |
|---|---|
| **Objetivo** | Volver a ejecutar todo después de corregir (no sólo las pruebas que fallaban). |
| **Lo que pasó** | Ronda 2: otra vez **37/39**, pero ahora fallaban **otras** pruebas (XSS e inyección SQL) con HTTP 302. Diagnóstico de la IA: la prueba de fuerza bruta dejaba 5 intentos fallidos de "ana" en la caché en memoria, y como la caché **no** se reinicia entre pruebas (la BD sí), las pruebas siguientes quedaban bloqueadas al iniciar sesión. |
| **Decisión** | Era un problema de **aislamiento de las pruebas**, no de la aplicación: `cache.clear()` en `setUp`. También quedó documentado como limitación real: el bloqueo vive en la memoria de un solo proceso. |
| **Resultado** | Ronda 3: **39/39** ([salida](evidencias/pruebas_ronda2_final.txt)). Commit `f69b93b`. |
| **Aprendizaje** | Una corrección de seguridad puede romper otra parte: hay que volver a ejecutar **toda** la batería de pruebas. |

## Interacción 6 — Pruebas en el servidor real (reinicio y expiración)

| | |
|---|---|
| **Objetivo** | Probar lo que el cliente de pruebas no puede: reiniciar el servidor y dejar que la sesión expire de verdad. |
| **Prompt de la etapa** | "Escribe una prueba de extremo a extremo que levante `runserver` con una BD temporal, haga los casos por HTTP con cookies reales, detenga y reinicie el servidor, y verifique la expiración. No imprimas contraseñas." |
| **Propuesta de la IA** | `scripts/prueba_e2e.py` con urllib (sin dependencias). Para probar la expiración sin esperar 30 min, `SESSION_MINUTOS` pasó a aceptar decimales (0.1 = 6 s). |
| **Errores encontrados** | La primera ejecución falló por dos **errores del propio script**, no de la app: (1) después de eliminar buscaba que el concepto ya no apareciera, pero sí aparecía en el mensaje de éxito "Gasto «…» eliminado"; (2) un argumento `concepto` duplicado. Se corrigió el script (se verifica que desaparezca el enlace del registro). |
| **Resultado** | **21/21** casos ([tabla](evidencias/e2e_resultados.md)), incluido el reinicio del servidor y la expiración de la sesión. |

## Interacción 7 — Revisión de secretos y documentación

| | |
|---|---|
| **Objetivo** | Asegurar que el repositorio y las evidencias no tengan secretos, y documentar. |
| **Acción** | Búsqueda automática de los valores reales de `DJANGO_SECRET_KEY`, `DEMO_PASSWORD_A` y `DEMO_PASSWORD_B` en todos los archivos, excluyendo `.env`, la BD local y `.git`. El primer intento de búsqueda dio un **falso positivo** porque el comando estaba mal escrito y revisaba también el `.env`; al corregirlo: **0 coincidencias**. `.env` y `db.sqlite3` están en `.gitignore`. |
| **Resultado** | README (instalación, configuración, arquitectura, limitaciones), [PRUEBAS.md](PRUEBAS.md), [GUION_DEMO.md](GUION_DEMO.md). |

---

## Resumen de decisiones tomadas

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| Django | Flask | Sesiones en el servidor, CSRF y autenticación incluidos y mantenidos |
| Argon2id | PBKDF2 (por defecto en Django) | Recomendación de OWASP para contraseñas |
| 404 para un ID ajeno | 403 | No revelar que el registro existe |
| Logout sólo por POST | Enlace GET | Evita CSRF de cierre de sesión |
| Validación en formulario + modelo + BD | Sólo HTML | Las validaciones del navegador se pueden omitir |
| Usuarios demo con `crear_demo` | Registro público | Fuera del alcance mínimo; contraseñas desde `.env` |
| Estilos dentro de `base.html` | Archivos estáticos | Funciona igual con `DEBUG=False`, sin configurar un servidor de estáticos |

## Revisión del alumno antes de entregar

- Que la aplicación cumpla cada requisito de la sección 3 y cada caso de la sección 8 (tabla en [PRUEBAS.md](PRUEBAS.md)).
- Que las evidencias no contengan contraseñas ni la clave secreta.
- El código de `views.py` (permisos), `forms_auth.py` (login y bloqueo) y `settings.py` (sesiones y cookies), que son las partes que se explican en la demostración.
