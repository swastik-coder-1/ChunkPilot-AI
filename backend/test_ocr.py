import subprocess
from pathlib import Path
import pymupdf

document_id = "89db7f7b-f4ce-46ce-9837-f7323ba9445a"

pdf_path = Path("uploads") / f"{document_id}.pdf"

pdf = pymupdf.open(pdf_path)

# Page 25 (Python index 24)
page = pdf[24]
pix = page.get_pixmap(dpi=200)
pix.save("ocr_test_page25.png")
# Run Tesseract with automatic text-region detection
result = subprocess.run(
    [r"C:\Program Files\Tesseract-OCR\tesseract.exe", "stdin", "stdout", "-l", "eng", "--psm", "11"],
    input=pix.tobytes("png"),
    capture_output=True,
    check=True
)

print("\n--- PYTHON OCR OUTPUT ---\n")
print(result.stdout.decode("utf-8", errors="replace"))
print("Image dimensions:", pix.width, "x", pix.height)
print("Images found:", len(page.get_images(full=True)))


pdf.close()
