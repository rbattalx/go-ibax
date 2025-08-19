import os
import signal
import subprocess
import threading
from pathlib import Path
from typing import Optional


class StreamingManager:
	"""Manage FFmpeg processes for HLS streaming and local recording."""

	def __init__(self, work_dir: str) -> None:
		self.work_dir = Path(work_dir)
		self.hls_dir = self.work_dir / "hls"
		self.records_dir = self.work_dir / "records"
		self.hls_dir.mkdir(parents=True, exist_ok=True)
		self.records_dir.mkdir(parents=True, exist_ok=True)

		self._hls_proc: Optional[subprocess.Popen] = None
		self._record_proc: Optional[subprocess.Popen] = None
		self._lock = threading.Lock()

	def is_hls_running(self) -> bool:
		with self._lock:
			return self._hls_proc is not None and self._hls_proc.poll() is None

	def start_hls(self, rtsp_url: str, target_name: str = "stream") -> str:
		"""Start HLS generation from the given RTSP URL. Returns playlist path."""
		with self._lock:
			if self.is_hls_running():
				return f"/hls/{target_name}.m3u8"

			playlist_path = self.hls_dir / f"{target_name}.m3u8"
			segment_pattern = self.hls_dir / f"{target_name}_%03d.ts"

			cmd = [
				"ffmpeg",
				"-rtsp_transport",
				"tcp",
				"-i",
				rtsp_url,
				"-fflags",
				"+genpts",
				"-flags",
				"+global_header",
				"-c:v",
				"copy",
				"-c:a",
				"aac",
				"-f",
				"hls",
				"-hls_time",
				"2",
				"-hls_list_size",
				"10",
				"-hls_flags",
				"delete_segments+append_list+omit_endlist",
				str(playlist_path),
			]

			self._hls_proc = subprocess.Popen(
				cmd,
				stdout=subprocess.DEVNULL,
				stderr=subprocess.DEVNULL,
			)
			return f"/hls/{target_name}.m3u8"

	def stop_hls(self) -> None:
		with self._lock:
			if self._hls_proc and self._hls_proc.poll() is None:
				try:
					self._hls_proc.send_signal(signal.SIGINT)
				except Exception:
					pass
			self._hls_proc = None

	def is_recording(self) -> bool:
		with self._lock:
			return self._record_proc is not None and self._record_proc.poll() is None

	def start_recording(self, rtsp_url: str, filename: Optional[str] = None) -> str:
		with self._lock:
			if self.is_recording():
				return str(self._current_record_path)

			if not filename:
				filename = "recording.mp4"
			record_path = self.records_dir / filename
			# Store for retrieval
			self._current_record_path = record_path

			cmd = [
				"ffmpeg",
				"-rtsp_transport",
				"tcp",
				"-i",
				rtsp_url,
				"-c",
				"copy",
				"-movflags",
				"+faststart",
				str(record_path),
			]
			self._record_proc = subprocess.Popen(
				cmd,
				stdout=subprocess.DEVNULL,
				stderr=subprocess.DEVNULL,
			)
			return str(record_path)

	def stop_recording(self) -> Optional[str]:
		with self._lock:
			if self._record_proc and self._record_proc.poll() is None:
				try:
					self._record_proc.send_signal(signal.SIGINT)
				except Exception:
					pass
				path = str(getattr(self, "_current_record_path", ""))
			else:
				path = None
			self._record_proc = None
			return path