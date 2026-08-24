"""Fill the official BSBI/UCA essays template with the assignment (text, tables, figures).

Starts from ESSAYS_TEMPLATE_BSBI_UCA.docx (converted from ESSAYS_TEMPLATE BSBI UCA.doc).
Does not rebuild a new layout.
"""

from __future__ import annotations

import json
import re
import shutil
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt, RGBColor, Cm, Emu
from docx.table import Table
from docx.text.paragraph import Paragraph

ROOT = Path(r"C:\Users\user\IAI_Credit_Default")
TEMPLATE = ROOT / "ESSAYS_TEMPLATE_BSBI_UCA.docx"
SRC_DOC = Path(r"C:\Users\user\Downloads\ESSAYS_TEMPLATE BSBI UCA.doc")
FIG = ROOT / "figures"
OUT_JSON = ROOT / "outputs" / "results.json"
FILLED = ROOT / "Zaeem_Uz_Zafar_IAI_BSBI_Template_Filled.docx"
DOWNLOADS = Path(r"C:\Users\user\Downloads")
NAVY = "1B365D"
GREEN = RGBColor(0x53, 0x81, 0x35)

with open(OUT_JSON, encoding="utf-8") as f:
    R = json.load(f)

BODY_WORDS: list[str] = []


def fmt(x, nd=3):
    return f"{x:.{nd}f}"


def set_run_font(run, size=11, bold=False, italic=False, color=None, name="Calibri"):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def insert_paragraph_after(paragraph: Paragraph) -> Paragraph:
    """Insert a new paragraph after `paragraph`, copying its paragraph properties."""
    new_p = deepcopy(paragraph._p)
    for child in list(new_p):
        if child.tag != qn("w:pPr"):
            new_p.remove(child)
    paragraph._p.addnext(new_p)
    return Paragraph(new_p, paragraph._parent)


def shade_cell(cell, hex_color: str):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def set_cell_border(cell):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "C5CDD6")
        tcBorders.append(el)
    tcPr.append(tcBorders)


class Filler:
    def __init__(self, doc: Document):
        self.doc = doc
        self.cursor = None

    def find(self, text: str) -> Paragraph:
        for p in self.doc.paragraphs:
            if p.text.replace("\x01", "").strip() == text:
                return p
        raise KeyError(text)

    def find_startswith(self, text: str) -> Paragraph:
        for p in self.doc.paragraphs:
            if p.text.replace("\x01", "").strip().startswith(text):
                return p
        raise KeyError(text)

    def fill_next_empty(self, after: Paragraph, text: str, size=14, bold=False):
        nxt = after._p.getnext()
        while nxt is not None and nxt.tag == qn("w:p"):
            para = Paragraph(nxt, after._parent)
            if not para.text.strip():
                run = para.add_run(text)
                set_run_font(run, size=size, bold=bold)
                return para
            nxt = nxt.getnext()
        p = insert_paragraph_after(after)
        run = p.add_run(text)
        set_run_font(run, size=size, bold=bold)
        return p

    def start(self, heading: Paragraph):
        self.cursor = heading

    def p(self, text: str, *, count=True, justify=True, size=11, bold=False, italic=False, center=False, style=None):
        self.cursor = insert_paragraph_after(self.cursor)
        self.cursor.style = self.doc.styles["Normal"]
        if style:
            self.cursor.style = style
        pf = self.cursor.paragraph_format
        pf.space_after = Pt(8)
        pf.space_before = Pt(0)
        pf.line_spacing = 1.5
        if center:
            self.cursor.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif justify:
            self.cursor.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = self.cursor.add_run(text)
        set_run_font(run, size=size, bold=bold, italic=italic)
        if count:
            BODY_WORDS.extend(re.findall(r"[A-Za-z0-9’'-]+", text))
        return self.cursor

    def h2(self, text: str):
        self.cursor = insert_paragraph_after(self.cursor)
        try:
            self.cursor.style = self.doc.styles["Heading 2"]
        except KeyError:
            pass
        pf = self.cursor.paragraph_format
        pf.space_before = Pt(12)
        pf.space_after = Pt(6)
        run = self.cursor.add_run(text)
        set_run_font(run, name="Calibri Light", size=14, bold=True, color=GREEN)
        return self.cursor

    def h1_new(self, text: str):
        """Insert an extra Heading 1 (template allows more chapters)."""
        self.cursor = insert_paragraph_after(self.cursor)
        self.cursor.style = self.doc.styles["Heading 1"]
        run = self.cursor.add_run(text)
        set_run_font(run, name="Calibri Light", size=16, bold=True)
        return self.cursor

    def picture(self, filename: str, cap: str, width=6.1):
        self.cursor = insert_paragraph_after(self.cursor)
        self.cursor.style = self.doc.styles["Normal"]
        self.cursor.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.cursor.paragraph_format.space_before = Pt(6)
        self.cursor.paragraph_format.space_after = Pt(2)
        run = self.cursor.add_run()
        run.add_picture(str(FIG / filename), width=Inches(width))
        self.p(cap, count=False, justify=False, center=True, size=10, italic=True)

    def table(self, headers, rows, caption=None):
        tbl = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        for i, h in enumerate(headers):
            cell = tbl.rows[0].cells[i]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(h)
            set_run_font(r, size=9, bold=True, color=RGBColor(255, 255, 255))
            shade_cell(cell, NAVY)
            set_cell_border(cell)
        for ri, row in enumerate(rows):
            for ci, val in enumerate(row):
                cell = tbl.rows[ri + 1].cells[ci]
                cell.text = ""
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(str(val))
                set_run_font(r, size=9)
                if ri % 2 == 1:
                    shade_cell(cell, "F4F7FA")
                set_cell_border(cell)
        # Move table from end of document to after cursor
        self.cursor._p.addnext(tbl._tbl)
        # caption after table
        cap = insert_paragraph_after(Paragraph(tbl._tbl.getnext() if False else self.cursor._p, self.cursor._parent) if False else self.cursor)
        # After moving, cursor still points to previous paragraph; table is next.
        # Set cursor to a new caption paragraph after the table element.
        dummy = insert_paragraph_after(self.cursor)
        # dummy is between cursor and table because addnext on cursor puts dummy after cursor, pushing table?
        # Order after addnext(tbl): cursor -> table.
        # Then insert_paragraph_after(cursor): cursor -> dummy -> table. That's wrong.
        # So: after moving table, create caption after table XML.
        dummy._p.getparent().remove(dummy._p)
        cap_p_elm = deepcopy(self.cursor._p)
        for child in list(cap_p_elm):
            if child.tag != qn("w:pPr"):
                cap_p_elm.remove(child)
        tbl._tbl.addnext(cap_p_elm)
        cap_para = Paragraph(cap_p_elm, self.cursor._parent)
        cap_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_para.paragraph_format.space_after = Pt(10)
        if caption:
            run = cap_para.add_run(caption)
            set_run_font(run, size=10, italic=True)
        self.cursor = cap_para
        return tbl

    def page_break(self):
        self.cursor = insert_paragraph_after(self.cursor)
        self.cursor.add_run().add_break()  # line break; use page break
        from docx.enum.text import WD_BREAK
        self.cursor.runs[0].add_break(WD_BREAK.PAGE) if False else None
        br = self.cursor._p.makeelement(qn("w:r"), {})
        # simpler:
        p = self.cursor
        p.clear() if hasattr(p, "clear") else None
        run = p.add_run()
        run.add_break(WD_BREAK.PAGE)


def set_paragraph_text(p: Paragraph, text: str, size=11, bold=False):
    for r in p.runs:
        r.text = ""
    if p.runs:
        p.runs[0].text = text
        set_run_font(p.runs[0], size=size, bold=bold)
    else:
        run = p.add_run(text)
        set_run_font(run, size=size, bold=bold)


def build():
    shutil.copy2(TEMPLATE, FILLED)
    # Keep a copy of the original .doc beside the filled file
    if SRC_DOC.exists():
        shutil.copy2(SRC_DOC, ROOT / "ESSAYS_TEMPLATE BSBI UCA.doc")

    doc = Document(str(FILLED))
    f = Filler(doc)
    m = R["baseline_metrics"]
    xgb_t = R["tuning"]["test_metrics_after"]
    rf_t = R["rf_tuning"]["test_metrics_after"]
    desc = R["descriptive"]
    miss = R["missing_counts"]

    # ----- COVER (fill template blanks, keep labels) -----
    title_lab = f.find("Essay / Assignment Title:")
    f.fill_next_empty(title_lab, "Predictive Modelling Using Machine Learning", size=14, bold=False)

    prog_lab = f.find("Programme title:")
    f.fill_next_empty(prog_lab, "MSc in Artificial Intelligence — Introduction to Artificial Intelligence", size=14)

    name_lab = f.find("Name:")
    f.fill_next_empty(name_lab, "Zaeem Uz Zafar", size=14)

    year_lab = f.find("Year:")
    f.fill_next_empty(year_lab, "2026", size=14)

    # ----- CONTENTS -----
    contents = f.find("CONTENTS")
    f.start(contents)
    toc = [
        "Statement of compliance with academic ethics and the avoidance of plagiarism",
        "Introduction",
        "Chapter One — Literature review and exploratory data analysis",
        "Chapter Two — Data preparation and model training",
        "Chapter Three — Model evaluation, tuning and interpretation",
        "Concluding remarks",
        "Bibliography",
        "Appendix",
    ]
    for line in toc:
        f.p(line, count=False, justify=False, size=12)

    # ----- ETHICS: keep template wording; fill name/date; add AI note -----
    expl = f.find_startswith("(In the case that is proved")
    f.start(expl)
    f.p(
        "Where the use of AI tools is permitted, I confirm that I have followed tutor guidance and cited in accordance with the UCA Harvard Referencing Standard. Cursor (2026) was used to assist with Python pipeline drafting, figure generation and editorial formatting. I checked the modelling choices, the leakage interpretation, the metrics and this write-up before submitting.",
        count=False,
    )

    for p in doc.paragraphs:
        raw = p.text.replace("\x01", "")
        if raw.strip().startswith("................................................................"):
            set_paragraph_text(p, "ZAEEM UZ ZAFAR", size=14, bold=True)
        if raw.strip().startswith("Date:"):
            set_paragraph_text(p, "Date: 24/08/2026", size=11)

    # ----- INTRODUCTION -----
    intro = f.find("INTRODUCTION")
    f.start(intro)
    f.p(
        "If a customer does not pay a card bill, the issuer takes the loss. Yeh and Lien (2009) treated this as something you can estimate from account data. I used the assignment file of 34,788 clients and 30 columns, with default.payment.next.month as the label. I looked at the distributions first, cleaned the file, trained six classifiers on an 80/20 split, then tuned the stronger ones and used SHAP to see which variables were moving the prediction (Lundberg and Lee, 2017)."
    )
    f.p(
        "Chapter One is the reading plus the exploratory plots. Chapter Two is how I prepared the data and fitted the models. Chapter Three is the test scores. The last section is what I would change if I ran the experiment again."
    )
    f.p("Word count (Introduction to Concluding Remarks): WORDCOUNT_PLACEHOLDER", count=False, bold=True, justify=False)

    # ----- CHAPTER ONE -----
    # Keep the official CHAPTER ONE heading text from the template.
    ch1 = f.find_startswith("CHAPTER ONE")
    f.start(ch1)
    f.h2("Literature review")
    f.p(
        "I started with Yeh and Lien (2009). They compared several methods on the original UCI credit-card set and argued that a probability is more useful than a hard 0/1, because expected loss needs that probability. Later comparisons usually put forests and boosting ahead of a single tree, and often ahead of logistic regression (Breiman, 2001; Brown and Mues, 2012; Lessmann et al., 2015). I used XGBoost as the boosting method (Chen and Guestrin, 2016; Addo, Guegan and Hassani, 2018). Defaults are the smaller class, so I report recall, F1 and AUC as well as accuracy (He and Garcia, 2009). SHAP and LIME are two ways to explain a score (Lundberg and Lee, 2017; Ribeiro, Singh and Guestrin, 2016). Kaufman et al. (2012) warn that a column built from the label will look brilliant on a test set and then fail. This file names one: risk_leak. I also checked SEX, EDUCATION and MARRIAGE because old labels can carry demographic bias (Barocas and Selbst, 2016)."
    )
    f.h2("Exploratory data analysis")
    f.p(
        "The label is lopsided. 28,132 clients did not default (80.9%) and 6,656 did (19.1%), about 4.23 to 1 (Figure 1). A dummy rule that always says “no default” would already score 80.9% accuracy and catch nobody. I therefore kept precision, recall, F1 and AUC alongside accuracy (He and Garcia, 2009)."
    )
    f.picture("fig01_class_imbalance.png", "Figure 1. Class distribution of default.payment.next.month (n = 34,788).")
    f.p(
        "Table 1 has the numeric fields the brief asked for. LIMIT_BAL is pulled to the right (mean NT$184,669, median 140,000), so LIMIT_BAL_LOG (mean 11.70) is easier to look at. Most ages sit in the mid-thirties (mean 35.5, range 21–79). BILL_AMT_SUM has a long tail and can go negative. In Figure 3 the limit boxes are only a little lower for defaulters, but risk_leak jumps a lot. That already looks like a leak."
    )
    f.table(
        ["Feature", "Mean", "Median", "SD", "Min", "Max"],
        [
            ["LIMIT_BAL (NT$)", f"{desc['LIMIT_BAL']['mean']:,.0f}", f"{desc['LIMIT_BAL']['median']:,.0f}", f"{desc['LIMIT_BAL']['std']:,.0f}", f"{desc['LIMIT_BAL']['min']:,.0f}", f"{desc['LIMIT_BAL']['max']:,.0f}"],
            ["AGE (years)", fmt(desc["AGE"]["mean"]), f"{desc['AGE']['median']:.0f}", fmt(desc["AGE"]["std"]), f"{desc['AGE']['min']:.0f}", f"{desc['AGE']['max']:.0f}"],
            ["BILL_AMT_SUM", f"{desc['BILL_AMT_SUM']['mean']:,.0f}", f"{desc['BILL_AMT_SUM']['median']:,.0f}", f"{desc['BILL_AMT_SUM']['std']:,.0f}", f"{desc['BILL_AMT_SUM']['min']:,.0f}", f"{desc['BILL_AMT_SUM']['max']:,.0f}"],
            ["LIMIT_BAL_LOG", fmt(desc["LIMIT_BAL_LOG"]["mean"]), fmt(desc["LIMIT_BAL_LOG"]["median"]), fmt(desc["LIMIT_BAL_LOG"]["std"]), fmt(desc["LIMIT_BAL_LOG"]["min"]), fmt(desc["LIMIT_BAL_LOG"]["max"])],
            ["risk_leak", fmt(desc["risk_leak"]["mean"]), fmt(desc["risk_leak"]["median"]), fmt(desc["risk_leak"]["std"]), fmt(desc["risk_leak"]["min"]), fmt(desc["risk_leak"]["max"])],
        ],
        caption="Table 1. Descriptive statistics for key numerical features after I repaired the types.",
    )
    f.picture("fig02_histograms.png", "Figure 2. Histograms of LIMIT_BAL, AGE, BILL_AMT_SUM, LIMIT_BAL_LOG and risk_leak.")
    f.picture("fig03_boxplots.png", "Figure 3. Box plots of the same fields, split by later default.")
    f.p(
        "Figure 4 is the demographic picture. Men defaulted more than women (21.0% against 18.1%). University and high-school groups were higher than graduates (20.7% and 21.8% against 16.4%). Married clients were a little higher than single clients (20.4% against 18.0%). RISK_RATING cut much more cleanly: 11.8%, 44.4% and 68.1%. Cities wander but none dominate (Figure 7). If PAY_0 is 2 or worse, default is 65% or more; if it is 0, about 11% (Figure 5). Correlations with the label: risk_leak 0.97, RISK_RATING 0.36, PAY_0 0.31. LIMIT_BAL_LOG is weakly protective (−0.16). BILL_AMT_SUM is almost flat (Figure 6)."
    )
    f.picture("fig04_categorical_default_rates.png", "Figure 4. Default rate by SEX, EDUCATION, MARRIAGE and RISK_RATING.")
    f.picture("fig05_pay0_default_rate.png", "Figure 5. Default rate by September repayment status (PAY_0).")
    f.picture("fig06_correlation_heatmap.png", "Figure 6. Pearson correlations among the key numeric fields and the label.")
    f.picture("fig07_city_default_rates.png", "Figure 7. Default rate across the 50 anonymised city labels.")

    # ----- CHAPTER TWO -----
    ch2 = f.find("CHAPTER TWO")
    f.start(ch2)
    f.h2("Data preparation and model training")
    f.p(
        "When I opened Credit_Card.csv it was semicolon-separated. LIMIT_BAL_LOG and some risk_leak cells had extra dots, as in 11.695.255.355.062.700. I rebuilt the log as ln(LIMIT_BAL) and BILL_AMT_SUM as the six-month bill total, and put the broken risk_leak strings back into about −0.39 to 1.40. After that, risk_leak had mean 0.192 — the default rate — and correlation 0.969 with the label. Five models then hit AUC 1.00, so I dropped that column from Chapter Three (Kaufman et al., 2012). I kept RISK_RATING, but I treat it as a band that may already contain someone’s judgement."
    )
    f.p(
        "Gaps sit in LIMIT_BAL, SEX, EDUCATION, MARRIAGE, AGE, PAY_AMT1 and PAY_AMT2 (about 1,710–1,770 cells each) and touch 10,491 rows (30.2%). Dropping them would waste almost a third of the file, so I used median for the skewed numbers and the mode for categories, both fit on the training fold only (Pedregosa et al., 2011). EDUCATION 0, 5 and 6 went into 4, and MARRIAGE 0 into 3 (Yeh and Lien, 2009). Categories were one-hot encoded. Numeric columns, including PAY_*, were scaled so the linear models and k-NN were not dominated by bill size."
    )
    f.table(
        ["Column", "Missing cells", "Share", "Handling", "Why"],
        [
            ["LIMIT_BAL / LOG", str(miss["LIMIT_BAL"]), "4.9%", "Median, then rebuild log", "Skewed; log comes from the limit"],
            ["AGE", str(miss["AGE"]), "5.0%", "Median", "Mild skew"],
            ["PAY_AMT1, PAY_AMT2", f"{miss['PAY_AMT1']}, {miss['PAY_AMT2']}", "5.0%", "Median", "Many zeros; long tail"],
            ["SEX, EDUCATION, MARRIAGE", f"{miss['SEX']} / {miss['EDUCATION']} / {miss['MARRIAGE']}", "5.0%", "Mode, then one-hot", "Nominal codes; keep the rows"],
        ],
        caption="Table 2. Missing values and what I did. Imputers saw training data only.",
    )
    f.p(
        "A check: ln(20,000) is about 9.90, which matches LIMIT_BAL_LOG on complete rows. I stored SEX as a string so 1 and 2 were not treated as a scale. No rows were deleted."
    )
    f.p(
        "I used a stratified 80/20 split (27,830 / 6,958) so both folds kept the 19.1% default rate. Six models were trained with library defaults and no class weights (Appendix A): logistic regression, linear SVM (LinearSVC with Platt scaling), an unpruned tree, random forest, k-NN and XGBoost. I skipped a kernel SVM because 27,830 rows plus 50 city dummies would have been too slow. The linear models are the usual baselines (Lessmann et al., 2015). Forests and XGBoost can pick up interactions (Breiman, 2001; Chen and Guestrin, 2016). I left imbalance unadjusted at this stage so I could see what class weights did later."
    )

    # Extra chapter allowed by the template note
    f.h1_new("CHAPTER THREE")
    f.h2("Model evaluation, tuning and interpretation")
    f.p(
        "If I leave risk_leak in, five models look perfect on the test set (k-NN still reaches AUC 0.996). That is not a win. It is the label leaking through. Table 3 is the run without that column. Precision, recall and F1 are for the default class at a 0.5 cut-off."
    )
    f.table(
        ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
        [
            ["Logistic Regression", fmt(m["Logistic Regression"]["accuracy"]), fmt(m["Logistic Regression"]["precision"]), fmt(m["Logistic Regression"]["recall"]), fmt(m["Logistic Regression"]["f1"]), fmt(m["Logistic Regression"]["roc_auc"])],
            ["Linear SVM", fmt(m["Linear SVM"]["accuracy"]), fmt(m["Linear SVM"]["precision"]), fmt(m["Linear SVM"]["recall"]), fmt(m["Linear SVM"]["f1"]), fmt(m["Linear SVM"]["roc_auc"])],
            ["Decision Tree", fmt(m["Decision Tree"]["accuracy"]), fmt(m["Decision Tree"]["precision"]), fmt(m["Decision Tree"]["recall"]), fmt(m["Decision Tree"]["f1"]), fmt(m["Decision Tree"]["roc_auc"])],
            ["Random Forest (default)", fmt(m["Random Forest"]["accuracy"]), fmt(m["Random Forest"]["precision"]), fmt(m["Random Forest"]["recall"]), fmt(m["Random Forest"]["f1"]), fmt(m["Random Forest"]["roc_auc"])],
            ["K-Nearest Neighbors", fmt(m["K-Nearest Neighbors"]["accuracy"]), fmt(m["K-Nearest Neighbors"]["precision"]), fmt(m["K-Nearest Neighbors"]["recall"]), fmt(m["K-Nearest Neighbors"]["f1"]), fmt(m["K-Nearest Neighbors"]["roc_auc"])],
            ["XGBoost (default)", fmt(m["XGBoost"]["accuracy"]), fmt(m["XGBoost"]["precision"]), fmt(m["XGBoost"]["recall"]), fmt(m["XGBoost"]["f1"]), fmt(m["XGBoost"]["roc_auc"])],
            ["XGBoost (tuned)", fmt(xgb_t["accuracy"]), fmt(xgb_t["precision"]), fmt(xgb_t["recall"]), fmt(xgb_t["f1"]), fmt(xgb_t["roc_auc"])],
            ["Random Forest (tuned)", fmt(rf_t["accuracy"]), fmt(rf_t["precision"]), fmt(rf_t["recall"]), fmt(rf_t["f1"]), fmt(rf_t["roc_auc"])],
        ],
        caption="Table 3. Test metrics after removing risk_leak (threshold 0.5).",
    )
    f.picture("fig08_confusion_matrices.png", "Figure 8. Confusion matrices for the six default-hyperparameter models (no risk_leak).")
    f.picture("fig09_roc_curves.png", "Figure 9. ROC curves on the held-out test set, risk_leak removed.")
    f.p(
        "The default random forest separated the classes best (AUC 0.874, accuracy 0.859, precision 0.815) but only caught 34.1% of defaulters. The linear models sat around AUC 0.75 with recall near 0.25. The unpruned tree overfit (AUC 0.667). At 0.5, many defaults slip through (Figure 8). The forest stays above the other ROC curves (Figure 9)."
    )
    f.p(
        "I then ran RandomizedSearchCV. For XGBoost the search picked 250 trees, depth 3, learning rate 0.05 and scale_pos_weight = 2. Test AUC barely moved (0.791), but recall went from 0.336 to 0.461 and F1 from 0.459 to 0.517. For the forest it picked 600 trees, min_samples_leaf = 2 and class_weight = 'balanced'. AUC dropped to 0.841 against the default forest, but recall rose to 0.533 and F1 to 0.570 (Figure 10). If a missed default costs more than an extra review — which it usually does — I would take the tuned forest even though the untuned one has the nicer AUC."
    )
    f.picture("fig10_tuning_comparison.png", "Figure 10. Default random forest versus tuned random forest versus tuned XGBoost.")
    f.p(
        "SHAP on the tuned XGBoost, still without risk_leak, puts PAY_0 at the top (Figures 11 and 12). Late status pushes the predicted default probability up, which matches Figure 5. The dummy for RISK_RATING = 1 pulls the prediction down. A higher LIMIT_BAL also pulls it down. BILL_AMT_SUM and the PAY_AMT fields are weaker and mixed, so how much someone has billed is less informative than whether they are already late. The city dummies do not show up in the top list. That is the same story Yeh and Lien (2009) told: recent repayment behaviour beats demographics."
    )
    f.picture("fig11_shap_summary.png", "Figure 11. SHAP summary, tuned XGBoost without risk_leak (800 test cases).")
    f.picture("fig12_shap_bar.png", "Figure 12. Mean |SHAP| for the same model.")

    # ----- CONCLUDING REMARKS -----
    conc = f.find("CONCLUDING REMARKS")
    f.start(conc)
    f.h2("What I found")
    f.p(
        "Once the leak is gone, the tree ensembles beat the linear models and k-NN, which is what Lessmann et al. (2015) would lead you to expect. The default forest is best on AUC (0.874). The class-weighted tuned forest is best on F1 (0.570) and recall (0.533). The perfect scores with risk_leak still in the matrix are just contamination (Kaufman et al., 2012). SHAP then says PAY_0, the internal risk band and the credit limit do most of the work. BILL_AMT_SUM is secondary."
    )
    f.h2("Limitations")
    f.p(
        "Median and mode imputation assume a blank cell is not itself a warning. 30.2% of rows are incomplete, so a missingness flag might change the fit. RISK_RATING may already contain an underwriter’s view. Men and high-school clients defaulted more often here; if SEX or EDUCATION stay in a live model, that gap can be copied (Barocas and Selbst, 2016). The accounts are from Taiwan in 2005, and a few LIMIT_BAL values of NT$5.6 million look like file artefacts."
    )
    f.h2("What I would do next")
    f.p(
        "Three changes follow from what I saw. First, keep risk_leak out of any model I would deploy, and check whether RISK_RATING is circular with the label. That is the only honest response to the AUC = 1.00 run. Second, stop using 0.5 as a business rule; move the cut-off with cost, and compare SMOTE with the class_weight setting that already lifted recall from 0.341 to 0.533. Third, train a version without SEX and EDUCATION and report equalised-odds gaps before anyone uses the scores (Figure 4)."
    )

    # ----- BIBLIOGRAPHY -----
    bib = f.find("BIBLIOGRAPHY")
    f.start(bib)
    refs = [
        "Addo, P.M., Guegan, D. and Hassani, B. (2018) ‘Credit risk analysis using machine and deep learning models’, Risks, 6(2), p. 38.",
        "Barocas, S. and Selbst, A.D. (2016) ‘Big data’s disparate impact’, California Law Review, 104(3), pp. 671–732.",
        "Breiman, L. (2001) ‘Random forests’, Machine Learning, 45(1), pp. 5–32.",
        "Brown, I. and Mues, C. (2012) ‘An experimental comparison of classification algorithms for imbalanced credit scoring data sets’, Expert Systems with Applications, 39(3), pp. 3446–3453.",
        "Chen, T. and Guestrin, C. (2016) ‘XGBoost: A scalable tree boosting system’, in Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining. New York: ACM, pp. 785–794.",
        "Cursor (2026) Cursor AI coding assistant. Available at: https://cursor.com (Accessed: 24 August 2026).",
        "He, H. and Garcia, E.A. (2009) ‘Learning from imbalanced data’, IEEE Transactions on Knowledge and Data Engineering, 21(9), pp. 1263–1284.",
        "Kaufman, S., Rosset, S., Perlich, C. and Stitelman, O. (2012) ‘Leakage in data mining: Formulation, detection, and avoidance’, ACM Transactions on Knowledge Discovery from Data, 6(4), pp. 1–21.",
        "Lessmann, S., Baesens, B., Seow, H.V. and Thomas, L.C. (2015) ‘Benchmarking state-of-the-art classification algorithms for credit scoring: An update of research’, European Journal of Operational Research, 247(1), pp. 124–136.",
        "Lundberg, S.M. and Lee, S.I. (2017) ‘A unified approach to interpreting model predictions’, in Advances in Neural Information Processing Systems 30. Curran Associates, pp. 4765–4774.",
        "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M. and Duchesnay, É. (2011) ‘Scikit-learn: Machine learning in Python’, Journal of Machine Learning Research, 12, pp. 2825–2830.",
        "Ribeiro, M.T., Singh, S. and Guestrin, C. (2016) ‘“Why should I trust you?” Explaining the predictions of any classifier’, in Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining. New York: ACM, pp. 1135–1144.",
        "Yeh, I.C. and Lien, C.H. (2009) ‘The comparisons of data mining techniques for the predictive accuracy of probability of default of credit card clients’, Expert Systems with Applications, 36(2), pp. 2473–2480.",
    ]
    for ref in refs:
        para = f.p(ref, count=False, justify=True, size=11)
        para.paragraph_format.left_indent = Cm(1.0)
        para.paragraph_format.first_line_indent = Cm(-1.0)

    # ----- APPENDIX -----
    app = f.find_startswith("APPENDIX")
    f.start(app)
    f.h2("Appendix A. Default hyperparameters (recorded before tuning)")
    f.p(
        "Logistic regression: C = 1.0, penalty = L2, solver = lbfgs, max_iter = 1,000, class_weight = None. Linear SVM: LinearSVC, C = 1.0, loss = squared_hinge, max_iter = 4,000, dual = auto, probabilities via CalibratedClassifierCV (cv = 3, sigmoid). Decision tree: criterion = gini, max_depth = None, min_samples_split = 2, min_samples_leaf = 1. Random forest: n_estimators = 100, max_depth = None, min_samples_split = 2, max_features = sqrt, class_weight = None. k-NN: n_neighbors = 5, weights = uniform, metric = Minkowski, p = 2. XGBoost: n_estimators = 100, max_depth = 6, learning_rate = 0.3, subsample = 1.0, colsample_bytree = 1.0, objective = binary:logistic, tree_method = hist. Random state = 42 throughout.",
        count=False,
    )
    f.h2("Appendix B. Replication notes")
    f.p(
        "Place Credit_Card.csv next to credit_default_analysis.py and noleak_evaluation.py, then run them in that order. Imputation and scaling sit inside a sklearn ColumnTransformer, so they are fit on training data only. The numbers in this report exclude risk_leak. Python 3.13, scikit-learn 1.9, XGBoost 3.4, SHAP 0.52. Figures 1–12 are embedded in the chapters above.",
        count=False,
    )
    f.h2("Appendix C. Embedded figures (attachments)")
    f.p(
        "The following plots were generated from Credit_Card.csv and are inserted in the body. They are also listed here so the file keeps a complete attachment set inside this template.",
        count=False,
    )
    for name, cap in [
        ("fig01_class_imbalance.png", "Attachment C1. Class imbalance."),
        ("fig08_confusion_matrices.png", "Attachment C2. Confusion matrices (no risk_leak)."),
        ("fig09_roc_curves.png", "Attachment C3. ROC curves (no risk_leak)."),
        ("fig11_shap_summary.png", "Attachment C4. SHAP summary."),
    ]:
        f.picture(name, cap)

    n_words = len(BODY_WORDS)
    for p in doc.paragraphs:
        for run in p.runs:
            if run.text and "WORDCOUNT_PLACEHOLDER" in run.text:
                run.text = run.text.replace("WORDCOUNT_PLACEHOLDER", f"{n_words} words")

    doc.save(str(FILLED))
    dst = DOWNLOADS / FILLED.name
    try:
        shutil.copy2(FILLED, dst)
        copied = dst
    except PermissionError:
        copied = DOWNLOADS / "Zaeem_Uz_Zafar_IAI_BSBI_Template_Filled_v2.docx"
        shutil.copy2(FILLED, copied)
    print("WORDCOUNT", n_words)
    print("WROTE", FILLED)
    print("COPIED", copied)
    print("TABLES", len(doc.tables))
    print("INLINE", sum(len(p.runs) for p in doc.paragraphs))


if __name__ == "__main__":
    build()
