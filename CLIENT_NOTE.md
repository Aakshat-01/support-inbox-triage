# Note for the Head of Customer Operations

I built a small, local triage script that reads the supplied inbox and ticket snapshot and creates a CSV for staff review. The file contains **24 emails, not the 30 described**; six messages were not included in the supplied sample. Each row has a category, urgency, route, brief summary, and (for a limited set) a draft reply. The full email body is excluded, and phone numbers and long numeric identifiers are redacted from generated text.

Routine service status drafts are created only when the email's ticket ID exactly matches the snapshot. Safety concerns, angry escalations, refunds, conduct complaints, personal data, cancellations, and vendor matters go to a person. Sales pitches are marked no reply. Installation drafts only ask for a preferred date and time. Nothing is sent automatically.

I would not auto-reply to every message because this sample includes safety questions, personal information, refund decisions, serious complaints, and cases where the ticket export may not support a reliable answer. A confident but incorrect automatic reply could create risk and undermine trust.

Next steps: confirm whether six more emails were intended in the sample, validate the categories and wording with the support team, and check that the ticket export is current and access-controlled. Trial the CSV workflow with staff and measure the percentage of drafts accepted unchanged, reasons for corrections, and time saved. Expand draft categories only where the data shows staff trust the drafts. A model could help draft later inside these same routing guardrails once a verified knowledge base exists; v1 is deliberately rule-based so every output is checkable.
