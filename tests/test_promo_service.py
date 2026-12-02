import json

from src.promo_service import InfraiClient, PromoRequest, choose_delivery


class Response:
    status = 200

    def __init__(self, value):
        self.value = value

    def read(self):
        return json.dumps(self.value).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def test_delivery_waits_until_completed_and_uses_same_storage_key():
    calls = []
    responses = iter([
        {"ok": True, "data": {"job_id": "job-7"}},
        {"ok": True, "data": {"state": "completed"}},
        {"ok": True, "data": {"url": "https://signed.example/clip"}},
    ])

    def transport(req, timeout):
        calls.append((req.method, req.full_url, json.loads(req.data) if req.data else None))
        return Response(next(responses))

    client = InfraiClient("from-env", transport)
    job_id = client.generate(PromoRequest("x", "documentary", "img-1"))
    status = client.status(job_id)
    assert choose_delivery(status) == "deliver"
    url = client.signed_clip("promos", "finished/job-7.mp4")
    assert url.startswith("https://")
    assert calls[0][0] == "POST"
    assert calls[1][0] == "GET"
    assert "/v1/storage/object/presign/" in calls[2][1]
    assert calls[2][1].endswith("promos/finished/job-7.mp4")
    assert calls[2][2]["op"] == "get"
