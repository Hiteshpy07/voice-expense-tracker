"""Local end-to-end test for Lane 1: Razorpay adapter -> SQLite DB -> Odia TTS."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import hmac
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.adapters.razorpay import parse_razorpay_webhook, verify_razorpay_signature
from app.db.models import Shop, Transaction
from app.db.session import AsyncSessionLocal, init_db
from app.voice.tts import format_payment, synthesize_speech


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Test Lane 1 payment-to-speech flow locally.")
    parser.add_argument("--tx-id", default="pay_test_001", help="Simulated Razorpay payment ID.")
    parser.add_argument("--amount", type=int, default=5000, help="Payment amount in paise (5000 = ₹50).")
    parser.add_argument("--payer", default="Rajesh", help="Simulated payer name.")
    parser.add_argument("--no-play", action="store_true", help="Skip afplay audio playback.")
    return parser.parse_args()


async def main() -> None:
    args = parse_args()

    # 1. Initialize DB and seed/fetch one test shop
    await init_db()
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Shop).where(Shop.razorpay_qr_id == "qr_test_1"))
        shop = result.scalar_one_or_none()
        if shop is None:
            shop = Shop(
                name="Hitesh Store",
                owner_name="ହିତେଶ ବାବୁ",
                razorpay_qr_id="qr_test_1",
                device_id="laptop-1",
            )
            session.add(shop)
            await session.commit()
            await session.refresh(shop)

        shop_id = shop.id
        owner_name = shop.owner_name
        tts_speaker = shop.tts_speaker

        # 2. Build, sign, and parse a simulated Razorpay qr_code.credited webhook
        payload = {
            "event": "qr_code.credited",
            "payload": {
                "qr_code": {"entity": {"id": "qr_test_1"}},
                "payment": {
                    "entity": {
                        "id": args.tx_id,
                        "amount": args.amount,
                        "currency": "INR",
                        "status": "captured",
                        "vpa": "rajesh@ybl",
                        "notes": {"payer_name": args.payer},
                    }
                },
            },
        }
        raw_body = json.dumps(payload).encode("utf-8")
        secret = "test_secret"
        signature = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()

        if not verify_razorpay_signature(raw_body, signature, secret):
            raise RuntimeError("Razorpay signature check failed!")

        event = parse_razorpay_webhook(raw_body)
        if event is None:
            raise RuntimeError("Expected qr_code.credited event, got None.")

        # 3. Format Odia text and attempt idempotent insert
        spoken = format_payment(event.amount_paise, owner_name, event.payer_name)
        tx = Transaction(
            shop_id=shop_id,
            provider=event.provider,
            provider_transaction_id=event.provider_transaction_id,
            provider_qr_id=event.provider_qr_id,
            amount_paise=event.amount_paise,
            currency=event.currency,
            status=event.status,
            payer_vpa=event.payer_vpa,
            payer_name=event.payer_name,
            spoken_text=spoken,
            raw_payload=event.raw_payload,
        )
        session.add(tx)
        try:
            await session.commit()
            await session.refresh(tx)
            print(f"[DB] Saved new transaction id={tx.id} ({event.provider_transaction_id})")
        except IntegrityError:
            await session.rollback()
            print(f"[DB] Duplicate transaction '{event.provider_transaction_id}' ignored (idempotent).")
            return

        # 4. Synthesize Odia WAV via Sarvam Bulbul V3 and play locally
        out_path = Path(f"output/lane1_{event.provider_transaction_id}.wav")
        print(f"[TTS] Synthesizing: {spoken}")
        await synthesize_speech(spoken, out_path, speaker=tts_speaker)
        tx.tts_status = "played"
        await session.commit()
        print(f"[TTS] Saved WAV: {out_path}")

        if not args.no_play and shutil.which("afplay"):
            subprocess.run(["afplay", str(out_path)], check=True)


if __name__ == "__main__":
    asyncio.run(main())


'''this was lane 1 just connectiing the paynmnt , the db and the sarvam tts , now in lane 2 we willl 
apply gaurdl=rails, make it intrrutible and give it some personality '''