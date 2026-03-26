"""
Generate a comprehensive Primary FRCA revision PDF from all transcripts.
Format: Student-Examiner conversation style with key points and diagrams.
"""

import os, re, json
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.platypus.flowables import Flowable
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, Circle
from reportlab.graphics import renderPDF

# ─── Paths ────────────────────────────────────────────────────────────────────
TRANSCRIPT_DIR = Path(r"C:\Users\Admin\Downloads\Dr Podcast\Primary\transcripts")
OUTPUT_PDF     = Path(r"C:\Users\Admin\Downloads\Dr Podcast\Primary\PrimFRCA_Complete_Revision_Guide.pdf")

# ─── Colours ──────────────────────────────────────────────────────────────────
C_NAVY   = colors.HexColor("#1a3a5c")
C_BLUE   = colors.HexColor("#2563eb")
C_TEAL   = colors.HexColor("#0891b2")
C_GREEN  = colors.HexColor("#16a34a")
C_AMBER  = colors.HexColor("#d97706")
C_RED    = colors.HexColor("#dc2626")
C_LGRAY  = colors.HexColor("#f1f5f9")
C_MGRAY  = colors.HexColor("#e2e8f0")
C_DGRAY  = colors.HexColor("#64748b")
C_WHITE  = colors.white
C_BLACK  = colors.black
C_EXAMQ  = colors.HexColor("#1e3a5f")
C_EXAMQBG= colors.HexColor("#dbeafe")
C_STUA   = colors.HexColor("#14532d")
C_STUABG = colors.HexColor("#dcfce7")
C_KEYPTS = colors.HexColor("#fef3c7")
C_KEYPTH = colors.HexColor("#92400e")
C_DIAG   = colors.HexColor("#f0f9ff")

# ─── Styles ───────────────────────────────────────────────────────────────────
def make_styles():
    base = getSampleStyleSheet()
    s = {}

    s['title'] = ParagraphStyle('title',
        fontName='Helvetica-Bold', fontSize=32, textColor=C_WHITE,
        alignment=TA_CENTER, spaceAfter=6, leading=38)

    s['subtitle'] = ParagraphStyle('subtitle',
        fontName='Helvetica', fontSize=16, textColor=C_MGRAY,
        alignment=TA_CENTER, spaceAfter=4, leading=20)

    s['section_hdr'] = ParagraphStyle('section_hdr',
        fontName='Helvetica-Bold', fontSize=20, textColor=C_WHITE,
        alignment=TA_CENTER, spaceAfter=4, leading=26)

    s['topic_title'] = ParagraphStyle('topic_title',
        fontName='Helvetica-Bold', fontSize=15, textColor=C_WHITE,
        alignment=TA_LEFT, spaceAfter=2, leading=20)

    s['toc_section'] = ParagraphStyle('toc_section',
        fontName='Helvetica-Bold', fontSize=13, textColor=C_NAVY,
        spaceAfter=4, spaceBefore=10)

    s['toc_item'] = ParagraphStyle('toc_item',
        fontName='Helvetica', fontSize=10, textColor=colors.black,
        leftIndent=12, spaceAfter=1)

    s['examiner'] = ParagraphStyle('examiner',
        fontName='Helvetica-Bold', fontSize=10, textColor=C_EXAMQ,
        spaceAfter=2, spaceBefore=6, leading=14)

    s['student'] = ParagraphStyle('student',
        fontName='Helvetica', fontSize=10, textColor=C_STUA,
        spaceAfter=2, spaceBefore=2, leading=14, alignment=TA_JUSTIFY)

    s['keypoint_hdr'] = ParagraphStyle('keypoint_hdr',
        fontName='Helvetica-Bold', fontSize=10, textColor=C_KEYPTH,
        spaceAfter=2, leading=13)

    s['keypoint'] = ParagraphStyle('keypoint',
        fontName='Helvetica', fontSize=9.5, textColor=colors.black,
        leftIndent=8, spaceAfter=1, leading=13)

    s['diagram_label'] = ParagraphStyle('diagram_label',
        fontName='Helvetica-Bold', fontSize=9, textColor=C_TEAL,
        alignment=TA_CENTER, spaceAfter=2)

    s['normal'] = ParagraphStyle('normal',
        fontName='Helvetica', fontSize=10, textColor=colors.black,
        spaceAfter=3, leading=14, alignment=TA_JUSTIFY)

    s['footer'] = ParagraphStyle('footer',
        fontName='Helvetica', fontSize=8, textColor=C_DGRAY,
        alignment=TA_CENTER)

    return s

STYLES = make_styles()

# ─── Page numbering ───────────────────────────────────────────────────────────
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        page = self._pageNumber
        if page > 2:  # Skip cover + TOC
            self.setFont("Helvetica", 8)
            self.setFillColor(C_DGRAY)
            self.drawRightString(A4[0] - 1.5*cm, 0.8*cm,
                f"Primary FRCA Revision Guide  |  Page {page} of {page_count}")
            self.setStrokeColor(C_MGRAY)
            self.setLineWidth(0.5)
            self.line(1.5*cm, 1.2*cm, A4[0] - 1.5*cm, 1.2*cm)

# ─── Custom flowables ─────────────────────────────────────────────────────────
def ColorBox(content_flowables, bg_color, border_color, width=None, radius=4):
    """Return a Table that acts as a coloured box containing flowables."""
    t = Table([[content_flowables]], colWidths=[width] if width else None)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), bg_color),
        ('BOX', (0,0), (-1,-1), 0.8, border_color),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    return t


class SectionBanner(Flowable):
    """Full-width coloured banner for section headings."""
    def __init__(self, text, subtitle='', bg=C_NAVY, height=52):
        super().__init__()
        self._text = text
        self._subtitle = subtitle
        self._bg = bg
        self._height = height

    def wrap(self, aw, ah):
        self._aw = aw
        return aw, self._height

    def draw(self):
        c = self.canv
        w, h = self._aw, self._height
        c.setFillColor(self._bg)
        c.roundRect(0, 0, w, h, 6, fill=1, stroke=0)
        c.setFillColor(C_WHITE)
        c.setFont("Helvetica-Bold", 16)
        ty = h/2 + (6 if self._subtitle else 0)
        c.drawCentredString(w/2, ty, self._text)
        if self._subtitle:
            c.setFont("Helvetica", 10)
            c.setFillColor(C_MGRAY)
            c.drawCentredString(w/2, h/2 - 10, self._subtitle)


class TopicBanner(Flowable):
    """Compact banner for each topic."""
    def __init__(self, number, title, section_color=C_TEAL):
        super().__init__()
        self._num = number
        self._title = title
        self._color = section_color

    def wrap(self, aw, ah):
        self._aw = aw
        return aw, 34

    def draw(self):
        c = self.canv
        w = self._aw
        # Left accent bar
        c.setFillColor(self._color)
        c.rect(0, 0, w, 34, fill=1, stroke=0)
        # Number badge
        c.setFillColor(C_WHITE)
        c.circle(20, 17, 12, fill=1, stroke=0)
        c.setFillColor(self._color)
        c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(20, 13, str(self._num))
        # Title
        c.setFillColor(C_WHITE)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(42, 11, self._title)


# ─── Diagrams (Drawing objects) ────────────────────────────────────────────────
def make_dose_response_diagram():
    d = Drawing(420, 200)
    # Background
    d.add(Rect(0, 0, 420, 200, fillColor=C_DIAG, strokeColor=C_TEAL, strokeWidth=1))
    # Axes
    d.add(Line(50, 20, 50, 180, strokeColor=C_BLACK, strokeWidth=1.5))
    d.add(Line(50, 20, 400, 20, strokeColor=C_BLACK, strokeWidth=1.5))
    # Y axis label
    d.add(String(8, 90, "Response (%)", fontSize=9, fillColor=C_BLACK))
    d.add(String(120, 4, "Log [Drug Concentration]", fontSize=9, fillColor=C_BLACK))
    # Y axis ticks
    for y, lbl in [(20,"0"), (100,"50"), (180,"100")]:
        d.add(Line(45, y, 50, y, strokeColor=C_BLACK, strokeWidth=1))
        d.add(String(25, y-4, lbl, fontSize=8, fillColor=C_BLACK))
    # Full agonist curve (sigmoid)
    pts = [(50,20),(80,22),(110,30),(140,55),(170,100),(200,145),(230,165),(260,175),(290,178),(320,179),(360,180)]
    for i in range(len(pts)-1):
        d.add(Line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1],
                   strokeColor=C_BLUE, strokeWidth=2.5))
    d.add(String(365, 178, "Full Agonist", fontSize=8, fillColor=C_BLUE))
    # Partial agonist curve
    pts2 = [(50,20),(80,22),(110,28),(140,45),(170,80),(200,105),(230,118),(260,124),(290,127),(320,128),(360,128)]
    for i in range(len(pts2)-1):
        d.add(Line(pts2[i][0], pts2[i][1], pts2[i+1][0], pts2[i+1][1],
                   strokeColor=C_AMBER, strokeWidth=2, strokeDashArray=[4,2]))
    d.add(String(365, 126, "Partial Agonist", fontSize=8, fillColor=C_AMBER))
    # Competitive antagonist shift arrow
    d.add(Line(170, 100, 220, 100, strokeColor=C_RED, strokeWidth=1.5))
    d.add(String(225, 97, "→ Competitive", fontSize=7, fillColor=C_RED))
    d.add(String(225, 88, "  antagonist shift", fontSize=7, fillColor=C_RED))
    # EC50 line
    d.add(Line(50, 100, 170, 100, strokeColor=C_DGRAY, strokeWidth=0.8, strokeDashArray=[3,2]))
    d.add(Line(170, 20, 170, 100, strokeColor=C_DGRAY, strokeWidth=0.8, strokeDashArray=[3,2]))
    d.add(String(55, 103, "EC50", fontSize=8, fillColor=C_DGRAY))
    # Title
    d.add(String(120, 185, "LOG DOSE-RESPONSE CURVE", fontSize=10,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    return d


def make_cardiac_cycle_diagram():
    d = Drawing(420, 210)
    d.add(Rect(0, 0, 420, 210, fillColor=C_DIAG, strokeColor=C_TEAL, strokeWidth=1))
    # Axes
    d.add(Line(50, 20, 50, 190, strokeColor=C_BLACK, strokeWidth=1.5))
    d.add(Line(50, 20, 400, 20, strokeColor=C_BLACK, strokeWidth=1.5))
    d.add(String(5, 100, "Pressure (mmHg)", fontSize=8, fillColor=C_BLACK))
    d.add(String(170, 4, "Time →", fontSize=9, fillColor=C_BLACK))
    # Y axis
    for y, lbl in [(20,"0"), (76,"80"), (132,"120")]:
        d.add(Line(45, y, 50, y, strokeColor=C_BLACK, strokeWidth=1))
        d.add(String(20, y-4, lbl, fontSize=8, fillColor=C_BLACK))
    # Aortic pressure curve
    aorta = [(50,76),(100,76),(120,76),(140,132),(180,132),(220,128),(260,120),(280,115),(300,109),(340,105),(380,100),(400,98)]
    for i in range(len(aorta)-1):
        d.add(Line(aorta[i][0], aorta[i][1], aorta[i+1][0], aorta[i+1][1],
                   strokeColor=C_RED, strokeWidth=2.5))
    d.add(String(345, 95, "Aortic P", fontSize=8, fillColor=C_RED))
    # LV pressure curve
    lv = [(50,24),(80,24),(100,26),(120,28),(140,132),(160,138),(180,132),(210,100),(230,60),(240,28),(260,24),(280,24),(310,26),(340,28),(360,132),(380,138),(400,132)]
    for i in range(len(lv)-1):
        d.add(Line(lv[i][0], lv[i][1], lv[i+1][0], lv[i+1][1],
                   strokeColor=C_BLUE, strokeWidth=2.5))
    d.add(String(155, 142, "LV P", fontSize=8, fillColor=C_BLUE))
    # Phase labels
    d.add(String(55, 165, "Diastole", fontSize=8, fillColor=C_DGRAY))
    d.add(String(130, 165, "Systole", fontSize=8, fillColor=C_DGRAY))
    d.add(String(240, 165, "Diastole", fontSize=8, fillColor=C_DGRAY))
    d.add(String(355, 165, "Sys", fontSize=8, fillColor=C_DGRAY))
    # Phase dividers
    for x in [120, 240, 350]:
        d.add(Line(x, 20, x, 155, strokeColor=C_MGRAY, strokeWidth=0.8, strokeDashArray=[2,2]))
    # Valve events
    d.add(String(115, 155, "MV\nclosed", fontSize=7, fillColor=C_NAVY))
    d.add(String(142, 148, "AV\nopens", fontSize=7, fillColor=C_GREEN))
    d.add(String(225, 155, "AV\ncloses", fontSize=7, fillColor=C_RED))
    # Title
    d.add(String(100, 197, "CARDIAC CYCLE — PRESSURE vs TIME", fontSize=10,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    return d


def make_pharmacokinetics_flowchart():
    d = Drawing(420, 200)
    d.add(Rect(0, 0, 420, 200, fillColor=C_DIAG, strokeColor=C_TEAL, strokeWidth=1))
    d.add(String(130, 185, "PHARMACOKINETICS — ADME", fontSize=10,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    boxes = [
        (10, 130, 90, 38, "ABSORPTION", C_BLUE),
        (120, 130, 90, 38, "DISTRIBUTION", C_TEAL),
        (230, 130, 90, 38, "METABOLISM", C_AMBER),
        (340, 130, 70, 38, "EXCRETION", C_GREEN),
    ]
    for x, y, w, h, label, col in boxes:
        d.add(Rect(x, y, w, h, fillColor=col, strokeColor=C_WHITE, strokeWidth=1, rx=4))
        d.add(String(x + w//2 - len(label)*3, y + 14, label, fontSize=8,
                     fillColor=C_WHITE, fontName="Helvetica-Bold"))
    for x in [100, 210, 320]:
        d.add(Line(x, 149, x+20, 149, strokeColor=C_NAVY, strokeWidth=2))
        d.add(Polygon([x+20, 149, x+14, 145, x+14, 153], fillColor=C_NAVY))
    # Sub-labels
    sublabels = [
        (10, 125, "Oral / IV / IM / Inhaled\nFirst-pass effect"),
        (120, 125, "Vd, protein binding\nLipid solubility"),
        (230, 125, "Phase 1 (CYP450)\nPhase 2 conjugation"),
        (340, 125, "Renal / Biliary\nLungs / Skin"),
    ]
    for x, y, txt in sublabels:
        for i, line in enumerate(txt.split('\n')):
            d.add(String(x, y - i*11, line, fontSize=7, fillColor=C_DGRAY))
    # Bioavailability arc
    d.add(Line(55, 130, 55, 90, strokeColor=C_MGRAY, strokeWidth=1, strokeDashArray=[2,2]))
    d.add(Line(55, 90, 165, 90, strokeColor=C_MGRAY, strokeWidth=1, strokeDashArray=[2,2]))
    d.add(String(70, 92, "Bioavailability = AUC(test) / AUC(IV)", fontSize=7.5, fillColor=C_DGRAY))
    # Vd formula box
    d.add(Rect(10, 20, 195, 55, fillColor=C_MGRAY, strokeColor=C_DGRAY, strokeWidth=0.5, rx=3))
    d.add(String(15, 60, "Volume of Distribution (Vd):", fontSize=8,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(String(15, 48, "Vd = Amount of drug in body / Plasma conc.", fontSize=8, fillColor=C_BLACK))
    d.add(String(15, 36, "Small Vd → confined to plasma (e.g. warfarin)", fontSize=7.5, fillColor=C_DGRAY))
    d.add(String(15, 26, "Large Vd → extensively distributed (e.g. amiodarone)", fontSize=7.5, fillColor=C_DGRAY))
    # Half-life box
    d.add(Rect(215, 20, 195, 55, fillColor=C_MGRAY, strokeColor=C_DGRAY, strokeWidth=0.5, rx=3))
    d.add(String(220, 60, "Half-life (t½):", fontSize=8,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(String(220, 48, "t½ = 0.693 × Vd / Cl", fontSize=8, fillColor=C_BLACK))
    d.add(String(220, 36, "Clearance (Cl) = Vd × Ke", fontSize=7.5, fillColor=C_DGRAY))
    d.add(String(220, 26, "Steady state achieved after ~5 × t½", fontSize=7.5, fillColor=C_DGRAY))
    return d


def make_odc_diagram():
    d = Drawing(420, 200)
    d.add(Rect(0, 0, 420, 200, fillColor=C_DIAG, strokeColor=C_TEAL, strokeWidth=1))
    d.add(String(80, 185, "OXYHAEMOGLOBIN DISSOCIATION CURVE", fontSize=10,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(Line(50, 20, 50, 175, strokeColor=C_BLACK, strokeWidth=1.5))
    d.add(Line(50, 20, 400, 20, strokeColor=C_BLACK, strokeWidth=1.5))
    d.add(String(5, 90, "SaO2 (%)", fontSize=8, fillColor=C_BLACK))
    d.add(String(180, 5, "PaO2 (mmHg)", fontSize=9, fillColor=C_BLACK))
    for y, lbl in [(20,"0"),(95,"50"),(170,"100")]:
        d.add(Line(45, y, 50, y, strokeColor=C_BLACK, strokeWidth=1))
        d.add(String(25, y-4, lbl, fontSize=8, fillColor=C_BLACK))
    for x, lbl in [(90,"20"),(160,"40"),(230,"60"),(300,"80"),(370,"100")]:
        d.add(Line(x, 18, x, 23, strokeColor=C_BLACK, strokeWidth=1))
        d.add(String(x-6, 8, lbl, fontSize=8, fillColor=C_BLACK))
    # Normal ODC
    odc = [(50,20),(90,38),(120,58),(140,75),(160,100),(180,128),(200,148),(220,158),(250,165),(280,168),(310,170),(350,171),(390,171)]
    for i in range(len(odc)-1):
        d.add(Line(odc[i][0], odc[i][1], odc[i+1][0], odc[i+1][1],
                   strokeColor=C_RED, strokeWidth=2.5))
    d.add(String(355, 173, "Normal", fontSize=8, fillColor=C_RED))
    # Right shift
    odc_r = [(50,20),(110,30),(150,50),(175,75),(200,100),(225,130),(250,148),(280,160),(310,165),(350,168)]
    for i in range(len(odc_r)-1):
        d.add(Line(odc_r[i][0], odc_r[i][1], odc_r[i+1][0], odc_r[i+1][1],
                   strokeColor=C_AMBER, strokeWidth=2, strokeDashArray=[4,2]))
    d.add(String(315, 163, "↑Temp/CO2/H+/2,3-DPG", fontSize=7, fillColor=C_AMBER))
    # Left shift
    odc_l = [(50,20),(75,40),(100,68),(115,90),(130,115),(150,140),(170,158),(200,165),(240,168),(280,169),(320,170)]
    for i in range(len(odc_l)-1):
        d.add(Line(odc_l[i][0], odc_l[i][1], odc_l[i+1][0], odc_l[i+1][1],
                   strokeColor=C_BLUE, strokeWidth=2, strokeDashArray=[4,2]))
    d.add(String(50, 165, "↓Temp/CO2/H+\nMetHb/HbF", fontSize=7, fillColor=C_BLUE))
    # P50 line
    d.add(Line(160, 20, 160, 100, strokeColor=C_DGRAY, strokeWidth=0.8, strokeDashArray=[3,2]))
    d.add(Line(50, 100, 160, 100, strokeColor=C_DGRAY, strokeWidth=0.8, strokeDashArray=[3,2]))
    d.add(String(155, 103, "P50=26.6mmHg", fontSize=7, fillColor=C_DGRAY))
    # Key points
    d.add(Rect(60, 100, 85, 60, fillColor=C_WHITE, strokeColor=C_MGRAY, strokeWidth=0.5, rx=2))
    d.add(String(63, 153, "Flat upper part:", fontSize=7, fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(String(63, 143, "O2 loading in lungs", fontSize=7, fillColor=C_BLACK))
    d.add(String(63, 130, "Steep lower part:", fontSize=7, fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(String(63, 120, "O2 delivery to tissues", fontSize=7, fillColor=C_BLACK))
    d.add(String(63, 110, "Bohr effect →", fontSize=7, fillColor=C_AMBER))
    return d


def make_gas_laws_table():
    data = [
        ["Law", "Statement", "Formula", "Clinical Use"],
        ["Boyle's", "P ∝ 1/V\n(const. temp)", "P₁V₁ = P₂V₂", "O₂ cylinder volume\ncalculation"],
        ["Charles'", "V ∝ T\n(const. pressure)", "V/T = constant", "Gas expansion\nwith heating"],
        ["Gay-Lussac's\n(3rd perfect)", "P ∝ T\n(const. volume)", "P/T = constant", "Hydrogen\nthermometer"],
        ["Universal Gas", "PV = nRT", "PV = nRT", "Vaporiser\ncalibration"],
        ["Dalton's", "Partial pressures\nadd up", "P_total = ΣP_i", "Alveolar gas\nequation"],
        ["Henry's", "Gas dissolved ∝\npartial pressure", "c = kP", "Hyperbaric O₂;\ndecompression sickness"],
        ["Avogadro's", "1 mol any gas =\n22.4 L at STP", "6.02×10²³ molecules/mol","Vaporiser\ncalibration"],
    ]
    return data


def make_acid_base_flowchart():
    d = Drawing(420, 220)
    d.add(Rect(0, 0, 420, 220, fillColor=C_DIAG, strokeColor=C_TEAL, strokeWidth=1))
    d.add(String(110, 206, "ACID-BASE INTERPRETATION ALGORITHM", fontSize=10,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    # Step 1
    d.add(Rect(155, 175, 110, 28, fillColor=C_NAVY, strokeColor=C_WHITE, strokeWidth=0, rx=3))
    d.add(String(158, 185, "Step 1: Check pH", fontSize=9, fillColor=C_WHITE, fontName="Helvetica-Bold"))
    d.add(Line(210, 175, 210, 158, strokeColor=C_NAVY, strokeWidth=1.5))
    # Acidosis / Alkalosis
    d.add(Line(210, 158, 100, 158, strokeColor=C_NAVY, strokeWidth=1.5))
    d.add(Line(210, 158, 320, 158, strokeColor=C_NAVY, strokeWidth=1.5))
    d.add(Rect(50, 135, 100, 22, fillColor=C_RED, strokeColor=C_WHITE, rx=3))
    d.add(String(55, 142, "pH < 7.35 = ACIDOSIS", fontSize=8, fillColor=C_WHITE))
    d.add(Rect(270, 135, 105, 22, fillColor=C_GREEN, strokeColor=C_WHITE, rx=3))
    d.add(String(273, 142, "pH > 7.45 = ALKALOSIS", fontSize=8, fillColor=C_WHITE))
    # Step 2
    d.add(String(60, 128, "Step 2: Respiratory or Metabolic?", fontSize=8,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(Line(100, 135, 100, 112, strokeColor=C_RED, strokeWidth=1))
    d.add(Line(322, 135, 322, 112, strokeColor=C_GREEN, strokeWidth=1))
    # Boxes acidosis
    boxes_a = [(10,75,90,34,"Resp. Acidosis\n↑PCO2 (>45)","Hypoventilation\nOpioids/COPD"),
               (110,75,90,34,"Met. Acidosis\n↓HCO3 (<22)","DKA/Sepsis\nRenal failure")]
    for x,y,w,h,t1,t2 in boxes_a:
        d.add(Rect(x, y, w, h, fillColor=C_RED, strokeColor=C_WHITE, rx=3, fillAlpha=0.15))
        d.add(String(x+3, y+22, t1, fontSize=7.5, fillColor=C_RED, fontName="Helvetica-Bold"))
        d.add(String(x+3, y+8, t2, fontSize=7, fillColor=C_BLACK))
    # Boxes alkalosis
    boxes_k = [(220,75,90,34,"Resp. Alkalosis\n↓PCO2 (<35)","Hyperventilation\nAnxiety/Altitude"),
               (320,75,90,34,"Met. Alkalosis\n↑HCO3 (>26)","Vomiting\nAntacids")]
    for x,y,w,h,t1,t2 in boxes_k:
        d.add(Rect(x, y, w, h, fillColor=C_GREEN, strokeColor=C_WHITE, rx=3, fillAlpha=0.15))
        d.add(String(x+3, y+22, t1, fontSize=7.5, fillColor=C_GREEN, fontName="Helvetica-Bold"))
        d.add(String(x+3, y+8, t2, fontSize=7, fillColor=C_BLACK))
    # Step 3
    d.add(String(10, 68, "Step 3: Is there compensation?", fontSize=8,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    comp_data = [
        (10, 20, 190, 44),  # comp table left
    ]
    d.add(Rect(10, 20, 400, 44, fillColor=C_MGRAY, strokeColor=C_DGRAY, strokeWidth=0.5, rx=2))
    comp_rows = [
        ("Metabolic acidosis", "↓PCO2 by 1.5×(HCO3)+8 ± 2 (Winters)"),
        ("Respiratory acidosis", "Acute: ↑HCO3 1mmol/L per 10mmHg PCO2 | Chronic: ↑HCO3 3.5"),
        ("Metabolic alkalosis", "↑PCO2 by 0.7×(ΔHCO3)"),
    ]
    for i, (cond, comp) in enumerate(comp_rows):
        y_pos = 50 - i * 12
        d.add(String(15, y_pos, cond + ":", fontSize=7, fillColor=C_NAVY, fontName="Helvetica-Bold"))
        d.add(String(130, y_pos, comp, fontSize=7, fillColor=C_BLACK))
    return d


def make_neuromuscular_flowchart():
    d = Drawing(420, 200)
    d.add(Rect(0, 0, 420, 200, fillColor=C_DIAG, strokeColor=C_TEAL, strokeWidth=1))
    d.add(String(90, 185, "NEUROMUSCULAR JUNCTION — SIGNAL FLOW", fontSize=10,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    steps = [
        (10, 140, 80, 32, "Action\nPotential", C_NAVY),
        (110, 140, 80, 32, "Ca²⁺ influx\nat terminal", C_BLUE),
        (210, 140, 80, 32, "ACh vesicle\nfusion/release", C_TEAL),
        (310, 140, 80, 32, "ACh binds\nnAChR", C_GREEN),
    ]
    for x,y,w,h,lbl,col in steps:
        d.add(Rect(x, y, w, h, fillColor=col, strokeColor=C_WHITE, rx=3))
        for i, line in enumerate(lbl.split('\n')):
            d.add(String(x+5, y+20-i*11, line, fontSize=8, fillColor=C_WHITE))
    for x in [90, 190, 290]:
        d.add(Line(x, 156, x+20, 156, strokeColor=C_NAVY, strokeWidth=2))
        d.add(Polygon([x+20,156, x+14,152, x+14,160], fillColor=C_NAVY))
    # Bottom row
    steps2 = [
        (10, 80, 80, 32, "Na⁺/K⁺ ion\nchannels open", C_AMBER),
        (110, 80, 80, 32, "End plate\npotential", C_AMBER),
        (210, 80, 80, 32, "Muscle action\npotential", C_RED),
        (310, 80, 80, 32, "Muscle\ncontraction", C_RED),
    ]
    for x,y,w,h,lbl,col in steps2:
        d.add(Rect(x, y, w, h, fillColor=col, strokeColor=C_WHITE, rx=3))
        for i, line in enumerate(lbl.split('\n')):
            d.add(String(x+5, y+20-i*11, line, fontSize=8, fillColor=C_WHITE))
    for x in [90, 190, 290]:
        d.add(Line(x, 96, x+20, 96, strokeColor=C_RED, strokeWidth=2))
        d.add(Polygon([x+20,96, x+14,92, x+14,100], fillColor=C_RED))
    d.add(Line(350, 140, 350, 112, strokeColor=C_DGRAY, strokeWidth=1.5))
    d.add(Line(350, 112, 350, 112, strokeColor=C_DGRAY, strokeWidth=1.5))
    # Drug annotations
    d.add(Rect(5, 30, 130, 44, fillColor=C_MGRAY, strokeColor=C_DGRAY, strokeWidth=0.5, rx=2))
    d.add(String(8, 66, "NMJ Blocking Drugs:", fontSize=8, fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(String(8, 55, "Suxamethonium: depolarising block", fontSize=7.5, fillColor=C_BLACK))
    d.add(String(8, 44, "Non-dep: compete at nAChR (reversible)", fontSize=7.5, fillColor=C_BLACK))
    d.add(String(8, 33, "Anticholinesterases: ↑ACh at NMJ", fontSize=7.5, fillColor=C_GREEN))
    d.add(Rect(145, 30, 135, 44, fillColor=C_MGRAY, strokeColor=C_DGRAY, strokeWidth=0.5, rx=2))
    d.add(String(148, 66, "ACh Metabolism:", fontSize=8, fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(String(148, 55, "Acetylcholinesterase → Choline + Acetate", fontSize=7.5, fillColor=C_BLACK))
    d.add(String(148, 44, "Pseudocholinesterase (plasma)", fontSize=7.5, fillColor=C_BLACK))
    d.add(String(148, 33, "Deficiency → prolonged suxamethonium", fontSize=7.5, fillColor=C_RED))
    return d


def make_lung_volumes_diagram():
    d = Drawing(420, 200)
    d.add(Rect(0, 0, 420, 200, fillColor=C_DIAG, strokeColor=C_TEAL, strokeWidth=1))
    d.add(String(120, 185, "LUNG VOLUMES AND CAPACITIES", fontSize=10,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(Line(50, 20, 50, 175, strokeColor=C_BLACK, strokeWidth=1.5))
    d.add(Line(50, 20, 390, 20, strokeColor=C_BLACK, strokeWidth=1.5))
    d.add(String(5, 90, "Volume (L)", fontSize=8, fillColor=C_BLACK))
    # Waveform
    wave = [(55,80),(90,80),(120,120),(150,120),(180,80),(210,80),(240,155),(270,155),
            (300,80),(330,80),(360,30),(390,30)]
    for i in range(len(wave)-1):
        d.add(Line(wave[i][0], wave[i][1], wave[i+1][0], wave[i+1][1],
                   strokeColor=C_BLUE, strokeWidth=2))
    # Labels with brackets
    d.add(Line(395, 80, 405, 80, strokeColor=C_BLACK, strokeWidth=0.8))
    d.add(Line(395, 120, 405, 120, strokeColor=C_BLACK, strokeWidth=0.8))
    d.add(Line(400, 80, 400, 120, strokeColor=C_BLACK, strokeWidth=0.8))
    d.add(String(410, 97, "TV 0.5L", fontSize=7, fillColor=C_NAVY))
    # ERV
    d.add(Rect(130, 30, 60, 50, fillColor=C_AMBER, strokeColor=C_WHITE, rx=2, fillAlpha=0.2))
    d.add(String(133, 54, "ERV~1.2L", fontSize=7.5, fillColor=C_AMBER, fontName="Helvetica-Bold"))
    # IRV
    d.add(Rect(240, 121, 60, 33, fillColor=C_GREEN, strokeColor=C_WHITE, rx=2, fillAlpha=0.2))
    d.add(String(243, 135, "IRV~3L", fontSize=7.5, fillColor=C_GREEN, fontName="Helvetica-Bold"))
    # RV
    d.add(Rect(350, 20, 40, 30, fillColor=C_RED, strokeColor=C_WHITE, rx=2, fillAlpha=0.2))
    d.add(String(352, 33, "RV~1.2L", fontSize=7.5, fillColor=C_RED, fontName="Helvetica-Bold"))
    # Capacities mini-table drawn manually
    rows = [("Capacity","Formula","~Value"),
            ("TLC","TV+IRV+ERV+RV","6 L"),
            ("VC","TV+IRV+ERV","4.8 L"),
            ("FRC","ERV+RV","2.4 L"),
            ("IC","TV+IRV","3.5 L")]
    tx, ty = 60, 75
    for i, (a,b,c) in enumerate(rows):
        bg = C_NAVY if i==0 else (C_WHITE if i%2 else C_LGRAY)
        tc = C_WHITE if i==0 else C_BLACK
        fn = "Helvetica-Bold" if i==0 else "Helvetica"
        d.add(Rect(tx, ty - i*13, 225, 13, fillColor=bg, strokeColor=C_MGRAY, strokeWidth=0.3))
        d.add(String(tx+3, ty - i*13 + 3, a, fontSize=7, fillColor=tc, fontName=fn))
        d.add(String(tx+78, ty - i*13 + 3, b, fontSize=7, fillColor=tc, fontName=fn))
        d.add(String(tx+178, ty - i*13 + 3, c, fontSize=7, fillColor=tc, fontName=fn))
    return d


def make_action_potential_diagram():
    d = Drawing(420, 200)
    d.add(Rect(0, 0, 420, 200, fillColor=C_DIAG, strokeColor=C_TEAL, strokeWidth=1))
    d.add(String(110, 185, "ACTION POTENTIAL — Neuronal", fontSize=10,
                 fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(Line(50, 60, 50, 175, strokeColor=C_BLACK, strokeWidth=1.5))
    d.add(Line(50, 60, 390, 60, strokeColor=C_BLACK, strokeWidth=1.5))
    d.add(String(5, 110, "mV", fontSize=8, fillColor=C_BLACK))
    for y, lbl in [(60,"-70"),(100,"-55"),(160,"+30")]:
        d.add(Line(45, y, 50, y, strokeColor=C_BLACK, strokeWidth=1))
        d.add(String(18, y-4, lbl, fontSize=7.5, fillColor=C_BLACK))
    # AP trace
    ap = [(55,60),(80,60),(100,60),(110,100),(120,163),(130,160),(140,105),(150,65),(160,55),(170,60),(200,60),(250,60),(300,60)]
    for i in range(len(ap)-1):
        d.add(Line(ap[i][0], ap[i][1], ap[i+1][0], ap[i+1][1],
                   strokeColor=C_BLUE, strokeWidth=2.5))
    # Threshold line
    d.add(Line(50, 100, 390, 100, strokeColor=C_RED, strokeWidth=0.8, strokeDashArray=[4,2]))
    d.add(String(350, 102, "Threshold -55mV", fontSize=7, fillColor=C_RED))
    # Phase labels
    labels = [(60,175,"Resting"),(105,175,"Depol"),(135,175,"Repol"),
              (152,175,"AHP"),(180,175,"Refractory")]
    for x,y,lbl in labels:
        d.add(String(x, y, lbl, fontSize=7, fillColor=C_DGRAY))
    # Ion movements
    d.add(Rect(200, 100, 180, 80, fillColor=C_MGRAY, strokeColor=C_DGRAY, strokeWidth=0.5, rx=2))
    d.add(String(203, 172, "Ion Channels:", fontSize=8, fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(String(203, 160, "Depolarisation: ↑Na⁺ in (fast Na⁺ channels)", fontSize=7, fillColor=C_BLACK))
    d.add(String(203, 149, "Repolarisation: ↑K⁺ out (slow K⁺ channels)", fontSize=7, fillColor=C_BLACK))
    d.add(String(203, 138, "AHP: K⁺ channels still open", fontSize=7, fillColor=C_BLACK))
    d.add(String(203, 127, "Na⁺/K⁺ ATPase restores baseline", fontSize=7, fillColor=C_BLACK))
    d.add(String(203, 116, "LA block: Na⁺ channel block → no AP", fontSize=7, fillColor=C_RED))
    # Resting potential table
    d.add(Rect(55, 18, 140, 38, fillColor=C_MGRAY, strokeColor=C_DGRAY, strokeWidth=0.5, rx=2))
    d.add(String(58, 48, "Nernst equation:", fontSize=8, fillColor=C_NAVY, fontName="Helvetica-Bold"))
    d.add(String(58, 37, "E = (RT/zF) × ln([outside]/[inside])", fontSize=7.5, fillColor=C_BLACK))
    d.add(String(58, 27, "K⁺ main determinant of resting potential", fontSize=7.5, fillColor=C_DGRAY))
    return d


def make_breathing_systems_table():
    data = [
        ["System", "Dead Space (ml/kg)", "FGF Required", "Rebreathing", "Key Feature"],
        ["Mapleson A\n(Magill)", "~2.1 × MV\n(spontaneous)", "Equal to MV", "Minimal\n(spontaneous)", "Best for\nspontaneous ventilation"],
        ["Mapleson D\n(Bain)", "~2.5 × MV\n(IPPV)\n~0.6 × MV\n(spon.)", "2–3× MV\n(IPPV)", "Some\n(IPPV)", "Coaxial; good\nfor IPPV/paediatrics"],
        ["Mapleson E\n(Ayre's T)", "Weight (mL/s)", "~2.5–3× MV", "Minimal", "Paediatric\nno valves"],
        ["Mapleson F\n(Jackson Rees)", "~2.5× MV", "2–3× MV", "Minimal", "Paediatric +\nIPPV capability"],
        ["Circle System", "Low flow\n50 mL/min", "0.5–1 L/min", "CO2 absorbed\nby soda lime", "Closed circuit\neconomical"],
    ]
    return data


def make_local_anaesthetic_table():
    data = [
        ["Agent", "pKa", "Protein\nBinding %", "Lipid\nSolubility", "Onset", "Duration", "Max Dose\n(plain/+adr)"],
        ["Lignocaine", "7.9", "65", "++", "Fast", "1–2 h", "3 mg/kg\n7 mg/kg"],
        ["Bupivacaine", "8.1", "95", "++++", "Slow", "3–8 h", "2 mg/kg\n2.5 mg/kg"],
        ["Ropivacaine", "8.1", "94", "+++", "Slow", "3–8 h", "3 mg/kg\n4 mg/kg"],
        ["Prilocaine", "7.9", "55", "++", "Fast", "1–2 h", "6 mg/kg\n8 mg/kg"],
        ["Cocaine", "8.7", "98", "+++", "Fast", "1–2 h", "1.5 mg/kg\n(vasoconstrictor)"],
        ["Procaine", "8.9", "5", "+", "Slow", "0.5–1 h", "10 mg/kg"],
    ]
    return data


def make_inhalational_agents_table():
    data = [
        ["Agent", "MAC (%)", "Blood:Gas\nCoeff.", "Oil:Gas\nCoeff.", "SVP\n(20°C)", "Metabolism\n%", "Key Property"],
        ["Halothane", "0.75", "2.4", "224", "32 kPa", "20", "Hepatotoxicity\narrhythmias"],
        ["Isoflurane", "1.15", "1.4", "91", "32 kPa", "0.2", "Coronary steal\n(controversial)"],
        ["Sevoflurane", "2.0", "0.65", "55", "21 kPa", "3–5", "Non-pungent\nCompound A"],
        ["Desflurane", "6.0", "0.42", "19", "89 kPa", "0.02", "Pungent\nheating required"],
        ["Nitrous Oxide", "105", "0.47", "1.4", "5.2 MPa", "<0.01", "Second gas effect\nvitamin B12"],
    ]
    return data


# ─── Text parsing ──────────────────────────────────────────────────────────────
def parse_qa(text):
    """Split transcript into (question, answer) pairs."""
    # Remove copyright notices
    text = re.sub(r"Just a quick reminder.*?pass it on\.?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"Remember folks.*?prosecuted\.?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"this audio material.*?pass it on\.?", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()

    # Split on question marks
    parts = re.split(r'(\?)', text)
    qa_pairs = []
    i = 0
    segments = []
    buf = ""
    for part in parts:
        if part == '?':
            buf += '?'
            segments.append(buf.strip())
            buf = ""
        else:
            buf = part
    if buf.strip():
        segments.append(buf.strip())

    # Each segment up to a "?" is either a question or narration
    # Heuristics: if segment starts with What/Describe/How/Can/Tell/Define/Explain/Compare/Give/Is
    #             → it's an examiner question; else it's answer/narration
    question_starters = re.compile(
        r'^(what|describe|how|can you|tell me|define|explain|compare|give|is|are|why|'
        r'when|where|which|would|do you|could|outline|discuss|classify|name)',
        re.IGNORECASE)

    qa = []
    current_q = ""
    current_a = ""

    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
        if seg.endswith('?') and question_starters.match(seg):
            # Save previous Q&A
            if current_q:
                qa.append((current_q.strip(), current_a.strip()))
            current_q = seg
            current_a = ""
        else:
            if current_q:
                current_a += " " + seg
            else:
                # Leading narration – use as answer of a preamble
                current_a += " " + seg

    if current_q:
        qa.append((current_q.strip(), current_a.strip()))

    return qa


def extract_key_points(text, topic_name):
    """Generate bullet-point key facts from the text."""
    # Find sentences with key numbers, definitions, drug names, formulae
    sentences = re.split(r'(?<=[.!?])\s+', text)
    key = []
    patterns = [
        r'\d+[\.,]\d+',         # numbers
        r'is defined as',
        r'equals?',
        r'formula',
        r'equation',
        r'normal (range|value|is)',
        r'\b(mg|ml|mmol|kPa|mmHg|%|litre|gram|mole)\b',
        r'classified',
        r'examples? (include|are|of)',
        r'important (because|for|clinical)',
        r'mechanism',
        r'adverse|side effect|toxicity',
        r'contraindicated',
        r'increases?|decreases?|reduces?',
    ]
    combined = re.compile('|'.join(patterns), re.IGNORECASE)
    for s in sentences:
        s = s.strip()
        if 20 < len(s) < 220 and combined.search(s):
            key.append(s)
        if len(key) >= 10:
            break
    return key[:8] if key else [sentences[0][:200] + '...' if sentences else "See transcript."]


# ─── Diagram registry ──────────────────────────────────────────────────────────
TOPIC_DIAGRAMS = {
    "Agonists_and_Antogonists":   ("Dose-Response Curve", make_dose_response_diagram),
    "Drug_Action_and_Receptors":  ("Dose-Response Curve", make_dose_response_diagram),
    "Pharmacokinetics_1":         ("Pharmacokinetics: ADME Flowchart", make_pharmacokinetics_flowchart),
    "Pharmacokinetics_2":         ("Pharmacokinetics: ADME Flowchart", make_pharmacokinetics_flowchart),
    "Local_Anaesthetics":         ("Local Anaesthetics: Key Properties", None),
    "Inhalational_Agents":        ("Inhalational Agents: Comparison Table", None),
    "Neuromuscular_Blocking_Agents": ("Neuromuscular Junction", make_neuromuscular_flowchart),
    "Suxamethonium":              ("Neuromuscular Junction", make_neuromuscular_flowchart),
    "Anticholinesterases":        ("Neuromuscular Junction", make_neuromuscular_flowchart),
    "Gas_Laws":                   ("Gas Laws Summary Table", None),
    "Breathing_Systems":          ("Breathing Systems Comparison", None),
    "Cardiac_Cycle":              ("Cardiac Cycle: Pressure-Time Curve", make_cardiac_cycle_diagram),
    "Action_Potentials":          ("Action Potential Diagram", make_action_potential_diagram),
    "Acid_Base_Physiology":       ("Acid-Base Algorithm", make_acid_base_flowchart),
    "Oxyhaemoglobin_Dissociation_Curve": ("Oxyhaemoglobin Dissociation Curve", make_odc_diagram),
    "Lung_Volumes":               ("Lung Volumes & Capacities", make_lung_volumes_diagram),
    "Neuromuscular_Junction":     ("Neuromuscular Junction", make_neuromuscular_flowchart),
}


def get_table_diagram(stem):
    if "Local_Anaesthetics" in stem:
        return "Local Anaesthetic Properties", make_local_anaesthetic_table()
    if "Inhalational_Agents" in stem:
        return "Inhalational Agents Comparison", make_inhalational_agents_table()
    if "Gas_Laws" in stem:
        return "Gas Laws Summary", make_gas_laws_table()
    if "Breathing_Systems" in stem:
        return "Breathing Systems Comparison", make_breathing_systems_table()
    return None, None


# ─── Section colours ──────────────────────────────────────────────────────────
SECTION_COLORS = {
    "Pharmacology": colors.HexColor("#1e3a5f"),
    "Physics":      colors.HexColor("#065f46"),
    "Physiology":   colors.HexColor("#7c2d12"),
}
TOPIC_COLORS = {
    "Pharmacology": colors.HexColor("#2563eb"),
    "Physics":      colors.HexColor("#059669"),
    "Physiology":   colors.HexColor("#dc2626"),
}

# ─── Cover page ───────────────────────────────────────────────────────────────
def make_cover(story):
    from reportlab.platypus.flowables import Flowable

    class CoverPage(Flowable):
        def wrap(self, aw, ah):
            self._aw, self._ah = aw, ah
            return aw, ah

        def draw(self):
            c = self.canv
            w, h = self._aw, self._ah
            # Background gradient simulation
            c.setFillColor(C_NAVY)
            c.rect(0, 0, w, h, fill=1, stroke=0)
            # Accent band
            c.setFillColor(C_TEAL)
            c.rect(0, h*0.38, w, 6, fill=1, stroke=0)
            c.rect(0, h*0.36, w, 2, fill=1, stroke=0)
            # Title block
            c.setFillColor(C_WHITE)
            c.setFont("Helvetica-Bold", 38)
            c.drawCentredString(w/2, h*0.72, "Primary FRCA")
            c.setFont("Helvetica-Bold", 30)
            c.setFillColor(C_TEAL)
            c.drawCentredString(w/2, h*0.63, "Complete Revision Guide")
            # Subtitle
            c.setFillColor(C_MGRAY)
            c.setFont("Helvetica", 14)
            c.drawCentredString(w/2, h*0.56, "Pharmacology  ·  Physics  ·  Physiology")
            c.setFont("Helvetica", 11)
            c.drawCentredString(w/2, h*0.51, "90 Topics  ·  Student–Examiner Q&A Format")
            c.drawCentredString(w/2, h*0.47, "Key Points  ·  Diagrams  ·  Flowcharts")
            # Stats boxes
            for i, (label, val, col) in enumerate([
                ("Pharmacology", "30 Topics", C_BLUE),
                ("Physics", "29 Topics", C_GREEN),
                ("Physiology", "31 Topics", C_AMBER),
            ]):
                bx = w/2 - 160 + i*107
                c.setFillColor(col)
                c.roundRect(bx, h*0.32, 95, 48, 6, fill=1, stroke=0)
                c.setFillColor(C_WHITE)
                c.setFont("Helvetica-Bold", 18)
                c.drawCentredString(bx+47, h*0.32+28, val)
                c.setFont("Helvetica", 9)
                c.drawCentredString(bx+47, h*0.32+14, label)
            # Footer
            c.setFillColor(C_MGRAY)
            c.setFont("Helvetica", 10)
            c.drawCentredString(w/2, h*0.22, "Based on Dr Podcast Primary FRCA Audio Series")
            c.setFont("Helvetica", 9)
            c.drawCentredString(w/2, h*0.18, "Transcribed and formatted for rapid exam revision")

    story.append(CoverPage())
    story.append(PageBreak())


# ─── Table of Contents ────────────────────────────────────────────────────────
def make_toc(story, grouped_topics):
    story.append(SectionBanner("TABLE OF CONTENTS", "Primary FRCA Revision Guide", C_NAVY, 60))
    story.append(Spacer(1, 8*mm))

    for section, topics in grouped_topics.items():
        color = SECTION_COLORS.get(section, C_NAVY)
        hex_str = color.hexval().replace('0x','').replace('0X','').lstrip('f')[:6] if len(color.hexval()) > 6 else color.hexval()
        story.append(Paragraph(f"{section}", STYLES['toc_section']))
        for i, (num, stem, title) in enumerate(topics, 1):
            story.append(Paragraph(f"{num}. {title}", STYLES['toc_item']))
        story.append(Spacer(1, 4*mm))

    story.append(PageBreak())


# ─── Build topic page ─────────────────────────────────────────────────────────
def build_topic(story, number, stem, title, text, section):
    s_color = TOPIC_COLORS.get(section, C_TEAL)

    # Topic banner
    story.append(TopicBanner(number, title, s_color))
    story.append(Spacer(1, 3*mm))

    # Key points box
    key_pts = extract_key_points(text, title)
    if key_pts:
        kp_paras = [Paragraph("★  KEY POINTS", STYLES['keypoint_hdr'])]
        for kp in key_pts:
            kp = re.sub(r'[<>&]', lambda m: {'<':'&lt;','>':'&gt;','&':'&amp;'}[m.group()], kp)
            kp_paras.append(Paragraph(f"• {kp}", STYLES['keypoint']))
        kp_tbl = Table([[kp_paras]], colWidths=['100%'])
        kp_tbl.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,-1), C_KEYPTS),
            ('BOX',(0,0),(-1,-1), 1.0, C_AMBER),
            ('LEFTPADDING',(0,0),(-1,-1), 8),
            ('RIGHTPADDING',(0,0),(-1,-1), 8),
            ('TOPPADDING',(0,0),(-1,-1), 6),
            ('BOTTOMPADDING',(0,0),(-1,-1), 6),
            ('VALIGN',(0,0),(-1,-1), 'TOP'),
        ]))
        story.append(kp_tbl)
        story.append(Spacer(1, 3*mm))

    # Q&A conversation
    qa_pairs = parse_qa(text)

    # Table diagram
    tbl_title, tbl_data = get_table_diagram(stem)
    if tbl_data:
        story.append(Paragraph(f"◆  {tbl_title}", STYLES['diagram_label']))
        col_widths = None
        if len(tbl_data[0]) == 5:
            col_widths = [85, 70, 70, 70, 90]
        elif len(tbl_data[0]) == 7:
            col_widths = [70, 45, 50, 50, 45, 45, 70]
        elif len(tbl_data[0]) == 4:
            col_widths = [90, 100, 80, 95]
        tbl = Table(tbl_data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(TableStyle([
            ('FONTNAME', (0,0),(-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0),(-1,-1), 8),
            ('BACKGROUND', (0,0),(-1,0), s_color),
            ('TEXTCOLOR', (0,0),(-1,0), C_WHITE),
            ('ROWBACKGROUNDS', (0,1),(-1,-1), [C_WHITE, C_LGRAY]),
            ('GRID', (0,0),(-1,-1), 0.3, C_MGRAY),
            ('ALIGN', (0,0),(-1,-1), 'LEFT'),
            ('VALIGN', (0,0),(-1,-1), 'MIDDLE'),
            ('TOPPADDING', (0,0),(-1,-1), 4),
            ('BOTTOMPADDING', (0,0),(-1,-1), 4),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 3*mm))

    # Drawing diagram
    diag_entry = None
    for k, v in TOPIC_DIAGRAMS.items():
        if k in stem:
            diag_entry = v
            break
    if diag_entry and diag_entry[1]:
        diag_title, diag_fn = diag_entry
        story.append(Paragraph(f"◆  {diag_title}", STYLES['diagram_label']))
        drw = diag_fn()
        story.append(drw)
        story.append(Spacer(1, 3*mm))

    # Q&A pairs
    def esc(s):
        return re.sub(r'[<>&]', lambda m: {'<':'&lt;','>':'&gt;','&':'&amp;'}[m.group()], s)

    if qa_pairs:
        for q, a in qa_pairs:
            if not q:
                continue
            q_clean = esc(q[:800])  # cap question length
            # Examiner question - use plain Paragraph, no Table
            story.append(Paragraph(f"<b>EXAMINER:</b>  {q_clean}", STYLES['examiner']))
            story.append(Spacer(1, 0.5*mm))
            if a:
                a_clean = esc(a)
                # Split long answers into ~600 char chunks at sentence boundaries
                sentences = re.split(r'(?<=[.!?])\s+', a_clean)
                chunks = []
                cur = ""
                for sent in sentences:
                    if len(cur) + len(sent) < 700:
                        cur += (" " if cur else "") + sent
                    else:
                        if cur:
                            chunks.append(cur)
                        cur = sent
                if cur:
                    chunks.append(cur)
                for ci, chunk in enumerate(chunks):
                    prefix = "<b>STUDENT:</b>  " if ci == 0 else ""
                    a_data = [[Paragraph(f"{prefix}{chunk}", STYLES['student'])]]
                    at = Table(a_data, colWidths=['100%'])
                    at.setStyle(TableStyle([
                        ('BACKGROUND',(0,0),(-1,-1), C_STUABG),
                        ('BOX',(0,0),(-1,-1), 0.8, C_GREEN),
                        ('LEFTPADDING',(0,0),(-1,-1), 8),
                        ('RIGHTPADDING',(0,0),(-1,-1), 8),
                        ('TOPPADDING',(0,0),(-1,-1), 4),
                        ('BOTTOMPADDING',(0,0),(-1,-1), 4),
                    ]))
                    story.append(at)
                    story.append(Spacer(1, 0.5*mm))
            story.append(Spacer(1, 2*mm))
    else:
        # Fallback: render as plain text
        clean = esc(text[:5000])
        story.append(Paragraph(clean, STYLES['normal']))

    story.append(HRFlowable(width="100%", thickness=0.5, color=C_MGRAY, spaceAfter=6))
    story.append(Spacer(1, 4*mm))


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    print("Loading transcripts...")
    json_path = TRANSCRIPT_DIR / "all_transcripts.json"
    with open(json_path, "r", encoding="utf-8") as f:
        transcripts = json.load(f)

    # Organise by section
    sections = ["Pharmacology", "Physics", "Physiology"]
    grouped = {s: [] for s in sections}
    global_num = 0

    for stem in sorted(transcripts.keys()):
        for sec in sections:
            if f"FRCA{sec}_" in stem or f"FRCAPhysics_" in stem or f"FRCAPhysiology_" in stem or f"FRCAPharmacology_" in stem:
                # Determine section
                if "Pharmacology" in stem:
                    s = "Pharmacology"
                elif "Physics" in stem:
                    s = "Physics"
                elif "Physiology" in stem:
                    s = "Physiology"
                else:
                    continue
                global_num += 1
                topic_title = stem.replace("PrimFRCAPharmacology_","").replace("PrimFRCAPhysics_","").replace("PrimFRCAPhysiology_","").replace("_"," ")
                grouped[s].append((global_num, stem, topic_title))
                break

    print(f"Found {global_num} topics total")

    # Build PDF
    doc = SimpleDocTemplate(
        str(OUTPUT_PDF),
        pagesize=A4,
        leftMargin=1.5*cm, rightMargin=1.5*cm,
        topMargin=1.5*cm, bottomMargin=2*cm,
        title="Primary FRCA Complete Revision Guide",
        author="Dr Podcast / Primary FRCA Series",
    )

    story = []
    make_cover(story)
    make_toc(story, grouped)

    for section in sections:
        s_color = SECTION_COLORS[section]
        counts = {"Pharmacology": 30, "Physics": 29, "Physiology": 31}
        story.append(SectionBanner(
            f"SECTION: {section.upper()}",
            f"{counts.get(section, len(grouped[section]))} Topics — Primary FRCA",
            s_color, 70))
        story.append(Spacer(1, 6*mm))

        for num, stem, title in grouped[section]:
            text = transcripts.get(stem, "")
            if not text:
                continue
            print(f"  [{num:02d}] {title}")
            build_topic(story, num, stem, title, text, section)

        story.append(PageBreak())

    print(f"\nBuilding PDF: {OUTPUT_PDF}")
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Done! PDF saved to: {OUTPUT_PDF}")
    size_mb = OUTPUT_PDF.stat().st_size / 1024 / 1024
    print(f"File size: {size_mb:.1f} MB")


if __name__ == "__main__":
    main()
