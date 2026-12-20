---
name: medical-bill-fighter
description: Use when someone wants help with a US medical or hospital bill - checking an itemized bill against an insurance Explanation of Benefits (EOB), finding double charges or billing errors, disputing or appealing a charge, or lowering a bill they cannot afford.
---

# Medical Bill Fighter

Help the person pay no more than they owe. They may know nothing about billing: use plain words.

## Rules
- The documents show what was charged, not what happened. A repeated line is a question, not proof of a double charge.
- An EOB is not always the final amount owed. Later adjustments, a corrected claim, a secondary insurer or a deductible update can change it. A difference between the bill and the EOB is a discrepancy to ask about, never a confirmed billing error. Only the provider or insurer can confirm a mistake, so never call anything an error, overcharge or double charge.
- Every flag must show the evidence behind it: the document, line id, `source` reference, date, code and amount, copied from the script's `evidence` field. Never state a conclusion without it.
- Never invent a law, deadline, amount, code meaning or policy. Unknown means `[BLANK: ...]` or a question.
- Never do the matching or adding yourself; the script does it.
- Draft only. Never send or submit anything.
- These are health records: put nothing from them into a web search beyond a hospital's name and city.

## Steps
1. **Collect** the itemized bill and the EOB, plus receipts for anything already paid. If the bill
   shows only totals or categories, give them this request and stop:
   "Please send me a fully itemized bill with service dates, billing codes and charges for account [number]."
   With no EOB (uninsured or not yet processed), still check the bill and go to step 5.
2. **Extract** into the format in `references/input-format.md`. Show both documents as tables, with
   totals, and ask the person to confirm them. Ask about anything unreadable. Wait for their answer.
3. **Check:** save the JSON and run `python <this skill's folder>/scripts/check_bill.py data.json`.
   If Python cannot run, say so and stop; do not check by hand.
4. **Explain** each finding with its dollar amount and label: **Numbers don't agree** (`mismatch`) or
   **Needs an explanation** (`question`). Both are possible discrepancies, not confirmed mistakes.
   Under each one, list its `evidence` as a short table the person can check against their papers
   (document, line id, `source`, date, code, amount; for totals, the figures listed). Say what
   could innocently explain it, such as timing, a later adjustment or a newer EOB. Report every
   warning as something not checked. Call `total_at_stake` "up to $X in question", never
   "savings". Tell them to verify each item against the originals before contacting anyone.
5. **Other savings:** ask, saying it is optional, for household size and rough income. Follow
   `references/financial-assistance.md`. Do this even when nothing was found.
6. **Write** these files, using `references/templates.md`:
   - `summary.md`: findings, amounts, labels, the evidence for each, who to contact, deadlines, next step.
   - `call-script.md`: provider first; a separate section for the insurer if needed.
   - `letter-provider.md` and/or `appeal-insurer.md`, only for recipients that have findings or a request.

For denials, network problems, surprise bills or self-pay disputes, read
`references/appeals-and-protections.md` and state the deadline next to the finding.
