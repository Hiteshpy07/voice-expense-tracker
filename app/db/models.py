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
    id: Mapped[int] = mapped_column(Integer, primary_key=True)# set the primary key here
    name:Mapped[str] = mapped_column(String(120), nullable=False)
    owner_name: Mapped[str] = mapped_column(String(120), nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(16), default="od-IN") #default language - odia for nwo , willl be scaled using input on production
    tts_speaker: Mapped[str] = mapped_column(String(64), default="priya") #priya is of sarvam tts 
    razorpay_qr_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    device_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)#will com from razor pay , will creae a pipeline later how to feed the dta here
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )#to keep of each data and its changes track

#connection between the two tables
    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="shop",
        cascade="all, delete-orphan",
    )

class Transaction(Base):
    __tablename__ = "transactions"








