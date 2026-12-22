'''here i will use the langraph states maintain concept to maiuntain states , s ot hst the interruptible feature acan work and 
we can do different tasks and have many loops as required rather than just one fixed flow (thisis my undersntanding of langraph workflow)'''


#imp points
# Think of LangGraph as a shared state notebook passed between functions (nodes), with a save-game checkpoint (thread_id)

'''
state -voiceangentstate-a dictuionary 
conversaion messages
khata_balances
cureent turn s audio audio path and reply



nodes-
saras v4-to stt the user input
llm call- to undersatand it , turn it into actions and logic
llm call- to get r=the customer balance , customer info , khata_update
bulbuklv3-to tts the llm answers with processing

'''


#CODE FINALLLYYYYYYYYYY

import os
import shutil
import subprocess
from pathlib import Path
from typing import Annotated, TypedDict

import httpx
from dotenv import load_dotenv

#langchain and langraph imports
from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langchain_sarvam import ChatSarvam
from langchain_openrouter import ChatOpenRouter
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import InjectedState, ToolNode, tools_condition
from langgraph.types import Command

#sarvam imports
from sarvamai import SarvamAI
from sarvamai.play import save

load_dotenv()


sarvam_client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])

#declaring state of the whole langraph loops 

class VoiceAgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    khata_balances: dict[str, int]  # e.g. {"Hitesh": 500}
    token_usage: dict[str, int]  # accumulated input/output/total tokens
    audio_path: str | None
    text_input: str | None
    transcript: str | None
    reply_text: str | None
    output_wav_path: str | None



#tools declaration

#necessary check , for no duplicate keyy
def find_customer_key(balances: dict[str, int], name: str) -> str:
    """Match existing customer name case-insensitively, or use the given name."""
    for existing in balances:
        if existing.lower() == name.strip().lower():
            return existing
    return name.strip().title()


@tool
def get_customer_balance(
    customer_name: str,
    state: Annotated[VoiceAgentState, InjectedState],
) -> str:
    """Get a customer's pending khata balance in rupees."""
    balances = state.get("khata_balances", {})
    key = find_customer_key(balances, customer_name)
    amount = balances.get(key, 0)
    return f"{key} has a pending balance of {amount} rupees."


@tool
def record_payment(
    customer_name: str,
    amount_inr: int,
    state: Annotated[VoiceAgentState, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Record a payment received from a customer (reduces their khata balance)."""
    if amount_inr <= 0:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content="Amount must be greater than zero.",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )

    balances = dict(state.get("khata_balances", {}))
    key = find_customer_key(balances, customer_name)
    new_balance = max(0, balances.get(key, 0) - amount_inr)
    balances[key] = new_balance

    return Command(
        update={
            "khata_balances": balances,
            "messages": [
                ToolMessage(
                    content=f"Recorded {amount_inr} rupees payment from {key}. New balance is {new_balance} rupees.",
                    tool_call_id=tool_call_id,
                )
            ],
        }
    )



@tool
def add_credit(
    customer_name: str,
    amount_inr: int,
    state: Annotated[VoiceAgentState, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Add credit (udhar/baki) to a customer's khata balance."""
    if amount_inr <= 0:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content="Amount must be greater than zero.",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )

    balances = dict(state.get("khata_balances", {}))
    key = find_customer_key(balances, customer_name)
    new_balance = balances.get(key, 0) + amount_inr
    balances[key] = new_balance

    return Command(
        update={
            "khata_balances": balances,
            "messages": [
                ToolMessage(
                    content=f"Added {amount_inr} rupees credit for {key}. New balance is {new_balance} rupees.",
                    tool_call_id=tool_call_id,
                )
            ],
        }
    )

TOOLS =[get_customer_balance,record_payment,add_credit]
llm_with_tools = ChatOpenRouter(model="google/gemini-2.5-flash", temperature=0.2,
max_tokens=200,# Hard cap on output tokens per call (cost + TTS speed)
max_retries=2,
    ).bind_tools(TOOLS)

#declared the v1 tools and gave sarvam, a conext about it 

#block 3 the 4 graph nodes
def stt_node(state: VoiceAgentState) -> dict:
    """Node 1: Transcribe audio via Saaras V4 (or use text_input) -> HumanMessage."""
    if state.get("audio_path"):
        with open(state["audio_path"], "rb") as audio_file:
            resp = sarvam_client.speech_to_text.transcribe(
                file=audio_file,
                model="saaras:v4",
                mode="codemix",
                language_code="od-IN",
                keyterms=["Hisabi", "Hitesh", "Rajesh", "PhonePe"],
            )
        user_text = resp.transcript.strip()
    else:
        user_text = (state.get("text_input") or "").strip()

    print(f"[STT] User said: {user_text}")
    return {
        "transcript": user_text,
        "messages": [HumanMessage(content=user_text)],
        "audio_path": None,
        "text_input": None,
    }#turned the audio inputs into messgaes to appent=d that for the agents
    #for now the input is audiopath need to figure hwo it the audio input is saved!!!
    # to reuce the latency and make the pipeline interruptible - think more of it

def agent_node(state: VoiceAgentState) -> dict:
    """Node 2: Think + pick tools or write the final spoken Odia reply."""
    system_prompt = SystemMessage(
        content=(
            "You are Hisabi, a voice assistant for an Indian shopkeeper. "
            "Use the tools to read or update customer khata balances. "
            "Reply in 1 to 2 short plain-text Odia sentences suitable for speech. "
            "Never use markdown, bullet points, or symbols like ₹."
        )#passign the context
    )
    response = llm_with_tools.invoke([system_prompt, *state["messages"]])#already pass the ttols in llm_with_tools

    # Track per-call and accumulated token usage across turns
    call_usage = getattr(response, "usage_metadata", None) or {}
    prev_usage = state.get("token_usage") or {}
    updated_usage = {
        "input_tokens": prev_usage.get("input_tokens", 0) + call_usage.get("input_tokens", 0),
        "output_tokens": prev_usage.get("output_tokens", 0) + call_usage.get("output_tokens", 0),
        "total_tokens": prev_usage.get("total_tokens", 0) + call_usage.get("total_tokens", 0),
    }
    if call_usage:
        print(
            f"[Tokens] This call: in={call_usage.get('input_tokens', 0)} "
            f"out={call_usage.get('output_tokens', 0)} | "
            f"Session total={updated_usage['total_tokens']}"
        )

    return {"messages": [response], "token_usage": updated_usage}
tools_node = ToolNode(TOOLS)

#will get a ai reply from teh agent , need to crop it to convert it for tts

def extract_reply_text(content: object) -> str:
    """Normalize AI reply into clean plain text for TTS."""
    if isinstance(content, list):
        parts = [
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        ]
        raw = " ".join(parts)
    else:
        raw = str(content or "")
    return raw.replace("*", "").replace("#", "").replace("`", "").strip()
#very clean way , to handle it , deep dowm more on it 

#speaking the cleaned and cropped reply
def tts_node(state: VoiceAgentState) -> dict:
    """Node 4:speaking the final cropped reply"""
    clean_reply = extract_reply_text(state["messages"][-1].content)
    print(f"[TTS] Speaking: {clean_reply}")

    resp = sarvam_client.text_to_speech.convert(
        text=clean_reply,
        language_code="od-IN",
        model="bulbul:v3",
        speaker="priya",
    )

#saving the reply , tts output audio for later conext
#but one im note- for passingit to conext , need to stream it , mange the storage , need to linmit it
    out_path = Path("output/langgraph_reply.wav")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    save(resp, str(out_path))

    if shutil.which("afplay"):
        subprocess.run(["afplay", str(out_path)], check=True)

    return {
        "reply_text": clean_reply,
        "output_wav_path": str(out_path),
    }

#building the graph and connecting the nodes
builder = StateGraph(VoiceAgentState)
builder.add_node("stt", stt_node)
builder.add_node("agent", agent_node)
builder.add_node("tools", tools_node)
builder.add_node("tts", tts_node)

builder.add_edge(START, "stt")
builder.add_edge("stt", "agent")
# If LLM called a tool -> "tools"; if finished -> "tts"
builder.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: "tts"})
builder.add_edge("tools", "agent")
builder.add_edge("tts", END)

app = builder.compile(checkpointer=MemorySaver())


def print_openrouter_key_usage() -> None:
    """Print OpenRouter API key spending and remaining key limit."""
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        print("[OpenRouter] OPENROUTER_API_KEY not set; skipping balance check.")
        return

    try:
        r = httpx.get(
            "https://openrouter.ai/api/v1/key",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=10.0,
        )
        r.raise_for_status()
        data = r.json().get("data", {})
        print(
            f"[OpenRouter] Used: ${data.get('usage', 0):.5f} | "
            f"Remaining limit: {data.get('limit_remaining')}"
        )
    except httpx.HTTPError as exc:
        print(f"[OpenRouter] Key usage check failed: {exc}")


#demo and testing main block 
if __name__ == "__main__":
    print_openrouter_key_usage()

    config = {
        "configurable": {"thread_id": "shop-demo-1"},
        "recursion_limit": 8,
    }

    audio_sample = Path("output/odia_test.wav")
    turn1_input: VoiceAgentState = {
        "messages": [],
        "khata_balances": {"Hitesh": 500},
        "token_usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
        "audio_path": str(audio_sample) if audio_sample.exists() else None,
        "text_input": None if audio_sample.exists() else "Hitesh 300 taka dela",
        "transcript": None,
        "reply_text": None,
        "output_wav_path": None,
    }

    print("--- Turn 1 ---")
    res1 = app.invoke(turn1_input, config=config)
    print("After Turn 1 balances:", res1["khata_balances"])

    print("\n--- Turn 2 (same thread_id, no khata_balances passed) ---")
    res2 = app.invoke({"text_input": "Ebe Hitesh ra baki kete achhi?"}, config=config)
    print("After Turn 2 balances:", res2["khata_balances"])
    print("Session token usage:", res2["token_usage"])
    print_openrouter_key_usage()








