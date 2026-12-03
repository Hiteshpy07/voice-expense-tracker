#test file fo rodia text to speecvh with sarvam bubulv3 model

#first direect implementatijn , from oth eofficial module , but later use openrouter, langgraph to manage states

from __future__ import annotations

import argparse
import asyncio
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError
from sarvamai.play import save

DEFAULT_TEXT = "ରାଜେଶ ଭାଇ, ୫୦ ଟଙ୍କା ମିଳିଗଲା। ଧନ୍ୟବାଦ ହିତେଶ ବାବୁ।"
DEFAULT_LANGUAGE_CODE = "od-IN"
DEFAULT_MODEL = "bulbul:v3"
DEFAULT_SPEAKER = "priya"
DEFAULT_OUTPUT = Path("output/odia_test.wav")

