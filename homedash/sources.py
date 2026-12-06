"""Data sources: National Weather Service forecast, electricity price (ComEd real-time or a TOU plan),
and local sensors (JSON file). US units (°F, mph, USD)."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import urllib.request
from pathlib import Path

UA = os.environ.get("NWS_USER_AGENT", "home-ai-dashboard (github.com/lowemalone141-afk/home-ai-dashboard)")


def http_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/geo+json, application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())


def weather(lat: float, lon: float, getter=http_json) -> dict:
    """Current conditions and next-12-hour high/low from api.weather.gov (US only, free, no key)."""
    point = getter(f"https://api.weather.gov/points/{lat:.4f},{lon:.4f}")["properties"]
    periods = getter(point["forecastHourly"])["properties"]["periods"]
    now, next12 = periods[0], periods[:12]
    temps = [p["temperature"] for p in next12]
    wind = re.findall(r"\d+", now.get("windSpeed", "0")) or ["0"]
    city = point.get("relativeLocation", {}).get("properties", {})
    return {"temp_f": now["temperature"], "wind_mph": int(wind[-1]), "condition": now.get("shortForecast", ""),
            "high_f": max(temps), "low_f": min(temps),
            "place": f"{city.get('city', '')}, {city.get('state', '')}".strip(", ")}


def comed_price(getter=http_json) -> dict:
    """ComEd (northern Illinois) real-time current-hour average supply price, cents/kWh."""
    rows = getter("https://hourlypricing.comed.com/api?type=currenthouraverage")
    cents = float(rows[0]["price"])
    level = "cheap" if cents < 3 else "expensive" if cents > 8 else "normal"
    return {"source": "ComEd real-time", "now_usd": round(cents / 100, 4), "level": level}


def tou_price(now: dt.datetime, peak: str = "16-21", peak_usd: float = 0.45, offpeak_usd: float = 0.30) -> dict:
    """Time-of-use plan, e.g. peak 4-9 pm. Configure with TOU_PEAK, TOU_PEAK_USD, TOU_OFFPEAK_USD."""
    start, end = (int(x) for x in peak.split("-"))
    on_peak = start <= now.hour < end and now.weekday() < 5
    return {"source": f"TOU (peak {start}:00-{end}:00 weekdays)", "now_usd": peak_usd if on_peak else offpeak_usd,
            "level": "expensive" if on_peak else "cheap", "peak_in_h": None if on_peak else (start - now.hour) % 24}


def sensors(path: str | Path) -> list[dict]:
    """Read sensors from a JSON file: [{"name": "Living room", "type": "temperature", "value": 70.5, "unit": "°F"}]"""
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def alerts(sensor_list: list[dict], w: dict | None) -> list[str]:
    out = []
    for s in sensor_list:
        v = s.get("value")
        if s.get("type") == "temperature" and isinstance(v, (int, float)):
            if v < 62:
                out.append(f"{s['name']} is cold ({v} °F)")
            elif v > 82:
                out.append(f"{s['name']} is hot ({v} °F)")
        if s.get("type") == "humidity" and isinstance(v, (int, float)) and v > 65:
            out.append(f"High humidity in {s['name']} ({v} %)")
        if s.get("type") == "door" and v == "open":
            out.append(f"{s['name']} is open")
        if s.get("type") == "battery" and isinstance(v, (int, float)) and v < 20:
            out.append(f"{s['name']} battery low ({v} %)")
    if w:
        if w.get("low_f") is not None and w["low_f"] <= 32:
            out.append(f"Freezing temperatures ahead ({w['low_f']} °F): protect pipes")
        if w.get("high_f") is not None and w["high_f"] >= 100:
            out.append(f"Extreme heat ahead ({w['high_f']} °F)")
    return out


def config() -> dict:
    return {"lat": float(os.environ.get("HOME_LAT", "30.2672")), "lon": float(os.environ.get("HOME_LON", "-97.7431")),
            "price_source": os.environ.get("PRICE_SOURCE", "tou"), "tou_peak": os.environ.get("TOU_PEAK", "16-21"),
            "tou_peak_usd": float(os.environ.get("TOU_PEAK_USD", "0.45")),
            "tou_offpeak_usd": float(os.environ.get("TOU_OFFPEAK_USD", "0.30")),
            "sensors": os.environ.get("SENSORS_FILE", "sensors.json")}
