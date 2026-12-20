# Data format for check_bill.py

Save the confirmed data as JSON:

```json
{
  "bill": {
    "lines": [{"id": "b1", "date": "2026-03-02", "code": "99213", "modifier": "",
               "description": "Office visit", "amount": "150.00"}],
    "charges": "150.00", "payments": "80.00", "adjustments": "0.00", "balance": "70.00"
  },
  "eob": {
    "lines": [{"id": "e1", "date": "2026-03-02", "code": "99213", "modifier": "",
               "description": "Office visit", "amount": "150.00", "insurer_paid": "80.00",
               "patient_owes": "20.00", "status": "paid", "network": "in"}],
    "patient_owes": "20.00"
  },
  "patient_paid": "0.00"
}
```

- Ids must be unique across both documents: `b1, b2…` and `e1, e2…`.
- Dates are `YYYY-MM-DD` on both documents. `amount` is the charged (billed) amount, not the allowed amount.
- Leave out a value that is not on the document. Write an unreadable one as `null`. Never guess.
- `status` is `paid`, `denied` or `pending`. `network` is `in` or `out`.
- `payments` is money received; `adjustments` is discounts and write-offs. Both are positive numbers.
- `balance` is the amount the bill currently asks the person to pay.
- `patient_paid` is what the person has already paid toward this bill, from receipts.

## Output

`findings` (each with `check`, `label`, `amount`, `line_ids`, `contact`), `warnings`, and
`total_at_stake`, an upper estimate that does not count overlapping findings twice.

| check | meaning |
|---|---|
| `total_mismatch` | The bill's own arithmetic is off |
| `duplicate` | Same date, code, modifier and amount repeated |
| `charge_differs` | Bill and EOB show different charges |
| `not_on_eob` | Billed, but not on the EOB |
| `not_on_bill` | On the EOB, but not on the bill |
| `balance_exceeds_eob` | Asking for more than the EOB says the patient owes |
| `payment_not_credited` | A payment is missing from the bill |
| `denied` | The insurer denied the line |
| `out_of_network` | Processed as out of network |
