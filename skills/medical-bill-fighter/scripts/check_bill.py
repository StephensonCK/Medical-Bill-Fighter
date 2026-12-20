"""Check an itemized medical bill against an insurer's Explanation of Benefits."""
import json
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation

ZERO = Decimal("0.00")


def money(value):
    """Return a Decimal in cents, or None when the value cannot be read."""
    if value is None:
        return None
    try:
        number = Decimal(str(value).replace("$", "").replace(",", "").strip())
        return number.quantize(Decimal("0.01")) if number.is_finite() else None
    except InvalidOperation:
        return None


class Report:
    def __init__(self):
        self.findings = []
        self.warnings = []
        self.lines = {}  # line id -> (document name, line)

    def evidence(self, line_id):
        """The exact line behind a finding, as the person can find it on the document."""
        document, line = self.lines[line_id]
        keys = ("id", "source", "date", "code", "modifier", "description", "amount",
                "insurer_paid", "patient_owes", "status", "network")
        shown = {"document": document}
        for key in keys:
            value = line.get(key)
            if value not in (None, ""):
                shown[key] = str(value)
        return shown

    def add(self, check, label, amount, line_ids, contact, totals=None):
        """`totals` lists document-level figures (not lines) that the finding rests on."""
        evidence = [self.evidence(i) for i in line_ids if i in self.lines]
        evidence += totals or []
        self.findings.append({"check": check, "label": label,
                              "amount": None if amount is None else str(amount),
                              "line_ids": line_ids, "contact": contact,
                              "evidence": evidence})

    def warn(self, message):
        self.warnings.append(message)


def read_lines(section, name, report):
    lines = []
    for raw in section.get("lines") or []:
        code = raw.get("code")
        entry = dict(raw, amount=money(raw.get("amount")),
                     code=str("" if code is None else code).strip().upper())
        if entry["amount"] is None:
            report.warn(f"{name} line {entry.get('id')}: amount could not be read.")
        if not entry.get("code"):
            report.warn(f"{name} line {entry.get('id')}: no billing code.")
        lines.append(entry)
    return lines


def figure(document, field, value, source=None):
    """A document-level number (a total or balance) shown as evidence."""
    shown = {"document": document, "field": field, "value": None if value is None else str(value)}
    if source:
        shown["source"] = source
    return shown


def check_totals(bill, lines, report):
    src = bill.get("source")
    charges = money(bill.get("charges"))
    if charges is not None and lines and all(l["amount"] is not None for l in lines):
        total = sum((l["amount"] for l in lines), ZERO)
        if charges > total:
            report.add("total_mismatch", "mismatch", charges - total, [], "provider",
                       [figure("bill", "stated charges", charges, src),
                        figure("bill", "sum of the itemized lines", total, src)])
        elif charges < total:
            report.warn(f"Bill lines add up to {total}, more than the stated charges {charges}. "
                        "Check for a discount or a misread line.")
    balance = money(bill.get("balance"))
    payments = money(bill.get("payments"))
    if None not in (charges, payments, balance):
        expected = charges - payments - (money(bill.get("adjustments")) or ZERO)
        if balance > expected:
            report.add("total_mismatch", "mismatch", balance - expected, [], "provider",
                       [figure("bill", "charges", charges, src),
                        figure("bill", "payments", payments, src),
                        figure("bill", "adjustments", money(bill.get("adjustments")) or ZERO, src),
                        figure("bill", "balance asked", balance, src)])


def check_duplicates(lines, report):
    groups, credits = {}, Counter()
    for l in lines:
        if l["amount"] is None:
            continue
        item = l.get("code") or str(l.get("description", "")).strip().lower()
        key = (l.get("date"), item, l.get("modifier") or "", abs(l["amount"]))
        if l["amount"] > 0:
            groups.setdefault(key, []).append(l["id"])
        elif l["amount"] < 0:
            credits[key] += 1
    for key, ids in groups.items():
        extra = len(ids) - credits[key] - 1
        if extra > 0:
            report.add("duplicate", "question", key[3] * extra, ids, "provider")


def match_lines(bill_lines, eob_lines, report):
    """Pair lines by date and code. Returns (pairs, every_bill_line_matched)."""
    pairs, open_eob = [], list(eob_lines)

    def take(bill_line, same_amount):
        for e in open_eob:
            if (e.get("date"), e.get("code")) != (bill_line.get("date"), bill_line.get("code")):
                continue
            if same_amount and (e["amount"], e.get("modifier") or "") != (
                    bill_line["amount"], bill_line.get("modifier") or ""):
                continue
            open_eob.remove(e)
            pairs.append((bill_line, e))
            return True
        return False

    # A line split in two on the EOB must be found before one half is paired off.
    open_bill = []
    for b in bill_lines:
        parts = [e for e in open_eob if b.get("code")
                 and (e.get("date"), e.get("code")) == (b.get("date"), b.get("code"))]
        same_key = [x for x in bill_lines
                    if (x.get("date"), x.get("code")) == (b.get("date"), b.get("code"))]
        if (len(same_key) == 1 and len(parts) > 1 and b["amount"] is not None
                and all(e["amount"] is not None for e in parts)
                and sum(e["amount"] for e in parts) == b["amount"]):
            for e in parts:
                open_eob.remove(e)
                pairs.append((b, e))
            report.warn(f"Bill line {b['id']} appears as {len(parts)} EOB lines. The match is uncertain.")
        else:
            open_bill.append(b)

    for same_amount in (True, False):
        open_bill = [b for b in open_bill if not (b.get("code") and take(b, same_amount))]
    for b in list(open_bill):
        similar = [e for e in open_eob if (e.get("date"), e["amount"]) == (b.get("date"), b["amount"])
                   and not (b.get("code") and e.get("code"))]
        if len(similar) == 1:
            open_eob.remove(similar[0])
            open_bill.remove(b)
            report.warn(f"Bill line {b['id']} matched {similar[0]['id']} by date and amount only. "
                        "The match is uncertain.")

    split = {b["id"] for b, _ in pairs if sum(x["id"] == b["id"] for x, _ in pairs) > 1}
    for b, e in pairs:
        if b["id"] not in split and None not in (b["amount"], e["amount"]) and b["amount"] != e["amount"]:
            report.add("charge_differs", "question", abs(b["amount"] - e["amount"]),
                       [b["id"], e["id"]], "provider")
    for b in open_bill:
        if b["amount"] is None or b["amount"] > 0:
            report.add("not_on_eob", "question", b["amount"], [b["id"]], "provider")
    for e in open_eob:
        report.add("not_on_bill", "question", e["amount"], [e["id"]], "insurer")
    unmatched = sum((max(b["amount"] or ZERO, ZERO) for b in open_bill), ZERO)
    return pairs, unmatched, bool(open_eob)


def check_claims(eob_lines, pairs, report):
    bill_id = {e["id"]: b["id"] for b, e in pairs}
    for e in eob_lines:
        ids = [bill_id[e["id"]], e["id"]] if e["id"] in bill_id else [e["id"]]
        status = str(e.get("status", "")).lower()
        if status == "denied":
            report.add("denied", "question", money(e.get("patient_owes")), ids, "insurer")
        if str(e.get("network", "")).lower().startswith("out"):
            report.add("out_of_network", "question", money(e.get("patient_owes")), ids, "insurer")


def total_of(lines, field):
    values = [money(l.get(field)) for l in lines]
    return None if not values or None in values else sum(values, ZERO)


def check_balance(data, bill, eob, eob_lines, unmatched, extra_on_eob, report):
    """Returns the full balance excess, which the total uses even when part is only unmatched."""
    if any(str(e.get("status", "")).lower() == "pending" for e in eob_lines):
        report.warn("A claim on the EOB is still pending, so the balance and payments were not "
                    "checked. Ask the provider to wait for the insurer.")
        return ZERO
    paid_by_patient = money(data.get("patient_paid")) or ZERO
    balance = money(bill.get("balance"))
    owes = money(eob.get("patient_owes"))
    if owes is None:
        owes = total_of(eob_lines, "patient_owes")
    excess = ZERO
    if balance is not None and owes is not None:
        excess = max(balance - max(owes - paid_by_patient, ZERO), ZERO)
        # Lines missing from the EOB may explain part of the excess, but not more than their value.
        unexplained = excess - unmatched
        totals = [figure("bill", "balance asked", balance, bill.get("source")),
                  figure("eob", "patient owes", owes, eob.get("source")),
                  figure("receipts", "patient already paid", paid_by_patient)]
        if unexplained > 0:
            report.add("balance_exceeds_eob", "mismatch", unexplained, [], "provider", totals)
        elif excess > 0:
            report.add("balance_exceeds_eob", "question", excess, [], "provider", totals)
    payments = money(bill.get("payments"))
    insurer_paid = total_of(eob_lines, "insurer_paid")
    if payments is not None and insurer_paid is not None:
        missing = insurer_paid + paid_by_patient - payments
        if missing > 0:
            # EOB lines absent from the bill may mean some payments belong elsewhere.
            report.add("payment_not_credited", "question" if extra_on_eob else "mismatch",
                       missing, [], "provider",
                       [figure("bill", "payments received", payments, bill.get("source")),
                        figure("eob", "insurer paid", insurer_paid, eob.get("source")),
                        figure("receipts", "patient already paid", paid_by_patient)])
    return excess


def total_at_stake(findings, balance, excess=ZERO):
    """Upper estimate of the patient's money in question, without counting it twice.

    Whole-balance findings and provider line findings may describe the same dollars,
    so only the larger of the two is used.
    """
    whole, provider, insurer = excess, {}, {}
    for f in findings:
        amount = money(f["amount"])
        if amount is None or f["check"] == "not_on_bill":
            continue
        if not f["line_ids"]:
            whole = max(whole, amount)
            continue
        bucket = insurer if f["contact"] == "insurer" else provider
        # For a duplicate, the money sits on the extra copies, not the first one.
        ids = f["line_ids"][1:] if f["check"] == "duplicate" else f["line_ids"][:1]
        for line_id in ids:
            bucket[line_id] = max(bucket.get(line_id, ZERO), amount / len(ids))
    lines = sum(provider.values(), ZERO) + sum(
        (v for k, v in insurer.items() if k not in provider), ZERO)
    total = max(whole, lines)
    if balance is not None:
        total = min(total, max(balance, ZERO))
    return total.quantize(Decimal("0.01"))


def check(data):
    report = Report()
    bill = data.get("bill", {})
    bill_lines = read_lines(bill, "Bill", report)
    eob = data.get("eob") or {}
    eob_lines = read_lines(eob, "EOB", report)
    for name, group in (("bill", bill_lines), ("eob", eob_lines)):
        for l in group:
            report.lines[l.get("id")] = (name, l)
    ids = [l.get("id") for l in bill_lines + eob_lines]
    if None in ids or len(set(ids)) != len(ids):
        raise ValueError("Every line on both documents needs a unique id.")
    if not bill_lines:
        report.warn("No bill lines were given, so nothing could be checked.")
    if not eob_lines:
        report.warn("No EOB lines were given, so the bill was not compared with insurance.")
    excess = ZERO
    check_totals(bill, bill_lines, report)
    check_duplicates(bill_lines, report)
    if eob_lines and bill_lines:
        if not {l.get("date") for l in bill_lines} & {l.get("date") for l in eob_lines}:
            report.warn("No service date is on both documents. This EOB looks like a different visit, "
                        "so the bill was not compared with it.")
        else:
            pairs, unmatched, extra_on_eob = match_lines(bill_lines, eob_lines, report)
            check_claims(eob_lines, pairs, report)
            excess = check_balance(data, bill, eob, eob_lines, unmatched, extra_on_eob, report)
    return {"findings": report.findings, "warnings": report.warnings,
            "total_at_stake": str(total_at_stake(report.findings, money(bill.get("balance")), excess))}


def main(argv):
    if len(argv) != 2:
        print("usage: python check_bill.py input.json", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8-sig") as handle:
            result = check(json.load(handle))
    except (OSError, ValueError) as error:
        print(f"Could not check this file: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
