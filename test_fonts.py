"""
Test which font names work in PyMuPDF
"""
import fitz

# Create a test PDF
doc = fitz.open()
page = doc.new_page(width=200, height=200)

test_fonts = [
    "Helvetica",
    "Helvetica-Bold",
    "Helvetica-Oblique", 
    "Helvetica-BoldOblique",
    "helv",
    "hebo",
    "heit",
    "hebi",
    "Times-Bold",
    "Courier-Bold"
]

y = 20
print("Testing PyMuPDF fonts:")
print("="*50)

for font in test_fonts:
    try:
        page.insert_text(
            fitz.Point(10, y),
            f"Test: {font}",
            fontname=font,
            fontsize=10
        )
        print(f"✅ '{font}' - WORKS")
        y += 15
    except Exception as e:
        print(f"❌ '{font}' - FAILED: {e}")

doc.save("font_test.pdf")
doc.close()
print("="*50)
print("Saved to font_test.pdf")
