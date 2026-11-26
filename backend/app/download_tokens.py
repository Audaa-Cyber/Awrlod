"""Short-lived HMAC-signed download tokens."""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import time

_TOKEN_SECRET_MIN_BYTES = 32
_JOB_ID = re.compile(r"^[0-9a-f-]{36}$")


class DownloadTokenError(ValueError):
    pass


def _secret() -> bytes:
    value = os.getenv("AWRLOD_DOWNLOAD_TOKEN_SECRET", "").encode("utf-8")
    if len(value) < _TOKEN_SECRET_MIN_BYTES:
        raise DownloadTokenError("Download token signing is not configured.")
    return value


def issue_download_token(job_id: str, expires_at: int | None = None) -> str:
    if not _JOB_ID.fullmatch(job_id):
        raise DownloadTokenError("Invalid job identifier.")
    expiry = expires_at if expires_at is not None else int(time.time()) + 300
    payload = f"{job_id}.{expiry}"
    signature = hmac.new(_secret(), payload.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def verify_download_token(token: str, *, now: int | None = None) -> str:
    if not token or len(token) > 256:
        raise DownloadTokenError("Invalid download token.")
    try:
        job_id, expiry_text, supplied_signature = token.split(".", 2)
        if not expiry_text.isdigit():
            raise ValueError("Invalid expiry.")
        expiry = int(expiry_text)
    except (ValueError, TypeError) as exc:
        raise DownloadTokenError("Invalid download token.") from exc
    if not _JOB_ID.fullmatch(job_id) or expiry <= (now if now is not None else int(time.time())):
        raise DownloadTokenError("Download token has expired or is invalid.")
    payload = f"{job_id}.{expiry}"
    expected = hmac.new(_secret(), payload.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, supplied_signature):
        raise DownloadTokenError("Invalid download token.")
    return job_id
