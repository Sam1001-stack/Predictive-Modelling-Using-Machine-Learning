"""Build the IAI assignment in the official BSBI/UCA essays template format."""

from __future__ import annotations

import json
import re
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Inches, Pt, RGBColor
from docx.enum.table import WD_TABLE_ALIGNMENT

ROOT = Path(r"C:\Users\user\IAI_Credit_Default")
FIG = ROOT / "figures"
OUT = ROOT / "outputs"
DOCX = ROOT / "Zaeem_Uz_Zafar_IAI_Predictive_Modelling_Assignment.docx"
DOWNLOADS = Path(r"C:\Users\user\Downloads")

GREEN = RGBColor(0x53, 0x81, 0x35)
NAVY = RGBColor(0x1B, 0x36, 0x5D)
BLACK = RGBColor(0x00, 0x00, 0x00)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

with open(OUT / "results.json", encoding="utf-8") as f:
    R = json.load(f)

BODY_WORDS: list[str] = []


def set_run_font(run, name="Calibri", size=11, bold=False, italic=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def set_spacing(p, before=0, after=8, line=1.5, align=None):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if align is not None:
        p.alignment = align


def add_page_number(paragraph):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def shade_cell(cell, hex_color: str):
    tc = cell._tePr if hasattr(cell, "_tePr") else cell._tc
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


def prevent_row_split(row):
    tr = row._tr
    trPr = tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    trPr.append(cant)


class Builder:
    def __init__(self):
        self.doc = Document()
        sec = self.doc.sections[0]
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Inches(1)
        sec.bottom_margin = Inches(1)
        sec.left_margin = Inches(1)
        sec.right_margin = Inches(1)
        normal = self.doc.styles["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(11)
        normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        self._header_footer()

    def _header_footer(self):
        header = self.doc.sections[0].header
        header.is_linked_to_previous = False
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = hp.add_run("Berlin School of Business and Innovation  |  MSc in Artificial Intelligence")
        set_run_font(r, size=9, italic=True, color=GREEN)
        footer = self.doc.sections[0].footer
        footer.is_linked_to_previous = False
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = fp.add_run("Predictive Modelling Using Machine Learning   ·   Page ")
        set_run_font(r, size=9, color=NAVY)
        add_page_number(fp)
        r2 = fp.add_run("   ·   Zaeem Uz Zafar")
        set_run_font(r2, size=9, color=NAVY)

    def cover_label(self, label: str, value: str):
        p = self.doc.add_paragraph()
        set_spacing(p, before=6, after=2, line=1.15)
        r = p.add_run(label)
        set_run_font(r, size=16, bold=True, color=GREEN)
        p2 = self.doc.add_paragraph()
        set_spacing(p2, before=0, after=10, line=1.15)
        r2 = p2.add_run(value)
        set_run_font(r2, size=14, color=BLACK)

    def h1(self, text: str):
        p = self.doc.add_paragraph()
        set_spacing(p, before=18, after=10, line=1.15)
        r = p.add_run(text.upper())
        set_run_font(r, name="Calibri Light", size=16, bold=True, color=NAVY)
        # underline bar
        pPr = p._p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "12")
        bottom.set(qn("w:space"), "4")
        bottom.set(qn("w:color"), "538135")
        pBdr.append(bottom)
        pPr.append(pBdr)
        return p

    def h2(self, text: str):
        p = self.doc.add_paragraph()
        set_spacing(p, before=12, after=6, line=1.15)
        r = p.add_run(text)
        set_run_font(r, name="Calibri Light", size=14, bold=True, color=GREEN)
        return p

    def body(self, text: str, count=True):
        p = self.doc.add_paragraph()
        set_spacing(p, before=0, after=8, line=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        r = p.add_run(text)
        set_run_font(r, size=11)
        if count:
            BODY_WORDS.extend(re.findall(r"[A-Za-z0-9’'-]+", text))
        return p

    def caption(self, text: str):
        p = self.doc.add_paragraph()
        set_spacing(p, before=2, after=12, line=1.15, align=WD_ALIGN_PARAGRAPH.CENTER)
        r = p.add_run(text)
        set_run_font(r, size=10, italic=True, color=NAVY)
        return p

    def figure(self, filename: str, cap: str, width=6.1):
        p = self.doc.add_paragraph()
        set_spacing(p, before=6, after=2, line=1.0, align=WD_ALIGN_PARAGRAPH.CENTER)
        run = p.add_run()
        run.add_picture(str(FIG / filename), width=Inches(width))
        self.caption(cap)

    def toc_line(self, title: str, page: str = ""):
        p = self.doc.add_paragraph()
        set_spacing(p, before=0, after=4, line=1.5)
        tab_stops = p.paragraph_format.tab_stops
        tab_stops.add_tab_stop(Inches(6.3), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r = p.add_run(title)
        set_run_font(r, size=12)
        if page:
            p.add_run("\t" + page)

    def table(self, headers, rows, col_widths=None, caption=None):
        t = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = True
        for i, h in enumerate(headers):
            cell = t.rows[0].cells[i]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(h)
            set_run_font(r, size=9, bold=True, color=WHITE)
            shade_cell(cell, "1B365D")
            set_cell_border(cell)
        for ri, row in enumerate(rows):
            for ci, val in enumerate(row):
                cell = t.rows[ri + 1].cells[ci]
                cell.text = ""
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(str(val))
                set_run_font(r, size=9)
                if ri % 2 == 1:
                    shade_cell(cell, "F4F7FA")
                set_cell_border(cell)
        if col_widths:
            for row in t.rows:
                prevent_row_split(row)
                for i, w in enumerate(col_widths):
                    row.cells[i].width = Inches(w)
        if caption:
            self.caption(caption)
        return t

    def bib(self, text: str):
        p = self.doc.add_paragraph()
        set_spacing(p, before=0, after=6, line=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        pf = p.paragraph_format
        pf.left_indent = Cm(1.0)
        pf.first_line_indent = Cm(-1.0)
        r = p.add_run(text)
        set_run_font(r, size=11)

    def save(self, path: Path):
        self.doc.save(str(path))


def fmt(x, nd=3):
    return f"{x:.{nd}f}"


def build():
    b = Builder()
    m = R["baseline_metrics"]
    xgb_t = R["tuning"]["test_metrics_after"]
    rf_t = R["rf_tuning"]["test_metrics_after"]
    desc = R["descriptive"]
    miss = R["missing_counts"]

    # ================= COVER =================
    b.cover_label("Essay / Assignment Title:", "Predictive Modelling Using Machine Learning")
    b.cover_label("Programme title:", "MSc in Artificial Intelligence  —  Introduction to Artificial Intelligence")
    b.cover_label("Name:", "Zaeem Uz Zafar")
    b.cover_label("Year:", "2026")

    p = b.doc.add_paragraph()
    set_spacing(p, before=4, after=4, line=1.15)
    r = p.add_run(
        "Practical skills assessment (50%)  ·  Issued by Dr Lawrence Ibeh  ·  "
        "Issue date 18/06/2026  ·  Submission date 16/09/2026"
    )
    set_run_font(r, size=11, italic=True, color=NAVY)

    p = b.doc.add_paragraph()
    set_spacing(p, before=0, after=8, line=1.15)
    r = p.add_run("Word count (Introduction to Concluding Remarks): WORDCOUNT_PLACEHOLDER")
    set_run_font(r, size=11, bold=True)

    b.doc.add_page_break()

    # ================= CONTENTS =================
    b.h1("Contents")
    for line in [
        "Statement of compliance with academic ethics and the avoidance of plagiarism",
        "Introduction",
        "Chapter One    Literature Review and Exploratory Data Analysis",
        "Chapter Two    Data Preparation and Model Training",
        "Chapter Three    Model Evaluation, Tuning and Interpretation",
        "Concluding Remarks",
        "Bibliography",
        "Appendix A    Default hyperparameters",
        "Appendix B    Replication notes",
    ]:
        b.toc_line(line)

    b.doc.add_page_break()

    # ================= ETHICS =================
    b.h1("Statement of compliance with academic ethics and the avoidance of plagiarism")
    b.body(
        "I honestly declare that this dissertation is entirely my own work and none of its part has been copied from printed or electronic sources, translated from foreign sources and reproduced from essays of other researchers or students. Wherever I have been based on ideas or other people texts I clearly declare it through the good use of references following academic ethics.",
        count=False,
    )
    b.body(
        "(In the case that is proved that part of the essay does not constitute an original work, but a copy of an already published essay or from another source, the student will be expelled permanently from the postgraduate program).",
        count=False,
    )
    b.body(
        "Where the use of AI tools is permitted, I confirm that I have followed tutor guidance and cited in accordance with the UCA Harvard Referencing Standard. Cursor (2026) was used to assist with Python pipeline drafting, figure generation and editorial formatting. All modelling choices, interpretation of leakage, evaluation metrics and written analysis were reviewed and are submitted as the student’s own work.",
        count=False,
    )

    p = b.doc.add_paragraph()
    set_spacing(p, before=12, after=4, line=1.5)
    r = p.add_run("Name and Surname (Capital letters):")
    set_run_font(r, size=11)
    p = b.doc.add_paragraph()
    set_spacing(p, before=0, after=8, line=1.5)
    r = p.add_run("ZAEEM UZ ZAFAR")
    set_run_font(r, size=14, bold=True)
    p = b.doc.add_paragraph()
    set_spacing(p, before=0, after=4, line=1.5)
    r = p.add_run(".......................................................................................................................................")
    set_run_font(r, size=11)
    p = b.doc.add_paragraph()
    set_spacing(p, before=8, after=8, line=1.5)
    r = p.add_run("Date: 24/08/2026")
    set_run_font(r, size=11)
    p = b.doc.add_paragraph()
    set_spacing(p, before=16, after=4, line=1.5)
    r = p.add_run("Signature (Student): ________________________________")
    set_run_font(r, size=11)

    b.doc.add_page_break()

    # ================= INTRODUCTION =================
    b.h1("Introduction")
    b.body(
        "Credit card default creates credit losses when clients miss scheduled payments (Yeh and Lien, 2009). This report uses 34,788 client records and 30 features to predict default.payment.next.month with six machine-learning classifiers. The work covers exploratory analysis, leakage-aware preparation, a stratified 80/20 split, model comparison, hyperparameter tuning and SHAP interpretation (Lundberg and Lee, 2017)."
    )
    b.body(
        "Chapter One reviews related research and explores the data. Chapter Two prepares the file and trains the models. Chapter Three evaluates, tunes and interprets them. Concluding remarks set out the findings, limitations and future work."
    )

    # ================= CHAPTER ONE =================
    b.h1("Chapter One")
    b.h2("Literature review")
    b.body(
        "Yeh and Lien (2009) compared data-mining techniques on the original UCI credit-card data and showed that probability estimates, not merely hard labels, matter for expected-loss calculation. Later benchmarks found that ensembles — random forests and gradient boosting in particular — consistently outperform single trees and often logistic regression on credit-scoring tasks (Breiman, 2001; Brown and Mues, 2012; Lessmann et al., 2015; Chen and Guestrin, 2016; Addo, Guegan and Hassani, 2018). Default is typically a minority class, so accuracy is misleading and recall, F1 and ROC-AUC are preferred, with class weights or resampling used to recover defaulters (He and Garcia, 2009). Production models also need explanations: SHAP attributes predictions in a consistent way (Lundberg and Lee, 2017) and LIME fits local surrogates (Ribeiro, Singh and Guestrin, 2016). Target leakage — features derived from the label — inflates hold-out metrics and fails in deployment (Kaufman et al., 2012). This file names such a field (risk_leak). Historical labels can also encode demographic disparities (Barocas and Selbst, 2016), so SEX, EDUCATION and MARRIAGE are inspected as potential sources of disparate impact."
    )
    b.h2("Exploratory Data Analysis")
    b.body(
        f"The target is imbalanced: 28,132 non-defaults (80.9%) versus 6,656 defaults (19.1%), a 4.23:1 ratio (Figure 1). A majority classifier would reach 80.9% accuracy while recovering no defaulters, so precision, recall, F1 and ROC-AUC are reported with accuracy (He and Garcia, 2009)."
    )
    b.figure("fig01_class_imbalance.png", "Figure 1. Class distribution of default.payment.next.month (n = 34,788).")

    b.body(
        "Table 1 summarises the required numeric fields. LIMIT_BAL is right-skewed (mean NT$184,669; median 140,000), so LIMIT_BAL_LOG (mean 11.70) is the more regular scale. AGE centres on early working life (mean 35.5, range 21–79). BILL_AMT_SUM has a long tail and a negative minimum where credits exceed bills. Figure 3 shows slightly lower limits among defaulters and a large shift in risk_leak, consistent with leakage rather than a behavioural signal."
    )
    b.table(
        ["Feature", "Mean", "Median", "SD", "Min", "Max"],
        [
            ["LIMIT_BAL (NT$)", f"{desc['LIMIT_BAL']['mean']:,.0f}", f"{desc['LIMIT_BAL']['median']:,.0f}", f"{desc['LIMIT_BAL']['std']:,.0f}", f"{desc['LIMIT_BAL']['min']:,.0f}", f"{desc['LIMIT_BAL']['max']:,.0f}"],
            ["AGE (years)", fmt(desc["AGE"]["mean"]), f"{desc['AGE']['median']:.0f}", fmt(desc["AGE"]["std"]), f"{desc['AGE']['min']:.0f}", f"{desc['AGE']['max']:.0f}"],
            ["BILL_AMT_SUM", f"{desc['BILL_AMT_SUM']['mean']:,.0f}", f"{desc['BILL_AMT_SUM']['median']:,.0f}", f"{desc['BILL_AMT_SUM']['std']:,.0f}", f"{desc['BILL_AMT_SUM']['min']:,.0f}", f"{desc['BILL_AMT_SUM']['max']:,.0f}"],
            ["LIMIT_BAL_LOG", fmt(desc["LIMIT_BAL_LOG"]["mean"]), fmt(desc["LIMIT_BAL_LOG"]["median"]), fmt(desc["LIMIT_BAL_LOG"]["std"]), fmt(desc["LIMIT_BAL_LOG"]["min"]), fmt(desc["LIMIT_BAL_LOG"]["max"])],
            ["risk_leak", fmt(desc["risk_leak"]["mean"]), fmt(desc["risk_leak"]["median"]), fmt(desc["risk_leak"]["std"]), fmt(desc["risk_leak"]["min"]), fmt(desc["risk_leak"]["max"])],
        ],
        caption="Table 1. Descriptive statistics for key numerical features after type repair.",
    )
    b.figure("fig02_histograms.png", "Figure 2. Histograms of LIMIT_BAL, AGE, BILL_AMT_SUM, LIMIT_BAL_LOG and risk_leak.")
    b.figure("fig03_boxplots.png", "Figure 3. Box plots of key numerical features by subsequent default.")

    b.body(
        "Figure 4 shows higher default among men than women (21.0% vs 18.1%), among university and high-school clients than graduates (20.7% and 21.8% vs 16.4%), and among married than single clients (20.4% vs 18.0%). RISK_RATING separates risk sharply (11.8%, 44.4% and 68.1% for ratings 1–3). City rates vary modestly across 50 anonymised labels (Figure 7). Clients with PAY_0 ≥ 2 default at 65% or more, versus about 11% when status is 0 (Figure 5). Correlations with the target rank risk_leak (0.97), RISK_RATING (0.36) and PAY_0 (0.31); LIMIT_BAL_LOG is weakly protective (−0.16) and BILL_AMT_SUM is near zero (Figure 6)."
    )
    b.figure("fig04_categorical_default_rates.png", "Figure 4. Default rate by SEX, EDUCATION, MARRIAGE and RISK_RATING.")
    b.figure("fig05_pay0_default_rate.png", "Figure 5. Default rate by September repayment status (PAY_0).")
    b.figure("fig06_correlation_heatmap.png", "Figure 6. Pearson correlations among key numeric features and the target.")
    b.figure("fig07_city_default_rates.png", "Figure 7. Default rate across 50 anonymised city labels, sorted.")

    # ================= CHAPTER TWO =================
    b.h1("Chapter Two")
    b.h2("Data Preparation and Model Training")
    b.body(
        "Credit_Card.csv is semicolon-delimited. LIMIT_BAL_LOG and some risk_leak values had extra thousands-separators (for example 11.695.255.355.062.700). LIMIT_BAL_LOG was recomputed as ln(LIMIT_BAL) and BILL_AMT_SUM as the six-month bill total; multi-dot risk_leak strings were restored to about −0.39 to 1.40. After repair, risk_leak has mean 0.192 (the default rate) and correlation 0.969 with the target; five of six classifiers then reached AUC = 1.00. The column is removed from all models reported in Chapter Three (Kaufman et al., 2012). RISK_RATING is retained but treated as a possibly judgemental band."
    )
    b.body(
        "Missingness is confined to LIMIT_BAL (and its log), SEX, EDUCATION, MARRIAGE, AGE, PAY_AMT1 and PAY_AMT2 (about 1,710–1,770 cells each) and touches 10,491 rows (30.2%). Listwise deletion would discard almost one third of the sample, so median imputation was used for skewed numeric fields and mode imputation for categoricals, both fitted on the training fold only (Pedregosa et al., 2011). EDUCATION codes 0, 5 and 6 were collapsed to 4 (“other”) and MARRIAGE code 0 to 3 (Yeh and Lien, 2009). Categorical variables were one-hot encoded; numeric variables, including PAY_*, were standardised so linear models and k-NN were not dominated by bill scale."
    )
    b.table(
        ["Column", "Missing cells", "Share", "Handling", "Justification"],
        [
            ["LIMIT_BAL / LIMIT_BAL_LOG", str(miss["LIMIT_BAL"]), "4.9%", "Median + recompute log", "Skewed; log derived from limit"],
            ["AGE", str(miss["AGE"]), "5.0%", "Median", "Mild skew; robust location"],
            ["PAY_AMT1, PAY_AMT2", f"{miss['PAY_AMT1']}, {miss['PAY_AMT2']}", "5.0%", "Median", "Heavy right skew; zeros common"],
            ["SEX, EDUCATION, MARRIAGE", f"{miss['SEX']} / {miss['EDUCATION']} / {miss['MARRIAGE']}", "5.0%", "Mode + one-hot", "Nominal codes; keep 30% of rows"],
        ],
        caption="Table 2. Missing-value inventory and handling. Imputers were fit on the training fold only.",
    )
    b.body(
        "Before preparation, LIMIT_BAL_LOG was unusable as a float; afterwards it equals ln(LIMIT_BAL) (ln(20,000) ≈ 9.90). Categorical codes were mapped to strings so SEX was not treated as numeric. StandardScaler was applied only to numeric columns. No rows were deleted. Imputers were fit on training data only."
    )
    b.body(
        "An 80/20 stratified split (27,830 / 6,958) preserved the 19.1% default rate and leaves enough test cases for ROC estimation. Six classifiers were trained with library defaults (Appendix A): logistic regression, linear SVM (LinearSVC with Platt scaling), an unpruned decision tree, random forest, k-NN and XGBoost. Linear SVM was used because a kernel SVM on 27,830 rows is prohibitive once 50 cities are one-hot encoded. Class imbalance was left unadjusted at this stage so that later class-weight effects are identifiable. Logistic regression and linear SVM are the regularised linear baselines still used in credit scoring (Lessmann et al., 2015); a single tree is a high-variance reference; random forest and XGBoost capture interactions among delays, limits and bills (Breiman, 2001; Chen and Guestrin, 2016); k-NN tests local similarity in scaled space."
    )

    # ================= CHAPTER THREE =================
    b.h1("Chapter Three")
    b.h2("Model Evaluation, Tuning and Interpretation")
    b.body(
        "With risk_leak retained, five classifiers record perfect test metrics (k-NN AUC 0.996). That is a noisy copy of the label, not a modelling success. Table 3 reports the uncontaminated experiment, with precision, recall and F1 referring to the default class at threshold 0.5."
    )
    b.table(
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
        caption="Table 3. Held-out test metrics with risk_leak removed (threshold = 0.5).",
    )
    b.figure("fig08_confusion_matrices.png", "Figure 8. Test-set confusion matrices for the six default-hyperparameter models (no risk_leak).")
    b.figure("fig09_roc_curves.png", "Figure 9. ROC curves on the held-out test set after removing risk_leak.")
    b.body(
        "Default random forest had the best discrimination (AUC 0.874, accuracy 0.859, precision 0.815) but recalled only 34.1% of defaulters. Linear models clustered around AUC 0.75 with recall near 0.25; the unpruned tree overfitted (AUC 0.667). A 0.5 threshold misses many defaults (Figure 8); the forest dominates the ROC (Figure 9)."
    )
    b.body(
        "RandomizedSearchCV on XGBoost selected 250 trees, depth 3, learning rate 0.05 and scale_pos_weight = 2. Test AUC was unchanged at 0.791, but recall rose from 0.336 to 0.461 and F1 from 0.459 to 0.517. Search on random forest selected 600 trees, min_samples_leaf = 2 and class_weight = 'balanced'. Test AUC fell to 0.841, yet recall rose to 0.533 and F1 to 0.570 (Figure 10). If missed defaults cost more than extra reviews, the tuned forest is the better operating model even though the default forest has the higher AUC."
    )
    b.figure("fig10_tuning_comparison.png", "Figure 10. Test metrics: default random forest, tuned random forest and tuned XGBoost.")
    b.body(
        "SHAP on tuned XGBoost without risk_leak (Figures 11–12) ranks PAY_0 first: late status raises predicted default, matching Figure 5. RISK_RATING = 1 lowers predicted risk; higher LIMIT_BAL is protective. BILL_AMT_SUM and PAY_AMT have smaller, mixed effects, so utilisation is weaker than delinquency. CITY dummies are not top drivers. This matches Yeh and Lien (2009): recent repayment behaviour dominates demographics."
    )
    b.figure("fig11_shap_summary.png", "Figure 11. SHAP summary plot, tuned XGBoost without risk_leak (800 test cases). Colour encodes feature value.")
    b.figure("fig12_shap_bar.png", "Figure 12. Mean |SHAP| global importance for the tuned XGBoost model without risk_leak.")

    # ================= CONCLUDING REMARKS =================
    b.h1("Concluding Remarks")
    b.h2("Summary of findings")
    b.body(
        "Without leakage, tree ensembles outperform linear and nearest-neighbour classifiers, in line with Lessmann et al. (2015). Default random forest is best on AUC (0.874); the class-weighted tuned forest is best on F1 (0.570) and recall (0.533). Perfect metrics with risk_leak retained are contamination, not superior learning (Kaufman et al., 2012). After the leak is removed, SHAP shows that repayment status, the internal risk band and credit limit drive predictions; BILL_AMT_SUM is secondary."
    )
    b.h2("Limitations")
    b.body(
        "Median/mode imputation assumes missingness is not itself a risk signal; 30.2% of rows are incomplete, so a missingness indicator could change results. RISK_RATING may embed underwriting judgement and be partly circular with the label. Higher default among men and high-school clients means a live model could reproduce historical disparities if SEX or EDUCATION are used (Barocas and Selbst, 2016). The 2005 Taiwanese origin also limits transportability to European portfolios, and LIMIT_BAL outliers of NT$5.6 million may be artefacts of the assignment file."
    )
    b.h2("Future work")
    b.body(
        "Three directions follow from the findings. (1) Drop risk_leak from every production candidate and audit RISK_RATING for circularity with the label, addressing the AUC = 1.00 artefact. (2) Replace the 0.5 threshold with a cost-sensitive cutoff and compare SMOTE with the class_weight setting that already lifted recall from 0.341 to 0.533. (3) Train a variant that drops SEX and EDUCATION and report equalised-odds gaps before any live decision (Figure 4). These steps would make the forest leakage-free, cost-aware and fairer."
    )

    # ================= BIBLIOGRAPHY =================
    b.h1("Bibliography")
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
        b.bib(ref)

    # ================= APPENDIX =================
    b.h1("Appendix")
    b.h2("Appendix A. Default hyperparameters (recorded before tuning)")
    b.body(
        "Logistic regression: C = 1.0, penalty = L2, solver = lbfgs, max_iter = 1,000, class_weight = None. Linear SVM: LinearSVC, C = 1.0, loss = squared_hinge, max_iter = 4,000, dual = auto, probabilities via CalibratedClassifierCV (cv = 3, sigmoid). Decision tree: criterion = gini, max_depth = None, min_samples_split = 2, min_samples_leaf = 1. Random forest: n_estimators = 100, max_depth = None, min_samples_split = 2, max_features = sqrt, class_weight = None. k-NN: n_neighbors = 5, weights = uniform, metric = Minkowski, p = 2. XGBoost: n_estimators = 100, max_depth = 6, learning_rate = 0.3, subsample = 1.0, colsample_bytree = 1.0, objective = binary:logistic, tree_method = hist. Random state = 42 throughout.",
        count=False,
    )
    b.h2("Appendix B. Replication notes")
    b.body(
        "Place Credit_Card.csv from the assignment GitHub repository alongside credit_default_analysis.py and noleak_evaluation.py. Run the former then the latter. The pipeline uses a scikit-learn ColumnTransformer so imputation and scaling are fit on training data only. Main reported metrics exclude risk_leak; a diagnostic run with the column retained is stored as leak_metrics. Software: Python 3.13, scikit-learn 1.9, XGBoost 3.4, SHAP 0.52.",
        count=False,
    )

    n_words = len(BODY_WORDS)
    # patch placeholder
    for para in b.doc.paragraphs:
        for run in para.runs:
            if run.text and "WORDCOUNT_PLACEHOLDER" in run.text:
                run.text = run.text.replace("WORDCOUNT_PLACEHOLDER", f"{n_words} words")

    # remove accidental empty page-break paragraphs created by leftover helper
    b.doc.save(str(DOCX))
    import shutil

    shutil.copy2(DOCX, DOWNLOADS / DOCX.name)
    print("WORDCOUNT", n_words)
    print("DOCX", DOCX)
    return n_words, DOCX


if __name__ == "__main__":
    build()
