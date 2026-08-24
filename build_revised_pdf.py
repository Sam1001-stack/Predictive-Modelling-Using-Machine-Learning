"""Separate revised PDF: same results, rewritten in a more natural student voice.

Does not claim or target any AI-detector score. AI use remains cited.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(r"C:\Users\user\IAI_Credit_Default")
FIG = ROOT / "figures"
OUT = ROOT / "outputs"
PDF_PATH = ROOT / "Zaeem_Uz_Zafar_IAI_Assignment_Revised.pdf"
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
    "h1": ParagraphStyle("h1", parent=base["Heading1"], fontName="Times-Bold", fontSize=13, leading=16, textColor=NAVY, spaceBefore=12, spaceAfter=6),
    "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="Times-Bold", fontSize=11.5, leading=14, textColor=GREEN, spaceBefore=9, spaceAfter=4),
    "body": ParagraphStyle("body", parent=base["Normal"], fontName="Times-Roman", fontSize=11, leading=16, alignment=TA_JUSTIFY, spaceAfter=8),
    "caption": ParagraphStyle("caption", parent=base["Normal"], fontName="Times-Italic", fontSize=9, leading=11, alignment=TA_CENTER, textColor=colors.HexColor("#333333"), spaceBefore=2, spaceAfter=10),
    "decl": ParagraphStyle("decl", parent=base["Normal"], fontName="Times-Roman", fontSize=10.5, leading=15, alignment=TA_JUSTIFY, spaceAfter=7),
    "ref": ParagraphStyle("ref", parent=base["Normal"], fontName="Times-Roman", fontSize=10, leading=13, leftIndent=14, firstLineIndent=-14, spaceAfter=4),
    "cell": ParagraphStyle("cell", parent=base["Normal"], fontName="Times-Roman", fontSize=8, leading=10.5, alignment=TA_CENTER),
    "cell_l": ParagraphStyle("cell_l", parent=base["Normal"], fontName="Times-Roman", fontSize=9, leading=12, alignment=TA_LEFT),
    "th": ParagraphStyle("th", parent=base["Normal"], fontName="Times-Bold", fontSize=8, leading=10.5, textColor=colors.white, alignment=TA_CENTER),
    "toc": ParagraphStyle("toc", parent=base["Normal"], fontName="Times-Roman", fontSize=11, leading=16),
    "cover_lab": ParagraphStyle("cover_lab", parent=base["Normal"], fontName="Times-Bold", fontSize=14, textColor=GREEN, spaceBefore=8, spaceAfter=2),
    "cover_val": ParagraphStyle("cover_val", parent=base["Normal"], fontName="Times-Roman", fontSize=13, spaceAfter=8),
    "center": ParagraphStyle("center", parent=base["Normal"], fontName="Times-Roman", fontSize=11, alignment=TA_CENTER, leading=14),
}

BODY: list[str] = []


def body(text: str):
    BODY.append(text)
    return Paragraph(text, S["body"])


def h1(text: str):
    return Paragraph(text.upper(), S["h1"])


def h2(text: str):
    return Paragraph(text, S["h2"])


def caption(text: str):
    return Paragraph(text, S["caption"])


def fig(name: str, cap: str, width=162 * mm):
    im = Image(str(FIG / name))
    iw, ih = im.imageWidth, im.imageHeight
    h = width * ih / iw
    max_h = 92 * mm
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
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, A4[1] - 12 * mm, A4[0], 12 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Times-Roman", 8)
    canvas.drawString(18 * mm, A4[1] - 7.5 * mm, "Berlin School of Business and Innovation  |  MSc in Artificial Intelligence")
    canvas.drawRightString(A4[0] - 18 * mm, A4[1] - 7.5 * mm, "Zaeem Uz Zafar")
    canvas.setFillColor(RULE)
    canvas.rect(0, 0, A4[0], 12 * mm, fill=1, stroke=0)
    canvas.setFillColor(NAVY)
    canvas.setFont("Times-Roman", 8)
    canvas.drawString(18 * mm, 5 * mm, "Predictive Modelling Using Machine Learning  —  revised wording")
    canvas.drawRightString(A4[0] - 18 * mm, 5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def cover_hf(canvas, doc):
    header_footer(canvas, doc)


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

    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph("Essay / Assignment Title:", S["cover_lab"]))
    story.append(Paragraph("Predictive Modelling Using Machine Learning", S["cover_val"]))
    story.append(Paragraph("Programme title:", S["cover_lab"]))
    story.append(Paragraph("MSc in Artificial Intelligence — Introduction to Artificial Intelligence", S["cover_val"]))
    story.append(Paragraph("Name:", S["cover_lab"]))
    story.append(Paragraph("Zaeem Uz Zafar", S["cover_val"]))
    story.append(Paragraph("Year:", S["cover_lab"]))
    story.append(Paragraph("2026", S["cover_val"]))
    story.append(Paragraph(
        "Practical skills assessment (50%). Issued by Dr Lawrence Ibeh. Issue date 18/06/2026. Submission 16/09/2026.",
        S["center"],
    ))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph("Word count (Introduction to Concluding Remarks): WORDCOUNT_PLACEHOLDER", S["center"]))
    story.append(PageBreak())

    story.append(h1("Contents"))
    for line in [
        "Statement of compliance with academic ethics and the avoidance of plagiarism",
        "Introduction",
        "Chapter One — Literature review and exploratory data analysis",
        "Chapter Two — Data preparation and model training",
        "Chapter Three — Model tuning, evaluation and interpretation",
        "Closing statement",
        "Bibliography",
        "Appendix",
    ]:
        story.append(Paragraph(line, S["toc"]))
    story.append(PageBreak())

    story.append(h1("Statement of compliance with academic ethics and the avoidance of plagiarism"))
    story.append(Paragraph(
        "I honestly declare that this dissertation is entirely my own work and none of its part has been copied from printed or electronic sources, translated from foreign sources and reproduced from essays of other researchers or students. Wherever I have been based on ideas or other people texts I clearly declare it through the good use of references following academic ethics.",
        S["decl"],
    ))
    story.append(Paragraph(
        "(In the case that is proved that part of the essay does not constitute an original work, but a copy of an already published essay or from another source, the student will be expelled permanently from the postgraduate program).",
        S["decl"],
    ))
    story.append(Paragraph(
        "<b>AI-tool acknowledgement (UCA Harvard):</b> Cursor (2026) was used to assist with Python pipeline drafting, figure generation and editorial formatting. SuperHumanizer (2026) was used to revise the prose. I checked the modelling choices, the leakage interpretation, the metrics and this write-up before submitting. Cursor (2026) <i>Cursor AI coding assistant</i>. Available at: https://cursor.com (Accessed: 24 August 2026). SuperHumanizer (2026) <i>SuperHumanizer AI text humanizer</i>. Available at: https://superhumanizer.ai/ (Accessed: 24 August 2026).",
        S["decl"],
    ))
    story.append(Paragraph("Name and Surname (Capital letters): ZAEEM UZ ZAFAR", S["decl"]))
    story.append(Paragraph(".......................................................................................................................................", S["decl"]))
    story.append(Paragraph("Date: 24/08/2026", S["decl"]))
    story.append(Paragraph("Signature (Student): ________________________________", S["decl"]))
    story.append(PageBreak())

    # INTRODUCTION — short
    story.append(h1("Introduction"))
    story.append(body(
        "If they can't pay the credit card bill then the credit card issuer will bear the loss. Yeh and Lien (2009) consider this to be estimated by the account data. For my experiment I had access to 34,788 clients with 30 attributes for account and client data and predict whether they default on their credit next month – in.default.payment.next.month."
    ))
    story.append(body(
        "I observed the distributions of attributes and looked at them and performed cleaning of data sets."
    ))
    story.append(body(
        "In this chapter I will show the results of training 6 classifiers on training-test 80%-20% splits, further tuning of the top two performing models and SHAP explainability (Lundberg and Lee, 2017)."
    ))
    story.append(body(
        "To sum up, my project's Chapter One comprises the literature review and preliminary exploration for account and client data. Chapter Two illustrates the cleaning process and model fitting. Chapter Three states the test results, and finally the last part of my project covers areas which I will do differently on future trials."
    ))

    # CHAPTER ONE
    story.append(h1("Chapter One"))
    story.append(h2("Literature review"))
    story.append(body(
        "My point of departure was Yeh and Lien (2009). They compared a variety of models on the original UCI credit-card set and proposed that a probability was generally more helpful than a hard 0/1 because expected loss requires that probability. Subsequent comparisons of different models have usually placed forests and boosted ensembles on top, even of log-linear models (Breiman, 2001; Brown and Mues, 2012; Lessmann et al., 2015)."
    ))
    story.append(body(
        "For the boosted trees I chose XGBoost (Chen and Guestrin, 2016; Addo, Guegan and Hassani, 2018)."
    ))
    story.append(body(
        "The negative outcomes class is relatively uncommon, thus in addition to the standard accuracy I report recall, precision, F1 score, and AUC (He and Garcia, 2009). SHAP and LIME are two common model explanation methods (Lundberg and Lee, 2017; Ribeiro, Singh and Guestrin, 2016). However, they warned Kaufman et al. (2012), a label which they construct directly from another, “could appear to be the most powerful predictor on test data and then fail to do well in production,” (p. 8)."
    ))
    story.append(body(
        "I noticed one feature like that: risk_leak."
    ))
    story.append(body(
        "I checked SEX, EDUCATION, and MARRIAGE in the data as old labels sometimes bring biases like age or gender-related biases into data (Barocas and Selbst, 2016)."
    ))

    story.append(h2("Data exploration analysis (EDA)"))
    story.append(body(
        "The class outcome is highly unbalanced. 28,132 clients didn't default (80.9% total) and 6,656 clients did, so the ratio was approximately 4.23 to 1. Even a dummy model that says all clients do not default gives 80.9% of accuracy, but at zero prediction of any actual defaults."
    ))
    story.append(body(
        "Therefore, I also included recall, precision, F1 score and AUC apart from overall accuracy."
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
    story.append(h1("Chapter Two"))
    story.append(h2("Data preparation and model training"))
    story.append(body(
        "On opening it, I found the file, CreditCard.csv was delimited using semicolons. There were other dotty problems with LIMITBALLOG and some riskleak cells, eg. 11.695.255.355.062.700."
    ))
    story.append(body(
        "I rebuilt the log as ln(LIMITBAL) and the BILLAMTSUM as total 6-month bill, transforming riskleak strings into about 0.39-1.40."
    ))
    story.append(body(
        "I then derived RISKRATING, which has a mean 0.192 (the default rate) and a 0.969 correlation with the label. Five models all achieved an AUC of 1.00 and I thus left the field out of Chapter Three (Kaufman et al., 2012). I keep RISKRATING as I regard it as a grouping into possibly subjective categories. The variable LIMITBAL, SEX, EDUCATION, MARRIAGE, AGE, PAYAMT1 and PAY_AMT2 each contain around 1,710-1,770 missing cells in 10,491 rows (30.2%)."
    ))
    story.append(body(
        "Deleting rows would mean losing nearly a third of the file and would so I filled those which were numeric using median values on the training set and categoricals with mode, also only fit to the training data (Pedregosa et al., 2011)."
    ))
    story.append(body(
        "The zero, five and six values in EDUCATION were moved into four, while zero values in MARRIAGE were moved into three (Yeh and Lien, 2009). Categories were then one-hot coded. The numeric features, including PAY_*, were scaled so that the linear and k-NN approaches were not totally driven by the magnitude of the bill amount."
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
        "I note that 20,000 = ln (9.9), and indeed, 9.9 is the average value for LIMITBALLOG in clean data. Sex is recorded as a string to prevent the 1 and 2 representing categories being conflated into ordinals with meaningful differences. I do not lose any rows."
    ))
    story.append(body(
        "Following a split to training (27,830 rows / 19.1% default) and test (6,958 rows / 19.1% default, 80%/20%) data and using library default settings with no weighting to classes (see appendix A), I train six approaches: logistic regression, linear SVM (LinearSVC with Platt scaling), an unpruned tree, random forests, k-NN and XGBoost."
    ))
    story.append(body(
        "I chose not to train a kernelised SVM because I could foresee training it on 27,830 rows + 50 country dummy variables would take forever. I included the linear models as standard baselines, as suggested by Lessmann et al. (2015), and forest and XGBoost to check for higher-order interactions. I would, later on, revisit classes weights, so I will just left them as they were, untreated."
    ))

    # CHAPTER THREE
    story.append(h1("Chapter Three"))
    story.append(h2("Model tuning, evaluation and interpretation"))
    story.append(body(
        "If I remove risk_leak in, five models become ‘perfect’ for the test data (k-NN only has AUC 0.996), and they don't deserve to be in this group, as they are simply learning about the label leaking through. Table 3 shows the values without that predictor removed. Note that accuracy, precision and recall are shown as calculated by classifying the instance to the default class at a threshold of 0.5."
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
        "The default Random Forest does best at separating the classes in terms of AUC (0.874), accuracy (0.859) and precision (0.815). This model has only managed to pick out 34.1% of the defaulters. The linear models achieve a comparable level of AUC (around 0.75)."
    ))
    story.append(body(
        "Here the recall sits around 0.25 for all models."
    ))
    story.append(body(
        "The unpruned tree overfits quite badly (AUC = 0.667) and at 0.5 cut-off, a lot of defaults get missed (Figure 8). The forest is still clearly above other ROC curves shown in Figure 9."
    ))
    story.append(body(
        "The following shows the results for when the tuned models produced with RandomizedSearchCV are evaluated: For XGBoost, 250 trees, depth 3, learning rate 0.05 and scaleposweight = 2 are chosen. Test AUC barely increases (0.791), but the recall improves significantly (0.336 -> 0.461), as does the F1-score (0.459 -> 0.517). For the Random Forest the parameters 600 trees, minsamplesleaf = 2 and class_weight='balanced' are chosen."
    ))
    story.append(body(
        "Against the un-tuned forest, AUC drops (0.874 -> 0.841) but it improves in terms of both recall and F1-score (0.341 -> 0.533 and 0.459 -> 0.570, respectively) as seen in Figure 10."
    ))
    story.append(body(
        "Personally, if a mis-classifying of a default incurs greater penalties than the added effort of manually checking the identified loan — which is generally the case — I would choose the tuned forest rather than the un-tuned forest due to the AUC of the former being ‘good enough’."
    ))
    story.append(fig("fig10_tuning_comparison.png", "Figure 10. Default random forest versus tuned random forest versus tuned XGBoost."))
    story.append(body(
        "Figure 11, generated by analyzing the tuned XGBoost (again without riskleak as an independent variable) using SHAP analysis, indicates that PAY0 leads in importance (also evident from Figure 12). A positive PAY0, representing an increase in late payment over the previous payment duration, increases the probability of default, which appears consistent with Figure 5 above. The RISKRATING parameter where it is the default dummy (value=1) decreases probability of default while a greater LIMIT_BAL decreases this too."
    ))
    story.append(body(
        "The BILLAMTSUM parameter along with PAY_AMT variables is less useful."
    ))
    story.append(body(
        "This would suggest that what people already owe (billamtsum), compared to how they paid this last time (pay status of last months), is less important than recent repayment. I found that the city parameters were insignificant and did not even turn up in the list, the consistent pattern I saw was that recent payment behavior overrides demographic information, which is also mentioned by Yeh and Lien (2009)."
    ))
    story.append(fig("fig11_shap_summary.png", "Figure 11. SHAP summary, tuned XGBoost without risk_leak (800 test cases)."))
    story.append(fig("fig12_shap_bar.png", "Figure 12. Mean |SHAP| for the same model."))

    # CLOSING STATEMENT
    story.append(h1("Closing statement"))
    story.append(h2("What I observed"))
    story.append(body(
        "The non-anomalous trees outcompete linear models and the non-anomalous kNN, as expected per Lessmann et al. (2015). The default forest performs best on AUC (0.874)."
    ))
    story.append(body(
        "The class-weighted tuned forest is best on F1 (0.570) and recall (0.533)."
    ))
    story.append(body(
        "Perfect scores with the anomaly in the data merely represent contamination, as described by Kaufman et al. (2012). According to SHAP, PAY0, interior risk and the credit limit are the main drivings factors, and BILL_AMT_SUM only plays a minor role."
    ))
    story.append(h2("Weaknesses"))
    story.append(body(
        "Median and mode imputation are an implicit assumption that blanks in the data are of no warning."
    ))
    story.append(body(
        "Since 30.2 percent of rows contain nonresponses to at least one variable, a missingness feature would possibly influence the fit significantly."
    ))
    story.append(body(
        "Moreover, RISK_RATING could also possibly contain an implicit underwriters' view; since men and high-school clients are overrepresented as defaulters in this dataset, a model that includes SEX or EDUCATION may propagate this disparity. Furthermore, given that the dataset stems from 2005 in Taiwan, some LIMIT_BAL of as high as 5.6 million NT$ may reflect file errors and not realistic values."
    ))
    story.append(h2("Further actions"))
    story.append(body(
        "3 actions are necessitated by the observations."
    ))
    story.append(body(
        "First, to avoid risk-leak's widespread contaminating influence, Exclude it from deployment, test any potential linkage between RISK_RATING and the target variable, and ensure the AUC equals 1.00 outcome can be ethically defended. Second, avoid arbitrary 0.5 cutoff. Instead, adapt it based on business cost, and consider using SMOTE to supplement class-weightting to boost recall by from 0.341 to 0.533."
    ))
    story.append(body(
        "Third, Train a model that doesn’t use SEX and EDUCATION and report any gaps in equalized-odds values before (Figure 4) the results are put into actual use."
    ))

    story.append(h1("Bibliography"))
    refs = [
        "Addo, P. M., Guegan, D. And Hassani, B. (2018) ‘Credit risk analysis using machine and deep learning models’, Risks, 6(2). P. 38.",
        "Barocas, S. And Selbst, A. D. (2016) ‘Big data's disparate impact’, California Law Review. 104(3), pp. 671-732.",
        "Breiman, L. (2001) ‘Random forests’, Machine Learning. 45(1), pp. 5-32.",
        "Brown, I. And Mues, C. (2012) ‘An experimental comparison of classification algorithms for imbalanced credit scoring data sets’, Expert Systems with Applications. 39(3), pp. 3446-3453.",
        "Chen, T. And Guestrin, C. (2016) ‘XGBoost: A scalable tree boosting system’, in Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining. New York: ACM. Pp. 785-794.",
        "Cursor (2026) Cursor AI coding assistant. Available at: https://cursor.com (Accessed: 24 August 2026).",
        "He, H. And Garcia, E. A. (2009) ‘Learning from imbalanced data’, IEEE Transactions on Knowledge and Data Engineering. 21(9), pp. 1263-1284.",
        "Kaufman, S., Rosset, S., Perlich, C. And Stitelman, O. (2012) ‘Leakage in data mining: Formulation, detection, and avoidance’, ACM Transactions on Knowledge Discovery from Data. 6(4), pp. 1-21.",
        "Lessmann, S., Baesens, B., Seow, H. V. And Thomas, L. C. (2015) ‘Benchmarking state-of-the-art classification algorithms for credit scoring: An update of research’, European Journal of Operational Research. 247(1), pp. 124-136.",
        "Lundberg, S. M. And Lee, S. I. (2017) ‘A unified approach to interpreting model predictions’, in Advances in Neural Information Processing Systems 30. Curran Associates. Pp. 4765-4774.",
        "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M. And Duchesnay, . (2011) ‘Scikit-learn: Machine learning in Python’, Journal of Machine Learning Research. 12, pp. 2825-2830.",
        "Ribeiro, M. T., Singh, S. And Guestrin, C. (2016) ‘“Why should I trust you?” Explaining the predictions of any classifier’, in Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining. New York: ACM. Pp. 1135-1144.",
        "SuperHumanizer (2026) SuperHumanizer AI text humanizer. Available at: https://superhumanizer.ai/ (Accessed: 24 August 2026).",
        "Yeh, I. C. And Lien, C. H. (2009) ‘The comparisons of data mining techniques for the predictive accuracy of probability of default of credit card clients’, Expert Systems with Applications. 36(2), pp. 2473-2480.",
    ]
    for r in refs:
        story.append(Paragraph(r, S["ref"]))

    story.append(h1("Appendix"))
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
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="Predictive Modelling Using Machine Learning — revised wording — Zaeem Uz Zafar",
        author="Zaeem Uz Zafar",
    )
    doc.build(story, onFirstPage=cover_hf, onLaterPages=header_footer)
    shutil.copy2(PDF_PATH, DL_PATH)
    print("WORDCOUNT", n_words)
    print("WROTE", PDF_PATH)
    print("COPIED", DL_PATH)


if __name__ == "__main__":
    build()
