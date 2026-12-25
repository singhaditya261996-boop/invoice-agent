# The property-management example: what it touches and how to remove it

The property-management scenario is speculative. Its research verdict was "realistic as a hypothesis" (`research/property-management-scenario.md`), and independent customer research may still overturn it. So it is built as an add-on that reuses the AP engine unchanged.

## Switch it off

Set `INVOICE_AGENT_PROPERTY_DEMO=0`, or `property_demo_enabled=False` in `Settings`. The API then refuses the dataset (404) and the start page hides it. Batches already saved stay readable.

## What it touches

| Place | What | Remove by |
|---|---|---|
| `data/property/` | Hand-built dataset and loader | Delete the folder |
| `app/api/main.py` | The `dataset == "property"` branch and `_property_batch` | Delete both |
| `app/api/schemas.py` | `"property"` in `DemoBatchCreate.dataset` | Remove the literal |
| `app/config.py` | `property_demo_enabled` | Delete the setting |
| `app/frontend/src/format.ts` | `terms()` property vocabulary | Keep the AP branch only |
| `app/frontend/src/pages/InvoicePage.tsx` | `localise()` word swaps | Return the text unchanged |
| `app/frontend/src/pages/BatchesPage.tsx` | The start-page card | Delete the card |
| `tests/test_workflow.py` | Tests that use the property batch as a fixture | Point them at the AP sample |

Not touched: the pipeline, validator, classifier, autonomy rules, evaluation and fixtures. The engine has no knowledge of the domain. `Batch.domain` is only a label the UI reads.
