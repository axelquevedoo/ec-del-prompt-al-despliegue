"""
Prueba de extremo a extremo contra el SERVIDOR REAL (runserver), con solicitudes
HTTP directas (sin navegador). Cubre lo que las pruebas unitarias no pueden:
reiniciar el servidor (persistencia) y esperar a que la sesión expire de verdad.

* Usa una base de datos temporal (no toca db.sqlite3).
* Lee las contraseñas demo de .env y NUNCA las imprime.
* Escribe la tabla de resultados en docs/evidencias/e2e_resultados.md

Uso:  python scripts/prueba_e2e.py
"""
import http.cookiejar
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PUERTO = 8765
BASE = f"http://127.0.0.1:{PUERTO}"
resultados = []


# ------------------------------------------------------------------ utilidades
def cargar_env():
    env = os.environ.copy()
    ruta = RAIZ / ".env"
    if ruta.exists():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            if "=" in linea and not linea.strip().startswith("#"):
                k, v = linea.split("=", 1)
                env.setdefault(k.strip(), v.strip())
    return env


class SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Navegador:
    """Cliente HTTP con cookies que NO sigue redirecciones (para verlas)."""

    def __init__(self):
        self.cookies = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookies), SinRedireccion())

    def pedir(self, metodo, ruta, datos=None):
        cuerpo = urllib.parse.urlencode(datos).encode() if datos is not None else None
        req = urllib.request.Request(BASE + ruta, data=cuerpo, method=metodo)
        try:
            with self.opener.open(req, timeout=30) as r:
                return r.status, r.headers, r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read().decode("utf-8", "replace")

    def csrf(self, ruta):
        _, _, html = self.pedir("GET", ruta)
        m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
        return m.group(1) if m else ""

    def enviar(self, ruta, datos, ruta_formulario=None):
        datos = dict(datos, csrfmiddlewaretoken=self.csrf(ruta_formulario or ruta))
        return self.pedir("POST", ruta, datos)

    def entrar(self, usuario, clave):
        return self.enviar("/acceso/", {"username": usuario, "password": clave})

    def cookie(self, nombre):
        return next((c.value for c in self.cookies if c.name == nombre), None)


def registrar(caso, esperado, ok, obtenido):
    resultados.append((caso, esperado, obtenido, "✅ PASA" if ok else "❌ FALLA"))
    print(f"[{'PASA' if ok else 'FALLA'}] {caso}: {obtenido}")


def iniciar_servidor(env):
    proc = subprocess.Popen([sys.executable, "manage.py", "runserver", "--noreload",
                             f"127.0.0.1:{PUERTO}"], cwd=RAIZ, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            socket.create_connection(("127.0.0.1", PUERTO), timeout=0.5).close()
            return proc
        except OSError:
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError("El servidor no arrancó")


def detener_servidor(proc):
    proc.terminate()
    proc.wait(timeout=15)


def datos_gasto(**cambios):
    d = {"concepto": "E2E Comida", "monto": "120.00", "fecha": date.today().isoformat(),
         "categoria": "ALI", "nota": ""}
    d.update(cambios)
    return d


def id_de(html, concepto):
    # Busca la fila del concepto y toma el ID de su enlace "Editar"
    fila = re.search(re.escape(concepto) + r".*?/gastos/(\d+)/editar/", html, re.S)
    return fila.group(1) if fila else None


# ------------------------------------------------------------------ prueba
def main():
    env = cargar_env()
    clave_a, clave_b = env.get("DEMO_PASSWORD_A"), env.get("DEMO_PASSWORD_B")
    if not (clave_a and clave_b and env.get("DJANGO_SECRET_KEY")):
        sys.exit("Faltan variables en .env (DJANGO_SECRET_KEY, DEMO_PASSWORD_A, DEMO_PASSWORD_B)")
    tmp = tempfile.mkdtemp(prefix="misgastos_e2e_")
    env.update(DJANGO_DB_PATH=os.path.join(tmp, "e2e.sqlite3"), DJANGO_DEBUG="False",
               PYTHONIOENCODING="utf-8")
    for cmd in (["migrate", "-v", "0"], ["crear_demo"]):
        subprocess.run([sys.executable, "manage.py", *cmd], cwd=RAIZ, env=env, check=True,
                       stdout=subprocess.DEVNULL)

    # ============ Servidor 1 (sesión de 30 min) ============
    srv = iniciar_servidor(env)
    try:
        # CP1 credenciales
        nav = Navegador()
        st, h, html = nav.entrar("ana_demo", "contraseña-incorrecta")
        registrar("CP1 Credenciales incorrectas", "Rechazo con mensaje claro",
                  st == 200 and "Usuario o contraseña incorrectos" in html,
                  f"HTTP {st}, mensaje mostrado: {'sí' if 'incorrectos' in html else 'no'}")
        st, h, _ = nav.entrar("ana_demo", clave_a)
        registrar("CP1 Credenciales correctas", "Acceso al listado",
                  st == 302 and h["Location"] == "/gastos/", f"HTTP {st} → {h['Location']}")

        # CP2 sin sesión
        anon = Navegador()
        st, h, html = anon.pedir("GET", "/gastos/")
        registrar("CP2 Listado sin sesión", "Redirige al login sin datos",
                  st == 302 and h["Location"].startswith("/acceso/") and "Despensa" not in html,
                  f"HTTP {st} → {h['Location']}")
        st, h, _ = anon.pedir("GET", "/gastos/1/editar/")
        registrar("CP2 Editar sin sesión", "Redirige al login",
                  st == 302 and h["Location"].startswith("/acceso/"), f"HTTP {st} → {h['Location']}")

        # CP3 CRUD (Ana)
        st, h, _ = nav.enviar("/gastos/nuevo/", datos_gasto(concepto="E2E Comida"))
        _, _, lista = nav.pedir("GET", "/gastos/")
        gid = id_de(lista, "E2E Comida")
        registrar("CP3 Crear", "Se guarda y aparece en el listado",
                  st == 302 and gid is not None, f"HTTP {st}, nuevo id={gid}")
        registrar("CP3 Leer", "Listado con el registro y total",
                  "E2E Comida" in lista and "Total" in lista, "listado contiene el gasto y el total")
        st, h, _ = nav.enviar(f"/gastos/{gid}/editar/", datos_gasto(concepto="E2E Comida editada", monto="135.75"))
        _, _, lista = nav.pedir("GET", "/gastos/")
        registrar("CP3 Editar", "Cambios guardados",
                  st == 302 and "E2E Comida editada" in lista and "135.75" in lista,
                  f"HTTP {st}, listado muestra concepto y monto nuevos")
        st, _, html = nav.pedir("GET", f"/gastos/{gid}/eliminar/")
        conf = "¿Eliminar este gasto?" in html
        st, h, _ = nav.enviar(f"/gastos/{gid}/eliminar/", {})
        _, _, lista = nav.pedir("GET", "/gastos/")
        registrar("CP3 Eliminar", "Confirmación y borrado por POST",
                  conf and st == 302 and f"/gastos/{gid}/editar/" not in lista,
                  f"confirmación={'sí' if conf else 'no'}, POST HTTP {st}, ya no aparece")

        # CP5 campos inválidos enviados directo al servidor (sin la validación del navegador)
        for desc, cambios, msg in [
            ("monto negativo", {"monto": "-10"}, "mayor que 0"),
            ("monto con texto", {"monto": "diez"}, "monto válido"),
            ("fecha futura", {"fecha": "2999-01-01"}, "futuro"),
            ("concepto vacío", {"concepto": ""}, "obligatorio"),
            ("categoría inventada", {"categoria": "ZZZ"}, "categoría de la lista"),
        ]:
            datos = datos_gasto(concepto=f"E2E inválido {desc}")
            datos.update(cambios)
            st, _, html = nav.enviar("/gastos/nuevo/", datos)
            _, _, lista = nav.pedir("GET", "/gastos/")
            registrar(f"CP5 Campo inválido: {desc}", "Rechazo en el servidor",
                      st == 200 and msg in html and "E2E inválido" not in lista,
                      f"HTTP {st}, error mostrado, no se guardó")

        # CP6 dos usuarios: Ana crea un gasto; Beto intenta verlo/modificarlo/borrarlo por ID
        nav.enviar("/gastos/nuevo/", datos_gasto(concepto="E2E Privado de Ana"))
        _, _, lista = nav.pedir("GET", "/gastos/")
        id_ana = id_de(lista, "E2E Privado de Ana")
        beto = Navegador()
        beto.entrar("beto_demo", clave_b)
        _, _, lista_b = beto.pedir("GET", "/gastos/")
        registrar("CP6 B lista", "B no ve registros de A",
                  "E2E Privado de Ana" not in lista_b and "Despensa semanal" not in lista_b,
                  "el listado de beto_demo no contiene gastos de ana_demo")
        st1, _, _ = beto.pedir("GET", f"/gastos/{id_ana}/editar/")
        st2, _, _ = beto.enviar(f"/gastos/{id_ana}/editar/", datos_gasto(concepto="Hackeado"),
                                ruta_formulario="/gastos/nuevo/")
        st3, _, _ = beto.enviar(f"/gastos/{id_ana}/eliminar/", {}, ruta_formulario="/gastos/nuevo/")
        _, _, lista = nav.pedir("GET", "/gastos/")
        registrar("CP6 B cambia el ID", "404 al consultar, editar y eliminar",
                  (st1, st2, st3) == (404, 404, 404) and "E2E Privado de Ana" in lista,
                  f"GET={st1}, POST editar={st2}, POST eliminar={st3}; el gasto de A sigue intacto")

        # Registro para comprobar persistencia tras reiniciar
        nav.enviar("/gastos/nuevo/", datos_gasto(concepto="E2E Persistente"))

        # CP7 logout
        _, h, _ = nav.pedir("GET", "/gastos/")
        registrar("CP7 Caché del navegador", "Cache-Control: no-store en páginas privadas",
                  "no-store" in h.get("Cache-Control", ""), f"Cache-Control: {h.get('Cache-Control')}")
        vieja = nav.cookie("misgastos_sesion")
        st, h, _ = nav.enviar("/salir/", {}, ruta_formulario="/gastos/")
        registrar("CP7 Cerrar sesión", "Invalida sesión y regresa al acceso",
                  st == 302 and h["Location"] == "/acceso/" and nav.cookie("misgastos_sesion") is None,
                  f"HTTP {st} → {h['Location']}, cookie eliminada del navegador")
        replay = Navegador()
        replay.cookies.set_cookie(http.cookiejar.Cookie(
            0, "misgastos_sesion", vieja, None, False, "127.0.0.1", False, False, "/", True,
            False, None, False, None, None, {}))
        st, h, _ = replay.pedir("GET", "/gastos/")
        registrar("CP7 Reusar la sesión cerrada", "Rechazada (volver atrás no restablece acceso)",
                  st == 302 and h["Location"].startswith("/acceso/"), f"HTTP {st} → {h['Location']}")
        st, _, _ = Navegador().pedir("GET", "/salir/")
        registrar("CP7 Logout por GET", "No permitido (sólo POST con CSRF)", st == 405, f"HTTP {st}")
    finally:
        detener_servidor(srv)

    # ============ Servidor 2: reinicio + sesión de 6 segundos ============
    env["SESSION_MINUTOS"] = "0.1"
    srv = iniciar_servidor(env)
    try:
        nav = Navegador()
        nav.entrar("ana_demo", clave_a)
        _, _, lista = nav.pedir("GET", "/gastos/")
        registrar("CP4 Reiniciar servidor", "Los registros siguen disponibles",
                  "E2E Persistente" in lista and "E2E Privado de Ana" in lista,
                  "tras detener y volver a iniciar el servidor, el listado conserva los gastos")
        time.sleep(8)
        st, h, _ = nav.pedir("GET", "/gastos/")
        registrar("CP8 Sesión expirada (6 s de inactividad)", "El servidor pide autenticarse de nuevo",
                  st == 302 and h["Location"].startswith("/acceso/"), f"HTTP {st} → {h['Location']}")
    finally:
        detener_servidor(srv)

    # ------------------------------------------------------------ reporte
    aprobados = sum(r[3].endswith("PASA") for r in resultados)
    lineas = ["# Resultados de la prueba de extremo a extremo (servidor real)", "",
              f"Ejecutada: {time.strftime('%Y-%m-%d %H:%M')} · script `scripts/prueba_e2e.py` · "
              "base de datos temporal · usuarios demo ana_demo y beto_demo (datos ficticios).", "",
              "| Caso | Resultado esperado | Resultado obtenido | Estado |", "|---|---|---|---|"]
    lineas += [f"| {c} | {e} | {o} | {s} |" for c, e, o, s in resultados]
    lineas += ["", f"**{aprobados} de {len(resultados)} casos aprobados.**", ""]
    salida = RAIZ / "docs" / "evidencias" / "e2e_resultados.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text("\n".join(lineas), encoding="utf-8")
    print(f"\n{aprobados}/{len(resultados)} casos aprobados. Reporte: {salida}")
    sys.exit(0 if aprobados == len(resultados) else 1)


if __name__ == "__main__":
    main()
