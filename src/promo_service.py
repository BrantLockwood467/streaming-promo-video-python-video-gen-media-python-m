"""Small client for a privacy-conscious streaming promo workflow."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib import request


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status
        self.detail = detail


@dataclass(frozen=True)
class PromoRequest:
    title: str
    prompt: str
    reference_image: str
    duration_seconds: int = 8
    resolution: str = "1080p"
    aspect_ratio: str = "16:9"
    model: str = "auto"


class InfraiClient:
    def __init__(self, key: str, transport: Callable[..., Any] | None = None):
        self.base_url = "https://api.infrai.cc"
        self.key = key
        self.transport = transport or request.urlopen

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else __import__("json").dumps(body).encode()
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        for attempt in range(4):
            req = request.Request(self.base_url + path, data=payload, headers=headers, method=method)
            try:
                with self.transport(req, timeout=30) as response:
                    status = response.status
                    env = __import__("json").loads(response.read())
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
                continue
            if not env.get("ok"):
                error = env.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status == 429:
                if attempt == 3:
                    raise InfraiError("RATE_LIMITED", env, status)
                time.sleep(2**attempt)
                continue
            return env
        raise RuntimeError("request did not complete")

    def create_bucket(self, bucket: str) -> dict[str, Any]:
        return self._call("POST", "/v1/storage/bucket/create", {"name": bucket})

    def generate(self, job: PromoRequest) -> str:
        env = self._call("POST", "/v1/video/generate", {
            "prompt": job.prompt,
            "model": job.model,
            "resolution": job.resolution,
            "duration_seconds": job.duration_seconds,
            "aspect_ratio": job.aspect_ratio,
            "reference_image": job.reference_image,
        })
        return str(env["data"]["job_id"])

    def status(self, job_id: str) -> dict[str, Any]:
        return self._call("GET", f"/v1/video/status/{job_id}")

    def signed_clip(self, bucket: str, key: str, expires_seconds: int = 900) -> str:
        env = self._call("POST", f"/v1/storage/object/presign/{bucket}/{key}", {
            "op": "get", "expires_seconds": expires_seconds,
            "response_disposition": "inline",
        })
        return str(env["data"]["url"])


def choose_delivery(status: dict[str, Any]) -> str:
    """Only completed jobs may be delivered to a creator."""
    state = status.get("data", {}).get("state")
    return "deliver" if state == "completed" else "wait"


def run_once() -> None:
    key = os.environ["INFRAI_API_KEY"]
    bucket = os.environ.get("INFRAI_BUCKET", "streaming-promos")
    client = InfraiClient(key)
    client.create_bucket(bucket)
    job = PromoRequest(
        title="Night train", prompt="A restrained 8 second promo for a night train documentary",
        reference_image="image-reference-id",
    )
    job_id = client.generate(job)
    result = client.status(job_id)
    if choose_delivery(result) == "deliver":
        clip_key = f"promos/{job.title.lower().replace(' ', '-')}/{job_id}.mp4"
        print(client.signed_clip(bucket, clip_key))
    else:
        print(f"job {job_id}: wait")


if __name__ == "__main__":
    run_once()
