import datetime as dt
import json

from homedash import sources
from homedash.server import briefing, snapshot

CT = dt.timezone(dt.timedelta(hours=-6))
NOW = dt.datetime(2026, 12, 4, 17, 20, tzinfo=CT)  # a Friday, 5:20 pm
POINT = {"properties": {"forecastHourly": "https://api.weather.gov/gridpoints/EWX/156,91/forecast/hourly",
                        "relativeLocation": {"properties": {"city": "Austin", "state": "TX"}}}}
HOURLY = {"properties": {"periods": [{"temperature": t, "windSpeed": "10 to 15 mph", "shortForecast": "Sunny"}
                                     for t in [80, 78, 74, 70, 66, 60, 55, 50, 45, 40, 33, 31]]}}


def getter(url):
    if url.endswith("/forecast/hourly"):
        return HOURLY
    if "api.weather.gov/points" in url:
        return POINT
    if "comed" in url:
        return [{"millisUTC": "1796494800000", "price": "9.5"}]
    raise AssertionError(url)


def test_weather_parsing():
    w = sources.weather(30.2672, -97.7431, getter)
    assert w == {"temp_f": 80, "wind_mph": 15, "condition": "Sunny", "high_f": 80, "low_f": 31, "place": "Austin, TX"}


def test_comed_price():
    p = sources.comed_price(getter)
    assert p["now_usd"] == 0.095 and p["level"] == "expensive"


def test_tou_peak_and_weekend():
    assert sources.tou_price(NOW)["level"] == "expensive"
    assert sources.tou_price(NOW.replace(day=5))["level"] == "cheap"  # Saturday
    assert sources.tou_price(NOW.replace(hour=10))["peak_in_h"] == 6


def test_alerts_fahrenheit():
    s = [{"name": "Bedroom", "type": "temperature", "value": 60}, {"name": "Door", "type": "door", "value": "open"}]
    a = sources.alerts(s, {"low_f": 31, "high_f": 80})
    assert len(a) == 3 and any("pipes" in x for x in a)


def test_snapshot_survives_failing_source(tmp_path):
    (tmp_path / "s.json").write_text(json.dumps([{"name": "Kitchen", "type": "humidity", "value": 80}]))
    def bad(url):
        if "weather.gov" in url:
            raise OSError("offline")
        return getter(url)
    cfg = {"lat": 0, "lon": 0, "price_source": "comed", "sensors": str(tmp_path / "s.json")}
    snap = snapshot(cfg, NOW, bad)
    assert snap["weather"] is None and snap["price"]["source"] == "ComEd real-time"
    assert any("weather" in e for e in snap["errors"]) and snap["alerts"]


class Fake:
    def ask(self, prompt, **kw):
        assert "English" in prompt and "US units" in prompt
        return "Good morning!"


def test_briefing():
    assert briefing(Fake(), {"x": 1}) == "Good morning!"
