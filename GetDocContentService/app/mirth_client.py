# mirth_client.py (tenacity quick retries, no circuit breaker)
from __future__ import annotations

from typing import Optional, Tuple

import requests
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
    before_sleep_log,
)

from app.config import get_settings
from app.logging_config import get_logger
from app.exceptions import (
    MirthClientError,
    MirthTimeoutError,
    MirthHTTPError,
    MirthConnectionError,
    MirthResponseError,
    MirthURLNotConfiguredError,
)

logger = get_logger()
_SESSION = requests.Session()

TRANSIENT = (requests.exceptions.Timeout, requests.exceptions.ConnectionError)


def _resolve_mirth_url(transaction: str) -> str:
    settings = get_settings()

    url = None
    if hasattr(settings, "mirth_urls") and isinstance(getattr(settings, "mirth_urls"), dict):
        url = settings.mirth_urls.get(transaction)
    if not url:
        raise MirthURLNotConfiguredError(f"Geen Mirth URL geconfigureerd voor tasktype '{transaction}'")
    return url


def _timeouts() -> Tuple[float, float]:
    settings = get_settings()
    connect_t = float(getattr(settings, "mirth_timeout_connect", 5))
    read_t = float( getattr(settings, "mirth_timeout_read", 30))
    return connect_t, read_t


@retry(
    retry=retry_if_exception_type(TRANSIENT),
    stop=stop_after_attempt(3),
    wait=wait_random_exponential(multiplier=0.5, max=4.0),
    reraise=True,
    before_sleep=before_sleep_log(logger, "WARNING"),
)
def _post_with_quick_retries(url: str, body_xml: str, timeout: Tuple[float, float], headers: dict) -> requests.Response:
    return _SESSION.post(
        url=url,
        data=body_xml.encode("utf-8"),
        headers=headers,
        timeout=timeout,
    )


def send_to_mirth(transaction: str, kmehr_xml: str, soap_action: Optional[str] = None) -> str:
    url = _resolve_mirth_url(transaction)
    timeout = _timeouts()

    headers = {"Content-Type": "text/xml; charset=utf-8", "Accept":"text/xml"}

    try:
        resp = _post_with_quick_retries(url, kmehr_xml, timeout, headers)

        if resp.status_code >= 400:
            preview = (resp.text or "")[:800]
            raise MirthHTTPError(f"Mirth HTTP {resp.status_code} voor '{transaction}'. Response preview: {preview}")

        if resp.text is None:
            raise MirthResponseError(f"Mirth response is leeg/None voor '{transaction}'")

        return resp.text

    except requests.exceptions.Timeout as e:
        raise MirthTimeoutError(f"Mirth timeout url={url} (connect={timeout[0]}s, read={timeout[1]}s): {e}") from e
    except requests.exceptions.ConnectionError as e:
        raise MirthConnectionError(f"Mirth connection error url={url}: {e}") from e
    except (MirthHTTPError, MirthResponseError, MirthURLNotConfiguredError):
        raise
    except Exception as e:
        raise MirthClientError(f"Unexpected Mirth error url={url}: {e}") from e
