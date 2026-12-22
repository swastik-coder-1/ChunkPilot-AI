
from pathlib import Path
from main import extract_pdf_text

document_id = "89db7f7b-f4ce-46ce-9837-f7323ba9445a"

pdf_path = Path("uploads") / f"{document_id}.pdf"

pdf_content = pdf_path.read_bytes()

extracted_text, page_count = extract_pdf_text(pdf_content)

# Save test output separately
Path("ocr_extraction_test.txt").write_text(
    extracted_text,
    encoding="utf-8"
)

print("\nTotal pages:", page_count)
print("GET found:", "GET" in extracted_text)
print("POST found:", "POST" in extracted_text)
print("PUT found:", "PUT" in extracted_text)
print("DELETE found:", "DELETE" in extracted_text)
print("OPTIONS found:", "OPTIONS" in extracted_text)

print("\nTest extraction completed.")
