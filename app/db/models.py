from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base #from sessions.py file


#we have two tabls for now(can be scaled later), one is containing all the details of the shop , all its final valeus , adn some important details for the context 
#and the other transcation table contain details regarding regarding eah trancsaction which will be passsed for tts and stt , 
#bothtthe tables will be connected via foreiginkey and there will be one-to-many relation
class Shop(Base):
        __tablename__ = "shops"


class Transaction(Base):
    __tablename__ = "transactions"








