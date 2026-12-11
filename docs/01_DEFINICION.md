# 1. Definición del proyecto (antes de programar)

**Alumno:** Quevedo Barrios Axel Miguel
**Actividad:** EC. Del Prompt al Despliegue — Proyecto libre: desarrollo con agentes de IA

| Punto | Definición |
|---|---|
| **Nombre del proyecto** | **MisGastos** — registro de gastos personales |
| **Problema** | Muchas personas (sobre todo estudiantes) no saben en qué se va su dinero: los gastos pequeños y diarios se olvidan y al final del mes no cuadra el presupuesto. Las hojas de cálculo son incómodas y no protegen la información. |
| **Usuario objetivo** | Estudiante o persona que quiere llevar el control de sus gastos personales desde el navegador, con su propia cuenta y sin que otras personas vean sus datos. |
| **Entidad principal** | **Gasto** (pertenece al usuario autenticado): concepto, monto, fecha, categoría y nota opcional. |
| **Acciones del usuario** | 1. **Registrar** un gasto nuevo. 2. **Consultar** su listado de gastos con el total acumulado (y filtrar por categoría). 3. **Corregir** o **eliminar** un gasto registrado por error. |

## Requisitos funcionales y criterios de aceptación

| # | Requisito | Criterio de aceptación |
|---|---|---|
| RF1 | Iniciar sesión | Con usuario y contraseña correctos entra al listado; con datos incorrectos ve "usuario o contraseña incorrectos" y no entra. |
| RF2 | Cerrar sesión | Botón "Cerrar sesión" visible en todas las páginas privadas; se envía por POST con token CSRF; borra la sesión en el servidor y la cookie; regresa al login. Después, cualquier ruta privada redirige al login. |
| RF3 | Crear gasto | Formulario con concepto, monto, fecha, categoría y nota; al guardar aparece en el listado. |
| RF4 | Consultar gastos | Listado sólo con los gastos del usuario, ordenados por fecha (más reciente primero), con total; estado vacío si no hay registros. |
| RF5 | Editar gasto | El formulario se llena con los datos actuales y al guardar se reflejan los cambios. |
| RF6 | Eliminar gasto | Pantalla de confirmación; se elimina sólo con POST. |
| RF7 | Persistencia | Los datos se guardan en SQLite y siguen al recargar y al reiniciar el servidor. |

## Reglas de negocio y validación (en el servidor)

| Campo | Regla |
|---|---|
| Concepto | Obligatorio, 2 a 120 caracteres, no sólo espacios. |
| Monto | Obligatorio, número decimal con máximo 2 decimales, **mayor que 0** y menor o igual a 1 000 000. |
| Fecha | Obligatoria, fecha válida, **no futura** y no anterior al 1 de enero de 2000. |
| Categoría | Una de: Alimentación, Transporte, Hogar, Salud, Educación, Entretenimiento, Otros. |
| Nota | Opcional, máximo 500 caracteres. |
| Propietario | **Nunca viene del formulario**: lo asigna el servidor con el usuario de la sesión. |

## Requisitos de seguridad

- Contraseñas con **Argon2id** (biblioteca `argon2-cffi`, integrada en Django).
- Sesiones administradas por el servidor (tabla `django_session`), expiración por inactividad de 30 minutos, cookies `HttpOnly`, `SameSite=Lax` y `Secure` cuando se usa HTTPS.
- Protección CSRF en todo POST (crear, editar, eliminar y cerrar sesión).
- Cada operación (incluido el listado) filtra por `propietario = usuario de la sesión`; un ID ajeno responde **404**.
- ORM de Django (consultas parametrizadas) y escape automático de plantillas (anti XSS).
- Secretos en variables de entorno (`.env`, excluido de Git); se entrega `.env.example`.

## Fuera del alcance de la primera versión

Registro público de cuentas, recuperación de contraseña, roles, paginación, despliegue público, IA dentro de la aplicación.
