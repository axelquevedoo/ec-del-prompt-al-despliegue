# EC. Del Prompt al Despliegue — **MisGastos**

**Alumno:** Quevedo Barrios Axel Miguel (trabajo individual)
**Actividad:** Proyecto libre: desarrollo con agentes de IA

MisGastos es una aplicación web para **registrar y controlar gastos personales**. Cada
persona entra con su cuenta, registra sus gastos (concepto, monto, fecha, categoría y
nota), ve el total acumulado, los filtra por categoría, los corrige o los elimina.
Nadie más puede ver ni tocar sus registros.

| Documento | Contenido |
|---|---|
| [docs/01_DEFINICION.md](docs/01_DEFINICION.md) | Nombre, problema, usuario objetivo, entidad, acciones, requisitos y reglas |
| [docs/PRUEBAS.md](docs/PRUEBAS.md) | Tabla de pruebas de aceptación con resultados reales |
| [docs/BITACORA_IA.md](docs/BITACORA_IA.md) | Bitácora del trabajo con agentes de IA (prompts, decisiones, correcciones) |
| [docs/GUION_DEMO.md](docs/GUION_DEMO.md) | Pasos de la demostración en vivo |
| [docs/evidencias/](docs/evidencias/) | Salidas de las pruebas (sin datos sensibles) |

## Requisitos cubiertos

| Requisito | Dónde se resuelve |
|---|---|
| Login con error comprensible | `config/urls.py` (LoginView) + `gastos/forms_auth.py` |
| Logout real (botón visible, POST + CSRF, borra la sesión del servidor y la cookie) | `templates/base.html` + LogoutView |
| CRUD completo de **Gasto** | `gastos/views.py`, plantillas en `gastos/templates/gastos/` |
| Persistencia | SQLite (`db.sqlite3`) mediante el ORM de Django |
| Protección de datos (sesión + propietario en cada operación) | `@login_required` + `Gasto.objects.de(request.user)` en `gastos/views.py` |
| Validación en el servidor | `gastos/forms.py`, `gastos/models.py` (clean + CheckConstraint) |
| Trabajo con IA verificable | `docs/BITACORA_IA.md` + historial de commits |

## Tecnologías

Python 3.11 · **Django 5.2** (vistas, plantillas, ORM, sesiones, CSRF) · **argon2-cffi**
(Argon2id) · SQLite. Sin JavaScript ni dependencias externas en la interfaz.

## Instalación y ejecución (Windows, Linux o macOS)

```bash
# 1) Clonar y entrar
git clone https://github.com/axelquevedoo/ec-del-prompt-al-despliegue.git
cd ec-del-prompt-al-despliegue

# 2) Entorno virtual y dependencias
python -m venv .venv
# Windows:      .venv\Scripts\activate
# Linux/macOS:  source .venv/bin/activate
pip install -r requirements.txt

# 3) Configuración (sin secretos en el repositorio)
#    Windows:  copy .env.example .env      Linux/macOS:  cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"
#    -> pega el resultado en DJANGO_SECRET_KEY dentro de .env
#    -> escribe contraseñas propias en DEMO_PASSWORD_A y DEMO_PASSWORD_B (mín. 10 caracteres)

# 4) Base de datos y usuarios de demostración
python manage.py migrate
python manage.py crear_demo        # crea ana_demo y beto_demo con gastos ficticios

# 5) Ejecutar
python manage.py runserver
```

Abrir <http://127.0.0.1:8000> y entrar con `ana_demo` o `beto_demo` usando las
contraseñas que pusiste en `.env`.

### Pruebas

```bash
python manage.py test -v 2          # 39 pruebas automatizadas (casos de aceptación + seguridad)
python scripts/prueba_e2e.py        # 21 casos contra el servidor real (reinicio y expiración incluidos)
```

### Variables de entorno (`.env.example`)

| Variable | Uso |
|---|---|
| `DJANGO_SECRET_KEY` | Clave para firmar cookies y tokens CSRF (obligatoria) |
| `DJANGO_DEBUG` | `True` sólo en desarrollo |
| `DJANGO_ALLOWED_HOSTS` | Dominios permitidos |
| `DJANGO_HTTPS` | `True` en producción con HTTPS: cookies `Secure`, HSTS y redirección |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Origen HTTPS de producción |
| `SESSION_MINUTOS` | Minutos de inactividad antes de que expire la sesión (30 por defecto) |
| `DEMO_PASSWORD_A` / `DEMO_PASSWORD_B` | Contraseñas de los usuarios demo (sólo las usa `crear_demo`) |
| `DJANGO_DB_PATH` | Opcional: ruta alternativa de la base de datos |

## Arquitectura

Aplicación **monolítica organizada por responsabilidades** (un solo proyecto Django).

```mermaid
flowchart LR
    U["Usuario (navegador)"] --> I["Interfaz<br/>templates/ y gastos/templates/"]
    I --> S["Servidor<br/>middleware de sesión y CSRF,<br/>@login_required, views.py, forms.py"]
    S --> L["Lógica<br/>models.py (reglas: monto > 0,<br/>fecha no futura) y forms.py"]
    L --> D[("SQLite<br/>ORM de Django")]
```

| Capa | Responsabilidad | Archivos |
|---|---|---|
| Interfaz | Pantalla de acceso, listado con total y estado vacío, formulario de creación/edición, confirmación de eliminación, botón de cerrar sesión, mensajes de error | `templates/base.html`, `templates/registration/login.html`, `gastos/templates/gastos/*.html` |
| Servidor | Autenticación, sesión, CSRF, autorización por propietario, sólo POST para cambios, `Cache-Control: no-store` | `config/settings.py`, `config/urls.py`, `gastos/views.py`, `gastos/forms_auth.py` |
| Lógica | Validación de campos y reglas del negocio | `gastos/forms.py`, `gastos/models.py` |
| Persistencia | Modelo, migraciones, restricción `monto > 0` en la BD, consultas parametrizadas del ORM | `gastos/models.py`, `gastos/migrations/` |
| Inicialización | Usuarios demo con contraseñas desde el entorno | `gastos/management/commands/crear_demo.py` |

### Modelo de datos

```
Usuario (django.contrib.auth.User)
- id
- username
- password  -> hash Argon2id ("argon2$argon2id$...")

Gasto
- id
- propietario_id -> Usuario.id   (lo asigna el servidor con request.user; nunca el formulario)
- concepto        texto 2-120
- monto           decimal(10,2), 0.01 a 1,000,000   (CHECK monto > 0 en la BD)
- fecha           no futura, desde 2000-01-01
- categoria       ALI | TRA | HOG | SAL | EDU | ENT | OTR
- nota            texto opcional, máx. 500
- fecha_creacion
- fecha_actualizacion
```

## Seguridad aplicada

| Tema | Implementación |
|---|---|
| Contraseñas | `Argon2PasswordHasher` de Django (Argon2id, `argon2-cffi`); política de mínimo 10 caracteres y no comunes |
| Fuerza bruta | Bloqueo temporal de 15 min tras 5 intentos fallidos por usuario + IP |
| Mensaje de error | El mismo para usuario inexistente o contraseña incorrecta (no revela cuentas) |
| Sesiones | Guardadas en el servidor (`django_session`), expiración por 30 min de inactividad, cookie `HttpOnly`, `SameSite=Lax`, `Secure` con HTTPS; el ID de sesión se regenera al entrar |
| Logout | Sólo POST con CSRF; `logout()` borra la sesión en la BD y la cookie; GET responde 405 |
| Caché | `Cache-Control: no-store` en páginas privadas: el botón Atrás no muestra datos tras salir |
| Autorización | Toda consulta pasa por `Gasto.objects.de(request.user)`; ID ajeno → 404 (igual que uno inexistente) |
| Validación | En el servidor (formulario + modelo + restricción de BD); el HTML sólo ayuda |
| Inyección SQL | Sólo ORM de Django (consultas parametrizadas), sin SQL concatenado |
| XSS | Escape automático de plantillas; las entradas se muestran como texto |
| CSRF | Middleware de Django en todos los POST (crear, editar, eliminar, logout) |
| Clickjacking y cabeceras | `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: same-origin` |
| Secretos | Variables de entorno; `.env` y `db.sqlite3` en `.gitignore`; se entrega `.env.example` |

## Limitaciones conocidas

- El bloqueo por intentos fallidos usa la caché en memoria de un solo proceso: se reinicia al reiniciar el servidor y no se comparte entre varios procesos (en producción se usaría Redis o la caché de BD).
- `runserver` es un servidor de desarrollo. Para un despliegue público harían falta un servidor WSGI (gunicorn, waitress), HTTPS (`DJANGO_HTTPS=True`) y archivos estáticos con `collectstatic`. El despliegue en Render se describe en la sección «Despliegue».
- No hay registro público de cuentas ni recuperación de contraseña (fuera del alcance; usuarios creados con `crear_demo`).
- Sin paginación: pensado para el volumen de un usuario individual.
- SQLite es adecuado para un solo servidor; con varios usuarios concurrentes se cambiaría a PostgreSQL (sólo cambia `DATABASES`).

## Estructura

```
├── config/                 # settings (seguridad, sesiones, Argon2), urls (login/logout)
├── gastos/
│   ├── models.py           # Gasto + reglas + CheckConstraint
│   ├── forms.py            # validación y mensajes en español
│   ├── forms_auth.py       # login con error claro y bloqueo de fuerza bruta
│   ├── views.py            # CRUD protegido (login_required + propietario + never_cache)
│   ├── urls.py
│   ├── tests.py            # 39 pruebas de aceptación y seguridad
│   ├── templates/gastos/   # lista, formulario, confirmar_eliminar
│   ├── management/commands/crear_demo.py
│   └── migrations/
├── templates/              # base.html (barra con "Cerrar sesión"), registration/login.html
├── scripts/prueba_e2e.py   # pruebas contra el servidor real
├── docs/                   # definición, pruebas, bitácora de IA, guion de demo, evidencias
├── .env.example
└── requirements.txt
```

## Uso de IA

El desarrollo se hizo con el agente **Claude Code (Claude, de Anthropic)** trabajando por
roles (analista, arquitecto, desarrollador, revisor y responsable de pruebas). El
detalle de prompts, propuestas, correcciones y pruebas está en
[docs/BITACORA_IA.md](docs/BITACORA_IA.md), y cada incremento quedó en el historial de commits.

## Despliegue (Render)

El repositorio incluye `render.yaml` (Blueprint) y `build.sh`. En Render: **New → Blueprint**,
elegir este repositorio y escribir `DEMO_PASSWORD_A` y `DEMO_PASSWORD_B` (mín. 10 caracteres).
Render genera `DJANGO_SECRET_KEY`, activa HTTPS y agrega su dominio a los hosts permitidos.
Se usa **gunicorn** y **WhiteNoise**. Limitación conocida: en el plan gratuito el disco es
efímero, por lo que SQLite se recrea (con los usuarios demo) en cada despliegue y tras
reinicios; es suficiente para la demostración, no para datos reales.
