# The property-management example: retired

**Status: retired on 25 December 2026.** Kept as a record of a decision.

## What it was

Built in the upgrade's Phase 9, it reused the AP engine for short-term rental supplier invoices by renaming the documents:
- a rate card or work order played the purchase order;
- the completed-task log played the goods receipt;
- the property played the cost centre.

A `domain` flag switched the interface's words.

## Why it was retired

The independent research of 25 December 2026 found:
- no purchase order object in Guesty's Open API or help centre;
- PO-based matching for vacation rentals listed among features to avoid;
- the biggest finance pains for these managers (payout, owner statements, trust accounting) already served.

Renaming fields made the demo look like a fit while describing a workflow the domain does not have. Details: [evidence review](../research/evidence-review.md), [D-27](../decision-log.md#d-27-the-property-scenario-is-a-separate-billback-auditor-not-purchase-order-matching).

## What replaced it

- **The data** is now `data/facilities/`: a nine-invoice facilities-services AP sample with real purchase orders and goods receipts, offered on the start page. Facilities work does use POs and work orders.
- **The short-term rental story** is a separate module, `scenarios/str_billback/`, with its own data model shaped like a vacation-rental platform's public API, its own checks and owner-charge explanations. It never imports the AP pipeline. Brief: [005](../briefs/005-billback-auditor.md).
- **The `domain` vocabulary switch** was removed from the interface. `Batch.domain` remains only so batches saved earlier still load.
