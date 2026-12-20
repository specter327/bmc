#!/usr/bin/env python3
"""Local BMC-O administrative WebGUI and API proxy."""
from __future__ import annotations

import argparse
import ipaddress
import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

TOKEN_PATH = Path("/tmp") / f"bmc-o-admin-{os.getuid()}" / "admin.token"
HTML = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BMC-O · WebGUI</title>
<style>
:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#10151d;color:#e8edf5}
body{margin:0;padding:28px;max-width:1400px;margin-inline:auto}
h1{margin:0 0 6px;font-size:1.65rem} .muted{color:#9aa8ba}
header{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:24px}
#status{font-size:.85rem;color:#9aa8ba}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:18px 0 28px}
.card,section{background:#192330;border:1px solid #2b394a;border-radius:12px;padding:16px}
.card .value{font-size:2rem;font-weight:700;margin-top:5px}
h2{font-size:1.05rem;margin:0 0 12px}
section{margin:14px 0;overflow:auto}
table{width:100%;border-collapse:collapse;font-size:.9rem}
th,td{text-align:left;padding:10px 8px;border-bottom:1px solid #2b394a;vertical-align:top}
th{color:#9aa8ba;font-weight:600}
.pill{display:inline-block;border-radius:20px;padding:3px 9px;background:#26374a;font-size:.78rem}
.active{color:#8ee0b1}.inactive{color:#f2c879}
.error{color:#ff9b9b}button{background:#26374a;color:#e8edf5;border:1px solid #40536a;border-radius:8px;padding:8px 12px}
@media(max-width:600px){body{padding:16px}header{align-items:flex-start;flex-direction:column}}

:root{color-scheme:dark;font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:#0b1119;color:#e7edf6;font-synthesis:none}
body{max-width:1560px;padding:30px clamp(16px,3vw,44px);line-height:1.45;background:radial-gradient(ellipse at 10% 0%,#17283b 0,transparent 38%),#0b1119}
header{align-items:center;margin-bottom:26px}h1{font-size:clamp(1.45rem,2.5vw,2rem);letter-spacing:-.035em}.muted{color:#93a4b8}#status{margin-top:7px;font-size:.8rem}
button{cursor:pointer;background:#24364a;border:1px solid #405873;padding:9px 15px;font-weight:650}button:hover{background:#304a65;border-color:#6b8bab}
.grid{grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin:20px 0 26px}.card,section{background:linear-gradient(145deg,#172433,#131e2b);border:1px solid #293b50;border-radius:14px;box-shadow:0 8px 28px #0002}.card{padding:17px}.card .value{font-size:clamp(1.7rem,3vw,2.2rem);letter-spacing:-.04em;font-variant-numeric:tabular-nums}
section{margin:14px 0;padding:18px;overflow:hidden}section h2{font-size:1rem;letter-spacing:.01em;margin-bottom:14px}.table-wrap{overflow:auto;max-height:480px;border:1px solid #29394c;border-radius:9px}table{min-width:760px;font-size:.84rem}th,td{padding:11px 12px;border-bottom:1px solid #263648}th{position:sticky;top:0;background:#1b2a3a;z-index:1;font-size:.75rem;text-transform:uppercase;letter-spacing:.055em;color:#a8b8ca}tbody tr:hover{background:#ffffff08}tbody tr:last-child td{border-bottom:0}
.pill{font-weight:650;padding:4px 10px;background:#26374a;border:1px solid #3b526b}.active{color:#8ee0b1;background:#15382e;border-color:#24614b}.inactive{color:#f2c879;background:#3b3020;border-color:#65502e}.error{color:#ff9b9b}.table-note{font-size:.78rem;color:#91a3b8;padding:9px 2px 0}.empty{color:#91a3b8;text-align:center;padding:22px}.table-tools{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:0 0 12px}.table-tools input{box-sizing:border-box;width:min(100%,480px);background:#0e1824;color:#e7edf6;border:1px solid #354a60;border-radius:9px;padding:10px 12px;font:inherit}.table-tools input:focus{outline:2px solid #648bb3;outline-offset:1px}h3{font-size:.88rem;color:#b9c9da;margin:20px 0 9px}h3:first-of-type{margin-top:0}
@media(max-width:1100px){.grid{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:600px){body{padding:18px 12px}header{align-items:flex-start;flex-direction:column}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.card{padding:13px}section{padding:13px}table{min-width:700px}}
</style>
</head>
<body>
<header><div><h1>BMC-O · Panel administrativo</h1><div class="muted">Estado operativo de servidores y tareas</div></div><div><button id="refresh">Actualizar</button><div id="status">Conectando…</div></div></header>
<div class="grid">
 <div class="card"><div class="muted">Servidores registrados</div><div class="value" id="registered">—</div></div>
 <div class="card"><div class="muted">Sesiones activas</div><div class="value" id="available">—</div></div>
 <div class="card"><div class="muted">Tareas pendientes</div><div class="value" id="pending">—</div></div>
 <div class="card"><div class="muted">En ejecución</div><div class="value" id="executing">—</div></div>
 <div class="card"><div class="muted">Finalizadas</div><div class="value" id="finished">—</div></div>
 <div class="card"><div class="muted">Fallidas</div><div class="value" id="failed">—</div></div>
</div>
<section><h2>Servidores registrados</h2><div class="table-tools"><input id="server-filter" type="search" placeholder="Filtrar por identidad, IP, país o sistema operativo" aria-label="Filtrar servidores"></div><div class="table-wrap"><table><thead><tr><th>Identificación</th><th>Sesión</th><th>IP observada</th><th>País</th><th>Sistema operativo</th><th>Primera presentación</th><th>Última actividad</th></tr></thead><tbody id="servers"><tr><td colspan="7" class="muted">Sin datos</td></tr></tbody></table></div><div class="table-note" id="servers-note"></div></section>
<section><h2>Cola de tareas</h2><div class="table-tools"><input id="task-filter" type="search" placeholder="Filtrar tareas por ID, módulo, servidor o error" aria-label="Filtrar tareas"><span id="task-filter-count" class="table-note"></span></div><h3>Tareas pendientes</h3><div class="table-wrap"><table><thead><tr><th>Identificación</th><th>Módulo</th><th>Creada</th></tr></thead><tbody id="pending-list"></tbody></table></div><div class="table-note" id="pending-note"></div></section>
<section><h3>Tareas en ejecución</h3><div class="table-wrap"><table><thead><tr><th>Identificación</th><th>Módulo</th><th>Servidor</th><th>Actualizada</th></tr></thead><tbody id="executing-list"></tbody></table></div><div class="table-note" id="executing-note"></div></section>
<section><h3>Tareas finalizadas</h3><div class="table-wrap"><table><thead><tr><th>Identificación</th><th>Módulo</th><th>Servidor</th><th>Finalizada</th></tr></thead><tbody id="finished-list"></tbody></table></div><div class="table-note" id="finished-note"></div></section>
<section><h3>Tareas fallidas</h3><div class="table-wrap"><table><thead><tr><th>Identificación</th><th>Módulo</th><th>Error</th></tr></thead><tbody id="failed-list"></tbody></table></div><div class="table-note" id="failed-note"></div></section>
<script>
const el=id=>document.getElementById(id);
const esc=value=>String(value??"—").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const date=value=>value?new Date(value).toLocaleString():"—";
const flagFromCode=code=>{if(!/^[A-Z]{2}$/.test(code||""))return "";return String.fromCodePoint(...[...code].map(ch=>0x1F1E6+ch.charCodeAt(0)-65));};
function rows(id,items,render,columns){const shown=items.slice(0,30);el(id).innerHTML=shown.length?shown.map(render).join(""):`<tr><td colspan="${columns}" class="empty">Sin registros</td></tr>`;const note=el(id==="servers"?"servers-note":id.replace("-list","-note"));if(note)note.textContent=items.length>30?`Mostrando 30 de ${items.length} registros.`:items.length?`${items.length} registro(s)`:"";}
function filterTable(inputId,tableIds){const query=el(inputId).value.trim().toLowerCase();let shown=0,total=0;for(const id of tableIds){for(const row of el(id).querySelectorAll("tr")){if(row.querySelector(".empty"))continue;total++;const match=row.textContent.toLowerCase().includes(query);row.hidden=!match;if(match)shown++;}}return {shown,total};}
function applyFilters(){filterTable("server-filter",["servers"]);const tasks=filterTable("task-filter",["pending-list","executing-list","finished-list","failed-list"]);el("task-filter-count").textContent=`Coincidencias: ${tasks.shown} de ${tasks.total}`;}
async function refresh(){
 try{
  const response=await fetch("/api/overview",{cache:"no-store"});
  const data=await response.json();
  if(!response.ok)throw new Error(data.error||"Error consultando BMC-O");
  for(const key of ["registered","available"])el(key).textContent=data.servers[key];
  for(const key of ["pending","executing","finished","failed"])el(key).textContent=data.tasks[key];
  rows("servers",data.servers.items,s=>`<tr><td>${esc(s.server_identification)}</td><td><span class="pill ${s.session_active?"active":"inactive"}">${s.session_active?"Activa":"Inactiva"}</span></td><td>${esc(s.observed_ip)}</td><td>${s.country_code?`${esc(s.country_flag||flagFromCode(s.country_code))} ${esc(s.country_name||s.country_code)}`:"—"}</td><td>${esc([s.os_name,s.os_release].filter(Boolean).join(" ")||"No reportado")}</td><td>${esc(date(s.first_seen))}</td><td>${esc(date(s.last_seen))}</td></tr>`,7);
  const tasks=data.tasks.items;
  const mod=t=>esc(t.module_identification)+"@"+esc(t.module_version);
  rows("pending-list",tasks.filter(t=>t.status==="PENDING").sort((a,b)=>String(b.created_at).localeCompare(String(a.created_at))),t=>`<tr><td>${esc(t.task_identification)}</td><td>${mod(t)}</td><td>${esc(date(t.created_at))}</td></tr>`,3);
  rows("executing-list",tasks.filter(t=>t.status==="EXECUTING").sort((a,b)=>String(b.updated_at).localeCompare(String(a.updated_at))),t=>`<tr><td>${esc(t.task_identification)}</td><td>${mod(t)}</td><td>${esc(t.assigned_to)}</td><td>${esc(date(t.updated_at))}</td></tr>`,4);
  rows("finished-list",tasks.filter(t=>t.status==="FINISHED").sort((a,b)=>String(b.updated_at).localeCompare(String(a.updated_at))),t=>`<tr><td>${esc(t.task_identification)}</td><td>${mod(t)}</td><td>${esc(t.assigned_to)}</td><td>${esc(date(t.updated_at))}</td></tr>`,4);
  rows("failed-list",tasks.filter(t=>t.status==="FAILED").sort((a,b)=>String(b.updated_at).localeCompare(String(a.updated_at))),t=>`<tr><td>${esc(t.task_identification)}</td><td>${mod(t)}</td><td>${esc(t.error)}</td></tr>`,3);
  applyFilters();
  el("status").textContent="Actualizado: "+new Date().toLocaleTimeString();
 }catch(error){el("status").innerHTML='<span class="error">'+esc(error.message)+'</span>';}
}
el("refresh").addEventListener("click",refresh);
el("server-filter").addEventListener("input",applyFilters);el("task-filter").addEventListener("input",applyFilters);
refresh();setInterval(refresh,3000);
</script>
</body></html>"""


def positive_port(value):
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return port


class Handler(BaseHTTPRequestHandler):
    server_version = "BMC-O-WebGUI/0.1"

    def log_message(self, fmt, *args):
        print(f"[BMC-O-WebGUI] {self.address_string()} - {fmt % args}")

    def send_bytes(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            return self.send_bytes(200, "text/html; charset=utf-8", HTML.encode("utf-8"))
        if path != "/api/overview":
            return self.send_bytes(404, "application/json", b'{"error":"not found"}')

        try:
            token = TOKEN_PATH.read_text(encoding="ascii").strip()
            if not token:
                raise RuntimeError("BMC-O admin token is empty")
            request = Request(
                self.server.orchestrator + "/api/v1/admin/overview",
                headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
                method="GET",
            )
            with urlopen(request, timeout=4) as response:
                payload = response.read(512 * 1024)
                if len(payload) >= 512 * 1024:
                    raise RuntimeError("BMC-O administrative response exceeds limit")
            return self.send_bytes(200, "application/json; charset=utf-8", payload)
        except FileNotFoundError:
            status, message = 503, "BMC-O no está activo o no ha generado su token administrativo."
        except HTTPError as exc:
            status, message = 503, f"BMC-O rechazó la consulta administrativa (HTTP {exc.code})."
        except (URLError, TimeoutError, OSError) as exc:
            status, message = 503, f"No se pudo consultar BMC-O: {exc}"
        except Exception as exc:
            status, message = 503, str(exc)
        body = json.dumps({"error": message}, ensure_ascii=False).encode("utf-8")
        return self.send_bytes(status, "application/json; charset=utf-8", body)


def main():
    parser = argparse.ArgumentParser(description="Serve the local BMC-O administrative WebGUI.")
    parser.add_argument("--host", default="127.0.0.1", help="Loopback address only (default: 127.0.0.1)")
    parser.add_argument("--port", type=positive_port, default=12222)
    parser.add_argument("--orchestrator", default="http://127.0.0.1:12221")
    args = parser.parse_args()

    try:
        if not ipaddress.ip_address(args.host).is_loopback:
            parser.error("--host must be a loopback IP address; public WebGUI exposure is disabled")
    except ValueError:
        parser.error("--host must be a loopback IP address")

    endpoint = urlsplit(args.orchestrator)
    if (endpoint.scheme != "http" or endpoint.hostname not in ("127.0.0.1", "::1", "localhost")
            or endpoint.path not in ("", "/") or endpoint.query or endpoint.fragment
            or endpoint.username is not None or endpoint.password is not None):
        parser.error("--orchestrator must be a local HTTP base URL")

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.orchestrator = args.orchestrator.rstrip("/")
    print(f"[BMC-O-WebGUI] Listening on http://{args.host}:{args.port}")
    print(f"[BMC-O-WebGUI] Administrative API proxy: {server.orchestrator} (loopback only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[BMC-O-WebGUI] Shutdown requested.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
