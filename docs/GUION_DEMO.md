# Guion de la demostración en vivo

Presenta: **Quevedo Barrios Axel Miguel**

## Antes de empezar

```bash
python manage.py runserver
```

Abrir <http://127.0.0.1:8000> en dos navegadores distintos (o una ventana normal y una
de incógnito): uno para **ana_demo** y otro para **beto_demo**.

## Pasos

| # | Acción | Qué decir / qué se ve | Código que lo resuelve |
|---|---|---|---|
| 1 | Entrar con una contraseña incorrecta | Mensaje "Usuario o contraseña incorrectos" (igual si el usuario no existe) | `gastos/forms_auth.py` |
| 2 | Entrar como ana_demo | Listado con 3 gastos y el total | `views.lista` |
| 3 | **Crear**: "Nuevo gasto", poner monto `-50` | El servidor rechaza: "El monto debe ser mayor que 0" | `forms.py`, `models.py` |
| 4 | Corregir a `85.50` y guardar | Aparece en el listado y el total sube | `views.crear` (propietario = `request.user`) |
| 5 | **Editar** el gasto | Cambios reflejados | `views.editar` |
| 6 | **Eliminar** un gasto | Pantalla de confirmación → "Sí, eliminar" (POST) | `views.eliminar` |
| 7 | Copiar la URL de editar un gasto de Ana (ej. `/gastos/1/editar/`) | | |
| 8 | En el otro navegador entrar como beto_demo | Sólo ve su gasto (Consulta médica) | `Gasto.objects.de(request.user)` |
| 9 | Beto pega la URL de Ana | **404**: no puede ver ni modificar el gasto de Ana | `_gasto_del_usuario` |
| 10 | Detener el servidor (Ctrl+C), volver a iniciarlo y recargar | Los datos siguen ahí (SQLite) | `db.sqlite3` |
| 11 | Ana pulsa **Cerrar sesión** | Regresa al acceso | `LogoutView` (POST + CSRF) |
| 12 | Pulsar **Atrás** y recargar | Vuelve a pedir login; no muestra datos | `logout()` borra la sesión + `never_cache` |
| 13 | Terminal: `python manage.py test` | 39 pruebas OK | `gastos/tests.py` |

## Preguntas probables

- **¿Cómo sabe el servidor quién es el dueño?** Por `request.user`, que Django obtiene de la sesión guardada en la BD; el formulario no tiene campo de propietario y, aunque se envíe uno, se ignora (hay una prueba para eso).
- **¿Por qué 404 y no 403?** Para no revelar que existe un registro con ese ID.
- **¿Qué pasa si alguien guarda la cookie y la usa después del logout?** El registro de la sesión se borró del servidor, así que la cookie ya no corresponde a ninguna sesión (prueba `test_reusar_cookie_anterior_es_rechazado`).
- **¿Cómo se guardan las contraseñas?** Con Argon2id: en la BD sólo hay `argon2$argon2id$v=19$m=102400,t=2,p=8$...`.
- **¿Por qué no se puede eliminar con un enlace?** Un GET puede dispararse desde otra página (CSRF) o desde el precargado del navegador; por eso se elimina sólo por POST con token.
- **¿Qué hizo la IA y qué revisaste tú?** Ver [BITACORA_IA.md](BITACORA_IA.md): la IA propuso e implementó; las pruebas encontraron 2 fallas de seguridad y 1 efecto secundario, que se corrigieron y se volvieron a probar.
