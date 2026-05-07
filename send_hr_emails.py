"""
=============================================================
  HR Email Automation Script
  Reads HR contacts from PDF and sends personalized emails
=============================================================

SETUP INSTRUCTIONS (Read before running!):
-------------------------------------------
1. Install required libraries:
      pip install pdfplumber

2. Enable Gmail App Password:
   a) Go to https://myaccount.google.com/security
   b) Turn ON "2-Step Verification" if not already
   c) Go to https://myaccount.google.com/apppasswords
   d) Create a new App Password (select "Mail" > "Other")
   e) Copy the 16-character password shown

3. Fill in YOUR details in the CONFIG section below.

4. Paste YOUR email template in the EMAIL_TEMPLATE section.

5. Run the script:
      python send_hr_emails.py
"""

import pdfplumber
import smtplib
import time
import re
import csv
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

# ─────────────────────────────────────────────
#  CONFIG — Fill in your details here
# ─────────────────────────────────────────────
YOUR_EMAIL    = "your_email@gmail.com"          # Your Gmail address
APP_PASSWORD  = "xxxx xxxx xxxx xxxx"           # Gmail App Password (16 chars)
YOUR_NAME     = "Your Full Name"                # Your name (used in signature)
YOUR_ROLE     = "Software Engineer"             # Role you are applying for
YOUR_PHONE    = "+91-XXXXXXXXXX"                # Your phone number
YOUR_LINKEDIN = "https://linkedin.com/in/yourprofile"  # Your LinkedIn URL

PDF_PATH      = "Company_Wise_HR_Contacts_-_HR_Contacts.pdf"  # PDF file path

# Delay between emails (seconds) — keeps Gmail happy, avoids spam flags
DELAY_BETWEEN_EMAILS = 10   # 10 seconds between each email (safe default)

# Set to True to do a dry run (print emails without sending)
DRY_RUN = True              # ← Change to False when ready to actually send!

# ─────────────────────────────────────────────
#  EMAIL TEMPLATE
#  {name}    → HR person's first name
#  {company} → Company name
#  {role}    → YOUR_ROLE from config above
#  {your_name}, {your_phone}, {your_linkedin} → your details
# ─────────────────────────────────────────────
EMAIL_SUBJECT = "Application for {role} Position – {your_name}"

EMAIL_BODY = """Dear {name},

I hope this message finds you well. I am writing to express my interest in opportunities for the role of {role} at {company}.

[PASTE YOUR EMAIL BODY HERE — describe yourself, your skills, experience, etc.]

I would love the opportunity to discuss how I can contribute to {company}. Please find my resume attached for your reference.

Looking forward to hearing from you.

Warm regards,
{your_name}
{your_phone}
{your_linkedin}
"""
# ─────────────────────────────────────────────
#  END OF CONFIG
# ─────────────────────────────────────────────


def extract_contacts_from_pdf(pdf_path):
    """Extract HR contacts from the PDF table."""
    contacts = []
    print(f"\n📄 Reading PDF: {pdf_path}")

    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if not row or len(row) < 4:
                        continue
                    # Columns: SNo | Name | Email | Title | Company
                    sno, name, email, title, company = (row + [None]*5)[:5]

                    # Skip header rows
                    if not email or not name:
                        continue
                    if str(name).strip().lower() == 'name':
                        continue
                    # Basic email validation
                    email = str(email).strip()
                    if '@' not in email or '.' not in email:
                        continue

                    name    = str(name).strip()
                    company = str(company).strip() if company else "your company"
                    title   = str(title).strip() if title else ""

                    contacts.append({
                        "name":    name,
                        "email":   email,
                        "title":   title,
                        "company": company,
                    })

    print(f"✅ Found {len(contacts)} contacts\n")
    return contacts


def get_first_name(full_name):
    """Extract first name from full name."""
    parts = full_name.strip().split()
    return parts[0] if parts else full_name


def build_email(contact):
    """Build personalized subject and body for one contact."""
    first_name = get_first_name(contact["name"])

    subject = EMAIL_SUBJECT.format(
        role=YOUR_ROLE,
        your_name=YOUR_NAME,
    )

    body = EMAIL_BODY.format(
        name=first_name,
        company=contact["company"],
        role=YOUR_ROLE,
        your_name=YOUR_NAME,
        your_phone=YOUR_PHONE,
        your_linkedin=YOUR_LINKEDIN,
    )

    return subject, body


def send_email(smtp, from_email, contact, subject, body):
    """Send one email via SMTP."""
    msg = MIMEMultipart()
    msg["From"]    = f"{YOUR_NAME} <{from_email}>"
    msg["To"]      = contact["email"]
    msg["Subject"] = subject

    msg.attach(MIMEText(body, "plain"))
    smtp.sendmail(from_email, contact["email"], msg.as_string())


def log_result(log_file, contact, status, error=""):
    """Write result to CSV log."""
    with open(log_file, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            contact["name"],
            contact["email"],
            contact["company"],
            status,
            error,
        ])


def main():
    print("=" * 60)
    print("  HR Email Automation")
    print("=" * 60)

    if DRY_RUN:
        print("\n⚠️  DRY RUN MODE — No emails will actually be sent.")
        print("   Change DRY_RUN = False in the script to send real emails.\n")

    # Check PDF exists
    if not os.path.exists(PDF_PATH):
        print(f"❌ PDF not found: {PDF_PATH}")
        print("   Make sure the PDF is in the same folder as this script.")
        return

    # Extract contacts
    contacts = extract_contacts_from_pdf(PDF_PATH)
    if not contacts:
        print("❌ No contacts found in PDF. Check the PDF format.")
        return

    # Setup log file
    log_file = f"email_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    with open(log_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Timestamp", "Name", "Email", "Company", "Status", "Error"])

    # Preview first 3 emails
    print("─" * 60)
    print("📧 PREVIEW (first 3 emails):")
    print("─" * 60)
    for contact in contacts[:3]:
        subject, body = build_email(contact)
        print(f"\nTO:      {contact['email']}")
        print(f"SUBJECT: {subject}")
        print(f"BODY:\n{body}")
        print("─" * 60)

    if not DRY_RUN:
        confirm = input(f"\n▶  Ready to send to {len(contacts)} contacts. Type YES to confirm: ")
        if confirm.strip().upper() != "YES":
            print("Cancelled.")
            return

    # Connect to Gmail SMTP
    smtp = None
    if not DRY_RUN:
        print("\n🔗 Connecting to Gmail SMTP...")
        try:
            smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465)
            smtp.login(YOUR_EMAIL, APP_PASSWORD)
            print("✅ Connected!\n")
        except Exception as e:
            print(f"❌ Gmail login failed: {e}")
            print("\nTroubleshooting:")
            print("  • Make sure you're using an App Password (not your Gmail password)")
            print("  • Check that 2-Step Verification is enabled on your Google account")
            print("  • Go to: https://myaccount.google.com/apppasswords")
            return

    # Send emails
    sent = 0
    failed = 0

    for i, contact in enumerate(contacts, 1):
        subject, body = build_email(contact)

        if DRY_RUN:
            print(f"[{i}/{len(contacts)}] DRY RUN → {contact['name']} <{contact['email']}> ({contact['company']})")
            log_result(log_file, contact, "DRY_RUN")
            sent += 1
        else:
            try:
                send_email(smtp, YOUR_EMAIL, contact, subject, body)
                print(f"[{i}/{len(contacts)}] ✅ Sent → {contact['name']} <{contact['email']}> ({contact['company']})")
                log_result(log_file, contact, "SENT")
                sent += 1
            except Exception as e:
                err = str(e)
                print(f"[{i}/{len(contacts)}] ❌ Failed → {contact['email']} | Error: {err}")
                log_result(log_file, contact, "FAILED", err)
                failed += 1

            # Wait between emails to avoid spam
            if i < len(contacts):
                time.sleep(DELAY_BETWEEN_EMAILS)

    # Cleanup
    if smtp:
        smtp.quit()

    # Summary
    print("\n" + "=" * 60)
    print(f"  DONE! Sent: {sent} | Failed: {failed}")
    print(f"  Log saved to: {log_file}")
    print("=" * 60)


if __name__ == "__main__":
    main()
