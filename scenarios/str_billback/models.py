"""Objects shaped like Guesty's public Open API (field names kept in camelCase on purpose), plus the rate card,
vendor invoice and management agreement that the documentation does not model and this scenario needs."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class Listing(BaseModel):
    id: str = Field(alias="_id")
    nickname: str
    bedrooms: int
    ownerId: str

    model_config = {"populate_by_name": True}


class Owner(BaseModel):
    id: str = Field(alias="_id")
    fullName: str

    model_config = {"populate_by_name": True}


class Vendor(BaseModel):
    id: str = Field(alias="_id")
    name: str

    model_config = {"populate_by_name": True}


class Task(BaseModel):
    id: str = Field(alias="_id")
    listingId: str
    reservationId: str | None = None
    taskType: Literal["turnover_clean", "deep_clean", "linen", "maintenance"]
    title: str
    status: Literal["pending", "in_progress", "completed", "cancelled"]
    completedAt: date | None = None
    assigneeVendorId: str
    quoteAmount: Decimal | None = None  # an agreed quote, for work the rate card does not price

    model_config = {"populate_by_name": True}


class Attachment(BaseModel):
    fileName: str
    invoiceNumber: str


class Expense(BaseModel):
    id: str = Field(alias="_id")
    vendorId: str
    listingId: str
    ownerId: str
    taskId: str | None
    reservationId: str | None = None
    category: str
    amount: Decimal
    currency: str = "GBP"
    createdAt: date
    attachments: list[Attachment] = Field(default_factory=list)

    model_config = {"populate_by_name": True}


class RateCardEntry(BaseModel):
    vendorId: str
    taskType: str
    bedrooms: int | None  # None: one price whatever the size
    rate: Decimal


class VendorInvoiceLine(BaseModel):
    taskId: str | None
    description: str
    amount: Decimal


class VendorInvoice(BaseModel):
    invoiceNumber: str
    vendorId: str
    issuedAt: date
    lines: list[VendorInvoiceLine]


class ManagementAgreement(BaseModel):
    ownerId: str
    markupPct: Decimal  # charged on top of vendor costs passed to the owner


class OwnerCharge(BaseModel):
    id: str = Field(alias="_id")
    expenseId: str
    ownerId: str
    listingId: str
    base: Decimal
    markupPct: Decimal
    amount: Decimal
    ownerShare: Decimal = Decimal("1")  # 1: the owner pays all of it; 0: the company absorbs it

    model_config = {"populate_by_name": True}


class Dataset(BaseModel):
    listings: list[Listing]
    owners: list[Owner]
    vendors: list[Vendor]
    tasks: list[Task]
    expenses: list[Expense]
    rateCard: list[RateCardEntry]
    vendorInvoices: list[VendorInvoice]
    agreements: list[ManagementAgreement]
    ownerCharges: list[OwnerCharge]
    # Ground truth for tests: the seeded problem behind each record, by record id. Never read by the checks.
    seeded: dict[str, str] = Field(default_factory=dict)
