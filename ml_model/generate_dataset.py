"""Generate a SYNTHETIC phishing / legitimate email dataset.

Owner: Member 1 (Machine Learning Developer)

IMPORTANT - be honest about this in your report and viva:
    This file builds emails from hand-written templates because a college
    machine may be offline and public datasets have licence/format differences.
    Scores measured on this data are OPTIMISTIC, because train and test emails
    come from the same templates. For your final report, replace
    dataset/emails.csv with a real public dataset (columns: text,label) and
    re-run:  python -m ml_model.train

The data deliberately includes "hard" cases so the task is not trivial:
    * subtle phishing with no urgent words (shared document, statement ready)
    * legitimate emails that use scary words (OTP, security alert, urgent)

Usage:
    python -m ml_model.generate_dataset            # 3000 emails (1500 + 1500)
    python -m ml_model.generate_dataset --per-class 2000 --seed 7
"""
import argparse
import csv
import random
import re
import string

from .paths import DATASET_PATH

# ----------------------------------------------------------------- slot values
BRANDS = [
    "SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "Paytm", "PhonePe", "Google Pay",
    "PayPal", "Amazon", "Flipkart", "Netflix", "Microsoft", "Apple", "Facebook",
    "Instagram", "WhatsApp", "Google", "Airtel", "Jio",
]
BRAND_SLUGS = [
    "sbi", "hdfc", "icici", "axisbank", "paytm", "phonepe", "paypal", "amazon",
    "flipkart", "netflix", "microsoft", "apple", "facebook", "instagram", "google",
    "airtel", "jio",
]
URL_WORDS = ["secure", "verify", "login", "update", "account", "support", "alert", "service", "helpdesk"]
BAD_TLDS = ["xyz", "top", "click", "tk", "info", "online", "support", "cc", "icu", "buzz"]
PATHS = ["login", "verify", "update", "secure/confirm", "account/restore", "claim", "pay", "signin.php"]
NAMES = ["Rahul", "Priya", "Aman", "Sneha", "Karan", "Neha", "Arjun", "Meera", "Rohan", "Isha", "Vikram", "Anjali"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
TIMES = ["10 AM", "11:30 AM", "2 PM", "3:30 PM", "4 PM", "5 PM"]
ROOMS = ["Room 204", "Lab 3", "Room B-12", "Seminar Hall", "Room 301"]
COURSES = ["Data Structures", "Machine Learning", "DBMS", "Computer Networks", "Operating Systems", "Python"]
AMOUNTS = ["₹5,000", "₹12,500", "₹25,000", "₹50,000", "₹1,00,000", "$500", "$2,500", "Rs. 75,000", "₹10 lakh"]
FEES = ["₹49", "₹99", "₹150", "₹499", "₹999", "$25", "Rs. 1,200"]
GOOD_URLS = [
    "https://meet.google.com/abc-defg-hij", "https://github.com/team/project/pull/12",
    "https://zoom.us/j/9876543210", "https://www.university.edu/notices",
    "https://docs.google.com/document/d/1AbCdEf", "https://www.amazon.in/gp/your-account/order-details",
    "https://classroom.google.com/c/123456", "https://www.linkedin.com/in/example",
    "https://teams.microsoft.com/l/meetup-join/xyz", "https://www.wikipedia.org/",
]


def _rand_id(rng, n, alphabet=string.digits):
    return "".join(rng.choice(alphabet) for _ in range(n))


def _phish_url(rng):
    kind = rng.random()
    if kind < 0.12:
        ip = ".".join(str(rng.randint(1, 254)) for _ in range(4))
        return f"http://{ip}/{rng.choice(PATHS)}"
    if kind < 0.27:
        return f"https://bit.ly/{_rand_id(rng, 7, string.ascii_letters + string.digits)}"
    b, w, w2, t = rng.choice(BRAND_SLUGS), rng.choice(URL_WORDS), rng.choice(URL_WORDS), rng.choice(BAD_TLDS)
    host = rng.choice([f"{b}-{w}.{t}", f"{w}-{b}.{t}", f"{b}{w}.{t}", f"{b}-{w}-{w2}.{t}", f"{w}.{b}-{w2}.{t}"])
    host = host.replace("paypal", rng.choice(["paypal", "paypa1"])).replace("amazon", rng.choice(["amazon", "amaz0n"]))
    scheme = rng.choice(["http", "https"])
    return f"{scheme}://{host}/{rng.choice(PATHS)}"


SLOTS = {
    "name": lambda r: r.choice(NAMES),
    "day": lambda r: r.choice(DAYS),
    "time": lambda r: r.choice(TIMES),
    "room": lambda r: r.choice(ROOMS),
    "course": lambda r: r.choice(COURSES),
    "amount": lambda r: r.choice(AMOUNTS),
    "fee": lambda r: r.choice(FEES),
    "hours": lambda r: r.choice(["2", "6", "12", "24", "48"]),
    "n": lambda r: r.choice(["3", "5", "10"]),
    "num": lambda r: _rand_id(r, 7),
    "num6": lambda r: _rand_id(r, 6),
    "order": lambda r: _rand_id(r, 6),
    "txn": lambda r: _rand_id(r, 12),
    "phish_url": _phish_url,
    "good_url": lambda r: r.choice(GOOD_URLS),
}
SLOT_RE = re.compile(r"\{(\w+)\}")


def fill(template, rng, brand):
    def repl(match):
        key = match.group(1)
        return brand if key == "brand" else SLOTS[key](rng)
    return SLOT_RE.sub(repl, template)


# ------------------------------------------------------------ phishing content
PHISH_LINKS = [
    "Click here to verify: {phish_url}", "Login now: {phish_url}", "{phish_url}",
    "Visit {phish_url} to continue.", "Use the secure link below:\n{phish_url}",
    "Confirm here: {phish_url}", "Open: {phish_url}",
]
PHISH_CLOSERS = [
    "Regards,\n{brand} Security Team", "{brand} Customer Care", "Do not ignore this message.",
    "Thank you for your cooperation.", "Support Desk", "Team {brand}",
]
PHISHING = {
    "account_suspended": dict(weight=3, subject=["Account suspended", "Security alert: action required", "{brand} account notice"],
        open=["Dear Customer,", "Dear {brand} user,", "Dear valued member,", "Attention account holder,", "Dear Sir/Madam,"],
        body=["We detected unusual activity on your {brand} account.", "Your {brand} account has been temporarily suspended.",
              "To restore access you must verify your identity within {hours} hours.",
              "Failure to verify will result in permanent closure of your account.",
              "Please confirm your password, card number and OTP to unlock your account.",
              "Your account will be blocked today if no action is taken.",
              "Our security system flagged a login attempt from an unknown device.",
              "Update your account details immediately to avoid suspension."]),
    "prize": dict(weight=2, subject=["You have won!", "Claim your reward"],
        open=["Congratulations!", "Dear Winner,", "Dear Lucky User,", "You are selected!!!"],
        body=["You have been selected as the lucky winner of {amount} in our annual {brand} lucky draw.",
              "To claim your prize, reply with your full name, bank account number and IFSC code.",
              "A small processing fee of {fee} must be paid before the amount can be released.",
              "This offer is valid for {hours} hours only.", "Your mobile number won the {brand} anniversary reward.",
              "Claim your reward now before it expires.", "Send your Aadhaar and PAN details to receive the transfer."]),
    "kyc": dict(weight=2, subject=["KYC update required", "Final KYC reminder"],
        open=["Dear Customer,", "Dear {brand} customer,", "Important notice:"],
        body=["Your {brand} KYC is expiring today.", "Update your PAN and Aadhaar details now or your account will be frozen.",
              "Your wallet will be blocked within {hours} hours if KYC is not completed.",
              "Complete your KYC by entering your card details and OTP on the secure page.",
              "This is your final reminder to avoid service interruption.",
              "Your account is on hold due to incomplete KYC."]),
    "parcel": dict(weight=1.5, subject=["Delivery failed", "Parcel on hold"],
        open=["Dear Customer,", "Hello,", "Delivery notice:"],
        body=["Your parcel could not be delivered due to an incomplete address.",
              "Pay the customs fee of {fee} to reschedule delivery.",
              "Your package is held at the warehouse and will be returned in {hours} hours.",
              "Confirm your address and card details to release the shipment.", "Delivery attempt failed. Reschedule now.",
              "A courier is waiting for your payment to deliver your {brand} order."]),
    "password_expiry": dict(weight=1.5, subject=["Password expires today", "Mailbox full"],
        open=["Dear User,", "Hello,", "Dear employee,", "Dear email user,"],
        body=["Your email password will expire today.", "Click the link below to keep your current password.",
              "Your mailbox storage is full and incoming messages will be rejected.",
              "Sign in with your email username and password to avoid losing your emails.",
              "IT helpdesk requires you to re-validate your account credentials.",
              "Your account will be deactivated if you do not verify your login."]),
    "invoice_attachment": dict(weight=1.5, subject=["Invoice attached", "Payment overdue"],
        open=["Dear Sir/Madam,", "Hello,", "Hi,", "Dear Customer,"],
        body=["Please find the attached invoice for your recent payment.",
              "Open the attachment and enable content to view the payment details.",
              "Your payment of {amount} is overdue; see attached document.",
              "Download the attached file and sign in with your email password to view it.",
              "We have not received payment, please review the attached invoice.",
              "Wire transfer details have changed; use the new account in the attachment."]),
    "tax_refund": dict(weight=1, subject=["Income tax refund", "Refund pending"],
        open=["Dear Taxpayer,", "Dear Sir/Madam,"],
        body=["The Income Tax Department has calculated a refund of {amount} for you.",
              "To receive your refund, submit your credit card details on the portal below.",
              "Your refund request will be cancelled if you do not respond within {hours} hours.",
              "Verify your bank account number and net banking password to receive the amount.",
              "A pending refund is waiting for your confirmation."]),
    "job_scam": dict(weight=1, subject=["Job offer", "Work from home opportunity"],
        open=["Hello,", "Dear Candidate,", "Hi,"],
        body=["We reviewed your resume and you are selected for a work from home position.",
              "Earn {amount} per week with no experience required.",
              "Pay a refundable registration fee of {fee} to confirm your seat.",
              "Send your bank details and a copy of your Aadhaar to receive the joining letter.",
              "Limited vacancies, reply today to secure the job.", "No interview needed, start earning from tomorrow."]),
    "ceo_fraud": dict(weight=1, subject=["Quick favour", "Are you available?"], link_p=0.0,
        open=["Hi {name},", "{name},", "Hello,"],
        body=["I am in a meeting and cannot talk right now.", "I need you to purchase {n} gift cards urgently and send me the codes.",
              "Keep this confidential for now, I will reimburse you today.", "Reply as soon as you see this, it is time sensitive.",
              "I need a quick favor, do not mention it to anyone.",
              "Please process an urgent wire transfer of {amount} to the account I will send you."]),
    "tech_support": dict(weight=1, subject=["Virus detected", "Security warning"],
        open=["WARNING:", "Dear User,", "Attention:"],
        body=["Your computer has been infected with a dangerous virus.",
              "Call our certified technician immediately at 1-800-{num} to remove it.",
              "Do not shut down your device or you will lose all your data.",
              "Install the remote access tool to let our team fix the problem.",
              "Your {brand} license has expired and your device is at risk.", "Security warning: malware detected on your system."]),
    # --- subtle phishing: no urgent vocabulary, mostly a suspicious link ---
    "subtle_doc_share": dict(weight=3, subject=["Document shared with you", "New voice message", "Statement ready"], link_p=0.95,
        open=["Hi {name},", "Hello,", "Hi,"],
        body=["I shared a document with you.", "Please sign in to view the file.", "Here is the file we discussed.",
              "You have a new voice message waiting.", "Your {brand} account statement is ready to view.",
              "Review the updated contract here.", "A new sign-in is required to open this shared folder.",
              "Please log in to see the shared document."]),
    "subtle_college": dict(weight=2, subject=["Scholarship update", "Exam portal notice"], link_p=0.95,
        open=["Dear student,", "Dear Student,", "Hello,"],
        body=["Your scholarship application has been approved.",
              "Confirm your enrolment by entering your university login details at the link below.",
              "Your exam fee payment failed. Please re-enter your card details to avoid being barred from the exam.",
              "The examination cell requires you to verify your student portal password.",
              "Your hall ticket is ready; log in with your credentials to download it."]),
}

# ------------------------------------------------------------ legitimate content
GOOD_CLOSERS = ["Thanks,\n{name}", "Regards,\n{name}", "Best,\n{name}", "Cheers, {name}", "See you there!", "Thank you.", ""]
LEGIT = {
    "meeting": dict(weight=2, subject=["Sprint review", "Meeting notes", "Project sync"],
        open=["Hi team,", "Hi {name},", "Hello everyone,", "Hey {name},"],
        body=["Reminder that our sprint review is {day} at {time} in {room}.", "Please bring your laptops and the latest version of the code.",
              "I have attached the slides for tomorrow's presentation, let me know if you have any feedback.",
              "Can we move the standup to {time}?", "Let's finalise the project timeline during the meeting.",
              "Please share your availability for next week.", "The agenda is attached, please go through it before the meeting.",
              "Thanks for sending the draft, it looks good overall."]),
    "order": dict(weight=1.5, subject=["Your order has shipped", "Order confirmation"],
        open=["Hi {name},", "Hello {name},", "Thanks for shopping with us!"],
        body=["Thank you for your order #{order}.", "Your order will be delivered by {day}.",
              "You can track your package in the app under My Orders.", "Your item has been shipped and is on its way.",
              "The total of {amount} was charged to your selected payment method at checkout.",
              "If you need help with your order, reply to this email or visit our help centre.",
              "This is an automated confirmation, no action is required."]),
    "newsletter": dict(weight=1, subject=["This week's top stories", "Newsletter"],
        open=["Hello,", "Hi there,"],
        body=["Here are this week's top stories from our editors.", "Read our latest article on how neural networks learn.",
              "Join our free webinar on cloud computing next {day}.", "New this month: three tutorials for beginners.",
              "You are receiving this email because you subscribed to our newsletter. You can unsubscribe at any time.",
              "Thanks for reading and see you next week."]),
    "college_notice": dict(weight=2, subject=["Notice", "Exam timetable", "Assignment reminder"],
        open=["Dear students,", "Dear all,", "Notice:"],
        body=["The mid-term examination timetable has been published on the notice board.",
              "Project proposals for {course} are due on {day}.", "The library will remain closed on Saturday for maintenance.",
              "Please collect your ID cards from the administrative office.", "Lab sessions for {course} will begin next week in {room}.",
              "Attendance below 75% will be reviewed by the department.",
              "Submit your assignment through the class portal before {time} on {day}.",
              "Results will be announced after the evaluation is complete."]),
    "payment_receipt": dict(weight=1.5, subject=["Payment received", "Receipt"],
        open=["Hi {name},", "Hello,", "Dear customer,"],
        body=["Your payment of {amount} to {brand} was successful.", "Transaction ID: {txn}.", "No action is required from your side.",
              "This receipt is for your records.", "The amount will reflect in your statement within two working days.",
              "Thank you for your payment."]),
    # hard negatives: legitimate security messages that use scary vocabulary
    "security_alert": dict(weight=2.5, subject=["New sign-in", "Your OTP", "Password changed"],
        open=["Hi {name},", "Hello,", "Dear customer,"],
        body=["We noticed a new sign-in to your account from a Chrome browser on Windows.", "If this was you, you can ignore this message.",
              "If you did not sign in, you can review recent activity in your account settings.",
              "Your OTP is {num6}. Do not share it with anyone.", "Bank staff will never ask you for your OTP or password.",
              "Your password was changed successfully. If you made this change, no action is needed.",
              "For your safety, always type the official website address yourself."]),
    "urgent_legit": dict(weight=2, subject=["Urgent: schedule change", "Action required: workshop"],
        open=["Hi all,", "Hello team,", "Hi {name},"],
        body=["Urgent: the server will be down for maintenance tonight at 11 PM.", "Please save your work before then.",
              "Please submit the report by {time} today, it is urgent.",
              "The deadline for the grant application is tomorrow, so please send your sections soon.",
              "Action required: confirm your attendance for the workshop by replying to this email.",
              "This is time sensitive, the client call has been moved to {time}.", "Immediately after the call I will send the notes."]),
    "personal": dict(weight=1.5, subject=["Hey", "Weekend plan", ""],
        open=["Hey {name},", "Hi {name},", "Hi!"],
        body=["Are we still on for dinner on Saturday?", "Mom asked if you can pick up some groceries on your way home.",
              "Happy birthday! Hope you have a wonderful day.", "Here are the photos from our trip, they turned out great.",
              "Let me know if you want to study together for the {course} exam.", "I will be late by ten minutes, sorry!",
              "Can you send me the notes from yesterday's lecture?", "Congratulations on your internship offer, you really deserve it!"]),
    "hr": dict(weight=1, subject=["Leave approved", "Onboarding"],
        open=["Hi {name},", "Hello,", "Dear team,"],
        body=["Your leave request for next week has been approved.", "Please complete the compliance training by Friday using the internal learning portal.",
              "The payroll for this month has been processed.", "Welcome to the team! Your onboarding schedule is attached.",
              "Please review the updated holiday calendar.", "Your performance review is scheduled for {day} at {time}.",
              "Please update your emergency contact details in the HR system when you get a chance."]),
    "dev": dict(weight=1.5, subject=["PR ready", "Build failing", "Deployment"], link_p=0.5,
        open=["Hi team,", "Hey {name},", "Hi,"],
        body=["I opened a pull request with the fix for the login bug.", "The build is failing on the test stage, can you take a look?",
              "I have updated the README with setup instructions.", "Please review my changes when you have time.",
              "The deployment to staging went smoothly.", "We should add input validation to the API endpoint."]),
}


# Sentences / openers / closers used by BOTH classes, so they carry no signal.
NEUTRAL = [
    "Please let me know if you have any questions.", "Thank you for your time.", "Looking forward to your reply.",
    "Have a great day.", "Feel free to reach out if you need help.", "Please check and confirm.",
    "Kindly do the needful.", "Please find the details below.", "Let me know.", "Please review and revert.",
    "Please verify the attached figures before submitting.", "Please confirm your attendance by replying to this email.",
    "Your account has been created successfully, welcome aboard.", "Please update the shared sheet when you are done.",
    "You can manage your preferences in your account settings.",
]
SHARED_OPEN = ["Hi,", "Hello,", "Dear {name},", "Hi {name},", "Good morning,", "Good afternoon,"]
SHARED_CLOSE = ["Thanks,", "Regards,", "Thank you.", "Best regards,", "Sincerely,\n{name}", "Team {brand}"]


def _typo(word, rng):
    if len(word) > 4:
        i = rng.randint(1, len(word) - 3)
        return word[:i] + word[i + 1] + word[i] + word[i + 2:]
    return word


def _add_noise(text, rng):
    """Random typos and dropped words, applied equally to both classes."""
    out = []
    for token in text.split(" "):
        if token.isalpha() and rng.random() < 0.03:
            token = _typo(token, rng)
        if token.isalpha() and rng.random() < 0.02:
            continue
        out.append(token)
    return " ".join(out)


def _compose(cat, rng, is_phish):
    brand = rng.choice(BRANDS)
    lines = []
    if cat.get("subject") and rng.random() < 0.55:
        subj = rng.choice(cat["subject"])
        if subj:
            lines.append("Subject: " + fill(subj, rng, brand))
            lines.append("")
    if rng.random() < 0.85:
        pool = SHARED_OPEN if (not cat.get("open") or rng.random() < 0.35) else cat["open"]
        lines.append(fill(rng.choice(pool), rng, brand))
    k = rng.randint(2, min(4, len(cat["body"])))
    sentences = [fill(s, rng, brand) for s in rng.sample(cat["body"], k)]
    if rng.random() < 0.40:
        sentences.insert(rng.randint(0, len(sentences)), fill(rng.choice(NEUTRAL), rng, brand))
    lines.append(" ".join(sentences))
    link_p = cat.get("link_p", 0.80 if is_phish else 0.35)
    if rng.random() < link_p:
        lines.append(fill(rng.choice(PHISH_LINKS) if is_phish else rng.choice(["Join here: {good_url}", "Details: {good_url}", "Link: {good_url}", "Click here: {good_url}", "{good_url}"]), rng, brand))
    if rng.random() < 0.7:
        pool = SHARED_CLOSE if rng.random() < 0.45 else (PHISH_CLOSERS if is_phish else GOOD_CLOSERS)
        closer = fill(rng.choice(pool), rng, brand)
        if closer:
            lines.append(closer)
    text = _add_noise("\n".join(lines).strip(), rng) if rng.random() < 0.6 else "\n".join(lines).strip()
    if is_phish:
        if rng.random() < 0.08:
            text = text.upper()
        elif rng.random() < 0.08:
            text += "!!!"
    elif rng.random() < 0.05:
        text = text.lower()
    return text


def _pick(rng, table):
    names = list(table)
    return table[rng.choices(names, weights=[table[n]["weight"] for n in names])[0]]


def generate(per_class=1500, seed=42):
    rng = random.Random(seed)
    rows, seen = [], set()
    for label, table in ((1, PHISHING), (0, LEGIT)):
        made, attempts = 0, 0
        while made < per_class and attempts < per_class * 40:
            attempts += 1
            cat_name = rng.choices(list(table), weights=[table[n]["weight"] for n in table])[0]
            text = _compose(table[cat_name], rng, bool(label))
            if text in seen:
                continue
            seen.add(text)
            rows.append({"text": text, "label": label, "category": cat_name})
            made += 1
    rng.shuffle(rows)
    return rows


def main(per_class=1500, seed=42, out_path=DATASET_PATH):
    rows = generate(per_class, seed)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["text", "label", "category"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} synthetic emails to {out_path}")
    return out_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--per-class", type=int, default=1500)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    main(args.per_class, args.seed)
