"""
Generate PDF report: VLA-SONIC System Analysis
GR00T N1.7 + SONIC WBC - Full Technical Report
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether
)
from reportlab.platypus.flowables import Flowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY

# ─── Color Palette ─────────────────────────────────────────────────────────────
NVIDIA_GREEN  = colors.HexColor("#76B900")
DARK_BG       = colors.HexColor("#1A1A2E")
MID_BLUE      = colors.HexColor("#0F3460")
ACCENT        = colors.HexColor("#533483")
LIGHT_GRAY    = colors.HexColor("#F5F5F5")
DARK_GRAY     = colors.HexColor("#333333")
TABLE_HEADER  = colors.HexColor("#0F3460")
TABLE_ALT     = colors.HexColor("#EEF2FF")
TABLE_BORDER  = colors.HexColor("#C5CAE9")
CODE_BG       = colors.HexColor("#1E1E2E")
CODE_FG       = colors.HexColor("#CDD6F4")
BOX_BLUE      = colors.HexColor("#E3F2FD")
BOX_GREEN     = colors.HexColor("#E8F5E9")
BOX_ORANGE    = colors.HexColor("#FFF3E0")
BOX_PURPLE    = colors.HexColor("#F3E5F5")

PAGE_W, PAGE_H = A4
MARGIN = 2.0 * cm


# ─── Styles ────────────────────────────────────────────────────────────────────
def S(name):
    """Return a named ParagraphStyle."""
    styles = {
        "h1": ParagraphStyle("h1", fontSize=15, fontName="Helvetica-Bold",
            textColor=colors.white, spaceBefore=12, spaceAfter=8,
            backColor=TABLE_HEADER, borderPad=8, leading=22),
        "h2": ParagraphStyle("h2", fontSize=12, fontName="Helvetica-Bold",
            textColor=MID_BLUE, spaceBefore=10, spaceAfter=5, leading=17),
        "h3": ParagraphStyle("h3", fontSize=10.5, fontName="Helvetica-Bold",
            textColor=DARK_GRAY, spaceBefore=7, spaceAfter=4, leading=15),
        "body": ParagraphStyle("body", fontSize=10, fontName="Helvetica",
            textColor=DARK_GRAY, alignment=TA_JUSTIFY, spaceAfter=5, leading=15),
        "body_l": ParagraphStyle("body_l", fontSize=10, fontName="Helvetica",
            textColor=DARK_GRAY, alignment=TA_LEFT, spaceAfter=4, leading=14),
        "note": ParagraphStyle("note", fontSize=8.5, fontName="Helvetica-Oblique",
            textColor=colors.HexColor("#666666"), spaceAfter=4, leading=12, leftIndent=6),
        "code": ParagraphStyle("code", fontSize=8.5, fontName="Courier",
            textColor=CODE_FG, backColor=CODE_BG, spaceAfter=2,
            leading=13, leftIndent=6, borderPad=5),
        "caption": ParagraphStyle("caption", fontSize=8.5, fontName="Helvetica-Oblique",
            textColor=colors.HexColor("#757575"), alignment=TA_CENTER, spaceAfter=5),
        "th": ParagraphStyle("th", fontSize=9, fontName="Helvetica-Bold",
            textColor=colors.white, alignment=TA_CENTER),
        "tc": ParagraphStyle("tc", fontSize=9, fontName="Helvetica",
            textColor=DARK_GRAY, alignment=TA_LEFT, leading=13),
        "tc_c": ParagraphStyle("tc_c", fontSize=9, fontName="Helvetica",
            textColor=DARK_GRAY, alignment=TA_CENTER, leading=13),
        "tc_code": ParagraphStyle("tc_code", fontSize=8, fontName="Courier",
            textColor=MID_BLUE, alignment=TA_LEFT, leading=11),
        "toc": ParagraphStyle("toc", fontSize=10.5, fontName="Helvetica",
            textColor=DARK_GRAY, spaceAfter=5, leading=16, leftIndent=8),
        "toc2": ParagraphStyle("toc2", fontSize=9.5, fontName="Helvetica",
            textColor=colors.HexColor("#555555"), spaceAfter=3, leading=14, leftIndent=24),
        "warn": ParagraphStyle("warn", fontSize=9, fontName="Helvetica-Oblique",
            textColor=colors.HexColor("#E65100"), spaceAfter=4, leading=13, leftIndent=6),
        "cover_title": ParagraphStyle("cover_title", fontSize=42, fontName="Helvetica-Bold",
            textColor=colors.white, alignment=TA_CENTER, spaceAfter=4, leading=50),
        "cover_sub": ParagraphStyle("cover_sub", fontSize=15, fontName="Helvetica",
            textColor=colors.HexColor("#B0BEC5"), alignment=TA_CENTER, spaceAfter=6),
        "cover_tag": ParagraphStyle("cover_tag", fontSize=10, fontName="Helvetica-Bold",
            textColor=NVIDIA_GREEN, alignment=TA_CENTER, spaceAfter=4),
        "cover_info": ParagraphStyle("cover_info", fontSize=9.5, fontName="Helvetica",
            textColor=colors.HexColor("#90A4AE"), alignment=TA_CENTER, spaceAfter=3),
        "pre_title": ParagraphStyle("pre_title", fontSize=11, fontName="Helvetica",
            textColor=NVIDIA_GREEN, alignment=TA_CENTER, spaceAfter=8),
    }
    return styles[name]


# ─── Custom Flowables ──────────────────────────────────────────────────────────
class SecHeader(Flowable):
    def __init__(self, num, title, color=TABLE_HEADER):
        super().__init__()
        self.num, self.title, self.color = num, title, color
    def wrap(self, aw, ah):
        self.w = aw; return aw, 36
    def draw(self):
        c = self.canv; w, h = self.w, 36
        c.setFillColor(self.color); c.rect(0,0,w,h,fill=1,stroke=0)
        c.setFillColor(NVIDIA_GREEN); c.circle(20,h/2,12,fill=1,stroke=0)
        c.setFillColor(colors.white); c.setFont("Helvetica-Bold",11)
        c.drawCentredString(20, h/2-4, str(self.num))
        c.setFont("Helvetica-Bold",14); c.drawString(42, h/2-5, self.title)
        c.setFillColor(NVIDIA_GREEN); c.rect(0,0,w,3,fill=1,stroke=0)


class SubHeader(Flowable):
    def __init__(self, title, color=MID_BLUE):
        super().__init__()
        self.title, self.color = title, color
    def wrap(self, aw, ah):
        self.w = aw; return aw, 28
    def draw(self):
        c = self.canv; w, h = self.w, 28
        c.setFillColor(colors.HexColor("#E8EAF6")); c.rect(0,0,w,h,fill=1,stroke=0)
        c.setFillColor(self.color); c.rect(0,0,4,h,fill=1,stroke=0)
        c.setFillColor(self.color); c.setFont("Helvetica-Bold",11.5)
        c.drawString(12, h/2-4, self.title)


class DiagBox(Flowable):
    def __init__(self, lines, height=None):
        super().__init__()
        self.lines = lines
        self.bh = height or (len(lines)*13 + 20)
    def wrap(self, aw, ah):
        self.w = aw; return aw, self.bh
    def draw(self):
        c = self.canv; w, h = self.w, self.bh
        c.setFillColor(CODE_BG); c.roundRect(0,0,w,h,6,fill=1,stroke=0)
        c.setFillColor(NVIDIA_GREEN); c.roundRect(0,h-8,w,8,6,fill=1,stroke=0)
        c.rect(0,h-8,w,4,fill=1,stroke=0)
        c.setFillColor(CODE_FG); c.setFont("Courier",8.5)
        y = h - 20
        for line in self.lines:
            if y < 6: break
            c.drawString(10, y, line); y -= 13


class DimCard(Flowable):
    def __init__(self, number, label, sublabel="", color=NVIDIA_GREEN):
        super().__init__()
        self.number, self.label, self.sublabel, self.color = number, label, sublabel, color
        self.bh = 75
    def wrap(self, aw, ah):
        self.w = aw; return aw, self.bh
    def draw(self):
        c = self.canv; w, h = self.w, self.bh
        c.setFillColor(colors.white); c.setStrokeColor(self.color)
        c.setLineWidth(2); c.roundRect(0,0,w,h,6,fill=1,stroke=1)
        c.setFillColor(self.color); c.roundRect(0,h-10,w,10,6,fill=1,stroke=0)
        c.rect(0,h-14,w,8,fill=1,stroke=0)
        c.setFillColor(self.color); c.setFont("Helvetica-Bold",22)
        c.drawCentredString(w/2, h/2-3, self.number)
        c.setFillColor(DARK_GRAY); c.setFont("Helvetica-Bold",8.5)
        c.drawCentredString(w/2, 18, self.label)
        if self.sublabel:
            c.setFillColor(colors.HexColor("#888888")); c.setFont("Helvetica",7.5)
            c.drawCentredString(w/2, 8, self.sublabel)


def info_box(lines, bg=BOX_BLUE, border=MID_BLUE, title=""):
    items = []
    ps_title = ParagraphStyle("ibt", fontSize=10, fontName="Helvetica-Bold",
        textColor=border, spaceAfter=3)
    ps_body = ParagraphStyle("ibb", fontSize=9.5, fontName="Helvetica",
        textColor=DARK_GRAY, spaceAfter=2, leading=14)
    if title:
        items.append([Paragraph(title, ps_title)])
    for line in lines:
        items.append([Paragraph(line, ps_body)])
    t = Table(items, colWidths=[PAGE_W - 2*MARGIN - 0.4*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,-1),bg),
        ("BOX",(0,0),(-1,-1),1.5,border),
        ("LEFTPADDING",(0,0),(-1,-1),10),("RIGHTPADDING",(0,0),(-1,-1),10),
        ("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8),
    ]))
    return t


def make_table(headers, rows, col_widths=None, alt=TABLE_ALT):
    hrow = [Paragraph(h, S("th")) for h in headers]
    data = [hrow]
    for row in rows:
        data.append([Paragraph(str(c), S("tc")) for c in row])
    if not col_widths:
        col_widths = [(PAGE_W-2*MARGIN)/len(headers)]*len(headers)
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),TABLE_HEADER),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("GRID",(0,0),(-1,-1),0.5,TABLE_BORDER),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,alt]),
        ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
        ("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("ALIGN",(0,0),(-1,-1),"CENTER"),
        ("ALIGN",(1,1),(-2,-1),"LEFT"),
    ]))
    return t


# ─── Page Callbacks ────────────────────────────────────────────────────────────
def cover_bg(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(DARK_BG); canvas.rect(0,0,PAGE_W,PAGE_H,fill=1,stroke=0)
    canvas.setFillColor(colors.HexColor("#0F3460")); canvas.circle(PAGE_W-70,PAGE_H-70,110,fill=1,stroke=0)
    canvas.setFillColor(colors.HexColor("#16213E")); canvas.circle(70,70,90,fill=1,stroke=0)
    canvas.setFillColor(colors.HexColor("#533483")); canvas.circle(PAGE_W/2,PAGE_H*0.38,190,fill=1,stroke=0)
    canvas.setFillColor(NVIDIA_GREEN)
    canvas.rect(0,PAGE_H*0.62,PAGE_W,4,fill=1,stroke=0)
    canvas.rect(0,PAGE_H*0.34,PAGE_W,2,fill=1,stroke=0)
    canvas.setFillColor(colors.HexColor("#0A0A1A")); canvas.rect(0,0,PAGE_W,55,fill=1,stroke=0)
    canvas.setFillColor(NVIDIA_GREEN); canvas.setFont("Helvetica",8.5)
    canvas.drawCentredString(PAGE_W/2, 20,
        "github.com/NVIDIA/Isaac-GR00T  |  github.com/NVlabs/GR00T-WholeBodyControl  |  arXiv:2511.07820")
    canvas.restoreState()


def normal_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(DARK_BG); canvas.rect(0,PAGE_H-28,PAGE_W,28,fill=1,stroke=0)
    canvas.setFillColor(NVIDIA_GREEN); canvas.rect(0,PAGE_H-31,PAGE_W,3,fill=1,stroke=0)
    canvas.setFillColor(colors.white); canvas.setFont("Helvetica-Bold",8)
    canvas.drawString(MARGIN, PAGE_H-17, "VLA-SONIC: He thong Dieu khien Toan than Robot Humanoid G1")
    canvas.setFont("Helvetica",8)
    canvas.drawRightString(PAGE_W-MARGIN, PAGE_H-17, "Phan tich Ky thuat | 2025")
    canvas.setFillColor(LIGHT_GRAY); canvas.rect(0,0,PAGE_W,22,fill=1,stroke=0)
    canvas.setFillColor(NVIDIA_GREEN); canvas.rect(0,22,PAGE_W,1.5,fill=1,stroke=0)
    canvas.setFillColor(colors.HexColor("#555555")); canvas.setFont("Helvetica",7.5)
    canvas.drawCentredString(PAGE_W/2, 7, f"Trang {doc.page}")
    canvas.drawString(MARGIN, 7, "GR00T N1.7 x SONIC WBC")
    canvas.drawRightString(PAGE_W-MARGIN, 7, "NVIDIA GEAR Team")
    canvas.restoreState()




# ─── Main content builder ──────────────────────────────────────────────────────
def build_content():
    story = []

    # ── COVER ─────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 3.5*cm))
    story.append(Paragraph("PHAN TICH KY THUAT", S("pre_title")))
    story.append(Paragraph("VLA-SONIC", S("cover_title")))
    story.append(Paragraph("He thong Dieu khien Toan than Robot Humanoid G1", S("cover_sub")))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("GR00T N1.7 (Isaac-GR00T)  x  GEAR-SONIC (GR00T-WholeBodyControl)", S("cover_tag")))
    story.append(Spacer(1, 1.0*cm))

    cw4 = (PAGE_W - 2*MARGIN - 0.4*cm) / 4
    cards_row = [
        DimCard("994D","SONIC Input","(Decoder obs)", MID_BLUE),
        DimCard("29D","SONIC Output","(Joint Angles)", NVIDIA_GREEN),
        DimCard("78D","VLA Output","(64D + 14D)", ACCENT),
        DimCard("43","G1 Total DOF","(Body + Hand)", colors.HexColor("#00796B")),
    ]
    tc = Table([cards_row], colWidths=[cw4]*4, rowHeights=[85])
    tc.setStyle(TableStyle([
        ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),
        ("ALIGN",(0,0),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
    ]))
    story.append(tc)
    story.append(Spacer(1, 1.2*cm))
    story.append(Paragraph("Dua tren phan tich ma nguon thuc te tu 2 repo cua NVIDIA", S("cover_info")))
    story.append(Paragraph("Robot: Unitree G1 | Platform: NVIDIA Isaac Lab + Jetson Orin | 2025", S("cover_info")))
    story.append(PageBreak())

    # ── TOC ───────────────────────────────────────────────────────────────────
    story.append(SecHeader("", "MUC LUC", color=DARK_BG))
    story.append(Spacer(1, 0.4*cm))
    toc = [
        ("1.", "Tong quan he thong VLA-SONIC", []),
        ("2.", "Robot Unitree G1 - Cau hinh phan cung", [
            "2.1  29 Body Joints (G1_MUJOCO_ORDER)",
            "2.2  14 Hand Joints (Three-Finger)",
            "2.3  Hai he thu tu joint: Mujoco vs IsaacLab",
        ]),
        ("3.", "SONIC WBC - Policy dieu khien toan than", [
            "3.1  Kien truc tong the",
            "3.2  INPUT: Observation Vector 994D",
            "3.3  OUTPUT: Action Vector 29D",
            "3.4  Ba loai Encoder va Motion Command",
            "3.5  Kien truc mang neural (Table S1)",
        ]),
        ("4.", "GR00T N1.7 - Vision-Language-Action Model", [
            "4.1  Kien truc VLA (Cosmos-Reason2-2B + DiT)",
            "4.2  INPUT cua GR00T N1.7",
            "4.3  OUTPUT cua GR00T N1.7 (78D)",
        ]),
        ("5.", "Luong du lieu toan he thong VLA-SONIC", [
            "5.1  Pipeline day du tu Camera den Motor",
            "5.2  Tan suat hoat dong tung thanh phan",
            "5.3  Giao tiep ZMQ",
        ]),
        ("6.", "Tong ket so lieu trong yeu", []),
    ]
    for num, title, subs in toc:
        story.append(Paragraph(f"<b>{num}</b>&nbsp;&nbsp;&nbsp;{title}", S("toc")))
        for sub in subs:
            story.append(Paragraph(f"&nbsp;&nbsp;&nbsp;&nbsp;• {sub}", S("toc2")))
        story.append(Spacer(1, 0.05*cm))
    story.append(PageBreak())

    return story




# ─── Page Callbacks ────────────────────────────────────────────────────────────
def cover_bg(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(DARK_BG); canvas.rect(0,0,PAGE_W,PAGE_H,fill=1,stroke=0)
    canvas.setFillColor(colors.HexColor("#0F3460")); canvas.circle(PAGE_W-70,PAGE_H-70,110,fill=1,stroke=0)
    canvas.setFillColor(colors.HexColor("#16213E")); canvas.circle(70,70,90,fill=1,stroke=0)
    canvas.setFillColor(colors.HexColor("#533483")); canvas.circle(PAGE_W/2,PAGE_H*0.38,190,fill=1,stroke=0)
    canvas.setFillColor(NVIDIA_GREEN)
    canvas.rect(0,PAGE_H*0.62,PAGE_W,4,fill=1,stroke=0)
    canvas.rect(0,PAGE_H*0.34,PAGE_W,2,fill=1,stroke=0)
    canvas.setFillColor(colors.HexColor("#0A0A1A")); canvas.rect(0,0,PAGE_W,55,fill=1,stroke=0)
    canvas.setFillColor(NVIDIA_GREEN); canvas.setFont("Helvetica",8.5)
    canvas.drawCentredString(PAGE_W/2, 20,
        "github.com/NVIDIA/Isaac-GR00T  |  github.com/NVlabs/GR00T-WholeBodyControl  |  arXiv:2511.07820")
    canvas.restoreState()


def normal_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(DARK_BG); canvas.rect(0,PAGE_H-28,PAGE_W,28,fill=1,stroke=0)
    canvas.setFillColor(NVIDIA_GREEN); canvas.rect(0,PAGE_H-31,PAGE_W,3,fill=1,stroke=0)
    canvas.setFillColor(colors.white); canvas.setFont("Helvetica-Bold",8)
    canvas.drawString(MARGIN, PAGE_H-17, "VLA-SONIC: He thong Dieu khien Toan than Robot Humanoid G1")
    canvas.setFont("Helvetica",8)
    canvas.drawRightString(PAGE_W-MARGIN, PAGE_H-17, "Phan tich Ky thuat | 2025")
    canvas.setFillColor(LIGHT_GRAY); canvas.rect(0,0,PAGE_W,22,fill=1,stroke=0)
    canvas.setFillColor(NVIDIA_GREEN); canvas.rect(0,22,PAGE_W,1.5,fill=1,stroke=0)
    canvas.setFillColor(colors.HexColor("#555555")); canvas.setFont("Helvetica",7.5)
    canvas.drawCentredString(PAGE_W/2, 7, f"Trang {doc.page}")
    canvas.drawString(MARGIN, 7, "GR00T N1.7 x SONIC WBC")
    canvas.drawRightString(PAGE_W-MARGIN, 7, "NVIDIA GEAR Team")
    canvas.restoreState()


# ─── Section 1: Tong quan ─────────────────────────────────────────────────────
def sec1_overview():
    story = []
    story.append(SecHeader(1, "TONG QUAN HE THONG VLA-SONIC"))
    story.append(Spacer(1, 0.25*cm))
    story.append(Paragraph(
        "He thong <b>VLA-SONIC</b> ket hop hai thanh phan chinh: <b>GR00T N1.7</b> "
        "(Vision-Language-Action model) va <b>GEAR-SONIC WBC</b> (Whole-Body Controller). "
        "GR00T N1.7 dong vai tro 'nao lon' - hieu ngon ngu va hinh anh, sinh ra ke hoach dong tac. "
        "SONIC WBC dong vai tro 'than kinh co bap' - thuc thi dong tac vat ly tren 29 khop robot "
        "o toc do 50 Hz voi do tre 1-2 ms. Hai tang ket hop theo kien truc System 1 + System 2.",
        S("body")))
    story.append(Spacer(1, 0.15*cm))
    story.append(DiagBox([
        "  HE THONG VLA-SONIC - TONG QUAN KIEN TRUC",
        "",
        "  GPU Machine (may chu xa)                   Robot Onboard (Jetson Orin)",
        "  ┌───────────────────────────────┐           ┌───────────────────────────────────┐",
        "  │  GR00T N1.7 PolicyServer      │           │  VLA Client   SONIC WBC (C++)     │",
        "  │  Backbone: Cosmos-Reason2-2B  │  ZMQ      │  Python       TensorRT/ONNX       │",
        "  │  + AlternateVLDiT Action Head │ REQ/REP   │                                   │",
        "  │                               │◄─────────►│  Nhan chunk   INPUT:  994D obs    │",
        "  │  INPUT:                       │           │  [40x78D]     OUTPUT: 29D joints  │",
        "  │  • Camera RGB  [256x256x3]    │           │                                   │",
        "  │  • Language prompt            │  ZMQ PUB  │  Publish      PD Controller       │",
        "  │  • Robot state [43D→132D]     │──────────►│  50 Hz        500 Hz              │",
        "  │                               │           │  64D token    → G1 Motor Torques  │",
        "  │  OUTPUT: [40 steps x 78D]     │           │  + 14D hand   → 29 Body Joints    │",
        "  │  • 64D motion token           │           │    (direct)   + 14 Hand Joints    │",
        "  │  • 7D left hand joints        │           │                                   │",
        "  │  • 7D right hand joints       │           └───────────────────────────────────┘",
        "  │  Tan suat: ~2.5 Hz            │",
        "  └───────────────────────────────┘",
    ], height=245))
    story.append(Spacer(1, 0.15*cm))
    story.append(info_box([
        "<b>Hai repo chinh tren GitHub:</b>",
        "• <b>Isaac-GR00T</b> (github.com/NVIDIA/Isaac-GR00T): GR00T N1.7 VLA model, "
          "PolicyServer, training/eval framework.",
        "• <b>GR00T-WholeBodyControl</b> (github.com/NVlabs/GR00T-WholeBodyControl): "
          "SONIC WBC training + C++ deployment (gear_sonic_deploy), "
          "VLA inference client (run_vla_inference.py), config robot G1.",
    ], bg=BOX_BLUE, border=MID_BLUE))
    story.append(PageBreak())
    return story





# ─── Section 2: Robot G1 ──────────────────────────────────────────────────────
def sec2_robot():
    story = []
    story.append(SecHeader(2, "ROBOT UNITREE G1 - CAU HINH PHAN CUNG"))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph(
        "Robot <b>Unitree G1</b> co <b>29 body DOF</b> (khong ke ban tay). "
        "Khi them bo ban tay ba ngon (Three-Finger), tong la <b>43 DOF</b>. "
        "SONIC WBC chi dieu khien 29 body joints. "
        "14 hand joints duoc dieu khien truc tiep tu VLA.",
        S("body")))
    story.append(Spacer(1, 0.1*cm))
    cw4 = (PAGE_W - 2*MARGIN - 0.4*cm) / 4
    dof_row = [
        DimCard("12","Leg DOF","6 trai+6 phai",colors.HexColor("#1565C0")),
        DimCard("3","Waist DOF","Yaw+Roll+Pitch",colors.HexColor("#6A1B9A")),
        DimCard("14","Arm DOF","7 trai+7 phai",colors.HexColor("#00695C")),
        DimCard("14","Hand DOF","7 trai+7 phai",colors.HexColor("#E65100")),
    ]
    tc = Table([dof_row], colWidths=[cw4]*4, rowHeights=[78])
    tc.setStyle(TableStyle([("LEFTPADDING",(0,0),(-1,-1),3),("RIGHTPADDING",(0,0),(-1,-1),3),
        ("ALIGN",(0,0),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
    story.append(tc)
    story.append(Spacer(1, 0.08*cm))
    story.append(Paragraph("Nguon: joint_utils.py | g1_supplemental_info.py | g1_29dof.xml", S("note")))
    story.append(Spacer(1, 0.18*cm))
    story.append(SubHeader("2.1  29 Body Joints - Thu tu Mujoco (G1_MUJOCO_ORDER)"))
    story.append(Spacer(1, 0.1*cm))
    grp_col = {
        "Chan trai": colors.HexColor("#DDEEFF"), "Chan phai": colors.HexColor("#DDFFEE"),
        "Eo": colors.HexColor("#FFFACD"), "Tay trai": colors.HexColor("#FFE4E1"),
        "Tay phai": colors.HexColor("#F0E6FF"),
    }
    joints_L = [("0","left_hip_pitch_joint","Chan trai"),("1","left_hip_roll_joint","Chan trai"),
        ("2","left_hip_yaw_joint","Chan trai"),("3","left_knee_joint","Chan trai"),
        ("4","left_ankle_pitch_joint","Chan trai"),("5","left_ankle_roll_joint","Chan trai"),
        ("6","right_hip_pitch_joint","Chan phai"),("7","right_hip_roll_joint","Chan phai"),
        ("8","right_hip_yaw_joint","Chan phai"),("9","right_knee_joint","Chan phai"),
        ("10","right_ankle_pitch_joint","Chan phai"),("11","right_ankle_roll_joint","Chan phai"),
        ("12","waist_yaw_joint","Eo"),("13","waist_roll_joint","Eo"),("14","waist_pitch_joint","Eo")]
    joints_R = [("15","left_shoulder_pitch_joint","Tay trai"),("16","left_shoulder_roll_joint","Tay trai"),
        ("17","left_shoulder_yaw_joint","Tay trai"),("18","left_elbow_joint","Tay trai"),
        ("19","left_wrist_roll_joint","Tay trai"),("20","left_wrist_pitch_joint","Tay trai"),
        ("21","left_wrist_yaw_joint","Tay trai"),("22","right_shoulder_pitch_joint","Tay phai"),
        ("23","right_shoulder_roll_joint","Tay phai"),("24","right_shoulder_yaw_joint","Tay phai"),
        ("25","right_elbow_joint","Tay phai"),("26","right_wrist_roll_joint","Tay phai"),
        ("27","right_wrist_pitch_joint","Tay phai"),("28","right_wrist_yaw_joint","Tay phai")]

    def jt(data):
        ph = ParagraphStyle("jh",fontSize=8.5,fontName="Helvetica-Bold",textColor=colors.white,alignment=TA_CENTER)
        pn = ParagraphStyle("jn",fontSize=8,fontName="Courier",textColor=MID_BLUE,leading=11)
        pg = ParagraphStyle("jg",fontSize=8.5,fontName="Helvetica",textColor=DARK_GRAY,alignment=TA_CENTER)
        pi = ParagraphStyle("ji",fontSize=8.5,fontName="Helvetica-Bold",textColor=DARK_GRAY,alignment=TA_CENTER)
        rows = [[Paragraph(h,ph) for h in ("#","Ten Joint","Nhom")]]
        sty = [("BACKGROUND",(0,0),(-1,0),TABLE_HEADER),("GRID",(0,0),(-1,-1),0.4,TABLE_BORDER),
            ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
            ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),("VALIGN",(0,0),(-1,-1),"MIDDLE")]
        for i,(num,name,grp) in enumerate(data,1):
            rows.append([Paragraph(num,pi),Paragraph(name,pn),Paragraph(grp,pg)])
            sty.append(("BACKGROUND",(0,i),(-1,i),grp_col.get(grp,colors.white)))
        hw = (PAGE_W-2*MARGIN-0.4*cm)/2
        t = Table(rows, colWidths=[0.65*cm, hw*0.62, hw*0.38-0.65*cm])
        t.setStyle(TableStyle(sty)); return t

    two = Table([[jt(joints_L), jt(joints_R)]], colWidths=[(PAGE_W-2*MARGIN)/2-0.1*cm]*2)
    two.setStyle(TableStyle([("LEFTPADDING",(0,0),(-1,-1),3),("RIGHTPADDING",(0,0),(-1,-1),3),("VALIGN",(0,0),(-1,-1),"TOP")]))
    story.append(two)
    story.append(Spacer(1, 0.08*cm))
    story.append(Paragraph("Mau: Xanh nhat=Chan trai | Xanh la=Chan phai | Vang=Eo | Hong=Tay trai | Tim=Tay phai", S("note")))
    story.append(Spacer(1, 0.18*cm))
    return story


