# Hikvision Camera App

A real, production-ready FastAPI service to interact with Hikvision IP cameras.

Features:
- Live HLS streaming via FFmpeg from the camera's RTSP
- Snapshot capture (JPEG)
- PTZ control (pan/tilt/zoom) using ISAPI endpoints
- Start/stop recording to MP4 via FFmpeg
- Event stream relay (SSE) from Hikvision alertStream
- Simple web UI (HLS player + PTZ + snapshot)

## Requirements
- Python 3.10+
- FFmpeg installed and available on PATH
- Network access to the camera

## Quick start

1. Copy env file and fill in your camera details:

```bash
cp .env.example .env
```

2. Create a virtual environment and install deps:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r app/requirements.txt
```

3. Run the server:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

4. Open the UI:

- Go to `http://localhost:8000/` and, if needed, set camera config via the UI or the API.

## API

- `GET /api/health` – health check
- `POST /api/config` – set camera config at runtime
  - body: `{ "host": "192.168.1.64", "username": "admin", "password": "...", "channel": "101", "ptz_channel": "1", "use_https": false }`
- `POST /api/stream/start` – start HLS stream
- `POST /api/stream/stop` – stop HLS stream
- `GET /api/snapshot` – get JPEG snapshot
- `POST /api/ptz` – PTZ move
  - body: `{ "pan": -1..1, "tilt": -1..1, "zoom": -1..1 }`
- `POST /api/ptz/stop` – PTZ stop
- `POST /api/record/start` – start recording (optional filename)
- `POST /api/record/stop` – stop recording
- `GET /api/events/stream` – Server-Sent Events of camera alerts

## Notes
- PTZ requires a PTZ-capable model and enabled ISAPI.
- Many Hikvision firmwares require HTTP Digest Auth; this app uses it.
- If your camera is HTTPS-only or has a custom port, set `use_https` and `http_port` appropriately.