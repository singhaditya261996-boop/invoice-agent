"""Property-management demo set: cleaning and maintenance invoices for short-term rentals.

Synthetic and hand-specified (see build.py). It reuses the AP engine unchanged: a rate card or work
order plays the purchase order, the completed-task log plays the goods receipt, and the property is
the cost centre. It shows the workflow; it is not evidence that property managers need it.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.models import GoodsReceipt, Invoice, PurchaseOrder

DATASET = Path(__file__).resolve().parent / "dataset.json"


def load() -> tuple[list[PurchaseOrder], list[GoodsReceipt], list[tuple[str, Invoice]], str]:
    data = json.loads(DATASET.read_text())
    return ([PurchaseOrder.model_validate(p) for p in data["purchase_orders"]],
            [GoodsReceipt.model_validate(g) for g in data["goods_receipts"]],
            [(i["doc_id"], Invoice.model_validate(i["invoice"])) for i in data["invoices"]], data["name"])
