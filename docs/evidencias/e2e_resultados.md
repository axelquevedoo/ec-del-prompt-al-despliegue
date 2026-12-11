# Resultados de la prueba de extremo a extremo (servidor real)

Ejecutada: 2026-12-10 18:36 · script `scripts/prueba_e2e.py` · base de datos temporal · usuarios demo ana_demo y beto_demo (datos ficticios).

| Caso | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|
| CP1 Credenciales incorrectas | Rechazo con mensaje claro | HTTP 200, mensaje mostrado: sí | ✅ PASA |
| CP1 Credenciales correctas | Acceso al listado | HTTP 302 → /gastos/ | ✅ PASA |
| CP2 Listado sin sesión | Redirige al login sin datos | HTTP 302 → /acceso/?next=/gastos/ | ✅ PASA |
| CP2 Editar sin sesión | Redirige al login | HTTP 302 → /acceso/?next=/gastos/1/editar/ | ✅ PASA |
| CP3 Crear | Se guarda y aparece en el listado | HTTP 302, nuevo id=5 | ✅ PASA |
| CP3 Leer | Listado con el registro y total | listado contiene el gasto y el total | ✅ PASA |
| CP3 Editar | Cambios guardados | HTTP 302, listado muestra concepto y monto nuevos | ✅ PASA |
| CP3 Eliminar | Confirmación y borrado por POST | confirmación=sí, POST HTTP 302, ya no aparece | ✅ PASA |
| CP5 Campo inválido: monto negativo | Rechazo en el servidor | HTTP 200, error mostrado, no se guardó | ✅ PASA |
| CP5 Campo inválido: monto con texto | Rechazo en el servidor | HTTP 200, error mostrado, no se guardó | ✅ PASA |
| CP5 Campo inválido: fecha futura | Rechazo en el servidor | HTTP 200, error mostrado, no se guardó | ✅ PASA |
| CP5 Campo inválido: concepto vacío | Rechazo en el servidor | HTTP 200, error mostrado, no se guardó | ✅ PASA |
| CP5 Campo inválido: categoría inventada | Rechazo en el servidor | HTTP 200, error mostrado, no se guardó | ✅ PASA |
| CP6 B lista | B no ve registros de A | el listado de beto_demo no contiene gastos de ana_demo | ✅ PASA |
| CP6 B cambia el ID | 404 al consultar, editar y eliminar | GET=404, POST editar=404, POST eliminar=404; el gasto de A sigue intacto | ✅ PASA |
| CP7 Caché del navegador | Cache-Control: no-store en páginas privadas | Cache-Control: max-age=0, no-cache, no-store, must-revalidate, private | ✅ PASA |
| CP7 Cerrar sesión | Invalida sesión y regresa al acceso | HTTP 302 → /acceso/, cookie eliminada del navegador | ✅ PASA |
| CP7 Reusar la sesión cerrada | Rechazada (volver atrás no restablece acceso) | HTTP 302 → /acceso/?next=/gastos/ | ✅ PASA |
| CP7 Logout por GET | No permitido (sólo POST con CSRF) | HTTP 405 | ✅ PASA |
| CP4 Reiniciar servidor | Los registros siguen disponibles | tras detener y volver a iniciar el servidor, el listado conserva los gastos | ✅ PASA |
| CP8 Sesión expirada (6 s de inactividad) | El servidor pide autenticarse de nuevo | HTTP 302 → /acceso/?next=/gastos/ | ✅ PASA |

**21 de 21 casos aprobados.**
