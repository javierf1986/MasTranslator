"""
Detailed analysis of Class Features text layout
"""
import sys
sys.path.append('.')

from pathlib import Path
import fitz

def analyze_class_features_layout():
    output_pdf = Path("FINAL_VERIFICATION_OUTPUT.pdf")
    
    print("="*80)
    print("DETAILED CLASS FEATURES LAYOUT ANALYSIS")
    print("="*80)
    
    doc = fitz.open(str(output_pdf))
    page = doc[0]
    
    # Class Features container
    container_rect = fitz.Rect(416.3, 279.2, 416.3 + 152.8, 279.2 + 100)  # Top 100px
    
    print(f"\n1. CONTAINER (top portion):")
    print(f"   Left edge: {container_rect.x0:.1f}")
    print(f"   Right edge: {container_rect.x1:.1f}")
    print(f"   Width: {container_rect.width:.1f}px")
    
    # Get words in this area
    words = page.get_text("words", clip=container_rect)
    
    print(f"\n2. TEXT LAYOUT (first 20 words):")
    
    lines = {}
    for word_data in words[:30]:
        x0, y0, x1, y1, text, block_n, line_n, word_n = word_data
        y_key = round(y0, 1)
        if y_key not in lines:
            lines[y_key] = []
        lines[y_key].append((text, x0, x1))
    
    for y, words_on_line in sorted(lines.items())[:10]:
        line_text = ' '.join(w[0] for w in words_on_line)
        first_x = words_on_line[0][1]
        last_x = words_on_line[-1][2]
        line_width = last_x - first_x
        
        # Check if any word extends beyond container
        overflow = ""
        for text, x0, x1 in words_on_line:
            if x1 > container_rect.x1:
                overflow = f" [OVERFLOW: {x1 - container_rect.x1:.1f}px]"
                break
        
        print(f"   Y={y:.1f}: '{line_text}'")
        print(f"      X: {first_x:.1f} - {last_x:.1f} (width: {line_width:.1f}px){overflow}")
    
    # Check original English text layout
    print(f"\n3. ORIGINAL ENGLISH (for comparison):")
    orig_pdf = Path("test_dnd_sheet.pdf")
    orig_doc = fitz.open(str(orig_pdf))
    orig_page = orig_doc[0]
    
    orig_words = orig_page.get_text("words", clip=container_rect)
    
    orig_lines = {}
    for word_data in orig_words[:30]:
        x0, y0, x1, y1, text, block_n, line_n, word_n = word_data
        y_key = round(y0, 1)
        if y_key not in orig_lines:
            orig_lines[y_key] = []
        orig_lines[y_key].append((text, x0, x1))
    
    for y, words_on_line in sorted(orig_lines.items())[:5]:
        line_text = ' '.join(w[0] for w in words_on_line)
        first_x = words_on_line[0][1]
        last_x = words_on_line[-1][2]
        line_width = last_x - first_x
        
        print(f"   Y={y:.1f}: '{line_text}'")
        print(f"      X: {first_x:.1f} - {last_x:.1f} (width: {line_width:.1f}px)")
    
    orig_doc.close()
    doc.close()
    
    print("\n" + "="*80)

if __name__ == "__main__":
    analyze_class_features_layout()
