import json
from pathlib import Path
import pymupdf

BASE_DIR = Path(__file__).parent
DOC_DIR = BASE_DIR / "documents"
DOC_DIR.mkdir(exist_ok=True)

documents = {
    "CP_Travel_Policies.pdf": [
        (
            "TR-104: Orion hotel reimbursement is INR 4800 per night.",
            "INR 4800 per night",
            "What is the hotel limit under TR-104?",
            "How much can Orion employees claim for overnight accommodation?"
        ),
        (
            "TR-105: Lyra hotel reimbursement is INR 3600 per night.",
            "INR 3600 per night",
            "What is the hotel limit under TR-105?",
            "How much can Lyra employees claim for lodging?"
        ),
        (
            "TR-201: Domestic meal allowance is INR 900 per day.",
            "INR 900 per day",
            "What is the allowance under TR-201?",
            "How much can employees spend on food during domestic trips?"
        ),
        (
            "TR-202: International meal allowance is INR 2400 per day.",
            "INR 2400 per day",
            "What is the allowance under TR-202?",
            "What is the daily food budget for overseas business trips?"
        ),
        (
            "TR-305: Employees must submit travel claims within 14 days.",
            "14 days",
            "What is the deadline under TR-305?",
            "How long do employees have to file travel expenses?"
        )
    ],

    "CP_IT_Operations.pdf": [
        (
            "IT-101: Critical incidents must be acknowledged within 15 minutes.",
            "15 minutes",
            "What is the response time under IT-101?",
            "How quickly must the IT team acknowledge a critical incident?"
        ),
        (
            "IT-102: Standard incidents must be acknowledged within 4 hours.",
            "4 hours",
            "What is the response time under IT-102?",
            "How quickly must ordinary technical incidents be acknowledged?"
        ),
        (
            "IT-205: Employee laptops are replaced every 36 months.",
            "36 months",
            "What is the replacement cycle under IT-205?",
            "How often does the company provide replacement laptops?"
        ),
        (
            "IT-310: Database backups are retained for 90 days.",
            "90 days",
            "What is the retention period under IT-310?",
            "How long are backup copies of databases kept?"
        ),
        (
            "IT-412: Return damaged laptops to Locker C-24.",
            "Locker C-24",
            "Where should equipment be returned under IT-412?",
            "Where do employees return broken laptops?"
        )
    ],

    "CP_People_Policies.pdf": [
        (
            "HR-110: Employees receive 12 days of sick leave each year.",
            "12 days",
            "What is the entitlement under HR-110?",
            "How much medical leave can employees take annually?"
        ),
        (
            "HR-111: Employees receive 8 days of casual leave each year.",
            "8 days",
            "What is the entitlement under HR-111?",
            "How much casual time off is available annually?"
        ),
        (
            "HR-210: The annual learning allowance is INR 15000.",
            "INR 15000",
            "What is the budget under HR-210?",
            "How much money is provided for employee professional development?"
        ),
        (
            "HR-305: Internship probation lasts 45 days.",
            "45 days",
            "What is the probation period under HR-305?",
            "How long are interns on probation?"
        ),
        (
            "HR-306: Full-time employee probation lasts 90 days.",
            "90 days",
            "What is the probation period under HR-306?",
            "How long are permanent new employees on probation?"
        )
    ]
}

questions = []

for filename, policies in documents.items():

    pdf = pymupdf.open()

    for page_number, policy in enumerate(policies, start=1):

        text, expected, exact, semantic = policy

        page = pdf.new_page()

        page.insert_text((50, 70), text, fontsize=11)

        for question, query_type in [
            (exact, "exact_keyword"),
            (semantic, "semantic")
        ]:
            questions.append({
                "question": question,
                "filename": filename,
                "page_number": page_number,
                "expected_text": expected,
                "query_type": query_type
            })

    pdf.save(DOC_DIR / filename)
    pdf.close()

with open(
    BASE_DIR / "benchmark_questions.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(questions, file, indent=4)

print("PDF documents:", len(documents))
print("Evaluation questions:", len(questions))
print("Benchmark generation successful!")