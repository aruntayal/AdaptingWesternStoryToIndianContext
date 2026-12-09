from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from config import DATA

CODES = ["ecology", "material_culture", "social_culture", "institutions", "gestures_habits", "slang_idiom",
         "offensive", "taboo", "humour", "names", "currency_units", "festivals_rituals", "social_norms"]
LEGEND = ["   ".join(f"{i} {c}" for i, c in enumerate(CODES[:7], 1)),
          "   ".join(f"{i} {c}" for i, c in enumerate(CODES[7:], 8))]

RULES = [
    "<b>Reader:</b> present-day Hindi-belt reader (UP, Bihar, MP, Rajasthan, Delhi).",
    "<b>Unit:</b> once per scene, at first mention; again in each later scene. Include foreignness 1.",
    "<b>Scene:</b> 2-digit number from the scene header, e.g. 03.",
    "<b>Span:</b> shortest exact words; situation = shortest clause; too long = first words ... last words.",
    "<b>Cat:</b> number from the list below. Two fit: 10 &gt; 12 &gt; 11 &gt; 13 &gt; rest.",
    "<b>Foreignness:</b> 3 = unknown, or wrong/jarring here (offensive, taboo, norms); 1 = ordinary in their "
    "life; 2 = known but not ordinary. Unsure: higher number + ?",
    "<b>Skip:</b> universal things (bread, river, fairy-tale king), old English (thee), Sir/Madam alone. "
    "Pen only, no AI.",
]

SMALL = ParagraphStyle("small", fontName="Helvetica", fontSize=8.5, leading=11)
TITLE = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=14, spaceAfter=3)
FIELD = ParagraphStyle("field", fontName="Helvetica", fontSize=10, leading=18)


def table(n_rows):
    rows = [["Scene", "Span (copy the exact words)", "Cat 1-13", "Foreignness 1-3"]] + [[""] * 4] * n_rows
    t = Table(rows, colWidths=[14 * mm, 122 * mm, 18 * mm, 26 * mm],
              rowHeights=[6 * mm] + [8.5 * mm] * n_rows, repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                           ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeeeee"))]))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(15 * mm, 16 * mm, LEGEND[0])
    canvas.drawString(15 * mm, 12.5 * mm, LEGEND[1])
    canvas.drawString(15 * mm, 8 * mm, "Story: ______________________________   Annotator: ______________   "
                                       "Page ___ of ___")
    canvas.restoreState()


def main():
    path = DATA / "CSI" / "paper" / "csi_marking_form.pdf"
    path.parent.mkdir(parents=True, exist_ok=True)
    parts = [Paragraph("CSI marking form", TITLE),
             Paragraph("Story title / id: ________________________________________________", FIELD),
             Paragraph("Annotator: ______________________     Date: ______________", FIELD),
             Spacer(1, 2 * mm)]
    parts += [Paragraph(f"{i}. {r}", SMALL) for i, r in enumerate(RULES, 1)]
    parts += [Spacer(1, 3 * mm), table(22), PageBreak(), table(25)]
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=14 * mm, bottomMargin=24 * mm, title="CSI marking form")
    doc.build(parts, onFirstPage=footer, onLaterPages=footer)
    print("written", path)


if __name__ == "__main__":
    main()
