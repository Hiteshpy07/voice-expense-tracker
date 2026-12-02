# Hisabi — AI Khata & Voice-First Shop Operating System

> *"PhonePe paisa sambhale. Hisabi dokan sambhale."*

**Hisabi** is a multilingual, voice-first operating system for small Indian shops. It starts as a deterministic UPI QR + personalized regional-language payment speaker (**V1**), evolves into a stateful **LangGraph AI Khata** for Odia and code-mixed voice ledger management (**V2**), adds production LLMOps, automated evals, and **ESP32-S3** speaker hardware (**V3**), and expands into voice-driven inventory and business intelligence (**V4**).

---

## Architecture

```text
PhonePe / Paytm / Razorpay / Cash
               │
               ▼
       Payment Adapters (Normalized Events)
               │
               ▼
         Hisabi Core (FastAPI + PostgreSQL)
         ├── Deterministic Payment Engine (V1 — Zero LLM)
         ├── Stateful LangGraph AI Khata (V2)
         │     ├── Saaras V4 / V3 (Odia & Code-Mix STT)
         │     ├── ChatSarvam / Sarvam 105B (Tool Calling)
         │     └── Bulbul V3 / V4 Flash (Regional TTS)
         ├── LLMOps & Evals (Langfuse + Promptfoo) (V3)
         └── WebSocket Hub ──► Laptop / ESP32-S3 Speaker
```

### Non-Negotiable Engineering Rules

1. **Zero LLM on deterministic payment events:** Razorpay `qr_code.credited` webhooks go straight through raw-body HMAC signature verification → PostgreSQL idempotency → plain-text Odia template → Sarvam Bulbul TTS.
2. **No direct LLM database mutations:** Every voice write follows:
   `Voice → Saaras STT → LangGraph (ChatSarvam) → Structured Tool Call → Pydantic Validation → Guardrails / HITL → PostgreSQL → Verification → Bulbul TTS`.
3. **Thin-client hardware:** Zero Razorpay or Sarvam API keys on the ESP32-S3 or frontend. Devices authenticate over WSS (`device_id` + `device_token`) and fetch WAV audio over HTTP(S).
4. **Prompt for the ear, not the eye:** All spoken outputs are plain text—no markdown, bullet points, or currency symbols that trip up TTS.

---

## Roadmap

### V1 — Deterministic Payment Speaker PoC
Prove the end-to-end payment-to-speech loop with zero LLM involvement:
- `₹1` UPI QR payment → `POST /webhooks/razorpay` (`qr_code.credited`) → raw-body HMAC-SHA256 verification → idempotent PostgreSQL write (`UNIQUE (provider, provider_transaction_id)`) → Odia template → Sarvam Bulbul (`od-IN`) → per-device WebSocket audio queue → laptop speaker.
- Razorpay `upi_qr` configured with `usage: "multiple_use"` and `fixed_amount: false`.

### V2 — Stateful LangGraph AI Khata
Turn Hisabi into a real-time, voice-first ledger where shopkeepers manage credit, payments, and expenses naturally in Odia/code-mixed speech:
- **PostgreSQL Ledger:** `shops`, `customers`, `transactions`, `expenses`, and `khata_entries`.
- **LangGraph `StateGraph`:**
  - Multi-step tool loops (`agent → tools → agent`) for compound commands (e.g., *"Hitesh 300 taka dela, ebe tara baki kete?"*).
  - Persistent state across turns via **`AsyncPostgresSaver`**.
  - **Human-in-the-Loop (`interrupt()`):** Dedicated confirmation gate for high-value transactions (`> ₹2,000`), deletions, or bulk edits.
  - **Guardrails & Latency Masking:** Ambiguous-name clarification, 2-minute duplicate-entry detection, `get_stream_writer()` spoken cues during DB calls, and `recursion_limit=8`.
  - **Core Tools:** `get_customer`, `get_customer_balance`, `add_credit`, `record_payment`, `record_expense`, `get_today_sales`, `get_outstanding_credits`.
- **Dashboard:** React + Tailwind CSS UI with live ledger updates and a developer tool-call inspector.

### V3 — Hardware, Production LLMOps & Custom Inference
- **ESP32-S3 Hardware:** ESP32-S3 + MAX98357A I2S amplifier + 3W–5W speaker (+ optional I2S mic) with exponential-backoff Wi-Fi reconnect, WSS auth, HTTP(S) WAV streaming, and per-device queueing.
- **LLMOps & Evals:** Langfuse tracing (payment-to-speech latency, STT latency, LLM TTFT, tool execution time) and a 30–50 sample Promptfoo / DeepEval suite on noisy Odia/code-mixed transcripts.
- **Optional GPU Phase:** QLoRA fine-tuned 3B–8B intent router on vLLM only if measured hosted latency or cost becomes a bottleneck.

### V4 — AI Shop Assistant & Business Intelligence
- Voice inventory updates (*"20 bag cement asila"*, *"Cement kete achhi?"*), purchase history summaries, late-payer trend alerts, consented overdue khata reminders, multi-provider payment adapters (e.g., PhonePe Offline Partner), and Redis Pub/Sub for multi-instance WebSocket routing.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy (async), Pydantic, WebSockets |
| **Database & Checkpoints** | PostgreSQL, `AsyncPostgresSaver` (`langgraph-checkpoint-postgres`, `psycopg-pool`) |
| **AI & Voice** | Sarvam AI (`Saaras V4/V3` STT, `Bulbul V3 / V4 Flash` TTS, `Sarvam 105B` via `langchain-sarvam`), LangGraph |
| **Payments** | Razorpay UPI QR API (`upi_qr`) & Webhooks |
| **Frontend** | React, Tailwind CSS |
| **Hardware** | ESP32-S3, MAX98357A I2S Amp, 3W–5W Speaker |
| **LLMOps & Infra** | Langfuse, Promptfoo / DeepEval, Docker, Redis (V4) |

---

## Planned Repository Structure

```text
hisabi/
├── app/
│   ├── main.py                 # FastAPI entrypoint, webhook & voice routes, WS hub
│   ├── config.py               # Environment & secrets (Sarvam, Razorpay, DB)
│   ├── adapters/
│   │   └── razorpay.py         # HMAC signature verification + event normalization
│   ├── db/
│   │   ├── models.py           # Shops, Customers, Transactions, Expenses, KhataEntries
│   │   └── session.py          # Async SQLAlchemy + AsyncPostgresSaver pool
│   ├── voice/
│   │   ├── stt.py              # Sarvam Saaras wrapper
│   │   └── tts.py              # Sarvam Bulbul wrapper + plain-text Odia templates
│   ├── agent/
│   │   ├── graph.py            # LangGraph StateGraph + interrupt() gates
│   │   └── tools.py            # Pydantic-validated Khata & analytics tools
│   └── devices/
│       └── manager.py          # WSS connections + per-device audio queue
├── firmware/
│   └── esp32_speaker/          # Thin-client I2S + WSS firmware
├── frontend/                   # React live dashboard + tool-call debugger
├── evals/                      # Odia/code-mix test transcripts & eval scripts
├── scripts/                    # Local TTS smoke test & laptop WS speaker client
└── docker-compose.yml
```

---

## December 2026 Execution Sprint

**Hard Scope for Dec 31, 2026:** Ship **V1 + V2** cleanly (do not let hardware shipping delays block the software launch).

| Week | Mode | Deliverables |
| :--- | :--- | :--- |
| **Week 1 (Dec 2–8)** | Exam Mode (30 mins/day) | Create Sarvam API key, test 1 local Odia Bulbul WAV, raise Razorpay `upi_qr` activation ticket, and order ESP32-S3 + MAX98357A + 3W speaker. |
| **Week 2 (Dec 9–15)** | Post-Exam Ramp → Ship V1 | Build `POST /webhooks/razorpay` (HMAC verification + Postgres idempotency), Odia templates, per-device audio queue, and live `₹1` payment → laptop speaker demo. |
| **Week 3 (Dec 16–22)** | Deep Build → Ship V2 | Integrate Saaras STT + `ChatSarvam` inside LangGraph with `AsyncPostgresSaver`, duplicate/ambiguity guardrails, HITL confirmation, and React live dashboard. |
| **Week 4 (Dec 23–31)** | Hardware & Launch | Wire ESP32-S3 over WSS (or ship with React dashboard + laptop speaker first), record 3-step demo (Payment → Balance Query → Voice Khata Update), finalize docs, and publish. |

---

## Environment Prerequisites

Once the application modules are scaffolded, the backend will require:

- `DATABASE_URL` — PostgreSQL connection string (for app tables and LangGraph `AsyncPostgresSaver` checkpoints)
- `SARVAM_API_KEY` — Sarvam AI API subscription key (`Saaras`, `Bulbul`, `Sarvam 105B`)
- `RAZORPAY_KEY_ID` & `RAZORPAY_KEY_SECRET` — Razorpay API credentials (`upi_qr` enabled)
- `RAZORPAY_WEBHOOK_SECRET` — Secret used to verify `X-Razorpay-Signature` on incoming webhooks
- `DEVICE_AUTH_SECRET` — Token/secret for authenticating speaker WebSocket connections

---

## Reliability & Security Checklist (Pre-Demo)

- [ ] Razorpay webhook HMAC signature verified against raw request body on every request
- [ ] Idempotency enforced via `UNIQUE (provider, provider_transaction_id)`
- [ ] Webhook responds `200 OK` within 5 seconds; TTS & WS broadcast run asynchronously
- [ ] Per-device audio queue handles simultaneous payments without overlap
- [ ] LangGraph `recursion_limit=8` and Pydantic tool validation active
- [ ] Human confirmation (`interrupt()`) required for high-value writes (`> ₹2,000`) and deletes (isolated from DB write side effects)
- [ ] Zero API keys stored on frontend or ESP32 firmware
- [ ] Real measured metrics logged (payment-to-speech latency, STT accuracy, tool-call accuracy)
