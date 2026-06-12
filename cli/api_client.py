import time
import httpx
from .config import get_token, get_base_url, save_config, clear_config, load_config


class TaskFailedError(Exception):
    pass


class PollTimeoutError(Exception):
    pass


class NotAuthenticatedError(Exception):
    pass


def _headers() -> dict:
    token = get_token()
    if not token:
        raise NotAuthenticatedError("No token found.")
    return {"Authorization": f"Bearer {token}"}


def request(method: str, path: str, **kwargs) -> dict:
    """Make an authenticated API request with one silent token refresh attempt."""
    base = get_base_url()
    url = f"{base}/{path.lstrip('/')}"
    response = httpx.request(method, url, headers=_headers(), **kwargs)

    if response.status_code == 401:
        cfg = load_config()
        refresh_token = cfg.get("refresh")
        if not refresh_token:
            clear_config()
            raise NotAuthenticatedError("Session expired.")
        refresh_response = httpx.post(f"{base}/auth/refresh", json={"refresh": refresh_token})
        if refresh_response.status_code == 200:
            cfg["access"] = refresh_response.json()["access"]
            save_config(cfg)
            response = httpx.request(method, url, headers=_headers(), **kwargs)
        else:
            clear_config()
            raise NotAuthenticatedError("Session expired.")

    response.raise_for_status()
    return response.json()


def poll_task(job_url: str, interval_s: int = 2, max_attempts: int = 60) -> dict:
    """Poll a job URL until status is 'complete' or 'failed', or timeout."""
    for _ in range(max_attempts):
        data = request("GET", job_url)
        status = data.get("status")
        if status == "complete":
            return data
        if status == "failed":
            raise TaskFailedError(data.get("error", "Task failed with no error message."))
        time.sleep(interval_s)
    raise PollTimeoutError(
        f"Job did not complete within {max_attempts * interval_s}s. "
        "Check status with the Reports screen."
    )
