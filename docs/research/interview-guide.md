# Interview guide — AP analysts

For 30–45 minute remote sessions. The goal is the participant's real work, not their opinion of the
product. Ask about specific past events; avoid "would you…".

## Opening (2 min)

- Thank them; explain that we are testing the product, not them, and that there are no wrong answers.
- Ask for consent to record. Say how the recording will be used and when it will be deleted.

## Their work (5 min)

1. What does a normal day of invoices look like for you — roughly how many, and how many of those
   need you to look at them?
2. Which systems are open on your screen while you work an exception?

## The last exceptions they handled (15 min)

Ask for the most recent specific case, then the one before. For each:

3. What was wrong with it? How did you find out?
4. Walk me through what you did, step by step. Where did you look? Who did you ask?
5. How long did it take, start to finish? How much of that was waiting for someone?
6. How did it end — paid, part-paid, returned, credit note, something else?

Then probe the assumptions, only if they have not already come up:

7. *(A4)* Tell me about the last invoice with the wrong VAT on it. What happened to it?
8. *(A5)* Tell me about the last delivery that arrived short. Was the invoice paid in full?
9. *(A6)* Think of the last few times you changed how something had been coded or matched. Why each
   time? *(Note the reasons in their words; sort them into the reason codes afterwards.)*
10. Who would be blamed if an invoice were paid twice? What happens then?

## Tasks on the demo (20 min)

Share the [hosted demo](https://singhaditya261996-boop.github.io/invoice-agent/). Ask them to think
aloud. Do not help unless they are stuck for more than a minute.

**Task 1 — first impression.** "This is a queue of invoices an assistant has checked. Tell me what
you think you are looking at and what you would do first."
*Watch for:* whether they understand the order (least confident first) and the confidence labels.

**Task 2 — timed (A1).** "Decide what to do with this invoice." Open an escalation they have not
seen. Time from opening to a decision. Then: "How would you have done this in your own system? How
long would that take?"
*Watch for:* whether they read the brief or go straight to the evidence; whether they trust the
figures or re-check them; what they would still need to look up.

**Task 3 — proposal (A7).** Half the participants: show an invoice where the agent proposes approval,
and ask for their decision. The other half: ask for their decision first, then reveal the proposal.
*Watch for:* agreement rate between the two halves; what they say when they disagree.

**Task 4 — override.** "You think the agent got the category wrong. Change it."
*Watch for:* whether a reason code fits; how long it takes; whether they would bother in a busy week.

## Closing (3 min)

11. What would have to be true for you to let something like this approve invoices without you
    seeing them?
12. What would worry you most about using it?
13. Who else should we talk to?

## Controller variant

Replace the tasks with three walk-throughs and one question each:

- **The audit trail** (export from the dashboard): "Is this what you would need to answer an auditor
  about an auto-approved invoice? What is missing?"
- **The policy sandbox:** "If your AP manager proposed this change, what would you ask before
  agreeing?"
- **The [launch plan](../launch-plan.md) gates:** "Would these convince you? What would you add?"
- **Ownership:** "Whose name goes on the decision to let it approve invoices on its own?"

## After each session

Within the hour, write one row per observation in the synthesis sheet: participant, what happened or
was said, which assumption it bears on, and whether it supports or contradicts it.
