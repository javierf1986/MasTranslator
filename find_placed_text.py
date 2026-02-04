"""
Check if text at specific coordinates exists
"""
import fitz

PDF = "dnd_simple_test.pdf"
doc = fitz.open(PDF)
page = doc[0]

# Check area where we know text was placed
# Placement 0: 'Neutral Buen Voluntario' at (240.5, 38.7)
check_rect = fitz.Rect(240, 35, 400, 45)

text = page.get_text("text", clip=check_rect)
print("Text in rect (240, 35, 400, 45):")
print(repr(text))
print()

# Try getting all text blocks
blocks = page.get_text("blocks")
print(f"Total blocks: {len(blocks)}")

# Find blocks near our target area
for block in blocks:
    if block[0] > 235 and block[0] < 250 and block[1] > 30 and block[1] < 50:
        print(f"Block at ({block[0]:.1f}, {block[1]:.1f}): {block[4][:50]}")

doc.close()
