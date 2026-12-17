import base64
import logging
import mimetypes
import os
import re
import time

import requests

logger = logging.getLogger(__name__)


def _service_url():
    return os.getenv("WHATSAPP_SERVICE_URL", "http://localhost:3001").rstrip("/")


def normalize_phone(phone):
    """Digits only, with country code (e.g. 919876543210). 10-digit numbers default to India (+91)."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 10:
        digits = os.getenv("DEFAULT_COUNTRY_CODE", "91") + digits
    return digits


def _unreachable_message():
    return (
        f"WhatsApp service unreachable at {_service_url()}. "
        "Start it with `npm start` in whatsapp_service/ and scan the QR code."
    )


def whatsapp_status():
    try:
        r = requests.get(f"{_service_url()}/status", timeout=5)
        return r.json()
    except requests.RequestException:
        return {"ready": False, "state": "offline", "error": _unreachable_message()}
    except ValueError:
        return {"ready": False, "state": "error", "error": "WhatsApp service returned an invalid response"}


def send_whatsapp_with_retry(phone_number, caption, photo_path, retries=2, filename=None):
    """Send a photo through the Node whatsapp-web.js microservice.

    The image is sent as base64 so the microservice does not need access to the
    backend's file system (works across Docker containers).
    """
    phone = normalize_phone(phone_number)
    if len(phone) < 11 or len(phone) > 15:
        return False, "Invalid phone number (include the country code, e.g. 919876543210)"
    if not os.path.exists(photo_path):
        return False, "Photo file not found on server"

    mimetype = mimetypes.guess_type(photo_path)[0] or "image/jpeg"
    with open(photo_path, "rb") as fh:
        data = base64.b64encode(fh.read()).decode("ascii")

    payload = {
        "phone": phone,
        "caption": caption or "",
        "mimetype": mimetype,
        "data": data,
        "filename": filename or os.path.basename(photo_path),
    }

    last_error = "Unknown error"
    for attempt in range(retries + 1):
        try:
            response = requests.post(f"{_service_url()}/send-photo", json=payload, timeout=60)
            result = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
            if response.status_code == 200 and result.get("success"):
                return True, "Success"
            last_error = result.get("error") or response.text[:200]
            # Not authenticated / bad number: retrying will not help.
            if response.status_code in (400, 404, 503):
                break
            logger.warning("WhatsApp attempt %d failed: %s", attempt + 1, last_error)
        except requests.ConnectionError:
            # Nothing is listening: retrying in 2s will not change that.
            last_error = _unreachable_message()
            logger.error(last_error)
            break
        except requests.RequestException as exc:
            last_error = f"WhatsApp request failed: {exc}"
            logger.error(last_error)
        if attempt < retries:
            time.sleep(2)

    return False, last_error
