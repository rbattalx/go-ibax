import os
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, Response, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

from .camera import HikvisionCamera
from .streaming import StreamingManager


ROOT_DIR = Path(__file__).resolve().parent
APP_DIR = ROOT_DIR
STATIC_DIR = APP_DIR / "static"
HLS_DIR = APP_DIR / "hls"

# Ensure dirs exist
STATIC_DIR.mkdir(exist_ok=True)
HLS_DIR.mkdir(exist_ok=True)

load_dotenv(dotenv_path=Path.cwd() / ".env")


class CameraConfig(BaseModel):
	host: str
	username: str
	password: str
	channel: str = "101"
	ptz_channel: str = "1"
	use_https: bool = False
	http_port: Optional[int] = None
	verify_tls: bool = False


def build_camera_from_env() -> HikvisionCamera:
	host = os.getenv("CAM_HOST", "")
	username = os.getenv("CAM_USER", "")
	password = os.getenv("CAM_PASS", "")
	channel = os.getenv("CAM_CHANNEL", "101")
	ptz_channel = os.getenv("CAM_PTZ_CHANNEL", "1")
	use_https = os.getenv("CAM_USE_HTTPS", "false").lower() == "true"
	http_port_str = os.getenv("CAM_HTTP_PORT")
	http_port = int(http_port_str) if http_port_str else None
	verify_tls = os.getenv("CAM_VERIFY_TLS", "false").lower() == "true"

	if not (host and username and password):
		# Placeholder camera. Endpoints that require camera will assert.
		return HikvisionCamera(
			host="0.0.0.0", username="", password="", channel=channel, ptz_channel=ptz_channel
		)
	return HikvisionCamera(
		host=host,
		username=username,
		password=password,
		channel=channel,
		ptz_channel=ptz_channel,
		use_https=use_https,
		http_port=http_port,
		verify_tls=verify_tls,
	)


app = FastAPI(title="Hikvision Camera App")
app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

# Static and HLS mounts
app.mount("/hls", StaticFiles(directory=str(HLS_DIR)), name="hls")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

streaming_manager = StreamingManager(work_dir=str(APP_DIR))
current_camera = build_camera_from_env()


@app.get("/api/health")
async def health() -> dict:
	return {"ok": True}


@app.post("/api/config")
async def set_config(cfg: CameraConfig) -> dict:
	global current_camera
	current_camera = HikvisionCamera(
		host=cfg.host,
		username=cfg.username,
		password=cfg.password,
		channel=cfg.channel,
		ptz_channel=cfg.ptz_channel,
		use_https=cfg.use_https,
		http_port=cfg.http_port,
		verify_tls=cfg.verify_tls,
	)
	return {"ok": True}


@app.post("/api/stream/start")
async def start_stream() -> dict:
	if not current_camera or not current_camera.username:
		raise HTTPException(status_code=400, detail="Camera is not configured")
	playlist_path = streaming_manager.start_hls(current_camera.rtsp_url())
	return {"ok": True, "playlist": playlist_path}


@app.post("/api/stream/stop")
async def stop_stream() -> dict:
	streaming_manager.stop_hls()
	return {"ok": True}


@app.get("/api/snapshot")
async def snapshot() -> Response:
	if not current_camera or not current_camera.username:
		raise HTTPException(status_code=400, detail="Camera is not configured")
	try:
		data = current_camera.get_snapshot()
	except Exception as exc:
		raise HTTPException(status_code=502, detail=str(exc))
	return Response(content=data, media_type="image/jpeg")


class PtzBody(BaseModel):
	pan: float = 0.0
	tilt: float = 0.0
	zoom: float = 0.0


@app.post("/api/ptz")
async def ptz_move(body: PtzBody) -> dict:
	if not current_camera or not current_camera.username:
		raise HTTPException(status_code=400, detail="Camera is not configured")
	try:
		current_camera.ptz_move(body.pan, body.tilt, body.zoom)
	except Exception as exc:
		raise HTTPException(status_code=502, detail=str(exc))
	return {"ok": True}


@app.post("/api/ptz/stop")
async def ptz_stop() -> dict:
	if not current_camera or not current_camera.username:
		raise HTTPException(status_code=400, detail="Camera is not configured")
	try:
		current_camera.ptz_stop()
	except Exception as exc:
		raise HTTPException(status_code=502, detail=str(exc))
	return {"ok": True}


class RecordBody(BaseModel):
	filename: Optional[str] = None


@app.post("/api/record/start")
async def record_start(body: RecordBody) -> dict:
	if not current_camera or not current_camera.username:
		raise HTTPException(status_code=400, detail="Camera is not configured")
	output = streaming_manager.start_recording(current_camera.rtsp_url(), body.filename)
	return {"ok": True, "file": output}


@app.post("/api/record/stop")
async def record_stop() -> dict:
	path = streaming_manager.stop_recording()
	return {"ok": True, "file": path}


@app.get("/api/events/stream")
async def events_stream() -> StreamingResponse:
	if not current_camera or not current_camera.username:
		raise HTTPException(status_code=400, detail="Camera is not configured")

	def event_generator():
		for line in current_camera.alert_stream():
			yield f"data: {line}\n\n"

	return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/")
async def index() -> HTMLResponse:
	index_file = STATIC_DIR / "index.html"
	if index_file.exists():
		return HTMLResponse(index_file.read_text("utf-8"))
	return HTMLResponse("<h1>Hikvision App</h1>")