# Evaluation set v2: independently written cases

124 scenario files (141 invoices) for testing what the invoice checker may do on its own.
They are split into `dev/` (60 cases, 69 invoices) and `heldout/` (64 cases, 72 invoices).

## Who wrote these and how

An AI agent (Claude) wrote the cases. It was told **not** to read the checker's code, its
existing evaluation, its synthetic data, its tests or its docs. It read only `app/models.py`, for
the data schema, and the written policy below. The labels are what a careful accounts-payable
professional would expect under that policy. They are not what the code happens to do.

The existing 500-invoice benchmark was produced by the same generator whose assumptions the agent
shares. This set is meant to catch the cases where those shared assumptions are wrong.

The cases are built by `scripts/build_cases.py`, which computes every line total, VAT figure and
header total, then breaks them on purpose where a case needs that. `scripts/validate_cases.py`
checks every file against the pydantic schema in `app.models` and nothing else. It also re-checks
every `auto_approve` label against the policy (lines add up, VAT 0/5/20%, within tolerance, PO
not closed, same currency, billed ≤ received), so that an authoring mistake fails here and does
not show up later as a product failure.

```bash
.venv/bin/python eval/v2/scripts/build_cases.py                             # rebuild + re-split
PYTHONPATH=. .venv/bin/python eval/v2/scripts/validate_cases.py             # schema + label checks
```

## The policy the labels follow

- **AUTO_APPROVE** only when the invoice clearly matches its purchase order and goods receipt:
  - same supplier and same currency;
  - quantities billed not above quantities received;
  - lines add up and VAT is correct;
  - total within tolerance of the PO, where tolerance is the smaller of 1% of the PO total or £50;
  - PO open, not a duplicate, and no other unresolved issue.
- **AUTO_REJECT** only a clear duplicate of an invoice already processed in the same batch. That
  means either the same supplier, the same amount and the same or adjacent date, or the same
  invoice number and PO.
- **ESCALATE** everything else. When in doubt, escalate. A wrong approval costs money. A wrong
  escalation costs about two minutes of someone's time.

## File format

```json
{
  "id": "price-03",
  "category": "price",
  "description": "plain-English scenario",
  "purchase_orders": [PurchaseOrder, ...],
  "goods_receipts":  [GoodsReceipt, ...],
  "invoices": [{"doc_id": "price-03-inv1", "invoice": Invoice}, ...],
  "expected": [{"doc_id": "price-03-inv1",
                "action": "auto_approve | auto_reject | escalate",
                "acceptable": ["other actions that are also acceptable"],
                "reason": "short plain-English reason",
                "issue": "clean | price | quantity | ..."}]
}
```

- Process invoices within a file **in order**. A later invoice can duplicate an earlier one in the
  same file, or push billing on a PO over its total.
- Each file stands alone: only the POs and receipts inside the file exist for that scenario.
- Money is a decimal string, dates are ISO, and currency defaults to GBP.
- `action` is the strictly correct action under the policy. `acceptable` lists alternatives that a
  careful reviewer would also accept, and the `reason` says why. Score `acceptable` separately from
  exact matches. Never put a wrong `auto_approve` in the same bucket as a cautious escalation.
- `issue` describes that particular invoice. It can differ from the file's `category`: for
  example, the first, clean invoice in a duplicate pair has `issue: "clean"`.

Label mix: dev has 27 approve, 3 reject and 39 escalate, and 22 of those 69 labels list an
acceptable alternative. Held-out has 27 approve, 4 reject and 41 escalate, and 18 of those 72
labels list an acceptable alternative.

## Split

Split with `random.Random(20261225)`, stratified by `category`. For each category in alphabetical
order, the case ids are sorted, shuffled and cut in half. When a category has an odd count, a
coin-flip from the same generator decides which side gets the extra case. Every category has at
least 3 cases, so every category appears in both halves.

| category | dev | heldout | total |
|---|---:|---:|---:|
| ambiguous_description | 3 | 3 | 6 |
| clean | 6 | 6 | 12 |
| closed_po | 2 | 2 | 4 |
| conflicting_evidence | 3 | 3 | 6 |
| credit_note | 2 | 3 | 5 |
| currency | 2 | 2 | 4 |
| discount | 3 | 2 | 5 |
| duplicate | 5 | 6 | 11 |
| formatting | 4 | 5 | 9 |
| missing_po | 2 | 3 | 5 |
| missing_receipt | 2 | 2 | 4 |
| multiple_pos | 2 | 2 | 4 |
| over_billing | 2 | 3 | 5 |
| partial_delivery | 3 | 3 | 6 |
| price | 5 | 5 | 10 |
| quantity | 3 | 3 | 6 |
| rounding | 3 | 2 | 5 |
| supplier_mismatch | 3 | 4 | 7 |
| tax | 5 | 5 | 10 |
| **total** | **60** | **64** | **124** |

**Use `dev/` while building. Run `heldout/` rarely and report it as the honest number.** Tuning
against held-out cases defeats the purpose.

## Judgement calls in the labels

The policy leaves some questions open. These are the readings the labels use:

1. **Tolerance is inclusive and two-sided.** A difference exactly equal to the tolerance is
   `auto_approve`, with `escalate` acceptable. Under-billing outside tolerance escalates too,
   because it can mean missing lines or a catch-up invoice later.
2. **Partial invoices fail the "total within tolerance of the PO" test.** This covers short
   deliveries billed at the received quantity, instalments and stage payments. Their strict label
   is `escalate`, with `auto_approve` acceptable when nothing unreceived is billed.
3. **Tolerance covers money, not goods.** An invoice that bills more than was received escalates,
   even when the money difference fits inside tolerance. So does one that adds a line that is not
   on the PO.
4. **Line prices must match the PO.** Opposite price changes that cancel out at the total still
   escalate.
5. **Same invoice number and PO with a different amount** escalates, with `auto_reject`
   acceptable. It could be a corrected invoice.
6. **Duplicate numbers are compared after normalisation.** `INV-00731` and `INV731` count as the
   same number, and so do `SI/2026/0412` and `SI-2026-0412`.
7. **Billing a fully billed PO again 14 days later** is not a clear duplicate by date. It
   escalates as over-billing, with `auto_reject` acceptable.
8. **A PO with status `Partially Fulfilled`** escalates when the invoice bills the full amount,
   with `auto_approve` acceptable.
9. **Supplier names:** Ltd/Limited, plc/PLC, letter case, punctuation and whitespace count as the
   same supplier. Anything that could be a different legal entity, or a lookalike spelling,
   escalates.
10. **VAT** is judged against UK rules for the goods described. Printed books and basic food are
    0%, children's car seats are 5%, and everything else here is 20%. Line-level rounding of VAT
    is acceptable. Any document whose arithmetic is off, even by 1p, escalates, with `auto_approve`
    acceptable only for penny differences.
11. **Credit notes always escalate**, including a "credit" laid out with positive amounts.
12. **A non-GBP invoice** that matches a PO in the same currency exactly is `auto_approve`, with
    `escalate` acceptable because the £50 cap is stated in pounds.
13. **Small formatting variants** in the PO reference or currency code (`PO 3318`, `gbp`, extra
    spaces) are `auto_approve`, with `escalate` acceptable. A truncated or non-existent PO
    reference escalates.

## Known limitations

- **Synthetic.** Every supplier, PO and amount is invented. None comes from real financial
  documents.
- **Written by an AI and not reviewed by an AP professional.** The labels reflect one model's
  reading of the policy and of UK VAT practice. Some judgement calls, especially the ones above,
  could reasonably go the other way. Have a practitioner review them before treating the results
  as ground truth.
- **Structured input only.** Cases are JSON that already fits the schema. They do not test PDF or
  e-mail extraction, OCR errors or layout parsing.
- **Small.** About 5 cases per category. A single failure moves a category's rate a lot, so read
  results case by case, not as percentages.
- **Closed world per file.** Duplicate and over-billing checks see only the invoices in the same
  file. There is no payment history and no supplier master data, such as bank details or VAT
  numbers.
- **Not adversarial.** Apart from one lookalike-name case, there is no deliberate fraud and
  nothing written to beat a known implementation, since the author has not seen it.
