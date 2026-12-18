# Support inbox triage review

The supplied `client-inbox.json` contains **24 emails, not 30**. The script reports the actual count on each run; six emails are absent from this sample.

## Run

```powershell
python main.py
python -m unittest
```

`main.py` uses only the Python standard library. It reads the supplied inbox and ticket export, then writes `review.csv` with the requested review columns. It does not send messages. Routine service drafts require an exact ticket ID match and use only the supplied ticket snapshot. Sensitive requests go to human review before routine status handling. The CSV omits the full email body and redacts phone numbers and long numeric identifiers in summaries, subjects, and drafts.

Routes are `draft_ready`, `human_review`, and `no_reply`. A draft is always for a person to review; nothing is sent automatically.

## Sample output counts

For the supplied 24-email sample: `draft_ready` 11, `human_review` 12, `no_reply` 1. Category counts: service status/scheduling 12, escalation/angry 3, refund 2, and 1 each for cancellation, conduct complaint, installation booking, personal data, safety, sales solicitation, and vendor.

The tests cover sensitive-first routing, exact ticket matching, privacy redaction, and customer-friendly draft wording without internal status terms.
