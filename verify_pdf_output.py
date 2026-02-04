"""
Verify the debug_translation.pdf output for quality
"""
import fitz
from pathlib import Path

def verify_pdf_output():
    pdf_path = Path("debug_translation.pdf")
    
    if not pdf_path.exists():
        print(f"PDF not found: {pdf_path}")
        return
    
    doc = fitz.open(str(pdf_path))
    page = doc[0]
    
    text = page.get_text()
    
    print("="*80)
    print("PDF OUTPUT VERIFICATION")
    print("="*80)
    
    # Check for split text issues
    issues = []
    
    if "S SKILL" in text or " SKILLE " in text:
        issues.append("SKILLED is split")
    if "RESI STENT" in text or " RESI " in text:
        issues.append("RESISTANT/TOUGH is split")
    
    # Check for proper Spanish
    spanish_words = ["Dotes", "Hábil", "hábil", "competencia", "habilidades"]
    found_spanish = []
    for word in spanish_words:
        if word in text:
            found_spanish.append(word)
    
    print(f"\n✅ Spanish words found: {', '.join(found_spanish) if found_spanish else 'None'}")
    
    if issues:
        print(f"\n❌ ISSUES DETECTED:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print(f"\n✅ NO TEXT SPLITTING ISSUES")
    
    # Show sample text (FEATS section)
    print(f"\n{'='*80}")
    print("SAMPLE TEXT FROM FEATS SECTION")
    print(f"{'='*80}")
    
    lines = text.split('\n')
    feats_section = []
    capture = False
    
    for line in lines:
        if "DOTES" in line.upper() or "FEATS" in line.upper():
            capture = True
        if capture:
            feats_section.append(line)
            if len(feats_section) > 15:  # Get ~15 lines
                break
    
    for line in feats_section:
        print(line)
    
    doc.close()

if __name__ == "__main__":
    verify_pdf_output()
