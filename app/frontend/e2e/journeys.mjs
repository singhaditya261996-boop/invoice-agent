// End-to-end checks of the review journeys in a real browser, against a running API and UI.
//
//   make demo            (or: uvicorn on :8000 and vite on :5173)
//   npx -y playwright@1.56.1 install chromium
//   PLAYWRIGHT=$(npm root -g)/playwright/index.mjs node app/frontend/e2e/journeys.mjs
//
// Playwright is not a project dependency (adding one needs agreement, see CLAUDE.md), so the module
// path is passed in. UI and API addresses default to the `make demo` ports. The billback steps record decisions
// that persist, so run against a fresh var/ folder (or a fresh review_log_path) for a clean result.

const { chromium } = await import(process.env.PLAYWRIGHT ?? "playwright");
const UI = process.env.UI_URL ?? "http://localhost:5173";
const API = process.env.API_URL ?? "http://localhost:8000";

const post = (path, body) => fetch(`${API}${path}`, {
  method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
}).then((r) => r.json());
const detail = (bid, doc) => fetch(`${API}/batches/${bid}/results/${doc}`).then((r) => r.json());

let failures = 0;
const check = (name, ok, extra = "") => {
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${ok ? "" : `  ${extra}`}`);
  if (!ok) failures += 1;
};

const browser = await chromium.launch({ executablePath: process.env.CHROME });
const { id: bid } = await post("/batches/demo", { dataset: "facilities" });
const at = (doc) => `${UI}/#/batches/${bid}/invoices/${doc}`;
/** Open an invoice and wait until its own verdict (not a queue row) is on screen. */
async function open(page, doc, verdict) {
  await page.goto(at(doc));
  await page.locator('section[aria-label="Verdict"]', { hasText: verdict }).waitFor();
}

async function as(name, role) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await page.addInitScript(([n, r]) => {
    localStorage.setItem("invoice-agent.analyst", n);
    localStorage.setItem("invoice-agent.role", r);
  }, [name, role]);
  return page;
}

// 1. The money question is answered first.
let page = await as("Sam Rivera", "analyst");
await open(page, "FM-02", "£250.00 above the PO");
check("verdict states the discrepancy in money", true);
check("reconciliation shows invoiced, authorised and at stake",
  (await page.getByText("+£250.00").count()) > 0 && (await page.getByText("£950.00").count()) > 0);

// 2. An analyst cannot approve above the PO.
check("approve is disabled for an analyst above the PO",
  await page.getByRole("button", { name: /^Approve/ }).isDisabled());

// 3. Keyboard: C stages a credit note; a note is required; Cmd+Enter confirms and moves on.
await page.keyboard.press("c");
const confirm = page.getByRole("button", { name: /Confirm: request credit note/ });
check("confirm is disabled until a note is written", await confirm.isDisabled());
await page.getByPlaceholder("What the credit note should cover").fill("Deep clean not on the PO");
check("draft supplier message is offered and labelled as not sent",
  (await page.getByText("Draft to supplier · not sent").count()) === 1);
await page.keyboard.press("Meta+Enter");
await page.waitForURL((u) => !u.hash.endsWith("FM-02"), { timeout: 5000 }).catch(() => {});
check("after deciding, the next invoice opens", !page.url().endsWith("FM-02"), page.url());
let d = await detail(bid, "FM-02");
check("decision persisted with role and note",
  d.history.length === 1 && d.history[0].decision === "request_credit_note" && d.history[0].role === "analyst");

// 4. A double-press records one decision.
await open(page, "FM-04", "£90.00 above the PO");
await page.keyboard.press("h");
await page.getByPlaceholder("What you are waiting for, and from whom").fill("Asked about the rate");
await Promise.all([page.keyboard.press("Meta+Enter"), page.keyboard.press("Meta+Enter")]);
await page.waitForTimeout(800);
d = await detail(bid, "FM-04");
check("a double confirm records one decision", d.history.length === 1, `history ${d.history.length}`);

// 5. A half-written note survives leaving and coming back.
await open(page, "FM-08", "No PO number on the invoice");
await page.keyboard.press("h");
await page.getByPlaceholder("What you are waiting for, and from whom").fill("Waiting on the work order from ops");
await page.goto(at("FM-03"));
await page.waitForTimeout(500);
await open(page, "FM-08", "No PO number on the invoice");
check("unsaved note restored after navigating away",
  (await page.getByPlaceholder("What you are waiting for, and from whom").inputValue().catch(() => "")) ===
  "Waiting on the work order from ops");

// 6. Refresh keeps the decision and the history.
await page.goto(at("FM-02"));
await page.reload();
await page.getByText("Credit note requested").first().waitFor();
check("history shows after a reload", (await page.getByText("Deep clean not on the PO").count()) > 0);
await page.close();

// 7. Send to approver, then segregation of duties, then the approver approves.
page = await as("Sam Rivera", "analyst");
await open(page, "FM-05", "£340.00 above the PO");
await page.keyboard.press("s");
await page.keyboard.press("Meta+Enter");
await page.waitForTimeout(600);
await page.close();
page = await as("Sam Rivera", "approver");
await open(page, "FM-05", "£340.00 above the PO");
check("the sender cannot approve it as approver", await page.getByRole("button", { name: /^Approve/ }).isDisabled());
await page.close();
page = await as("R. Patel", "approver");
await open(page, "FM-05", "£340.00 above the PO");
await page.keyboard.press("a");
check("approval states what will be paid",
  (await page.getByText("Releases £768.00 to Harbour Property Maintenance Ltd for payment.").count()) === 1);
check("approving an exception needs a note", await page.getByRole("button", { name: /Confirm: approve/ }).isDisabled());
await page.getByPlaceholder("Why it is acceptable to pay as billed").fill("Repair cost agreed with the site owner");
await page.getByRole("button", { name: /Confirm: approve/ }).click();
await page.waitForTimeout(600);
d = await detail(bid, "FM-05");
check("approver's approval recorded", d.status === "done" && d.history.at(-1).role === "approver");
await page.close();

// 8. Phone layout: one decision screen with the suggested action reachable.
page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true });
await open(page, "FM-09", "VAT £32.00 less than 20% of the lines");
const primary = page.getByRole("button", { name: /^Hold/ });
check("phone shows the suggested action", await primary.isVisible());
const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
check("no horizontal scrolling on a phone", !overflow);
await page.close();

// 9. A check that could not run is shown as such, never as a pass (D-25).
page = await as("Sam Rivera", "analyst");
await page.goto(at("FM-08"));
await page.locator('section[aria-label="Checks"]').getByText("Not checked").first().waitFor();
check("not-checked checks have their own group with a reason",
  (await page.getByText(/could not run: no purchase order matched/).count()) > 0);
await page.close();

// 10. Billback audit: the separate short-term-rental scenario (brief 005).
page = await as("M. Manager", "analyst");
await page.goto(`${UI}/#/billback/E-019`);
await page.locator('section[aria-label="Verdict"]', { hasText: "£250.00 above the agreed quote" }).waitFor();
check("billback states the quote overrun in money", true);
await page.goto(`${UI}/#/billback/E-006`);
await page.locator('section[aria-label="Verdict"]', { hasText: "Markup 20%" }).waitFor();
check("owner explanation cannot be approved while its flag is open",
  await page.getByRole("button", { name: "Approve for the statement" }).isDisabled());
await page.getByRole("button", { name: "Correct" }).click();
await page.getByPlaceholder("What was wrong and what you changed").fill("Agreement says 10 percent");
await page.getByRole("button", { name: "Record decision" }).click();
await page.getByText("corrected it").first().waitFor();
check("after a correction, the old explanation cannot be approved until edited",
  await page.getByRole("button", { name: "Approve for the statement" }).isDisabled());
await page.getByRole("button", { name: "Edit", exact: true }).click();
await page.locator('section[aria-label="Owner charge"] textarea').fill("Turnover clean at The Old Mill: £110.00 plus the agreed 10% markup of £11.00, £121.00 in total.");
await page.getByRole("button", { name: "Save edit" }).click();
await page.getByText(/Edited by/).first().waitFor();
check("once edited, the explanation can be approved",
  !(await page.getByRole("button", { name: "Approve for the statement" }).isDisabled()));
await page.close();

await browser.close();
console.log(failures ? `\n${failures} check(s) failed` : "\nAll journeys pass");
process.exit(failures ? 1 : 0);
