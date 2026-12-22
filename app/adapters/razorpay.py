import hashlib
import hmac
import json
from typing import Any

from pydantic import BaseModel, Field

class NormalizedPaymentEvent(BaseModel):
    """passses the razorpay payload into structured format to DB, TTS, and WebSocket layers."""

    provider: str
    provider_transaction_id: str
    provider_qr_id: str | None = None
    amount_paise: int = Field(gt=0)
    currency: str = "INR"
    status: str = "captured"
    payer_vpa: str | None = None
    payer_name: str | None = None
    raw_payload: dict[str, Any]

def verify_razorpay_signature(
    raw_body: bytes,
    signature_header: str | None,
    webhook_secret: str,
) -> bool:
    """Verify Razorpay's X-Razorpay-Signature header against raw request bytes."""
    if not signature_header or not webhook_secret:
        return False

    expected = hmac.new(
        key=webhook_secret.encode("utf-8"),
        msg=raw_body,
        digestmod=hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())


#extract the payers name from th razorpay payload
def _extract_payer_name(payment_entity: dict[str, Any]) -> str | None:
    """Extract payer name if present in notes/UPI metadata; otherwise return None."""
    notes = payment_entity.get("notes")
    if isinstance(notes, dict):
        for key in ("payer_name", "customer_name", "name"):
            val = notes.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return None

def parse_razorpay_webhook(raw_body: bytes) -> NormalizedPaymentEvent | None:
    """
    Parse a verified Razorpay webhook body.

    Returns NormalizedPaymentEvent for `qr_code.credited`, or None for events
    that should be acknowledged (200 OK) without triggering TTS.
    """
    payload = json.loads(raw_body.decode("utf-8"))
    if payload.get("event") != "qr_code.credited":
        return None

    inner = payload.get("payload", {})
    payment = inner.get("payment", {}).get("entity", {})
    qr_code = inner.get("qr_code", {}).get("entity", {})

    tx_id = payment.get("id")
    amount_paise = payment.get("amount")
    if not tx_id or not isinstance(amount_paise, int) or amount_paise <= 0:
        raise ValueError("Invalid qr_code.credited payload: missing payment id or positive amount")

    return NormalizedPaymentEvent(
        provider="razorpay",
        provider_transaction_id=tx_id,
        provider_qr_id=qr_code.get("id"),
        amount_paise=amount_paise,
        currency=payment.get("currency", "INR"),
        status=payment.get("status", "captured"),
        payer_vpa=payment.get("vpa"),
        payer_name=_extract_payer_name(payment),
        raw_payload=payload,
    )   