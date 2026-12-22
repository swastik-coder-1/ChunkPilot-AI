
import pymupdf
from pathlib import Path

document_id = "89db7f7b-f4ce-46ce-9837-f7323ba9445a"

pdf_path = Path("uploads") / f"{document_id}.pdf"

pdf = pymupdf.open(pdf_path)

pages_with_images = 0

for page_number, page in enumerate(pdf, start=1):

    text = page.get_text("text")
    images = page.get_images(full=True)

    if not images:
        continue

    pages_with_images += 1

    page_area = page.rect.width * page.rect.height
    image_area = 0

    for img in images:
        rectangles = page.get_image_rects(img[0])

        for rect in rectangles:
            image_area += rect.width * rect.height

    coverage = (image_area / page_area) * 100

    print(
        f"Page {page_number}: "
        f"Text characters = {len(text)}, "
        f"Image coverage = {coverage:.2f}%"
    )

print("\nTotal pages:", len(pdf))
print("Pages containing images:", pages_with_images)

pdf.close()
