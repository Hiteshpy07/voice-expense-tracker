import os
from pathlib import Path
from dotenv import load_dotenv
from sarvamai import AsyncSarvamAI
from sarvamai.play import save


load_dotenv()


def format_payment(amount_paise:int,owner_name:str,payer_name:str)->str:
    'this function role is to recieve the payment , convert it into a odia markdown text and sent it for tts'
    amount_paise=amount_paise%100
    amt_rs=amount_paise//100
    if payer_name:
        final_odiatxt="{payer_name} ଭାଇ, {amount_rs} ଟଙ୍କା ମୋଲି ଯାଉ। ଧନ୍ୟବାଦ {owner_name}।"
    else:
        final_odiatxt=None
    
    return final_odiatxt



    
    
    