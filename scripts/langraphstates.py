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

from dotenv import load_dotenv

#langchain and langraph imports
from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langchain_sarvam import ChatSarvam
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

class VoiceagentState(TypedDict):
    messages:Annotated[list[AnyMessage],add_messages]
    kahat_balances:dict[str,list] #{"Hitesh": 500}
    audio_path: str | None
    text_input: str | None
    transcript: str | None
    reply_text: str | None
    output_wav_path: str | None



