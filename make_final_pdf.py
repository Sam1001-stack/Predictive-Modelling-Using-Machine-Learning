"""Final PDF: Word-template first page + assignment body and figures."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont("Calibri", r"C:\Windows\Fonts\calibri.ttf"))
pdfmetrics.registerFont(TTFont("Calibri-Bold", r"C:\Windows\Fonts\calibrib.ttf"))
pdfmetrics.registerFont(TTFont("Calibri-Italic", r"C:\Windows\Fonts\calibrii.ttf"))
pdfmetrics.registerFont(TTFont("Calibri-Light", r"C:\Windows\Fonts\calibril.ttf"))

ROOT = Path(r"C:\Users\user\IAI_Credit_Default")
FIG = ROOT / "figures"
OUT = ROOT / "outputs"
PDF_PATH = ROOT / "Zaeem_Uz_Zafar_IAI_Final.pdf"
DL_PATH = Path(r"C:\Users\user\Downloads") / PDF_PATH.name

NAVY = colors.HexColor("#1B365D")
TEAL = colors.HexColor("#2E5A88")
RULE = colors.HexColor("#C5CDD6")
ROW = colors.HexColor("#F4F7FA")
GREEN = colors.HexColor("#538135")

with open(OUT / "results.json", encoding="utf-8") as f:
    R = json.load(f)

base = getSampleStyleSheet()
S = {
    "h1": ParagraphStyle("h1", parent=base["Heading1"], fontName="Calibri-Light", fontSize=16, leading=20, textColor=colors.black, spaceBefore=12, spaceAfter=3),
    "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="Calibri-Light", fontSize=14, leading=18, textColor=colors.black, spaceBefore=12, spaceAfter=3),
    "body": ParagraphStyle("body", parent=base["Normal"], fontName="Calibri", fontSize=11, leading=12.65, alignment=TA_JUSTIFY, spaceAfter=10),
    "caption": ParagraphStyle("caption", parent=base["Normal"], fontName="Calibri-Italic", fontSize=9, leading=12, alignment=TA_CENTER, textColor=colors.HexColor("#333333"), spaceBefore=2, spaceAfter=10),
    "decl": ParagraphStyle("decl", parent=base["Normal"], fontName="Calibri", fontSize=11, leading=12.65, alignment=TA_JUSTIFY, spaceAfter=10),
    "ref": ParagraphStyle("ref", parent=base["Normal"], fontName="Calibri", fontSize=11, leading=12.65, leftIndent=14, firstLineIndent=-14, spaceAfter=10),
    "cell": ParagraphStyle("cell", parent=base["Normal"], fontName="Calibri", fontSize=8, leading=10.5, alignment=TA_CENTER),
    "cell_l": ParagraphStyle("cell_l", parent=base["Normal"], fontName="Calibri", fontSize=9, leading=12, alignment=TA_LEFT),
    "th": ParagraphStyle("th", parent=base["Normal"], fontName="Calibri-Bold", fontSize=8, leading=10.5, textColor=colors.white, alignment=TA_CENTER),
    "toc": ParagraphStyle("toc", parent=base["Normal"], fontName="Calibri", fontSize=12, leading=16, spaceAfter=8),
    "cover_lab": ParagraphStyle("cover_lab", parent=base["Normal"], fontName="Calibri-Bold", fontSize=16, leading=20, textColor=GREEN, spaceBefore=0, spaceAfter=10),
    "cover_val": ParagraphStyle("cover_val", parent=base["Normal"], fontName="Calibri", fontSize=14, leading=18, spaceAfter=10),
    "ethics_title": ParagraphStyle("ethics_title", parent=base["Normal"], fontName="Calibri-Bold", fontSize=14, leading=18, alignment=TA_CENTER, spaceBefore=0, spaceAfter=10),
    "center": ParagraphStyle("center", parent=base["Normal"], fontName="Calibri", fontSize=11, alignment=TA_CENTER, leading=14),
    "empty": ParagraphStyle("empty", parent=base["Normal"], fontName="Calibri", fontSize=11, leading=12.65, spaceAfter=10),
    "name_cap": ParagraphStyle("name_cap", parent=base["Normal"], fontName="Calibri-Bold", fontSize=14, leading=18, spaceAfter=10),
}

BODY: list[str] = []


def body(text: str):
    BODY.append(text)
    return Paragraph(text, S["body"])


def h1(text: str):
    return Paragraph(text, S["h1"])


def h2(text: str):
    return Paragraph(text, S["h2"])


def caption(text: str):
    return Paragraph(text, S["caption"])


def fig(name: str, cap: str, width=6.4 * inch):
    im = Image(str(FIG / name))
    iw, ih = im.imageWidth, im.imageHeight
    h = width * ih / iw
    max_h = 3.6 * inch
    if h > max_h:
        h = max_h
        width = h * iw / ih
    return KeepTogether([Image(str(FIG / name), width=width, height=h), caption(cap)])


def table(data, col_widths):
    styled = []
    for i, row in enumerate(data):
        styled.append([Paragraph(str(c), S["th"] if i == 0 else S["cell"]) for c in row])
    t = Table(styled, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.3, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for r in range(1, len(data)):
        if r % 2 == 0:
            cmds.append(("BACKGROUND", (0, r), (-1, r), ROW))
    t.setStyle(TableStyle(cmds))
    return t


def fmt(x):
    return f"{x:.3f}"


def header_footer(canvas, doc):
    """Later pages: Word-template footer (page number only)."""
    canvas.saveState()
    canvas.setFillColor(colors.black)
    canvas.setFont("Calibri", 11)
    canvas.drawCentredString(letter[0] / 2, 0.5 * inch, str(doc.page))
    canvas.restoreState()


def cover_hf(canvas, doc):
    """First page of the official .doc: no header and no footer."""
    return


def patch(flowable, n_words: str):
    if isinstance(flowable, Paragraph) and "WORDCOUNT_PLACEHOLDER" in getattr(flowable, "text", ""):
        flowable.text = flowable.text.replace("WORDCOUNT_PLACEHOLDER", n_words)
        if hasattr(flowable, "frags"):
            for frag in flowable.frags:
                if hasattr(frag, "text") and "WORDCOUNT_PLACEHOLDER" in frag.text:
                    frag.text = frag.text.replace("WORDCOUNT_PLACEHOLDER", n_words)
    elif isinstance(flowable, Table):
        for row in flowable._cellvalues:
            for cell in row:
                if isinstance(cell, list):
                    for c in cell:
                        patch(c, n_words)
                else:
                    patch(cell, n_words)
    elif isinstance(flowable, KeepTogether):
        for c in flowable._content:
            patch(c, n_words)


def build():
    m = R["baseline_metrics"]
    xgb_t = R["tuning"]["test_metrics_after"]
    rf_t = R["rf_tuning"]["test_metrics_after"]
    desc = R["descriptive"]
    miss = R["missing_counts"]
    story = []

    # PAGE 1 = official Word template first page (same blank lines, green labels, CONTENTS)
    for _ in range(4):
        story.append(Paragraph("&nbsp;", S["empty"]))
    story.append(Paragraph("Essay / Assignment Title:", S["cover_lab"]))
    story.append(Paragraph("Predictive Modelling Using Machine Learning", S["cover_val"]))
    story.append(Paragraph("&nbsp;", S["empty"]))
    story.append(Paragraph("Programme title:", S["cover_lab"]))
    story.append(Paragraph("MSc in Artificial Intelligence — Introduction to Artificial Intelligence", S["cover_val"]))
    story.append(Paragraph("Name:", S["cover_lab"]))
    story.append(Paragraph("Zaeem Uz Zafar", S["cover_val"]))
    story.append(Paragraph("Year:", S["cover_lab"]))
    story.append(Paragraph("2026", S["cover_val"]))
    story.append(h1("CONTENTS"))
    for line in [
        "Statement of compliance with academic ethics and the avoidance of plagiarism",
        "Introduction",
        "Chapter One — Literature review and exploratory data analysis",
        "Chapter Two — Data preparation and model training",
        "Chapter Three — Model evaluation, tuning and interpretation",
        "Concluding remarks",
        "Bibliography",
        "Appendix",
    ]:
        story.append(Paragraph(line, S["toc"]))
    story.append(PageBreak())

    story.append(Paragraph("Statement of compliance with academic ethics and the avoidance of plagiarism", S["ethics_title"]))
    story.append(Paragraph(
        "I honestly declare that this dissertation is entirely my own work and none of its part has been copied from printed or electronic sources, translated from foreign sources and reproduced from essays of other researchers or students. Wherever I have been based on ideas or other people texts I clearly declare it through the good use of references following academic ethics.",
        S["decl"],
    ))
    story.append(Paragraph(
        "(In the case that is proved that part of the essay does not constitute an original work, but a copy of an already published essay or from another source, the student will be expelled permanently from the postgraduate program).",
        S["decl"],
    ))
    story.append(Paragraph(
        "<b>AI-tool acknowledgement (UCA Harvard):</b> Cursor (2026) was used to assist with Python pipeline drafting, figure generation and editorial formatting. I checked the modelling choices, the leakage interpretation, the metrics and this write-up before submitting. Cursor (2026) <i>Cursor AI coding assistant</i>. Available at: https://cursor.com (Accessed: 24 August 2026).",
        S["decl"],
    ))
    story.append(Paragraph("&nbsp;", S["empty"]))
    story.append(Paragraph("Name and Surname (Capital letters):", S["decl"]))
    story.append(Paragraph("&nbsp;", S["empty"]))
    story.append(Paragraph("ZAEEM UZ ZAFAR", S["name_cap"]))
    story.append(Paragraph("&nbsp;", S["empty"]))
    story.append(Paragraph("Date: 24/08/2026", S["decl"]))
    story.append(PageBreak())

    # INTRODUCTION — short
    story.append(h1("INTRODUCTION"))
    story.append(body(
        "If a customer does not pay a card bill, the issuer takes the loss. Yeh and Lien (2009) treated this as something you can estimate from account data. I used the assignment file of 34,788 clients and 30 columns, with default.payment.next.month as the label. I looked at the distributions first, cleaned the file, trained six classifiers on an 80/20 split, then tuned the stronger ones and used SHAP to see which variables were moving the prediction (Lundberg and Lee, 2017)."
    ))
    story.append(body(
        "Chapter One is the reading plus the exploratory plots. Chapter Two is how I prepared the data and fitted the models. Chapter Three is the test scores. The last section is what I would change if I ran the experiment again."
    ))

    # CHAPTER ONE
    story.append(h1("CHAPTER ONE"))
    story.append(h2("Literature review"))
    story.append(body(
        "I started with Yeh and Lien (2009). They compared several methods on the original UCI credit-card set and argued that a probability is more useful than a hard 0/1, because expected loss needs that probability. Later comparisons usually put forests and boosting ahead of a single tree, and often ahead of logistic regression (Breiman, 2001; Brown and Mues, 2012; Lessmann et al., 2015). I used XGBoost as the boosting method (Chen and Guestrin, 2016; Addo, Guegan and Hassani, 2018). Defaults are the smaller class, so I report recall, F1 and AUC as well as accuracy (He and Garcia, 2009). SHAP and LIME are two ways to explain a score (Lundberg and Lee, 2017; Ribeiro, Singh and Guestrin, 2016). Kaufman et al. (2012) warn that a column built from the label will look brilliant on a test set and then fail. This file names one: risk_leak. I also checked SEX, EDUCATION and MARRIAGE because old labels can carry demographic bias (Barocas and Selbst, 2016)."
    ))

    story.append(h2("Exploratory data analysis"))
    story.append(body(
        "The label is lopsided. 28,132 clients did not default (80.9%) and 6,656 did (19.1%), about 4.23 to 1 (Figure 1). A dummy rule that always says “no default” would already score 80.9% accuracy and catch nobody. I therefore kept precision, recall, F1 and AUC alongside accuracy (He and Garcia, 2009)."
    ))
    story.append(fig("fig01_class_imbalance.png", "Figure 1. Class distribution of default.payment.next.month (n = 34,788)."))
    story.append(body(
        "Table 1 has the numeric fields the brief asked for. LIMIT_BAL is pulled to the right (mean NT$184,669, median 140,000), so LIMIT_BAL_LOG (mean 11.70) is easier to look at. Most ages sit in the mid-thirties (mean 35.5, range 21–79). BILL_AMT_SUM has a long tail and can go negative. In Figure 3 the limit boxes are only a little lower for defaulters, but risk_leak jumps a lot. That already looks like a leak."
    ))
    story.append(table(
        [
            ["Feature", "Mean", "Median", "SD", "Min", "Max"],
            ["LIMIT_BAL (NT$)", f"{desc['LIMIT_BAL']['mean']:,.0f}", f"{desc['LIMIT_BAL']['median']:,.0f}", f"{desc['LIMIT_BAL']['std']:,.0f}", f"{desc['LIMIT_BAL']['min']:,.0f}", f"{desc['LIMIT_BAL']['max']:,.0f}"],
            ["AGE (years)", fmt(desc["AGE"]["mean"]), f"{desc['AGE']['median']:.0f}", fmt(desc["AGE"]["std"]), f"{desc['AGE']['min']:.0f}", f"{desc['AGE']['max']:.0f}"],
            ["BILL_AMT_SUM", f"{desc['BILL_AMT_SUM']['mean']:,.0f}", f"{desc['BILL_AMT_SUM']['median']:,.0f}", f"{desc['BILL_AMT_SUM']['std']:,.0f}", f"{desc['BILL_AMT_SUM']['min']:,.0f}", f"{desc['BILL_AMT_SUM']['max']:,.0f}"],
            ["LIMIT_BAL_LOG", fmt(desc["LIMIT_BAL_LOG"]["mean"]), fmt(desc["LIMIT_BAL_LOG"]["median"]), fmt(desc["LIMIT_BAL_LOG"]["std"]), fmt(desc["LIMIT_BAL_LOG"]["min"]), fmt(desc["LIMIT_BAL_LOG"]["max"])],
            ["risk_leak", fmt(desc["risk_leak"]["mean"]), fmt(desc["risk_leak"]["median"]), fmt(desc["risk_leak"]["std"]), fmt(desc["risk_leak"]["min"]), fmt(desc["risk_leak"]["max"])],
        ],
        [38 * mm, 28 * mm, 26 * mm, 26 * mm, 24 * mm, 28 * mm],
    ))
    story.append(caption("Table 1. Descriptive statistics for key numerical features after I repaired the types."))
    story.append(fig("fig02_histograms.png", "Figure 2. Histograms of LIMIT_BAL, AGE, BILL_AMT_SUM, LIMIT_BAL_LOG and risk_leak."))
    story.append(fig("fig03_boxplots.png", "Figure 3. Box plots of the same fields, split by later default."))
    story.append(body(
        "Figure 4 is the demographic picture. Men defaulted more than women (21.0% against 18.1%). University and high-school groups were higher than graduates (20.7% and 21.8% against 16.4%). Married clients were a little higher than single clients (20.4% against 18.0%). RISK_RATING cut much more cleanly: 11.8%, 44.4% and 68.1%. Cities wander but none dominate (Figure 7). If PAY_0 is 2 or worse, default is 65% or more; if it is 0, about 11% (Figure 5). Correlations with the label: risk_leak 0.97, RISK_RATING 0.36, PAY_0 0.31. LIMIT_BAL_LOG is weakly protective (−0.16). BILL_AMT_SUM is almost flat (Figure 6)."
    ))
    story.append(fig("fig04_categorical_default_rates.png", "Figure 4. Default rate by SEX, EDUCATION, MARRIAGE and RISK_RATING."))
    story.append(fig("fig05_pay0_default_rate.png", "Figure 5. Default rate by September repayment status (PAY_0)."))
    story.append(fig("fig06_correlation_heatmap.png", "Figure 6. Pearson correlations among the key numeric fields and the label."))
    story.append(fig("fig07_city_default_rates.png", "Figure 7. Default rate across the 50 anonymised city labels."))

    # CHAPTER TWO
    story.append(h1("CHAPTER TWO"))
    story.append(h2("Data preparation and model training"))
    story.append(body(
        "When I opened Credit_Card.csv it was semicolon-separated. LIMIT_BAL_LOG and some risk_leak cells had extra dots, as in 11.695.255.355.062.700. I rebuilt the log as ln(LIMIT_BAL) and BILL_AMT_SUM as the six-month bill total, and put the broken risk_leak strings back into about −0.39 to 1.40. After that, risk_leak had mean 0.192 — the default rate — and correlation 0.969 with the label. Five models then hit AUC 1.00, so I dropped that column from Chapter Three (Kaufman et al., 2012). I kept RISK_RATING, but I treat it as a band that may already contain someone’s judgement."
    ))
    story.append(body(
        "Gaps sit in LIMIT_BAL, SEX, EDUCATION, MARRIAGE, AGE, PAY_AMT1 and PAY_AMT2 (about 1,710–1,770 cells each) and touch 10,491 rows (30.2%). Dropping them would waste almost a third of the file, so I used median for the skewed numbers and the mode for categories, both fit on the training fold only (Pedregosa et al., 2011). EDUCATION 0, 5 and 6 went into 4, and MARRIAGE 0 into 3 (Yeh and Lien, 2009). Categories were one-hot encoded. Numeric columns, including PAY_*, were scaled so the linear models and k-NN were not dominated by bill size."
    ))
    story.append(table(
        [
            ["Column", "Missing cells", "Share", "Handling", "Why"],
            ["LIMIT_BAL / LOG", str(miss["LIMIT_BAL"]), "4.9%", "Median, then rebuild log", "Skewed; log comes from the limit"],
            ["AGE", str(miss["AGE"]), "5.0%", "Median", "Mild skew"],
            ["PAY_AMT1, PAY_AMT2", f"{miss['PAY_AMT1']}, {miss['PAY_AMT2']}", "5.0%", "Median", "Many zeros; long tail"],
            ["SEX, EDUCATION, MARRIAGE", f"{miss['SEX']} / {miss['EDUCATION']} / {miss['MARRIAGE']}", "5.0%", "Mode, then one-hot", "Nominal codes; keep the rows"],
        ],
        [40 * mm, 28 * mm, 22 * mm, 38 * mm, 42 * mm],
    ))
    story.append(caption("Table 2. Missing values and what I did. Imputers saw training data only."))
    story.append(body(
        "A check: ln(20,000) is about 9.90, which matches LIMIT_BAL_LOG on complete rows. I stored SEX as a string so 1 and 2 were not treated as a scale. No rows were deleted."
    ))
    story.append(body(
        "I used a stratified 80/20 split (27,830 / 6,958) so both folds kept the 19.1% default rate. Six models were trained with library defaults and no class weights (Appendix A): logistic regression, linear SVM (LinearSVC with Platt scaling), an unpruned tree, random forest, k-NN and XGBoost. I skipped a kernel SVM because 27,830 rows plus 50 city dummies would have been too slow. The linear models are the usual baselines (Lessmann et al., 2015). Forests and XGBoost can pick up interactions (Breiman, 2001; Chen and Guestrin, 2016). I left imbalance unadjusted at this stage so I could see what class weights did later."
    ))

    # CHAPTER THREE
    story.append(h1("CHAPTER THREE"))
    story.append(h2("Model evaluation, tuning and interpretation"))
    story.append(body(
        "If I leave risk_leak in, five models look perfect on the test set (k-NN still reaches AUC 0.996). That is not a win. It is the label leaking through. Table 3 is the run without that column. Precision, recall and F1 are for the default class at a 0.5 cut-off."
    ))
    story.append(table(
        [
            ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
            ["Logistic Regression", fmt(m["Logistic Regression"]["accuracy"]), fmt(m["Logistic Regression"]["precision"]), fmt(m["Logistic Regression"]["recall"]), fmt(m["Logistic Regression"]["f1"]), fmt(m["Logistic Regression"]["roc_auc"])],
            ["Linear SVM", fmt(m["Linear SVM"]["accuracy"]), fmt(m["Linear SVM"]["precision"]), fmt(m["Linear SVM"]["recall"]), fmt(m["Linear SVM"]["f1"]), fmt(m["Linear SVM"]["roc_auc"])],
            ["Decision Tree", fmt(m["Decision Tree"]["accuracy"]), fmt(m["Decision Tree"]["precision"]), fmt(m["Decision Tree"]["recall"]), fmt(m["Decision Tree"]["f1"]), fmt(m["Decision Tree"]["roc_auc"])],
            ["Random Forest (default)", fmt(m["Random Forest"]["accuracy"]), fmt(m["Random Forest"]["precision"]), fmt(m["Random Forest"]["recall"]), fmt(m["Random Forest"]["f1"]), fmt(m["Random Forest"]["roc_auc"])],
            ["K-Nearest Neighbors", fmt(m["K-Nearest Neighbors"]["accuracy"]), fmt(m["K-Nearest Neighbors"]["precision"]), fmt(m["K-Nearest Neighbors"]["recall"]), fmt(m["K-Nearest Neighbors"]["f1"]), fmt(m["K-Nearest Neighbors"]["roc_auc"])],
            ["XGBoost (default)", fmt(m["XGBoost"]["accuracy"]), fmt(m["XGBoost"]["precision"]), fmt(m["XGBoost"]["recall"]), fmt(m["XGBoost"]["f1"]), fmt(m["XGBoost"]["roc_auc"])],
            ["XGBoost (tuned)", fmt(xgb_t["accuracy"]), fmt(xgb_t["precision"]), fmt(xgb_t["recall"]), fmt(xgb_t["f1"]), fmt(xgb_t["roc_auc"])],
            ["Random Forest (tuned)", fmt(rf_t["accuracy"]), fmt(rf_t["precision"]), fmt(rf_t["recall"]), fmt(rf_t["f1"]), fmt(rf_t["roc_auc"])],
        ],
        [48 * mm, 24 * mm, 24 * mm, 22 * mm, 22 * mm, 25 * mm],
    ))
    story.append(caption("Table 3. Test metrics after removing risk_leak (threshold 0.5)."))
    story.append(fig("fig08_confusion_matrices.png", "Figure 8. Confusion matrices for the six default-hyperparameter models (no risk_leak)."))
    story.append(fig("fig09_roc_curves.png", "Figure 9. ROC curves on the held-out test set, risk_leak removed."))
    story.append(body(
        "The default random forest separated the classes best (AUC 0.874, accuracy 0.859, precision 0.815) but only caught 34.1% of defaulters. The linear models sat around AUC 0.75 with recall near 0.25. The unpruned tree overfit (AUC 0.667). At 0.5, many defaults slip through (Figure 8). The forest stays above the other ROC curves (Figure 9)."
    ))
    story.append(body(
        "I then ran RandomizedSearchCV. For XGBoost the search picked 250 trees, depth 3, learning rate 0.05 and scale_pos_weight = 2. Test AUC barely moved (0.791), but recall went from 0.336 to 0.461 and F1 from 0.459 to 0.517. For the forest it picked 600 trees, min_samples_leaf = 2 and class_weight = 'balanced'. AUC dropped to 0.841 against the default forest, but recall rose to 0.533 and F1 to 0.570 (Figure 10). If a missed default costs more than an extra review — which it usually does — I would take the tuned forest even though the untuned one has the nicer AUC."
    ))
    story.append(fig("fig10_tuning_comparison.png", "Figure 10. Default random forest versus tuned random forest versus tuned XGBoost."))
    story.append(body(
        "SHAP on the tuned XGBoost, still without risk_leak, puts PAY_0 at the top (Figures 11 and 12). Late status pushes the predicted default probability up, which matches Figure 5. The dummy for RISK_RATING = 1 pulls the prediction down. A higher LIMIT_BAL also pulls it down. BILL_AMT_SUM and the PAY_AMT fields are weaker and mixed, so how much someone has billed is less informative than whether they are already late. The city dummies do not show up in the top list. That is the same story Yeh and Lien (2009) told: recent repayment behaviour beats demographics."
    ))
    story.append(fig("fig11_shap_summary.png", "Figure 11. SHAP summary, tuned XGBoost without risk_leak (800 test cases)."))
    story.append(fig("fig12_shap_bar.png", "Figure 12. Mean |SHAP| for the same model."))

    # CONCLUDING REMARKS
    story.append(h1("CONCLUDING REMARKS"))
    story.append(h2("What I found"))
    story.append(body(
        "Once the leak is gone, the tree ensembles beat the linear models and k-NN, which is what Lessmann et al. (2015) would lead you to expect. The default forest is best on AUC (0.874). The class-weighted tuned forest is best on F1 (0.570) and recall (0.533). The perfect scores with risk_leak still in the matrix are just contamination (Kaufman et al., 2012). SHAP then says PAY_0, the internal risk band and the credit limit do most of the work. BILL_AMT_SUM is secondary."
    ))
    story.append(h2("Limitations"))
    story.append(body(
        "Median and mode imputation assume a blank cell is not itself a warning. 30.2% of rows are incomplete, so a missingness flag might change the fit. RISK_RATING may already contain an underwriter’s view. Men and high-school clients defaulted more often here; if SEX or EDUCATION stay in a live model, that gap can be copied (Barocas and Selbst, 2016). The accounts are from Taiwan in 2005, and a few LIMIT_BAL values of NT$5.6 million look like file artefacts."
    ))
    story.append(h2("What I would do next"))
    story.append(body(
        "Three changes follow from what I saw. First, keep risk_leak out of any model I would deploy, and check whether RISK_RATING is circular with the label. That is the only honest response to the AUC = 1.00 run. Second, stop using 0.5 as a business rule; move the cut-off with cost, and compare SMOTE with the class_weight setting that already lifted recall from 0.341 to 0.533. Third, train a version without SEX and EDUCATION and report equalised-odds gaps before anyone uses the scores (Figure 4)."
    ))

    story.append(h1("BIBLIOGRAPHY"))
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
    for r in refs:
        story.append(Paragraph(r, S["ref"]))

    story.append(h1("APPENDIX (if necessary)"))
    story.append(h2("Appendix A. Default hyperparameters (recorded before tuning)"))
    story.append(Paragraph(
        "Logistic regression: C = 1.0, penalty = L2, solver = lbfgs, max_iter = 1,000, class_weight = None. Linear SVM: LinearSVC, C = 1.0, loss = squared_hinge, max_iter = 4,000, dual = auto, probabilities via CalibratedClassifierCV (cv = 3, sigmoid). Decision tree: criterion = gini, max_depth = None, min_samples_split = 2, min_samples_leaf = 1. Random forest: n_estimators = 100, max_depth = None, min_samples_split = 2, max_features = sqrt, class_weight = None. k-NN: n_neighbors = 5, weights = uniform, metric = Minkowski, p = 2. XGBoost: n_estimators = 100, max_depth = 6, learning_rate = 0.3, subsample = 1.0, colsample_bytree = 1.0, objective = binary:logistic, tree_method = hist. Random state = 42 throughout.",
        S["body"],
    ))
    story.append(h2("Appendix B. Replication notes"))
    story.append(Paragraph(
        "Place Credit_Card.csv next to credit_default_analysis.py and noleak_evaluation.py, then run them in that order. Imputation and scaling sit inside a sklearn ColumnTransformer, so they are fit on training data only. The numbers in this report exclude risk_leak. Python 3.13, scikit-learn 1.9, XGBoost 3.4, SHAP 0.52.",
        S["body"],
    ))

    text = " ".join(BODY)
    n_words = len(re.findall(r"[A-Za-z0-9’'-]+", re.sub(r"<[^>]+>", " ", text)))
    for item in story:
        patch(item, f"{n_words} words")

    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=letter,
        leftMargin=1 * inch,
        rightMargin=1 * inch,
        topMargin=1 * inch,
        bottomMargin=1 * inch,
        title="Predictive Modelling Using Machine Learning — Zaeem Uz Zafar",
        author="Zaeem Uz Zafar",
    )
    doc.build(story, onFirstPage=cover_hf, onLaterPages=header_footer)
    shutil.copy2(PDF_PATH, DL_PATH)
    print("WORDCOUNT", n_words)
    print("WROTE", PDF_PATH)
    print("COPIED", DL_PATH)


if __name__ == "__main__":
    build()
