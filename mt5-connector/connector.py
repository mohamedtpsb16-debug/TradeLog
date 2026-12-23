"""TradeLog local MT5 bridge. Read-only: no trading/order APIs are called."""
from __future__ import annotations

import json
import os
import secrets
import subprocess
import sys
from pathlib import Path
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HOST = "127.0.0.1"
PORT = 8765
APP_URL = "https://tradelog-a9m.pages.dev/"
ALLOWED_ORIGINS = {
    "https://tradelog-a9m.pages.dev",
    "https://mohamedtpsb16-debug.github.io",
    "http://localhost:5500",
    "http://127.0.0.1:5500",
}
VERSION = "2026-12-20"


def load_token():
    """Jeton conservé sur ce PC uniquement : TradeLog s'en souvient après le premier jumelage."""
    folder = Path(os.environ.get("APPDATA") or Path(__file__).resolve().parent) / "TradeLog"
    path = folder / "connecteur-jeton.txt"
    try:
        token = path.read_text(encoding="utf-8").strip()
        if len(token) >= 32:
            return token
    except OSError:
        pass
    token = secrets.token_urlsafe(32)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(token, encoding="utf-8")
    except OSError:
        pass
    return token


TOKEN = load_token()


def origin_allowed(origin):
    """Adresse officielle, ancienne adresse GitHub, versions de test Cloudflare (*.tradelog-a9m.pages.dev) ou développement local."""
    if origin in ALLOWED_ORIGINS:
        return True
    try:
        u = urlparse(origin)
    except ValueError:
        return False
    return u.scheme == "https" and u.hostname is not None and u.hostname.endswith(".tradelog-a9m.pages.dev") and u.port is None
MT5_LOCK = threading.RLock()


def mt5_module():
    try:
        import MetaTrader5 as mt5
        return mt5
    except ImportError as exc:
        raise RuntimeError("Package MetaTrader5 missing. Run install.bat first.") from exc


def mt5_is_running():
    """Vrai si MetaTrader 5 est déjà ouvert : le connecteur ne lance jamais MT5 lui-même."""
    if os.name != "nt":
        return True
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq terminal64.exe", "/NH"], capture_output=True, text=True, timeout=10).stdout
        return "terminal64.exe" in out.lower()
    except Exception:
        return True


def connect():
    mt5 = mt5_module()
    if not mt5_is_running():
        raise RuntimeError("MetaTrader 5 n'est pas ouvert. Ouvre MT5 sur ce PC, puis relance la synchronisation.")
    if not mt5.initialize():
        raise RuntimeError(f"MT5 initialization failed: {mt5.last_error()}")
    return mt5


@contextmanager
def selected_account(login: int | None = None, server: str | None = None):
    """Lit uniquement le compte DÉJÀ ouvert dans MT5.

    Sécurité challenge : le connecteur ne change jamais de compte (aucun appel à mt5.login).
    Si le compte demandé n'est pas celui ouvert dans MT5, la lecture est refusée.
    """
    with MT5_LOCK:
        mt5 = connect()
        try:
            account = mt5.account_info()
            if account is None:
                raise RuntimeError(f"Lecture du compte MT5 impossible : {mt5.last_error()}")
            if login is not None:
                if not server:
                    raise ValueError("Le serveur MT5 est obligatoire.")
                if int(account.login) != login or str(account.server).casefold() != server.casefold():
                    raise RuntimeError(
                        "Le compte ouvert dans MT5 n'est pas celui demandé. Ouvre ce compte dans MT5 "
                        "(le connecteur ne change jamais de compte lui-même), puis relance."
                    )
            yield mt5, account, mt5.terminal_info()
        finally:
            mt5.shutdown()


def account_status(login: int | None = None, server: str | None = None):
    with selected_account(login, server) as (mt5, account, terminal):
        return {
            "connected": True,
            "terminal_connected": bool(terminal.connected) if terminal else False,
            "trade_allowed": bool(terminal.trade_allowed) if terminal else None,
            "account_login_masked": ("*" * max(0, len(str(account.login)) - 3)) + str(account.login)[-3:],
            "account_login": int(account.login),
            "server": str(account.server),
            "currency": str(account.currency),
            "mode": "read_only",
            "original_account_restored": True,
        }


def read_history(days: int = 90, login: int | None = None, server: str | None = None):
    if not 1 <= days <= 365:
        raise ValueError("days must be between 1 and 365")
    with selected_account(login, server) as (mt5, account, terminal):
        # MT5 lit ces dates à l'heure du serveur du broker (souvent UTC+2 ou +3) :
        # une marge d'un jour évite de manquer les trades clôturés dans les dernières heures.
        end = datetime.now() + timedelta(days=1)
        start = datetime.now() - timedelta(days=days + 1)
        deals = mt5.history_deals_get(start, end)
        if deals is None:
            raise RuntimeError(f"MT5 history retrieval failed: {mt5.last_error()}")
        rows = []
        movements = []
        for d in deals:
            deal_type = int(d.type)
            row = {
                "ticket": int(d.ticket), "order": int(d.order), "position_id": int(d.position_id),
                "time": int(d.time), "time_utc": datetime.fromtimestamp(int(d.time), timezone.utc).isoformat(),
                "symbol": str(d.symbol), "type": deal_type, "entry": int(d.entry),
                "volume": float(d.volume), "price": float(d.price), "commission": float(d.commission),
                "swap": float(d.swap), "profit": float(d.profit), "fee": float(d.fee),
                "comment": str(d.comment), "external_id": str(d.external_id),
                "reason": int(getattr(d, "reason", -1)),
            }
            rows.append(row)
            # MT5 DEAL_TYPE_BALANCE (2) represents cash balance operations.
            # Positive amounts are deposits; negative amounts are withdrawals.
            # Credits, bonuses, charges and corrections are deliberately not
            # auto-classified as deposits/withdrawals.
            if deal_type == 2 and float(d.profit) != 0:
                amount = abs(float(d.profit))
                movements.append({
                    "ticket": int(d.ticket),
                    "movement_type": "deposit" if float(d.profit) > 0 else "withdrawal",
                    "amount": amount,
                    "time": int(d.time),
                    "movement_date": datetime.fromtimestamp(int(d.time), timezone.utc).date().isoformat(),
                    "comment": str(d.comment),
                    "currency": str(account.currency),
                })
        return {
            "mode": "read_only", "account_login": int(account.login), "server": str(account.server),
            "currency": str(account.currency), "original_account_restored": True,
            "from": start.isoformat(), "to": end.isoformat(), "count": len(rows), "deals": rows,
            "movement_count": len(movements), "movements": movements,
        }


class Handler(BaseHTTPRequestHandler):
    server_version = "TradeLogLocalBridge/0.1"

    def send_json(self, status, payload):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        origin = self.headers.get("Origin", "")
        if origin_allowed(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            if self.headers.get("Access-Control-Request-Private-Network") == "true":
                self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        origin = self.headers.get("Origin", "")
        if not origin_allowed(origin):
            self.send_json(403, {"error": "Origin not allowed"})
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        if self.headers.get("Access-Control-Request-Private-Network") == "true":
            self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()

    def do_GET(self):
        origin = self.headers.get("Origin", "")
        if origin and not origin_allowed(origin):
            self.send_json(403, {"error": "Origin not allowed"})
            return
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self.send_json(401, {"error": "Unauthorized"})
            return
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/health":
                self.send_json(200, {"service": "TradeLog MT5 bridge", "mode": "read_only", "version": VERSION, "account_switching": False})
            elif parsed.path == "/status":
                query = parse_qs(parsed.query)
                login = int(query["login"][0]) if query.get("login") else None
                server = query.get("server", [None])[0]
                self.send_json(200, account_status(login, server))
            elif parsed.path == "/history":
                query = parse_qs(parsed.query)
                days = int(query.get("days", ["90"])[0])
                login = int(query["login"][0]) if query.get("login") else None
                server = query.get("server", [None])[0]
                self.send_json(200, read_history(days, login, server))
            else:
                self.send_json(404, {"error": "Not found"})
        except Exception as exc:
            self.send_json(503, {"error": str(exc)})

    def log_message(self, fmt, *args):
        print("[TradeLog bridge]", fmt % args)


if __name__ == "__main__":
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError:
        # Le connecteur tourne déjà (démarrage automatique) : on ouvre seulement TradeLog avec le même jeton.
        print("Le connecteur TradeLog est déjà en marche sur ce PC.")
        if "--no-browser" not in sys.argv:
            import webbrowser
            webbrowser.open(APP_URL + "#mt5=" + TOKEN)
        sys.exit(0)
    print("TradeLog MT5 bridge — READ ONLY")
    print(f"Listening only on http://{HOST}:{PORT}")
    print("Jeton de jumelage (privé, enregistré sur ce PC) :", TOKEN[:6] + "…")
    print("Lecture seule : aucun ordre, aucun changement de compte. Garde MT5 ouvert. Ctrl+C pour arrêter.")
    if "--no-browser" not in sys.argv:
        # Ouvre TradeLog avec le jeton dans l'adresse (#mt5=...) : l'appli se connecte toute seule, sans copier-coller.
        try:
            import webbrowser
            webbrowser.open(APP_URL + "#mt5=" + TOKEN)
            print("TradeLog s'ouvre dans le navigateur : le connecteur y est relié automatiquement.")
        except Exception as exc:  # pragma: no cover
            print("Ouverture automatique impossible :", exc)
    server.serve_forever()
