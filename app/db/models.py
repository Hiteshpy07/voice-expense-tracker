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
    customers: Mapped[list["Customer"]] = relationship(
        back_populates="shop",
        cascade="all, delete-orphan",
    )
    khata_entries: Mapped[list["KhataEntry"]] = relationship(
        back_populates="shop",
        cascade="all, delete-orphan",
    )

class Transaction(Base):
    __tablename__ = "transactions"

    #idk whats this means
    #thesse are special rules applied to all table 

    __table_args__ = (
        UniqueConstraint("provider", "provider_transaction_id", name="uq_provider_tx"),#thises values will exist itn the table only once ,and no duplicate valuyes
        CheckConstraint("amount_paise > 0", name="ck_positive_amount"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )#foreign key to connect the two tables

    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    provider_transaction_id: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_qr_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    amount_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR")
    status: Mapped[str] = mapped_column(String(32), default="captured")
    payer_vpa: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payer_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    spoken_text: Mapped[str | None] = mapped_column(String(500), nullable=True)
    tts_status: Mapped[str] = mapped_column(String(32), default="pending")
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    shop: Mapped["Shop"] = relationship(back_populates="transactions")




class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        UniqueConstraint("shop_id", "name", name="uq_shop_customer_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # Positive = customer owes shop (udhar); negative = advance credit with shop
    current_balance_paise: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    shop: Mapped["Shop"] = relationship(back_populates="customers")
    entries: Mapped[list["KhataEntry"]] = relationship(
        back_populates="customer",
        cascade="all, delete-orphan",
    )


class KhataEntry(Base):
    __tablename__ = "khata_entries"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="ck_khata_positive_amount"),
        CheckConstraint("entry_type IN ('credit', 'payment')", name="ck_khata_entry_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Optional link back to a Lane 1 UPI Transaction when settled via QR
    transaction_id: Mapped[int | None] = mapped_column(
        ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
    )
    entry_type: Mapped[str] = mapped_column(String(16), nullable=False)
    amount_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(String(250), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    shop: Mapped["Shop"] = relationship(back_populates="khata_entries")
    customer: Mapped["Customer"] = relationship(back_populates="entries")

