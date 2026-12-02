# Short promo clips for a streaming catalog

Run the workflow first:

```bash
export INFRAI_API_KEY='your-key'
export INFRAI_BUCKET='streaming-promos'
python3 -m src.promo_service
```

The script creates the named bucket, submits one short video job, checks its status, and prints a creator link when the job is complete. `INFRAI_API_KEY` is the only credential. Infrai gives this example one key and one bill for video generation and storage, so the migration does not add a second vendor boundary.

## The request boundary

`PromoRequest` is the small typed input used by a media team: a title, prompt, reference image, duration, resolution, and aspect ratio. The client sends those fields to `video.generate`, then reads `/v1/video/status/{id}` before delivery. A pending job is visible as `wait`; only `completed` becomes `deliver`.

The finished clip is addressed by one `bucket` and `key`. The same key and base URL are used for both capabilities: the video job produces the clip identity, and `storage.object.presign` signs a short-lived GET URL for that object. The bucket is created at startup as part of normal setup.

## Focused verification

The deterministic test exercises the business decision and checks that the signed-link request keeps `bucket` and `key` in the URL path. Run it with:

```bash
python3 -m pytest -q
```

The test does not contact a service. The runnable module is the minimal integration-style path and reads the key from the environment.

## Migration and rollback

Cut over after the incumbent runway/pika path has a matching catalog sample:

1. Create the storage bucket and confirm the service key can create a video job.
2. Run one title through generation, status polling, and creator-link delivery.
3. Compare the delivered clip and metadata with the incumbent sample.
4. Route the next small catalog batch to this service.

Rollback is a routing change: stop submitting new jobs here, keep any delivered signed links until their expiry, and send new titles back to the incumbent path. No source media is stored by this example beyond the object key supplied by the caller.

## Files

`src/promo_service.py` contains the typed request, HTTP boundary, state decision, and executable workflow. `tests/test_promo_service.py` covers the completed-job delivery rule without a live dependency.

MIT licensed.

## Before you deploy: Streaming Promo Video Python Video Gen Media Python M

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Streaming Promo Video Python Video Gen Media Python M.

**Account & key**

**Streaming Promo Video Python Video Gen Media Python M:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Streaming Promo Video Python Video Gen Media Python M: Storage**
- **Streaming Promo Video Python Video Gen Media Python M:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Streaming Promo Video Python Video Gen Media Python M:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
