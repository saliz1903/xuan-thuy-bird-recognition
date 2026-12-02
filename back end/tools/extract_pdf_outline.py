from __future__ import annotations

import re
from pathlib import Path

from pypdf import PdfReader


def compact(text: str, limit: int = 260) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "…"


def main() -> None:
    pdf_path = Path(r"D:/Downloads/da2_1.pdf")
    if not pdf_path.exists():
        raise SystemExit(f"PDF not found: {pdf_path}")

    reader = PdfReader(str(pdf_path))
    print(f"PDF pages: {len(reader.pages)}")

    chapter_patterns = [
        r"CHƯƠNG\s*1",
        r"CHƯƠNG\s*2",
        r"CHƯƠNG\s*3",
        r"CHƯƠNG\s*4",
        r"CHƯƠNG\s*I{1,3}",
        r"CHƯƠNG\s*IV",
        r"CHUONG\s*1",
        r"CHUONG\s*2",
        r"CHUONG\s*3",
        r"CHUONG\s*4",
        r"Chương\s*1",
        r"Chương\s*2",
        r"Chương\s*3",
        r"Chương\s*4",
        r"Chương\s*I{1,3}",
        r"Chương\s*IV",
        r"Chuong\s*1",
        r"Chuong\s*2",
        r"Chuong\s*3",
        r"Chuong\s*4",
        r"Chuong\s*I{1,3}",
        r"Chuong\s*IV",
    ]

    hits: list[tuple[int, str, str]] = []
    keyword_hits: list[tuple[int, str, str]] = []
    keyword_patterns = [
        ("cai_dat", r"cài\s*đặt|cai\s*dat"),
        ("trien_khai", r"triển\s*khai|trien\s*khai"),
        ("deployment", r"deploy|deployment|production"),
        ("huong_dan", r"hướng\s*dẫn|huong\s*dan"),
    ]
    for page_index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        one_line = re.sub(r"\s+", " ", text)
        one_line_lower = one_line.lower()
        for pat in chapter_patterns:
            if re.search(pat, one_line):
                hits.append((page_index, pat, compact(text)))
                break

        for name, pat in keyword_patterns:
            if re.search(pat, one_line_lower):
                keyword_hits.append((page_index, name, compact(text)))
                break

    print("\nChapter markers found:")
    if not hits:
        print("- (none found via text extraction; PDF may be scanned images)")
    else:
        for page_index, pat, snippet in hits[:50]:
            print(f"- page {page_index}: {pat} | {snippet}")

    print("\nPreview first 2 pages:")
    for i in range(min(2, len(reader.pages))):
        text = reader.pages[i].extract_text() or ""
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        print(f"\n--- PAGE {i+1} ---\n{text[:1800]}")

    if len(reader.pages) >= 3:
        toc_text = reader.pages[2].extract_text() or ""
        toc_text = re.sub(r"\n{3,}", "\n\n", toc_text).strip()
        print("\n--- PAGE 3 (likely TOC) ---")
        print(toc_text[:3500])

    print("\nInstall/Deploy keyword hits (first 20):")
    if not keyword_hits:
        print("- (none found via text extraction)")
    else:
        for page_index, name, snippet in keyword_hits[:20]:
            print(f"- page {page_index}: {name} | {snippet}")


if __name__ == "__main__":
    main()
