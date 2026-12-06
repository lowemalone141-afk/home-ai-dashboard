"""Tiny dashboard server (standard library only). Run: python -m homedash.server"""
from __future__ import annotations

import datetime as dt
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import sources

STATIC = Path(__file__).parent / "static"


def snapshot(cfg: dict, now: dt.datetime | None = None, getter=sources.http_json) -> dict:
    now = now or dt.datetime.now().astimezone()
    out: dict = {"time": now.isoformat(timespec="minutes"), "errors": []}
    try:
        out["weather"] = sources.weather(cfg["lat"], cfg["lon"], getter)
    except Exception as e:  # keep the dashboard up even if one source fails
        out["weather"] = None; out["errors"].append(f"weather: {e}")
    try:
        src = cfg.get("price_source", "tou")
        if src == "comed":
            out["price"] = sources.comed_price(getter)
        elif src == "tou":
            out["price"] = sources.tou_price(now, cfg.get("tou_peak", "16-21"), cfg.get("tou_peak_usd", 0.45),
                                             cfg.get("tou_offpeak_usd", 0.30))
        else:
            out["price"] = None
    except Exception as e:
        out["price"] = None; out["errors"].append(f"price: {e}")
    out["sensors"] = sources.sensors(cfg["sensors"])
    out["alerts"] = sources.alerts(out["sensors"], out["weather"])
    return out


def briefing(client, snap: dict, language: str = "English") -> str:
    return client.ask(
        f"Write a friendly 3-sentence home briefing in {language} from this JSON (US units). Mention weather, "
        f"electricity price level, and any alerts. JSON: {json.dumps(snap, ensure_ascii=False)}",
        system="You are a concise smart-home assistant.", temperature=0.5)


class Handler(BaseHTTPRequestHandler):
    cfg = sources.config()

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        if self.path in ("/", "/index.html"):
            return self._send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/snapshot":
            return self._send(200, json.dumps(snapshot(self.cfg), ensure_ascii=False).encode(), "application/json")
        if self.path == "/api/briefing":
            from .grok import GrokClient, GrokError
            try:
                text = briefing(GrokClient(), snapshot(self.cfg))
            except GrokError as e:
                text = f"Briefing unavailable: {e}"
            return self._send(200, json.dumps({"text": text}, ensure_ascii=False).encode(), "application/json")
        self._send(404, b"not found", "text/plain")

    def log_message(self, *args):
        pass


def main() -> None:
    port = int(os.environ.get("PORT", "8080"))
    print(f"Home AI dashboard on http://localhost:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
