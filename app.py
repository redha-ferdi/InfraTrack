"""InfraTrack: local IT incident management demo, Python standard library only."""
import argparse
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
STATUSES = ("Ouvert", "En cours", "En attente", "Résolu")
PRIORITIES = ("P1", "P2", "P3", "P4")
SLA_HOURS = dict(zip(PRIORITIES, (4, 8, 24, 72)))
SERVICES = ("Infrastructure", "Réseau", "Sécurité", "Applicatif", "Support")
FIELDS = ("title", "service", "priority", "assignee", "status", "description")


def now_utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db(path, seed=True):
    with sqlite3.connect(path) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, service TEXT NOT NULL, priority TEXT NOT NULL,
            assignee TEXT NOT NULL, status TEXT NOT NULL, description TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL, resolved_at TEXT
        )""")
        if seed and con.execute("SELECT COUNT(*) FROM incidents").fetchone()[0] == 0:
            samples = [
                ("Latence sur le stockage partagé","Infrastructure","P1","Équipe Infra","En cours","Le temps de réponse des volumes augmente. Vérifier la saturation et les chemins de stockage.",6,None),
                ("Tunnel VPN intersite indisponible","Réseau","P2","Équipe Réseau","En cours","Interruption constatée sur un site fictif. Vérifier la supervision et la connectivité.",3,None),
                ("Échec de sauvegarde nocturne","Infrastructure","P2","Équipe Infra","Ouvert","Un job de sauvegarde doit être requalifié et relancé après analyse.",11,None),
                ("Revue d'une alerte EDR","Sécurité","P2","Équipe Cyber","En attente","Attente de qualification par le propriétaire du service.",2,None),
                ("Accès applicatif intermittent","Applicatif","P3","Équipe Applications","Ouvert","Erreur remontée par plusieurs utilisateurs de démonstration.",5,None),
                ("Demande de revue des droits","Support","P4","Équipe Support","Ouvert","Vérifier la demande et le périmètre d'accès.",8,None),
                ("Alerte espace disque","Infrastructure","P3","Équipe Infra","Résolu","Capacité rétablie et contrôlée.",30,3),
                ("Incident de résolution DNS","Réseau","P2","Équipe Réseau","Résolu","Résolution validée sur environnement fictif.",14,2),
            ]
            now = datetime.now(timezone.utc)
            for title,service,p,owner,status,desc,age,duration in samples:
                created = now-timedelta(hours=age)
                resolved = (created+timedelta(hours=duration)).isoformat(timespec="seconds") if duration is not None else None
                con.execute("INSERT INTO incidents (title,service,priority,assignee,status,description,created_at,updated_at,resolved_at) VALUES (?,?,?,?,?,?,?,?,?)",
                            (title,service,p,owner,status,desc,created.isoformat(timespec="seconds"),resolved or now_utc(),resolved))


def connect(path):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Objet JSON attendu.")
    if set(data) != set(FIELDS):
        raise ValueError("Champs du ticket incomplets ou non autorisés.")
    result = {}
    for key in FIELDS:
        value = data[key]
        if not isinstance(value, str):
            raise ValueError("Les champs doivent être textuels.")
        value = value.strip()
        maximum = 2000 if key == "description" else 140
        if len(value) > maximum or (key != "description" and not value):
            raise ValueError(f"Champ invalide : {key}.")
        result[key] = value
    if result["priority"] not in PRIORITIES or result["status"] not in STATUSES or result["service"] not in SERVICES:
        raise ValueError("Priorité, statut ou service invalide.")
    return result


def view(row, now=None):
    item = dict(row)
    start = datetime.fromisoformat(item["created_at"])
    deadline = start + timedelta(hours=SLA_HOURS[item["priority"]])
    end = datetime.fromisoformat(item["resolved_at"]) if item["resolved_at"] else (now or datetime.now(timezone.utc))
    item["sla_due"] = deadline.isoformat(timespec="seconds")
    item["sla_breached"] = end > deadline
    item["resolution_hours"] = round((end-start).total_seconds()/3600,2) if item["resolved_at"] else None
    return item


class IncidentStore:
    def __init__(self, path): self.path = path
    def list(self):
        with connect(self.path) as con:
            return [view(row) for row in con.execute("SELECT * FROM incidents ORDER BY created_at DESC,id DESC")]

    def get(self, incident_id):
        with connect(self.path) as con:
            row = con.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
            return view(row) if row else None

    def create(self, data):
        data = validate(data)
        now = now_utc()
        resolved = now if data["status"] == "Résolu" else None
        with connect(self.path) as con:
            cur = con.execute("INSERT INTO incidents (title,service,priority,assignee,status,description,created_at,updated_at,resolved_at) VALUES (?,?,?,?,?,?,?,?,?)",
                              (*(data[key] for key in FIELDS), now, now,resolved))
            row = con.execute("SELECT * FROM incidents WHERE id=?", (cur.lastrowid,)).fetchone()
            return view(row)

    def update(self, incident_id, data):
        data = validate(data)
        now = now_utc()
        with connect(self.path) as con:
            con.execute("BEGIN IMMEDIATE")
            old = con.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
            if old is None:
                return None
            resolved = (old["resolved_at"] or now) if data["status"] == "Résolu" else None
            con.execute("UPDATE incidents SET title=?,service=?,priority=?,assignee=?,status=?,description=?,updated_at=?,resolved_at=? WHERE id=?",
                        (*(data[key] for key in FIELDS),now,resolved,incident_id))
            return view(con.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone())


def handler_for(store, port):
    class Handler(BaseHTTPRequestHandler):
        def send_bytes(self, status, content, mime):
            self.send_response(status)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(content)))
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(content)

        def json(self,status,data):
            self.send_bytes(status,json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8")

        def authorized_origin(self):
            allowed = {f"127.0.0.1:{port}",f"localhost:{port}"}
            if self.headers.get("Host") not in allowed:
                self.json(403,{"error":"Hôte non autorisé."}); return False
            if self.headers.get("Origin") and self.headers["Origin"] not in {"http://"+a for a in allowed}:
                self.json(403,{"error":"Origine non autorisée."}); return False
            return True

        def read_json(self):
            if self.headers.get_content_type() != "application/json":
                raise ValueError("Content-Type application/json requis.")
            try:
                length = int(self.headers.get("Content-Length",0))
            except ValueError:
                raise ValueError("Taille de requête invalide.") from None
            if not 0 < length <= 16384:
                raise ValueError("Taille de requête invalide.")
            try:
                return json.loads(self.rfile.read(length))
            except (UnicodeDecodeError,json.JSONDecodeError):
                raise ValueError("JSON invalide.") from None

        def do_GET(self):
            if not self.authorized_origin(): return
            path = urlsplit(self.path).path
            if path == "/api/incidents":
                self.json(200,store.list()); return
            assets = {"/":("index.html","text/html"),"/app.js":("app.js","text/javascript"),"/style.css":("style.css","text/css")}
            if path in assets:
                file,mime = assets[path]
                self.send_bytes(200,(ROOT/"static"/file).read_bytes(),mime+"; charset=utf-8"); return
            self.json(404,{"error":"Introuvable."})

        def do_POST(self):
            if not self.authorized_origin(): return
            if urlsplit(self.path).path != "/api/incidents":
                self.json(404,{"error":"Introuvable."}); return
            try:
                self.json(201,store.create(self.read_json()))
            except ValueError as exc:
                self.json(400,{"error":str(exc)})

        def do_PUT(self):
            if not self.authorized_origin(): return
            parts = urlsplit(self.path).path.strip("/").split("/")
            if len(parts)!=3 or parts[:2]!=["api","incidents"] or not parts[2].isascii() or not parts[2].isdigit() or len(parts[2])>18:
                self.json(404,{"error":"Introuvable."}); return
            try:
                item=store.update(int(parts[2]),self.read_json())
                self.json(200,item) if item else self.json(404,{"error":"Ticket introuvable."})
            except ValueError as exc:
                self.json(400,{"error":str(exc)})
    return Handler


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--db",type=Path,default=ROOT/"infratrack.db")
    parser.add_argument("--empty",action="store_true",help="Do not populate the sample dataset")
    args=parser.parse_args()
    if not 1<=args.port<=65535: parser.error("invalid port")
    init_db(args.db,not args.empty)
    server=ThreadingHTTPServer(("127.0.0.1",args.port),handler_for(IncidentStore(args.db),args.port))
    print(f"InfraTrack : http://127.0.0.1:{args.port}",flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()


if __name__=="__main__": main()
