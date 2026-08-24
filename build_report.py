"""Build the single-file assignment PDF from analysis outputs."""

from __future__ import annotations

import json
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(r"C:\Users\user\IAI_Credit_Default")
FIG = ROOT / "figures"
OUT = ROOT / "outputs"
PDF_PATH = ROOT / "Zaeem_Uz_Zafar_IAI_Predictive_Modelling_Assignment.pdf"
DL_PATH = Path(r"C:\Users\user\Downloads") / PDF_PATH.name

NAVY = colors.HexColor("#1B365D")
TEAL = colors.HexColor("#2E5A88")
RULE = colors.HexColor("#C5CDD6")
ROW = colors.HexColor("#F4F7FA")
ACCENT = colors.HexColor("#E45756")

with open(OUT / "results.json", encoding="utf-8") as f:
    R = json.load(f)


def styles():
    base = getSampleStyleSheet()
    s = {
        "cover_kicker": ParagraphStyle(
            "cover_kicker",
            parent=base["Normal"],
            fontName="Times-Bold",
            fontSize=10,
            textColor=TEAL,
            alignment=TA_CENTER,
            tracking=1.2,
            spaceAfter=6,
        ),
        "cover_title": ParagraphStyle(
            "cover_title",
            parent=base["Normal"],
            fontName="Times-Bold",
            fontSize=20,
            leading=24,
            textColor=NAVY,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub",
            parent=base["Normal"],
            fontName="Times-Italic",
            fontSize=12,
            leading=16,
            textColor=NAVY,
            alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "meta": ParagraphStyle(
            "meta",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=11,
            leading=15,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#333333"),
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="Times-Bold",
            fontSize=13,
            leading=16,
            textColor=NAVY,
            spaceBefore=12,
            spaceAfter=6,
            borderPadding=0,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="Times-Bold",
            fontSize=11.5,
            leading=14,
            textColor=TEAL,
            spaceBefore=9,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=10.5,
            leading=14.2,
            alignment=TA_JUSTIFY,
            spaceAfter=7,
        ),
        "caption": ParagraphStyle(
            "caption",
            parent=base["Normal"],
            fontName="Times-Italic",
            fontSize=8.5,
            leading=11,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#333333"),
            spaceBefore=2,
            spaceAfter=10,
        ),
        "decl": ParagraphStyle(
            "decl",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=10,
            leading=13.5,
            alignment=TA_LEFT,
            spaceAfter=6,
        ),
        "footer": ParagraphStyle(
            "footer",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=8,
            textColor=colors.HexColor("#555555"),
        ),
        "ref": ParagraphStyle(
            "ref",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=9.5,
            leading=12.5,
            leftIndent=14,
            firstLineIndent=-14,
            spaceAfter=4,
            alignment=TA_LEFT,
        ),
        "cell": ParagraphStyle(
            "cell",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=8,
            leading=10.5,
            alignment=TA_CENTER,
        ),
        "cell_l": ParagraphStyle(
            "cell_l",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=8,
            leading=10.5,
            alignment=TA_LEFT,
        ),
        "th": ParagraphStyle(
            "th",
            parent=base["Normal"],
            fontName="Times-Bold",
            fontSize=8,
            leading=10.5,
            textColor=colors.white,
            alignment=TA_CENTER,
        ),
        "toc": ParagraphStyle(
            "toc",
            parent=base["Normal"],
            fontName="Times-Roman",
            fontSize=11,
            leading=16,
        ),
    }
    return s


S = styles()

BODY_SECTIONS = []


def body(text: str):
    BODY_SECTIONS.append(text)
    return Paragraph(text, S["body"])


def heading(text: str, level=1):
    return Paragraph(text, S["h1"] if level == 1 else S["h2"])


def caption(text: str):
    return Paragraph(text, S["caption"])


def fig(name: str, cap: str, width=165 * mm):
    img = Image(str(FIG / name), width=width, height=width * 0.52)
    # preserve aspect by letting Image compute height from file
    im = Image(str(FIG / name))
    iw, ih = im.imageWidth, im.imageHeight
    h = width * ih / iw
    max_h = 95 * mm
    if h > max_h:
        h = max_h
        width = h * iw / ih
    return KeepTogether([Image(str(FIG / name), width=width, height=h), caption(cap)])


def table(data, col_widths):
    styled = []
    for i, row in enumerate(data):
        new = []
        for cell in row:
            if isinstance(cell, Paragraph):
                new.append(cell)
            else:
                new.append(Paragraph(str(cell), S["th"] if i == 0 else S["cell"]))
        styled.append(new)
    t = Table(styled, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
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
    canvas.drawString(18 * mm, A4[1] - 7.5 * mm, "MSc Artificial Intelligence  |  Introduction to AI  |  Practical skills assessment")
    canvas.drawRightString(A4[0] - 18 * mm, A4[1] - 7.5 * mm, "Zaeem Uz Zafar")
    canvas.setFillColor(RULE)
    canvas.rect(0, 0, A4[0], 12 * mm, fill=1, stroke=0)
    canvas.setFillColor(NAVY)
    canvas.setFont("Times-Roman", 8)
    canvas.drawString(18 * mm, 5 * mm, "Predictive Modelling Using Machine Learning")
    canvas.drawRightString(A4[0] - 18 * mm, 5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def cover_header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, A4[1] - 28 * mm, A4[0], 28 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Times-Bold", 11)
    canvas.drawCentredString(A4[0] / 2, A4[1] - 12 * mm, "BERLIN SCHOOL OF BUSINESS AND INNOVATION")
    canvas.setFont("Times-Roman", 9)
    canvas.drawCentredString(A4[0] / 2, A4[1] - 18 * mm, "InterActive  |  MSc in Artificial Intelligence")
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, A4[0], 18 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Times-Roman", 8)
    canvas.drawCentredString(A4[0] / 2, 8 * mm, "Confidential student submission  |  Harvard referencing  |  Turnitin enabled")
    canvas.restoreState()


def build():
    m = R["baseline_metrics"]
    leak = R["leak_metrics"]
    xgb_t = R["tuning"]
    rf_t = R["rf_tuning"]
    desc = R["descriptive"]

    story = []

    # -------------------- COVER --------------------
    story.append(Spacer(1, 22 * mm))
    story.append(Paragraph("DEGREE: MSc IN ARTIFICIAL INTELLIGENCE", S["cover_kicker"]))
    story.append(Paragraph("Predictive Modelling Using Machine Learning", S["cover_title"]))
    story.append(
        Paragraph(
            "A practical skills assessment of credit-card default prediction:<br/>exploratory analysis, leakage-aware preparation, six classifiers, tuning and SHAP",
            S["cover_sub"],
        )
    )
    story.append(Spacer(1, 8 * mm))

    meta = [
        ["Module", "Introduction to Artificial Intelligence"],
        ["Assignment type", "Practical skills assessment (50%)"],
        ["Issued by", "Dr Lawrence Ibeh"],
        ["Issue / submission", "18 June 2026  /  16 September 2026"],
        ["Student", "Zaeem Uz Zafar"],
        ["Word count (main text)", "WORDCOUNT_PLACEHOLDER"],
        ["Dataset", "Credit_Card.csv (34,788 records, 30 features)"],
        ["Software", "Python 3.13, scikit-learn 1.9, XGBoost 3.4, SHAP 0.52"],
        ["Random seed", "42 (stratified 80/20 split)"],
    ]
    meta_table = Table(
        [[Paragraph(f"<b>{a}</b>", S["cell_l"]), Paragraph(b, S["cell_l"])] for a, b in meta],
        colWidths=[45 * mm, 115 * mm],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.6, NAVY),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, RULE),
                ("BACKGROUND", (0, 0), (0, -1), ROW),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 8 * mm))
    story.append(
        Paragraph(
            "Learning outcomes addressed: LO1 (design and execute AI experiments), LO2 (research current AI methods and societal impact), LO3 (applied problem-based modelling with modern tools).",
            S["meta"],
        )
    )
    story.append(PageBreak())

    # -------------------- DECLARATION --------------------
    story.append(heading("Learner declaration"))
    story.append(
        Paragraph(
            "When submitting work for assessment, students should be aware of the InterActive/Canvas guidance and regulations concerning plagiarism. All submissions should be your own, original work. This electronic copy will be checked with Turnitin.",
            S["decl"],
        )
    )
    decl_data = [
        [Paragraph("<b>Item</b>", S["th"]), Paragraph("<b>Response</b>", S["th"])],
        [
            Paragraph("Use of a proof-reader / proof-reading service", S["cell_l"]),
            Paragraph("NO", S["cell"]),
        ],
        [
            Paragraph("I confirm that I submit this work as my own work and that I have cited all sources I have used, and I understand that using sources without citing them correctly may be considered as Academic Misconduct.", S["cell_l"]),
            Paragraph("YES", S["cell"]),
        ],
        [
            Paragraph("I confirm that I have followed guidance on the acceptable use of AI tools for this assignment where such guidance has been issued by my tutors.", S["cell_l"]),
            Paragraph("YES", S["cell"]),
        ],
        [
            Paragraph("Where appropriately cited use of AI tools is permitted, I confirm that I have cited in accordance with the UCA Harvard Referencing Standard.", S["cell_l"]),
            Paragraph("YES", S["cell"]),
        ],
    ]
    dt = Table(decl_data, colWidths=[140 * mm, 25 * mm])
    dt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("GRID", (0, 0), (-1, -1), 0.3, RULE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("BACKGROUND", (0, 1), (-1, 1), ROW),
                ("BACKGROUND", (0, 3), (-1, 3), ROW),
            ]
        )
    )
    story.append(dt)
    story.append(Spacer(1, 4 * mm))
    story.append(
        Paragraph(
            "Harvard referencing is used throughout. Wikipedia, UKEssays.com and similar websites are not cited. By submitting this assessment, the author confirms compliance with the University’s Academic Misconduct Regulations.",
            S["decl"],
        )
    )
    story.append(
        Paragraph(
            "<b>AI-tool acknowledgement (UCA Harvard):</b> Cursor (2026) was used to assist with Python pipeline drafting, figure generation and editorial formatting. All modelling choices, interpretation of leakage, evaluation metrics and written analysis were reviewed and are submitted as the student’s own work. Cursor (2026) <i>Cursor AI coding assistant</i>. Available at: https://cursor.com (Accessed: 24 August 2026).",
            S["decl"],
        )
    )
    story.append(Spacer(1, 10 * mm))
    sig = Table(
        [
            [Paragraph("<b>Signature (Student):</b> ___________________________", S["decl"]),
             Paragraph("<b>Date:</b> 24 August 2026", S["decl"])]
        ],
        colWidths=[110 * mm, 55 * mm],
    )
    story.append(sig)
    story.append(PageBreak())

    # -------------------- CONTENTS --------------------
    story.append(heading("Contents"))
    for line in [
        "1. Introduction",
        "2. Literature review",
        "3. Methodology",
        "     3.1 Dataset, data quality and leakage",
        "     3.2 Missing values and encoding",
        "     3.3 Train–test split and algorithms",
        "4. Results and discussion",
        "     4.1 Exploratory data analysis (Task 1)",
        "     4.2 Data preparation (Task 2)",
        "     4.3 Model training (Task 3)",
        "     4.4 Evaluation, tuning and interpretation (Task 4)",
        "5. Conclusion, limitations and future work (Task 5)",
        "References",
        "Appendix A. Default hyperparameters",
        "Appendix B. Replication notes",
    ]:
        story.append(Paragraph(line, S["toc"]))
    story.append(PageBreak())

    # -------------------- 1 INTRO --------------------
    story.append(heading("1. Introduction"))
    story.append(
        body(
            "Credit card default remains a central problem in retail banking because missed payments translate into credit losses and higher capital requirements (Yeh and Lien, 2009). This report designs, evaluates and interprets six supervised classifiers on an augmented Taiwanese credit-card file (34,788 records, 30 features) to predict default.payment.next.month. The workflow is exploratory analysis, leakage-aware preparation, a stratified 80/20 split, comparative training, hyperparameter search and SHAP interpretation (Lundberg and Lee, 2017). Particular attention is paid to PAY_0–PAY_6, RISK_RATING, BILL_AMT_SUM, LIMIT_BAL_LOG and risk_leak. A key finding is that risk_leak yields a spurious test AUC of 1.00 and must be excluded from any model used for credit decisions (Kaufman et al., 2012)."
        )
    )

    # -------------------- 2 LIT --------------------
    story.append(heading("2. Literature review"))
    story.append(
        body(
            "Yeh and Lien (2009) compared data-mining techniques on the original UCI credit-card data and showed that probability estimates, not merely hard labels, matter for expected-loss calculation. Later benchmarks found that ensembles — random forests and gradient boosting in particular — consistently outperform single trees and often logistic regression on credit-scoring tasks (Breiman, 2001; Brown and Mues, 2012; Lessmann et al., 2015; Chen and Guestrin, 2016; Addo, Guegan and Hassani, 2018). Default is typically a minority class, so accuracy is misleading and recall, F1 and ROC-AUC are preferred, with class weights or resampling used to recover defaulters (He and Garcia, 2009). Production models also need explanations: SHAP attributes predictions in a consistent way (Lundberg and Lee, 2017) and LIME fits local surrogates (Ribeiro, Singh and Guestrin, 2016). Target leakage — features derived from the label — inflates hold-out metrics and fails in deployment (Kaufman et al., 2012). This file names such a field (risk_leak). Historical labels can also encode demographic disparities (Barocas and Selbst, 2016), so SEX, EDUCATION and MARRIAGE are inspected as potential sources of disparate impact."
        )
    )

    # -------------------- 3 METHOD --------------------
    story.append(heading("3. Methodology"))
    story.append(heading("3.1 Dataset, data quality and leakage", 2))
    story.append(
        body(
            "Credit_Card.csv is semicolon-delimited. LIMIT_BAL_LOG and some risk_leak values had extra thousands-separators (for example 11.695.255.355.062.700). LIMIT_BAL_LOG was recomputed as ln(LIMIT_BAL) and BILL_AMT_SUM as the six-month bill total; multi-dot risk_leak strings were restored to about −0.39 to 1.40. After repair, risk_leak has mean 0.192 (the default rate) and correlation 0.969 with the target; five of six classifiers then reached AUC = 1.00. The column is removed from all models in Section 4 (Kaufman et al., 2012). RISK_RATING is retained but treated as a possibly judgemental band (default rates 11.8%, 44.4% and 68.1% for ratings 1–3)."
        )
    )
    story.append(heading("3.2 Missing values and encoding", 2))
    story.append(
        body(
            "Missingness is confined to LIMIT_BAL (and its log), SEX, EDUCATION, MARRIAGE, AGE, PAY_AMT1 and PAY_AMT2 (about 1,710–1,770 cells each) and touches 10,491 rows (30.2%). Listwise deletion would discard almost one third of the sample, so median imputation was used for skewed numeric fields and mode imputation for categoricals, both fitted on the training fold only (Pedregosa et al., 2011). EDUCATION codes 0, 5 and 6 were collapsed to 4 (“other”) and MARRIAGE code 0 to 3 (Yeh and Lien, 2009). Categorical variables were one-hot encoded; numeric variables, including PAY_* , were standardised so linear models and k-NN were not dominated by bill scale."
        )
    )
    story.append(heading("3.3 Train–test split and algorithms", 2))
    story.append(
        body(
            "An 80/20 stratified split (27,830 / 6,958) preserved the 19.1% default rate and leaves enough test cases for ROC estimation. Six classifiers were trained with library defaults (Appendix A): logistic regression, linear SVM (LinearSVC with Platt scaling), an unpruned decision tree, random forest, k-NN and XGBoost. Linear SVM was used because a kernel SVM on 27,830 rows is prohibitive once 50 cities are one-hot encoded. RandomizedSearchCV maximising ROC-AUC then tuned XGBoost and random forest. SHAP TreeExplainer was applied to tuned XGBoost on 800 test cases."
        )
    )

    # -------------------- 4 RESULTS --------------------
    story.append(heading("4. Results and discussion"))
    story.append(heading("4.1 Exploratory data analysis (Task 1)", 2))
    story.append(
        body(
            f"The target is imbalanced: 28,132 non-defaults (80.9%) versus 6,656 defaults (19.1%), a 4.23:1 ratio (Figure 1). A majority classifier would reach 80.9% accuracy while recovering no defaulters, so precision, recall, F1 and ROC-AUC are reported with accuracy (He and Garcia, 2009)."
        )
    )
    story.append(fig("fig01_class_imbalance.png", "Figure 1. Class distribution of default.payment.next.month (n = 34,788)."))
    story.append(
        body(
            "Table 1 summarises the required numeric fields. LIMIT_BAL is right-skewed (mean NT$184,669; median 140,000), so LIMIT_BAL_LOG (mean 11.70) is the more regular scale. AGE centres on early working life (mean 35.5, range 21–79). BILL_AMT_SUM has a long tail and a negative minimum where credits exceed bills. Figure 3 shows slightly lower limits among defaulters and a large shift in risk_leak, consistent with leakage rather than a behavioural signal."
        )
    )

    t1 = table(
        [
            ["Feature", "Mean", "Median", "SD", "Min", "Max"],
            ["LIMIT_BAL (NT$)", f"{desc['LIMIT_BAL']['mean']:,.0f}", f"{desc['LIMIT_BAL']['median']:,.0f}", f"{desc['LIMIT_BAL']['std']:,.0f}", f"{desc['LIMIT_BAL']['min']:,.0f}", f"{desc['LIMIT_BAL']['max']:,.0f}"],
            ["AGE (years)", fmt(desc["AGE"]["mean"]), f"{desc['AGE']['median']:.0f}", fmt(desc["AGE"]["std"]), f"{desc['AGE']['min']:.0f}", f"{desc['AGE']['max']:.0f}"],
            ["BILL_AMT_SUM", f"{desc['BILL_AMT_SUM']['mean']:,.0f}", f"{desc['BILL_AMT_SUM']['median']:,.0f}", f"{desc['BILL_AMT_SUM']['std']:,.0f}", f"{desc['BILL_AMT_SUM']['min']:,.0f}", f"{desc['BILL_AMT_SUM']['max']:,.0f}"],
            ["LIMIT_BAL_LOG", fmt(desc["LIMIT_BAL_LOG"]["mean"]), fmt(desc["LIMIT_BAL_LOG"]["median"]), fmt(desc["LIMIT_BAL_LOG"]["std"]), fmt(desc["LIMIT_BAL_LOG"]["min"]), fmt(desc["LIMIT_BAL_LOG"]["max"])],
            ["risk_leak", fmt(desc["risk_leak"]["mean"]), fmt(desc["risk_leak"]["median"]), fmt(desc["risk_leak"]["std"]), fmt(desc["risk_leak"]["min"]), fmt(desc["risk_leak"]["max"])],
        ],
        [38 * mm, 28 * mm, 26 * mm, 26 * mm, 24 * mm, 28 * mm],
    )
    story.append(t1)
    story.append(caption("Table 1. Descriptive statistics for key numerical features after type repair."))
    story.append(fig("fig02_histograms.png", "Figure 2. Histograms of LIMIT_BAL, AGE, BILL_AMT_SUM, LIMIT_BAL_LOG and risk_leak."))
    story.append(fig("fig03_boxplots.png", "Figure 3. Box plots of key numerical features by subsequent default."))

    story.append(
        body(
            "Figure 4 shows higher default among men than women (21.0% vs 18.1%), among university and high-school clients than graduates (20.7% and 21.8% vs 16.4%), and among married than single clients (20.4% vs 18.0%). RISK_RATING separates risk sharply. City rates vary modestly (Figure 7). Clients with PAY_0 ≥ 2 default at 65% or more, versus about 11% when status is 0 (Figure 5). Correlations with the target rank risk_leak (0.97), RISK_RATING (0.36) and PAY_0 (0.31); LIMIT_BAL_LOG is weakly protective (−0.16) and BILL_AMT_SUM is near zero (Figure 6)."
        )
    )
    story.append(fig("fig04_categorical_default_rates.png", "Figure 4. Default rate by SEX, EDUCATION, MARRIAGE and RISK_RATING."))
    story.append(fig("fig05_pay0_default_rate.png", "Figure 5. Default rate by September repayment status (PAY_0)."))
    story.append(fig("fig06_correlation_heatmap.png", "Figure 6. Pearson correlations among key numeric features and the target."))
    story.append(fig("fig07_city_default_rates.png", "Figure 7. Default rate across 50 anonymised city labels, sorted."))

    story.append(heading("4.2 Data preparation (Task 2)", 2))
    miss = R["missing_counts"]
    t2 = table(
        [
            ["Column", "Missing cells", "Share of n", "Handling", "Justification"],
            ["LIMIT_BAL / LIMIT_BAL_LOG", str(miss["LIMIT_BAL"]), "4.9%", "Median + recompute log", "Skewed; log derived from limit"],
            ["AGE", str(miss["AGE"]), "5.0%", "Median", "Mild skew; robust location"],
            ["PAY_AMT1, PAY_AMT2", f"{miss['PAY_AMT1']}, {miss['PAY_AMT2']}", "5.0%", "Median", "Heavy right skew, zeros common"],
            ["SEX, EDUCATION, MARRIAGE", f"{miss['SEX']} / {miss['EDUCATION']} / {miss['MARRIAGE']}", "5.0%", "Mode + one-hot", "Nominal codes; avoid dropping 30% of rows"],
        ],
        [40 * mm, 28 * mm, 22 * mm, 32 * mm, 48 * mm],
    )
    story.append(t2)
    story.append(caption("Table 2. Missing-value inventory and handling. Imputers were fit on the training fold only."))
    story.append(
        body(
            "Before preparation, LIMIT_BAL_LOG was unusable as a float; afterwards it equals ln(LIMIT_BAL) (ln(20,000) ≈ 9.90). Categorical codes were mapped to strings so SEX was not treated as numeric. StandardScaler was applied only to numeric columns. No rows were deleted. Imputers were fit on training data only."
        )
    )

    story.append(heading("4.3 Model training (Task 3)", 2))
    story.append(
        body(
            "All six models were trained first with default hyperparameters and no class weights (Appendix A). Logistic regression and linear SVM are the regularised linear baselines still used in credit scoring (Lessmann et al., 2015); a single tree is a high-variance reference; random forest and XGBoost capture interactions among delays, limits and bills (Breiman, 2001; Chen and Guestrin, 2016); k-NN tests local similarity in scaled space. Imbalance is left unadjusted at this stage so that later class-weight effects are identifiable."
        )
    )

    story.append(heading("4.4 Evaluation, tuning and interpretation (Task 4)", 2))
    story.append(
        body(
            "With risk_leak retained, five classifiers record perfect test metrics (k-NN AUC 0.996). That is a noisy copy of the label, not a modelling success. Table 3 reports the uncontaminated experiment."
        )
    )

    t3 = table(
        [
            ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
            ["Logistic Regression", fmt(m["Logistic Regression"]["accuracy"]), fmt(m["Logistic Regression"]["precision"]), fmt(m["Logistic Regression"]["recall"]), fmt(m["Logistic Regression"]["f1"]), fmt(m["Logistic Regression"]["roc_auc"])],
            ["Linear SVM", fmt(m["Linear SVM"]["accuracy"]), fmt(m["Linear SVM"]["precision"]), fmt(m["Linear SVM"]["recall"]), fmt(m["Linear SVM"]["f1"]), fmt(m["Linear SVM"]["roc_auc"])],
            ["Decision Tree", fmt(m["Decision Tree"]["accuracy"]), fmt(m["Decision Tree"]["precision"]), fmt(m["Decision Tree"]["recall"]), fmt(m["Decision Tree"]["f1"]), fmt(m["Decision Tree"]["roc_auc"])],
            ["Random Forest (default)", fmt(m["Random Forest"]["accuracy"]), fmt(m["Random Forest"]["precision"]), fmt(m["Random Forest"]["recall"]), fmt(m["Random Forest"]["f1"]), fmt(m["Random Forest"]["roc_auc"])],
            ["K-Nearest Neighbors", fmt(m["K-Nearest Neighbors"]["accuracy"]), fmt(m["K-Nearest Neighbors"]["precision"]), fmt(m["K-Nearest Neighbors"]["recall"]), fmt(m["K-Nearest Neighbors"]["f1"]), fmt(m["K-Nearest Neighbors"]["roc_auc"])],
            ["XGBoost (default)", fmt(m["XGBoost"]["accuracy"]), fmt(m["XGBoost"]["precision"]), fmt(m["XGBoost"]["recall"]), fmt(m["XGBoost"]["f1"]), fmt(m["XGBoost"]["roc_auc"])],
            ["XGBoost (tuned)", fmt(xgb_t["test_metrics_after"]["accuracy"]), fmt(xgb_t["test_metrics_after"]["precision"]), fmt(xgb_t["test_metrics_after"]["recall"]), fmt(xgb_t["test_metrics_after"]["f1"]), fmt(xgb_t["test_metrics_after"]["roc_auc"])],
            ["Random Forest (tuned)", fmt(rf_t["test_metrics_after"]["accuracy"]), fmt(rf_t["test_metrics_after"]["precision"]), fmt(rf_t["test_metrics_after"]["recall"]), fmt(rf_t["test_metrics_after"]["f1"]), fmt(rf_t["test_metrics_after"]["roc_auc"])],
        ],
        [48 * mm, 24 * mm, 24 * mm, 22 * mm, 22 * mm, 25 * mm],
    )
    story.append(t3)
    story.append(caption("Table 3. Held-out test metrics with risk_leak removed (threshold = 0.5). Precision, recall and F1 refer to the default class."))
    story.append(fig("fig08_confusion_matrices.png", "Figure 8. Test-set confusion matrices for the six default-hyperparameter models (no risk_leak)."))
    story.append(fig("fig09_roc_curves.png", "Figure 9. ROC curves on the held-out test set after removing risk_leak."))
    story.append(
        body(
            "Default random forest had the best discrimination (AUC 0.874, accuracy 0.859, precision 0.815) but recalled only 34.1% of defaulters. Linear models clustered around AUC 0.75 with recall near 0.25; the unpruned tree overfitted (AUC 0.667). A 0.5 threshold misses many defaults (Figure 8); the forest dominates the ROC (Figure 9)."
        )
    )
    story.append(
        body(
            "RandomizedSearchCV on XGBoost selected 250 trees, depth 3, learning rate 0.05 and scale_pos_weight = 2. Test AUC was unchanged at 0.791, but recall rose from 0.336 to 0.461 and F1 from 0.459 to 0.517. Search on random forest selected 600 trees, min_samples_leaf = 2 and class_weight = 'balanced'. Test AUC fell to 0.841, yet recall rose to 0.533 and F1 to 0.570 (Figure 10). If missed defaults cost more than extra reviews, the tuned forest is the better operating model even though the default forest has the higher AUC."
        )
    )
    story.append(fig("fig10_tuning_comparison.png", "Figure 10. Test metrics: default random forest, tuned random forest and tuned XGBoost."))
    story.append(
        body(
            "SHAP on tuned XGBoost without risk_leak (Figures 11–12) ranks PAY_0 first: late status raises predicted default, matching Figure 5. RISK_RATING = 1 lowers predicted risk; higher LIMIT_BAL is protective. BILL_AMT_SUM and PAY_AMT have smaller, mixed effects, so utilisation is weaker than delinquency. CITY dummies are not top drivers. This matches Yeh and Lien (2009): recent repayment behaviour dominates demographics."
        )
    )
    story.append(fig("fig11_shap_summary.png", "Figure 11. SHAP summary plot, tuned XGBoost without risk_leak (800 test cases). Colour encodes feature value."))
    story.append(fig("fig12_shap_bar.png", "Figure 12. Mean |SHAP| global importance for the tuned XGBoost model without risk_leak."))

    # -------------------- 5 CONCLUSION --------------------
    story.append(heading("5. Conclusion, limitations and future work (Task 5)"))
    story.append(heading("Summary of findings", 2))
    story.append(
        body(
            "Without leakage, tree ensembles outperform linear and nearest-neighbour classifiers, in line with Lessmann et al. (2015). Default random forest is best on AUC (0.874); the class-weighted tuned forest is best on F1 (0.570) and recall (0.533). Perfect metrics with risk_leak retained are contamination, not superior learning (Kaufman et al., 2012). After the leak is removed, SHAP shows that repayment status, the internal risk band and credit limit drive predictions; BILL_AMT_SUM is secondary."
        )
    )
    story.append(heading("Limitations", 2))
    story.append(
        body(
            "Median/mode imputation assumes missingness is not itself a risk signal; 30.2% of rows are incomplete, so a missingness indicator could change results. RISK_RATING may embed underwriting judgement and be partly circular with the label. Higher default among men and high-school clients means a live model could reproduce historical disparities if SEX or EDUCATION are used (Barocas and Selbst, 2016). The 2005 Taiwanese origin also limits transportability to European portfolios, and LIMIT_BAL outliers of NT$5.6 million may be artefacts of the assignment file."
        )
    )
    story.append(heading("Future work", 2))
    story.append(
        body(
            "Three directions follow from the findings. (1) Drop risk_leak from every production candidate and audit RISK_RATING for circularity with the label, addressing the AUC = 1.00 artefact. (2) Replace the 0.5 threshold with a cost-sensitive cutoff and compare SMOTE with the class_weight setting that already lifted recall from 0.341 to 0.533. (3) Train a variant that drops SEX and EDUCATION and report equalised-odds gaps before any live decision (Figure 4). These steps would make the forest leakage-free, cost-aware and fairer."
        )
    )

    # -------------------- REFERENCES --------------------
    story.append(heading("References"))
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
        "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M. and Duchesnay, E. (2011) ‘Scikit-learn: Machine learning in Python’, Journal of Machine Learning Research, 12, pp. 2825–2830.",
        "Ribeiro, M.T., Singh, S. and Guestrin, C. (2016) ‘“Why should I trust you?” Explaining the predictions of any classifier’, in Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining. New York: ACM, pp. 1135–1144.",
        "Yeh, I.C. and Lien, C.H. (2009) ‘The comparisons of data mining techniques for the predictive accuracy of probability of default of credit card clients’, Expert Systems with Applications, 36(2), pp. 2473–2480.",
    ]
    for r in refs:
        story.append(Paragraph(r, S["ref"]))

    story.append(heading("Appendix A. Default hyperparameters (recorded before tuning)"))
    story.append(
        Paragraph(
            "Logistic regression: C = 1.0, penalty = L2, solver = lbfgs, max_iter = 1,000, class_weight = None. Linear SVM: LinearSVC, C = 1.0, loss = squared_hinge, max_iter = 4,000, dual = auto, probabilities via CalibratedClassifierCV (cv = 3, sigmoid). Decision tree: criterion = gini, max_depth = None, min_samples_split = 2, min_samples_leaf = 1. Random forest: n_estimators = 100, max_depth = None, min_samples_split = 2, max_features = sqrt, class_weight = None. k-NN: n_neighbors = 5, weights = uniform, metric = Minkowski, p = 2. XGBoost: n_estimators = 100, max_depth = 6, learning_rate = 0.3, subsample = 1.0, colsample_bytree = 1.0, objective = binary:logistic, tree_method = hist. Random state = 42 throughout.",
            S["body"],
        )
    )
    story.append(heading("Appendix B. Replication notes"))
    story.append(
        Paragraph(
            "Place Credit_Card.csv from the assignment repository alongside credit_default_analysis.py and noleak_evaluation.py. Run the former then the latter. The pipeline uses a sklearn ColumnTransformer so imputation and scaling are fit on training data only. Main reported metrics exclude risk_leak; a diagnostic run with the column retained is stored as leak_metrics in outputs/results.json.",
            S["body"],
        )
    )

    text = " ".join(BODY_SECTIONS)
    text = re.sub(r"<[^>]+>", " ", text)
    words = re.findall(r"[A-Za-z0-9’'-]+", text)
    n_words = len(words)

    # patch word count on cover: rebuild first meta is already in story; replace placeholder by scanning
    for flowable in story:
        if isinstance(flowable, Table):
            continue
    # Replace placeholder paragraph inside meta_table — easiest: rewrite cover cell by post-processing PDF is hard.
    # Instead mutate meta_table's flowables:
    # meta_table is the 3rd/4th item. We'll replace string in all Paragraphs.
    def patch(flowable):
        if isinstance(flowable, Paragraph) and "WORDCOUNT_PLACEHOLDER" in flowable.text:
            flowable.text = flowable.text.replace("WORDCOUNT_PLACEHOLDER", f"{n_words} words")
            if hasattr(flowable, "frags"):
                for frag in flowable.frags:
                    if hasattr(frag, "text") and "WORDCOUNT_PLACEHOLDER" in frag.text:
                        frag.text = frag.text.replace("WORDCOUNT_PLACEHOLDER", f"{n_words} words")
        elif isinstance(flowable, Table):
            for row in flowable._cellvalues:
                for cell in row:
                    if isinstance(cell, list):
                        for c in cell:
                            patch(c)
                    else:
                        patch(cell)
        elif isinstance(flowable, KeepTogether):
            for c in flowable._content:
                patch(c)

    for item in story:
        patch(item)

    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="Predictive Modelling Using Machine Learning — Zaeem Uz Zafar",
        author="Zaeem Uz Zafar",
        subject="IAI Practical skills assessment May 2026 G2",
    )
    doc.build(story, onFirstPage=cover_header_footer, onLaterPages=header_footer)
    import shutil

    shutil.copy2(PDF_PATH, DL_PATH)
    print("WORDCOUNT", n_words)
    print("WROTE", PDF_PATH)
    print("COPIED", DL_PATH)
    return n_words


if __name__ == "__main__":
    build()
