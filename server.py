# -*- coding: utf-8 -*-
"""
DidIDo Clone - Backend Server avec Authentification & Synchronisation de Compte (Payload JWT)
Port: 8089
"""
import os, sys, json, http.server, socketserver, urllib.parse, urllib.request

PORT = 8089
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from auth_engine import AuthEngine, handle_auth_routes, get_authenticated_user

auth_engine = AuthEngine(os.path.join(BASE_DIR, "accounts.db"))

CHECKS = [
    {"id": "door", "title": "Porte d'entree verrouillee", "icon": "key", "last_checked": "08:15", "checked_today": True, "streak": 14},
    {"id": "oven", "title": "Plaques & Four eteints", "icon": "fire", "last_checked": "08:12", "checked_today": True, "streak": 22},
    {"id": "keys", "title": "Cles & Portefeuille dans la poche", "icon": "bag", "last_checked": "08:18", "checked_today": True, "streak": 18},
    {"id": "iron", "title": "Fer a lisser / repasser debranche", "icon": "plug", "last_checked": None, "checked_today": False, "streak": 5},
    {"id": "vitamins", "title": "Complements / Vitamines pris", "icon": "pill", "last_checked": None, "checked_today": False, "streak": 9},
    {"id": "water", "title": "Robinet & Fenetres fermes", "icon": "water", "last_checked": None, "checked_today": False, "streak": 12}
]

def handle_get(handler, parsed):
    if parsed.path == "/api/checks":
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"checks": CHECKS}).encode("utf-8"))
        return True
    
    if parsed.path == "/api/auth/me":
        ok, user_payload = get_authenticated_user(handler, auth_engine)
        if not ok:
            handler.send_response(401)
            handler.send_header("Content-Type", "application/json")
            handler.end_headers()
            handler.wfile.write(json.dumps({"success": False, "error": user_payload}).encode("utf-8"))
            return True
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"success": True, "user": user_payload}).encode("utf-8"))
        return True

    return False

def handle_post(handler, parsed, payload):
    # 1. Routes Auth
    if handle_auth_routes(handler, parsed, payload, auth_engine):
        return True

    # 2. Bascule d'etat d'une verification
    if parsed.path == "/api/toggle_check":
        cid = payload.get("id")
        for c in CHECKS:
            if c["id"] == cid:
                c["checked_today"] = not c["checked_today"]
                c["last_checked"] = "A l'instant" if c["checked_today"] else None
                if c["checked_today"]: c["streak"] += 1
                else: c["streak"] = max(0, c["streak"] - 1)
                handler.send_response(200)
                handler.send_header("Content-Type", "application/json")
                handler.end_headers()
                handler.wfile.write(json.dumps({"status": "success", "check": c}).encode("utf-8"))
                return True
        handler.send_response(404)
        handler.end_headers()
        return True
    return False

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy", "service": "DidIDo_Clone", "port": PORT, "auth": "enabled"}).encode("utf-8"))
            return
        if handle_get(self, parsed):
            return
        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        try:
            payload = json.loads(body)
        except Exception:
            payload = {}
        if handle_post(self, parsed, payload):
            return
        self.send_response(404)
        self.end_headers()

if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    os.chdir(BASE_DIR)
    with socketserver.TCPServer(("", PORT), CustomHandler) as httpd:
        print(f"[DidIDo Clone] Serveur actif avec Auth sur http://localhost:{PORT}")
        httpd.serve_forever()
