"""QA: filled document must follow the official template pattern and PDF numbers."""

from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader

ROOT = Path(r"C:\Users\user\IAI_Credit_Default")
TEMPLATE = ROOT / "ESSAYS_TEMPLATE_BSBI_UCA.docx"
FILLED = ROOT / "Zaeem_Uz_Zafar_IAI_BSBI_Template_Filled.docx"
PDF = Path(r"C:\Users\user\Downloads\Zaeem_Uz_Zafar_IAI_Assignment_Revised.pdf")
JSON = ROOT / "outputs" / "results.json"


def para_map(doc: Document) -> dict[str, object]:
    out = {}
    for p in doc.paragraphs:
        t = p.text.replace("\x01", "").strip()
        if t:
            out[t] = p
    return out


def main():
    fails = []
    warns = []
    t = Document(str(TEMPLATE))
    f = Document(str(FILLED))
    R = json.loads(JSON.read_text(encoding="utf-8"))
    pdf_text = "\n".join((p.extract_text() or "") for p in PdfReader(str(PDF)).pages)
    filled_text = "\n".join(p.text for p in f.paragraphs)

    # 1) Template cover labels still present with green 16pt bold
    for label in ["Essay / Assignment Title:", "Programme title:", "Name:", "Year:"]:
        hits = [p for p in f.paragraphs if p.text.strip() == label]
        if not hits:
            fails.append(f"missing cover label {label!r}")
            continue
        r = hits[0].runs[0]
        if r.bold is not True:
            fails.append(f"{label} not bold")
        if str(r.font.color.rgb) != "538135":
            fails.append(f"{label} colour {r.font.color.rgb} != 538135")
        if r.font.size is None or r.font.size.pt != 16:
            fails.append(f"{label} size {r.font.size} != 16pt")

    # 2) Cover values filled
    for val in [
        "Predictive Modelling Using Machine Learning",
        "Zaeem Uz Zafar",
        "2026",
    ]:
        if val not in filled_text:
            fails.append(f"missing cover value {val!r}")

    # 3) Exact ethics wording from template
    ethics = (
        "I honestly declare that this dissertation is entirely my own work and none of its part has been copied from printed or electronic sources, translated from foreign sources and reproduced from essays of other researchers or students. Wherever I have been based on ideas or other people texts I clearly declare it through the good use of references following academic ethics."
    )
    if ethics not in filled_text:
        fails.append("ethics declaration wording does not match template")
    ethics_heads = [
        p
        for p in f.paragraphs
        if p.text.strip() == "Statement of compliance with academic ethics and the avoidance of plagiarism"
        and p.alignment is not None
        and int(p.alignment) == 1
    ]
    if not ethics_heads:
        fails.append("centred ethics heading missing")
    else:
        r = ethics_heads[0].runs[0]
        if r.bold is not True or r.font.size is None or r.font.size.pt != 14:
            fails.append(f"ethics heading font {r.bold} {r.font.size}")

    # 4) Heading 1 sequence from template (CHAPTER THREE extra is allowed)
    h1 = [p.text.strip() for p in f.paragraphs if p.style.name == "Heading 1"]
    required = [
        "CONTENTS",
        "INTRODUCTION",
        "CHAPTER ONE (the number of Chapters could be more depending on the content)",
        "CHAPTER TWO",
        "CONCLUDING REMARKS",
        "BIBLIOGRAPHY",
        "APPENDIX (if necessary)",
    ]
    for name in required:
        if name not in h1:
            fails.append(f"Heading 1 missing: {name}")

    # 5) Margins / page size
    ts, fs = t.sections[0], f.sections[0]
    if round(fs.left_margin.inches, 2) != round(ts.left_margin.inches, 2):
        fails.append("left margin differs from template")
    if round(fs.page_width.inches, 2) != round(ts.page_width.inches, 2):
        fails.append("page width differs from template")

    # 6) Data vs JSON (source of PDF tables)
    m = R["baseline_metrics"]
    rf = R["rf_tuning"]["test_metrics_after"]
    xgb = R["tuning"]["test_metrics_after"]
    table3 = {row.cells[0].text.strip(): [c.text.strip() for c in row.cells[1:]] for row in f.tables[2].rows[1:]}

    def chk(name, key, val):
        got = table3.get(name)
        if not got:
            fails.append(f"table3 missing {name}")
            return
        idx = {"accuracy": 0, "precision": 1, "recall": 2, "f1": 3, "roc_auc": 4}[key]
        exp = f"{val:.3f}"
        if got[idx] != exp:
            fails.append(f"{name} {key} {got[idx]} != {exp}")

    chk("Random Forest (default)", "roc_auc", m["Random Forest"]["roc_auc"])
    chk("Random Forest (default)", "accuracy", m["Random Forest"]["accuracy"])
    chk("Random Forest (tuned)", "recall", rf["recall"])
    chk("Random Forest (tuned)", "f1", rf["f1"])
    chk("XGBoost (tuned)", "recall", xgb["recall"])
    chk("XGBoost (tuned)", "roc_auc", xgb["roc_auc"])

    # 7) Key facts in both PDF and filled docx
    facts = [
        "34,788",
        "28,132",
        "6,656",
        "19.1%",
        "80.9%",
        "0.874",
        "0.533",
        "0.570",
        "0.791",
        "0.969",
        "10,491",
        "27,830",
        "6,958",
        "PAY_0",
        "risk_leak",
        "Yeh and Lien (2009)",
    ]
    for fact in facts:
        if fact not in filled_text:
            fails.append(f"filled docx missing fact {fact}")
        if fact not in pdf_text:
            warns.append(f"PDF extract missing {fact} (may be split across lines)")

    imgs = sum(1 for rel in f.part.rels.values() if "image" in rel.reltype)
    if imgs < 12:
        fails.append(f"only {imgs} images, expected >= 12")
    if len(f.tables) != 3:
        fails.append(f"{len(f.tables)} tables, expected 3")

    wc = re.search(r"Word count \(Introduction to Concluding Remarks\): (\d+) words", filled_text)
    if not wc:
        fails.append("word count line missing")
    else:
        n = int(wc.group(1))
        if not (1000 <= n <= 1500):
            fails.append(f"word count {n} outside 1000-1500")

    print("Heading 1 list:")
    for h in h1:
        print(" -", h)
    print("images", imgs, "tables", len(f.tables))
    print("FAILS", len(fails))
    for x in fails:
        print("  FAIL:", x)
    print("WARNS", len(warns))
    for x in warns:
        print("  WARN:", x)
    if fails:
        raise SystemExit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
