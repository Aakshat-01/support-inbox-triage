"""Create a human-review CSV from the sample support inbox."""

import csv
import json
import re
from collections import Counter
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "client-inbox.json"
OUTPUT_FILE = BASE_DIR / "review.csv"
EXPECTED_EMAILS = 30
FIELDS = [
    "id", "received", "subject", "category", "urgency", "route",
    "summary", "draft_reply",
]


def redact(text):
    """Remove phone numbers and long numeric identifiers from text."""
    protected = []

    def hold_value(match):
        protected.append(match.group(0))
        return f"__SAFEVALUE_{len(protected) - 1}__"

    text = re.sub(r"\bSR-\d{5}\b|\b\d{4}-\d{2}-\d{2}\b", hold_value, text, flags=re.IGNORECASE)
    text = re.sub(r"(?<!\w)(?:\+?\d[\d ()-]{7,}\d)(?!\w)", "[REDACTED]", text)
    text = re.sub(r"(?<!\w)\d{4,}(?!\w)", "[REDACTED]", text)
    for index, value in enumerate(protected):
        text = text.replace(f"__SAFEVALUE_{index}__", value)
    return text


def ticket_id(text):
    match = re.search(r"\bSR\s*-?\s*(\d{5})\b", text, re.IGNORECASE)
    return f"SR-{match.group(1)}" if match else None


def classify(email, tickets):
    subject = email.get("subject", "")
    body = email.get("body", "")
    text = f"{subject} {body}".lower()
    tid = ticket_id(f"{subject} {body}")

    # Sensitive categories must be evaluated before routine service requests.
    if any(word in text for word in ("burning", "smoke", "sparks", "electric shock", "safe to use")):
        return "safety", "high", "human_review", "Safety concern; human should assess and contact the customer.", ""
    if any(word in text for word in ("consumer forum", "third visit", "third mail", "very disappointed", "following up on my earlier mail")):
        return "escalation/angry", "high", "human_review", "Customer reports a repeated or unresolved service problem and needs human follow-up.", ""
    if "refund" in text or "money back" in text or "returned" in text:
        return "refund", "normal", "human_review", "Customer asks about a return or refund; verify the order and refund status.", ""
    if "technician" in text and any(word in text for word in ("rude", "extra", "cash", "behavior", "behaviour")):
        return "conduct complaint", "high", "human_review", "Customer reports technician conduct and an extra cash request; investigate.", ""
    if any(word in text for word in ("aadhaar", "passport", "identity", "personal data")):
        return "personal data", "high", "human_review", "Email includes personal identity information; handle securely and review the attachment.", ""
    if any(word in text for word in ("cancel", "cancellation")):
        return "cancellation", "normal", "human_review", "Customer requests a service cancellation; verify and update the ticket.", ""
    if "invoice" in text or "payment reminder" in text or "overdue" in text:
        return "vendor", "normal", "human_review", "Vendor requests payment on an overdue invoice; route to accounts.", ""
    if any(word in text for word in ("partnership", "platform used by", "show you how")):
        return "sales solicitation", "low", "no_reply", "Unsolicited sales or partnership pitch.", ""

    if any(word in text for word in ("install", "installation", "book installation")):
        return "installation booking", "normal", "draft_ready", "Customer asks how to arrange installation for a newly purchased appliance.", "Hi, thanks for reaching out about installation. What date and time would you prefer? Our team will confirm availability."

    if tid or any(word in text for word in ("status", "when will", "when is", "technician kab", "kab hoga", "visit?")):
        if not tid or tid not in tickets:
            return "service status/scheduling", "normal", "human_review", "Service status request has no exact matching ticket in the supplied export.", ""
        ticket = tickets[tid]
        status = ticket.get("status", "unknown")
        visit_date = ticket.get("visit_date")
        slot = ticket.get("slot")
        if status == "scheduled":
            detail = "Your service request is scheduled"
        elif status == "unassigned":
            detail = "Your service request is with our team and a visit window is not confirmed yet"
        elif status == "awaiting_part":
            detail = "Your service visit is waiting on a part, and a visit window is not confirmed yet"
        elif status == "awaiting_documents":
            detail = "Your service request is waiting for documents, and a visit window is not confirmed yet"
        else:
            detail = "Your service request is being reviewed by our team"
        if visit_date and slot:
            detail += f" for {visit_date} between {slot.replace('-', ' and ')}"
        summary = f"Customer asks for an update on {tid}; ticket details: {detail}."
        if status == "scheduled":
            draft = f"Hi, thanks for checking in. Your service request {tid} is scheduled"
            if visit_date and slot:
                draft += f" for {visit_date} between {slot.replace('-', ' and ')}"
            draft += ". If that window doesn't work for you, just reply to this email."
        elif status == "unassigned":
            draft = f"Hi, thanks for checking in. Your service request {tid} is with our team and a visit window is not confirmed yet. We will share the window once it is assigned."
        elif status == "awaiting_part":
            draft = f"Hi, thanks for checking in. Your service request {tid} is waiting on a part, and a visit window is not confirmed yet."
        elif status == "awaiting_documents":
            draft = f"Hi, thanks for checking in. Your service request {tid} is waiting for documents, and a visit window is not confirmed yet."
        else:
            draft = f"Hi, thanks for checking in. Our team is reviewing service request {tid}."
        return "service status/scheduling", "normal", "draft_ready", summary, draft

    return "other", "normal", "human_review", "Request needs review because no safe matching response rule applies.", ""


def process(inbox_data):
    tickets = {item["ticket"]: item for item in inbox_data.get("open_tickets_export", {}).get("tickets", [])}
    emails = inbox_data.get("inbox", [])
    ticket_counts = Counter(tid for email in emails if (tid := ticket_id(f"{email.get('subject', '')} {email.get('body', '')}")))
    rows = []
    for email in emails:
        category, urgency, route, summary, draft = classify(email, tickets)
        tid = ticket_id(f"{email.get('subject', '')} {email.get('body', '')}")
        if tid and ticket_counts[tid] > 1:
            summary += " Duplicate ticket reference — staff to check."
        rows.append({
            "id": email.get("id", ""),
            "received": email.get("received", ""),
            "subject": redact(email.get("subject", "")),
            "category": category,
            "urgency": urgency,
            "route": route,
            "summary": redact(summary),
            "draft_reply": redact(draft),
        })
    return rows


def main():
    with INPUT_FILE.open(encoding="utf-8") as handle:
        data = json.load(handle)
    rows = process(data)
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    categories = Counter(row["category"] for row in rows)
    routes = Counter(row["route"] for row in rows)
    print(f"Processed {len(rows)} emails (expected 30; input contains {len(rows)}).")
    print("Category counts:")
    for name, count in sorted(categories.items()):
        print(f"  {name}: {count}")
    print("Route counts:")
    for name, count in sorted(routes.items()):
        print(f"  {name}: {count}")
    print(f"Review file: {OUTPUT_FILE.name}")


if __name__ == "__main__":
    main()
