import os
import time
import json
import logging
from typing import Generator, Optional

import requests
from requests.auth import HTTPDigestAuth


logger = logging.getLogger(__name__)


class HikvisionCamera:
	"""Thin client for Hikvision ISAPI endpoints and RTSP URL helpers."""

	def __init__(
		self,
		host: str,
		username: str,
		password: str,
		channel: str = "101",
		ptz_channel: str = "1",
		use_https: bool = False,
		http_port: Optional[int] = None,
		verify_tls: bool = False,
	) -> None:
		self.host = host.strip()
		self.username = username
		self.password = password
		self.channel = channel
		self.ptz_channel = ptz_channel
		self.use_https = use_https
		self.verify_tls = verify_tls
		self.http_port = http_port

	# -------------------- URL builders --------------------
	def _http_base(self) -> str:
		scheme = "https" if self.use_https else "http"
		if self.http_port:
			return f"{scheme}://{self.host}:{self.http_port}"
		return f"{scheme}://{self.host}"

	def rtsp_url(self) -> str:
		# 101 is main stream, 102 is sub stream on Hikvision
		return (
			f"rtsp://{self.username}:{self.password}@{self.host}:554/Streaming/Channels/{self.channel}"
		)

	# -------------------- HTTP helpers --------------------
	def _auth(self) -> HTTPDigestAuth:
		return HTTPDigestAuth(self.username, self.password)

	def _request(self, method: str, path: str, **kwargs) -> requests.Response:
		url = f"{self._http_base()}{path}"
		timeout = kwargs.pop("timeout", 15)
		response = requests.request(
			method=method,
			url=url,
			auth=self._auth(),
			timeout=timeout,
			verify=self.verify_tls,
			**kwargs,
		)
		response.raise_for_status()
		return response

	# -------------------- Public operations --------------------
	def get_snapshot(self) -> bytes:
		"""Return JPEG bytes for the current frame of the channel."""
		resp = self._request(
			"GET",
			f"/ISAPI/Streaming/channels/{self.channel}/picture",
			headers={"Accept": "image/jpeg"},
			timeout=20,
		)
		return resp.content

	def ptz_move(self, pan: float = 0.0, tilt: float = 0.0, zoom: float = 0.0) -> None:
		"""Send a continuous PTZ move command.

		pan/tilt/zoom are in range [-1.0, 1.0] where sign indicates direction.
		"""
		# Clamp values
		pan = max(-1.0, min(1.0, float(pan)))
		tilt = max(-1.0, min(1.0, float(tilt)))
		zoom = max(-1.0, min(1.0, float(zoom)))

		# Hikvision expects XML
		body = (
			"<PTZData>"
			f"<pan>{pan:.2f}</pan>"
			f"<tilt>{tilt:.2f}</tilt>"
			f"<zoom>{zoom:.2f}</zoom>"
			"</PTZData>"
		)
		self._request(
			"PUT",
			f"/ISAPI/PTZCtrl/channels/{self.ptz_channel}/continuous",
			data=body,
			headers={"Content-Type": "application/xml"},
		)

	def ptz_stop(self) -> None:
		self.ptz_move(0.0, 0.0, 0.0)

	def alert_stream(self) -> Generator[str, None, None]:
		"""Yield raw lines from the alertStream endpoint for SSE relay."""
		with requests.get(
			f"{self._http_base()}/ISAPI/Event/notification/alertStream",
			auth=self._auth(),
			stream=True,
			timeout=60,
			verify=self.verify_tls,
		) as resp:
			resp.raise_for_status()
			for line in resp.iter_lines(decode_unicode=True):
				if line is None:
					continue
				# Some firmwares send empty heartbeats; filter but keep alive
				if not line.strip():
					yield "\n"
					continue
				yield line + "\n"