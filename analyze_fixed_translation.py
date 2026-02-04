"""
Analyze all issues in FIXED_TRANSLATION.pdf
"""
import sys
sys.path.append('.')

from pathlib import Path
import fitz

def analyze_translation_issues():
    pdf_path = Path("FIXED_TRANSLATION.pdf")
    
    print("="*80)
    print("ANALYZING FIXED_TRANSLATION.PDF ISSUES")
    print("="*80)
    
    doc = fitz.open(str(pdf_path))
    page = doc[0]
    
    # Get all text
    full_text = page.get_text("text")
    
    # Issue 1: Untranslated English words
    print("\n1. UNTRANSLATED ENGLISH WORDS:")
    
    english_keywords = [
        "STRENGTH", "DEXTERITY", "CONSTITUTION", "INTELLIGENCE", 
        "WISDOM", "CHARISMA", "ARMOR CLASS", "HIT POINTS",
        "SPEED", "SIZE", "WEAPON ATTACKS", "FEATS", "CLASS FEATURES",
        "SPELLCASTING", "CANTRIPS", "SPELLBOOK", "Medium", "Feet"
    ]
    
    found_english = []
    for keyword in english_keywords:
        if keyword in full_text:
            found_english.append(keyword)
            # Find position
            words = page.get_text("words")
            for word_data in words:
                x0, y0, x1, y1, text, block_n, line_n, word_n = word_data
                if keyword.lower() in text.lower() and text == keyword:
                    print(f"   '{keyword}' at ({x0:.1f}, {y0:.1f})")
                    break
    
    if not found_english:
        print("   None found (all translated)")
    
    # Issue 2: Check specific containers for text overflow
    print("\n2. CONTAINER OVERFLOW CHECK:")
    
    # Key containers to check
    containers_to_check = [
        ("Strength", fitz.Rect(23.0, 297.7, 118.7, 399.7)),
        ("Dexterity", fitz.Rect(23.0, 408.5, 118.7, 538.1)),
        ("Constitution", fitz.Rect(23.0, 546.0, 118.7, 628.4)),
        ("Intelligence", fitz.Rect(128.6, 297.7, 224.3, 455.7)),
        ("Wisdom", fitz.Rect(128.6, 462.4, 224.3, 619.3)),
        ("Charisma", fitz.Rect(128.6, 626.4, 224.3, 768.1)),
        ("Class Features", fitz.Rect(416.3, 279.2, 569.1, 767.8))
    ]
    
    for name, rect in containers_to_check:
        text_in_container = page.get_text("text", clip=rect)
        
        # Get words and check bounds
        words = page.get_text("words", clip=rect)
        overflow_count = 0
        
        for word_data in words:
            x0, y0, x1, y1, text, block_n, line_n, word_n = word_data
            if x1 > rect.x1 + 2:  # Allow 2px tolerance
                overflow_count += 1
        
        # Check if English label still present
        has_english = any(eng.lower() in text_in_container.lower() 
                         for eng in ["STRENGTH", "DEXTERITY", "CONSTITUTION", 
                                    "INTELLIGENCE", "WISDOM", "CHARISMA"])
        
        status = ""
        if overflow_count > 0:
            status += f" [OVERFLOW: {overflow_count} words]"
        if has_english:
            status += " [ENGLISH LABEL]"
        
        if status:
            print(f"   {name}: {status}")
            print(f"      First 50 chars: {text_in_container[:50].replace(chr(10), ' ')}")
    
    # Issue 3: Translation quality check
    print("\n3. TRANSLATION QUALITY SAMPLES:")
    
    # Get specific areas
    samples = [
        ("Feats box", fitz.Rect(236.3, 279.2, 405.4, 430.97)),
        ("Alignment", fitz.Rect(237.5, 24.7, 528.7, 96.5)),
        ("Hit Points", fitz.Rect(310.8, 106.5, 528.7, 178.3))
    ]
    
    for name, rect in samples:
        text = page.get_text("text", clip=rect).strip()
        print(f"\n   {name}:")
        print(f"      {text[:100].replace(chr(10), ' / ')}")
    
    # Issue 4: Check for mixed Spanish/English
    print("\n4. MIXED LANGUAGE DETECTION:")
    
    lines = full_text.split('\n')
    mixed_lines = []
    
    spanish_indicators = ['de', 'el', 'la', 'los', 'las', 'para', 'con', 'más', 'y']
    english_indicators = ['the', 'of', 'and', 'for', 'with', 'your', 'you', 'to']
    
    for i, line in enumerate(lines[:50]):  # Check first 50 lines
        line_lower = line.lower()
        has_spanish = any(f' {word} ' in f' {line_lower} ' for word in spanish_indicators)
        has_english = any(f' {word} ' in f' {line_lower} ' for word in english_indicators)
        
        if has_spanish and has_english and len(line) > 10:
            mixed_lines.append(line[:80])
    
    if mixed_lines:
        print(f"   Found {len(mixed_lines)} mixed lines:")
        for line in mixed_lines[:5]:
            print(f"      '{line}'")
    else:
        print("   No obvious mixed-language lines")
    
    doc.close()
    
    print("\n" + "="*80)
    print("SUMMARY OF ISSUES:")
    print(f"  - Untranslated English words: {len(found_english)}")
    print(f"  - Containers with issues: Multiple")
    print(f"  - Mixed language lines: {len(mixed_lines)}")
    print("="*80)

if __name__ == "__main__":
    analyze_translation_issues()
