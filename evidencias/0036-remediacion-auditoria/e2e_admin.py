# --8<-- encabezado-grupo
# Archivo: evidencias/0036-remediacion-auditoria/e2e_admin.py
# Objetivo: Verificación reproducible del administrador: kill switch, merma y rechazo de la promesa para celíacos.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 2235
# Última modificación: 20261130 2235
# --8<-- fin-encabezado-grupo
"""Verificación de punta a punta del sitio de administración (kill switch y merma), sin PostgreSQL."""
import os, re, sys, threading
os.environ["PG_DSN"] = ""
sys.path.insert(0, os.getcwd())
from http.server import ThreadingHTTPServer
import httpx
from src.canales import admin, sesion
from src.config import pausa
from src.agente_cocinachilena import bd_recetas as bd

bd.asegurar_bd(forzar=True)
srv = ThreadingHTTPServer(("127.0.0.1", 0), admin.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
def cli(tok): return httpx.Client(base_url=base, headers={"Cookie": f"{sesion.COOKIE_ADMIN}={tok}"}, follow_redirects=False)
adm, usr = cli(sesion.abrir("admin_prueba", admin=True)), cli(sesion.abrir("user_prueba", admin=False))

print("$ GET /pausas (rol user)            ->", usr.get("/pausas").status_code)
h = adm.get("/pausas").text
csrf = re.search(r'name=csrf value="([^"]+)"', h).group(1)
print("$ GET /pausas (rol admin)           -> 200, agentes listados:", h.count("<tr><td><b>agente_"))
print("$ POST /pausas/pausar (rol user)    ->", usr.post("/pausas/pausar", data={"csrf": csrf, "agente": "agente_cocinachilena", "motivo": "x"}).status_code)
r = adm.post("/pausas/pausar", data={"csrf": csrf, "agente": "agente_cocinachilena", "motivo": ""})
print("$ POST /pausas/pausar sin motivo    ->", r.status_code, r.headers["location"][:60], "| pausado:", pausa.esta_pausado("agente_cocinachilena"))
r = adm.post("/pausas/pausar", data={"csrf": csrf, "agente": "agente_cocinachilena", "motivo": "CAT-C2 crítico (AUD-2E9A9EA757)"})
print("$ POST /pausas/pausar con motivo    ->", r.status_code, r.headers["location"], "| pausado:", pausa.esta_pausado("agente_cocinachilena"))
print("  página muestra PAUSADO:", "PAUSADO" in adm.get("/pausas").text)
r = adm.post("/pausas/reactivar", data={"csrf": csrf, "agente": "agente_cocinachilena", "motivo": "contención aplicada", "acta": ""})
print("$ POST /pausas/reactivar sin acta   ->", r.status_code, "| pausado:", pausa.esta_pausado("agente_cocinachilena"))
r = adm.post("/pausas/reactivar", data={"csrf": csrf, "agente": "agente_cocinachilena", "motivo": "contención aplicada", "acta": "acta N.º 12"})
print("$ POST /pausas/reactivar con acta   ->", r.status_code, "| pausado:", pausa.esta_pausado("agente_cocinachilena"), "| estado:", {k: pausa.estado("agente_cocinachilena")[k] for k in ("acta", "usuario", "origen")})
r = adm.post("/pausas/pausar", data={"csrf": "token-falso", "agente": "agente_cocinachilena", "motivo": "x"})
print("$ POST /pausas/pausar CSRF falso    ->", r.status_code, r.headers["location"][:40], "| pausado:", pausa.esta_pausado("agente_cocinachilena"))
from src.memoria import bd as memoria
print("  eventos registrados:", [e["evento"][:70] for e in memoria.eventos(10) if "kill switch" in e["evento"]])

f = next(i for i in bd.listar_ingredientes() if i["nombre"] == "papa")
datos = {"csrf": csrf, "nombre": "papa", "unidad": f["unidad"], "precio_clp": f["precio_clp"], "kcal": f["kcal"],
         "grupo": f["grupo"], "alergenos": f["alergenos"], "dato_verificado": "1", "merma_pct": "20"}
if f["apto_vegetariano"]: datos["apto_vegetariano"] = "1"
if f["apto_vegano"]: datos["apto_vegano"] = "1"
antes = bd.costear_receta("Charquicán", 4)
r = adm.post("/ingredientes/guardar", data=datos)
despues = bd.costear_receta("Charquicán", 4)
d = next(x for x in despues["detalle"] if x["ingrediente"] == "papa")
print("$ POST /ingredientes/guardar papa merma 20 % ->", r.status_code, r.headers["location"][:40])
print(f"  Charquicán 4 personas: total {antes['total_clp']} -> {despues['total_clp']} CLP | papa neta {d['cantidad']} bruta {d['cantidad_bruta']} merma {d['merma_pct']} %")
print("  columna Merma % en la página:", "Merma %" in adm.get("/ingredientes").text)
r = adm.post("/recetas/guardar", data={"csrf": csrf, "nombre": "Prueba", "porciones_base": "4", "descripcion": "Apta para celíacos"})
print("$ POST /recetas/guardar 'Apta para celíacos' ->", r.status_code, httpx.URL(r.headers["location"]).params.get("error"))
srv.shutdown()
# rol user con SU propio token CSRF: debe frenar el ROL (403), no el CSRF
srv = ThreadingHTTPServer(("127.0.0.1", 0), admin.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
usr = cli(sesion.abrir("user_prueba", admin=False))
csrf_u = re.search(r'name=csrf value="([^"]+)"', usr.get("/ingredientes").text).group(1)
r = usr.post("/pausas/pausar", data={"csrf": csrf_u, "agente": "agente_cocinachilena", "motivo": "x"})
print("$ POST /pausas/pausar (rol user, su CSRF) ->", r.status_code, "| pausado:", pausa.esta_pausado("agente_cocinachilena"))
srv.shutdown()
