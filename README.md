# home-ai-dashboard

A self-hosted **smart-home dashboard with an AI briefing**. One small Python server (standard library only) shows the local weather forecast, what your electricity costs right now and your home sensors, raises alerts, and asks xAI Grok for a short "good morning" summary of everything. US units: °F, mph, ¢/kWh.

## Features

- 🌦️ Current conditions and the 12-hour high/low from the **National Weather Service** ([api.weather.gov](https://www.weather.gov/documentation/services-web-api); free, no key, US locations)
- ⚡ Electricity price now, from either:
  - your **time-of-use plan** (for example peak 4–9 pm on weekdays), or
  - **ComEd real-time hourly pricing** (northern Illinois, public feed)
- 🌡️ Sensors from a simple `sensors.json` file (temperature, humidity, doors, batteries). Any script or integration can write it.
- 🚨 Alerts: cold or hot rooms, high humidity, open doors, low batteries, freezing nights (protect pipes), extreme heat
- 🤖 `/api/briefing`: a 3-sentence home summary from Grok
- Keeps working when a data source is down (errors are shown, the dashboard stays up)
- JSON API: `/api/snapshot`

## Quick start

```bash
git clone https://github.com/lowemalone141-afk/home-ai-dashboard
cd home-ai-dashboard
cp sensors.example.json sensors.json
export HOME_LAT=30.2672 HOME_LON=-97.7431      # Austin, TX (default)
export XAI_API_KEY="your-key"                  # only needed for the briefing
python -m homedash.server                      # http://localhost:8080
```

## Example `/api/snapshot`

```json
{
  "time": "2026-12-05T12:30-06:00",
  "weather": {"temp_f": 78, "wind_mph": 10, "condition": "Chance Rain Showers", "high_f": 85, "low_f": 74, "place": "Austin, TX"},
  "price": {"source": "TOU (peak 16:00-21:00 weekdays)", "now_usd": 0.3, "level": "cheap", "peak_in_h": 4},
  "alerts": []
}
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `XAI_API_KEY` | – | Your xAI API key from https://console.x.ai (required for Grok features) |
| `GROK_MODEL` | `grok-4` | Grok model to use |
| `XAI_BASE_URL` | `https://api.x.ai/v1` | API base URL |
| `HOME_LAT` / `HOME_LON` | Austin, TX | Your location (US) for the NWS forecast |
| `PRICE_SOURCE` | `tou` | `tou`, `comed` or `none` |
| `TOU_PEAK` | `16-21` | Peak hours (24 h clock, weekdays) |
| `TOU_PEAK_USD` / `TOU_OFFPEAK_USD` | `0.45` / `0.30` | Your plan's rates in $/kWh (example values; check your bill) |
| `SENSORS_FILE` | `sensors.json` | Path to your sensors file |
| `NWS_USER_AGENT` | project URL | The NWS asks for an identifying User-Agent, so put your contact info here |
| `PORT` | `8080` | Server port |

The TOU calculation uses your computer's local time.

## Tests

```bash
pip install -r requirements.txt
pytest
```

All network/API calls are mocked in the tests, so no API key is needed.

## Roadmap

- [ ] Home Assistant REST integration for sensors
- [ ] Thermostat schedule card (see [smart-thermostat-tou-optimizer](https://github.com/lowemalone141-afk/smart-thermostat-tou-optimizer))
- [ ] Tesla charging status card
- [ ] Text-to-speech playback of the briefing

## License

MIT © 2026 Lowe Malone
