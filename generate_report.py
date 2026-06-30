"""Bao cao PDF: He thong VLA-SONIC cho Unitree G1 - Part 1: Imports & Setup"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
    TableStyle, PageBreak, HRFlowable, KeepTogether)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
import datetime, math

FD = "/usr/share/fonts/truetype/dejavu"
pdfmetrics.registerFont(TTFont("DV",  f"{FD}/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", f"{FD}/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", f"{FD}/DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DVM", f"{FD}/DejaVuSansMono.ttf"))
pdfmetrics.registerFont(TTFont("DVMB",f"{FD}/DejaVuSansMono-Bold.ttf"))

G=colors.HexColor; WH=colors.white
GREEN=G("#76B900"); DARK=G("#1A1A2E"); BLUE=G("#0F3460"); LBLUE=G("#E8F4FD")
LGREE=G("#F0FAE8"); LORAN=G("#FFF8E7"); MGRAY=G("#CCCCCC"); DGRAY=G("#555555")
THBG=G("#2C3E50"); ROWALT=G("#F4F6F7"); ORANG=G("#E67E22"); RED=G("#E74C3C")
PURP=G("#8E44AD"); TEAL=G("#16A085"); LGRAY=G("#F8F8F8"); GGRAY=G("#333333")
W,H=A4; M=2.0*cm; TW=W-2*M

def S(n,**k): return ParagraphStyle(n,fontName="DV",**k)
sBody=S("sBody",fontSize=10,leading=15,spaceAfter=5,alignment=TA_JUSTIFY,textColor=GGRAY)
sH2=S("sH2",fontSize=13,leading=18,textColor=BLUE,spaceBefore=10,spaceAfter=4,fontName="DVB")
sH3=S("sH3",fontSize=11,leading=16,textColor=DGRAY,spaceBefore=7,spaceAfter=3,fontName="DVB")
sNote=S("sNote",fontSize=8.5,leading=12,textColor=DGRAY,fontName="DVI",spaceAfter=3)
sCap=S("sCap",fontSize=8.5,leading=12,textColor=DGRAY,fontName="DVI",alignment=TA_CENTER,spaceAfter=6)
sTH=S("sTH",fontName="DVB",fontSize=9,leading=12,textColor=WH,alignment=TA_CENTER)
sTL=S("sTL",fontName="DV",fontSize=8.5,leading=12,textColor=GGRAY,alignment=TA_LEFT)
sTC=S("sTC",fontName="DV",fontSize=8.5,leading=12,textColor=GGRAY,alignment=TA_CENTER)
sTCode=S("sTCode",fontName="DVM",fontSize=7.5,leading=11,textColor=BLUE,alignment=TA_LEFT)
sTG=S("sTG",fontName="DVB",fontSize=9,leading=12,textColor=GREEN,alignment=TA_CENTER)
sCode=S("sCode",fontName="DVM",fontSize=8,leading=12,backColor=G("#F0F0F0"),leftIndent=8,spaceAfter=3)
sTOC=S("sTOC",fontSize=9.5,leading=16,textColor=DARK)
sTOCS=S("sTOCS",fontSize=9.5,leading=16,textColor=DGRAY,leftIndent=16)
OUTPUT="/home/robotics/Documents/DAUCAOLOC/S_VLA/project/VLA_SONIC_Report.pdf"

# ── HELPER FUNCTIONS ─────────────────────────────────────────────────────────
def sec_hdr(num,title,col=GREEN):
    d=Drawing(TW,34)
    d.add(Rect(0,0,TW,34,fillColor=DARK,strokeColor=None))
    d.add(Rect(0,0,5,34,fillColor=col,strokeColor=None))
    lbl=f"  {num}  {title}" if num else f"  {title}"
    d.add(String(14,10,lbl,fontName="DVB",fontSize=13,fillColor=WH))
    return d

def info_box(txt,bg=LBLUE,bord=BLUE,icon="INFO"):
    data=[[Paragraph(f"<b>{icon}</b>",S("_i",fontSize=9,textColor=bord,fontName="DVB")),
           Paragraph(txt,S("_t",fontSize=9.5,leading=14,textColor=GGRAY))]]
    t=Table(data,colWidths=[0.8*cm,TW-1.1*cm])
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),bg),
        ("LINEBEFORE",(0,0),(0,-1),3,bord),("LINEABOVE",(0,0),(-1,0),1,bord),
        ("LINEBELOW",(0,0),(-1,-1),0.5,bord),
        ("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7),
        ("LEFTPADDING",(1,0),(1,-1),8),("VALIGN",(0,0),(-1,-1),"TOP")]))
    return t

def warn_box(txt): return info_box(txt,bg=LORAN,bord=ORANG,icon="WARN")
def ok_box(txt):   return info_box(txt,bg=LGREE,bord=GREEN,icon="OK")

def std_tbl(hdr,rows,cw,specials=None):
    data=[[Paragraph(str(c),sTH) for c in hdr]]
    for row in rows:
        data.append([Paragraph(str(c),sTCode if j==0 and any(
            ch in str(c) for ch in ['_','.','/','(','>','<']) else sTL)
                     for j,c in enumerate(row)])
    t=Table(data,colWidths=cw,repeatRows=1)
    sty=[("BACKGROUND",(0,0),(-1,0),THBG),
         ("ROWBACKGROUNDS",(0,1),(-1,-1),[WH,ROWALT]),
         ("LINEBELOW",(0,0),(-1,0),1.5,GREEN),
         ("GRID",(0,0),(-1,-1),0.4,MGRAY),
         ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
         ("LEFTPADDING",(0,0),(-1,-1),6),("VALIGN",(0,0),(-1,-1),"MIDDLE")]
    if specials:
        for idx,c in specials: sty.append(("BACKGROUND",(0,idx+1),(-1,idx+1),c))
    t.setStyle(TableStyle(sty)); return t

def flow_boxes(items):
    bw=(TW-1*cm)/len(items)
    d=Drawing(TW,56)
    for i,(lbl,sub,col) in enumerate(items):
        x=i*(bw+0.15*cm)
        d.add(Rect(x,4,bw,48,fillColor=col,strokeColor=WH,strokeWidth=1.5,rx=4,ry=4))
        d.add(String(x+bw/2,34,lbl,fontName="DVB",fontSize=8.5,fillColor=WH,textAnchor="middle"))
        d.add(String(x+bw/2,18,sub,fontName="DV",fontSize=7,fillColor=G("#DDD"),textAnchor="middle"))
        if i<len(items)-1:
            ax=x+bw+0.05*cm
            d.add(Line(ax,28,ax+0.1*cm,28,strokeColor=DGRAY,strokeWidth=1.5))
    return d

def drw_arrow(d,x1,y1,x2,y2,lbl="",col=DGRAY,lw=1.2):
    d.add(Line(x1,y1,x2,y2,strokeColor=col,strokeWidth=lw))
    dx=x2-x1; dy=y2-y1; ln=math.sqrt(dx*dx+dy*dy)
    if ln>0:
        ux,uy=dx/ln,dy/ln; px,py=-uy*4,ux*4
        d.add(Polygon([x2,y2,x2-ux*8+px,y2-uy*8+py,x2-ux*8-px,y2-uy*8-py],
                      fillColor=col,strokeColor=col,strokeWidth=0.5))
    if lbl:
        d.add(String((x1+x2)/2+3,(y1+y2)/2+3,lbl,fontName="DV",fontSize=6.5,fillColor=col))

def drw_box(d,x,y,bw,bh,lbl,sub="",fill=BLUE,r=4):
    d.add(Rect(x,y,bw,bh,fillColor=fill,strokeColor=WH,strokeWidth=1,rx=r,ry=r))
    cy=y+bh/2
    d.add(String(x+bw/2,cy+(5 if sub else 0),lbl,fontName="DVB",fontSize=8,
                 fillColor=WH,textAnchor="middle"))
    if sub:
        d.add(String(x+bw/2,cy-8,sub,fontName="DV",fontSize=6.5,
                     fillColor=G("#DDD"),textAnchor="middle"))

def make_header_footer(canvas,doc):
    canvas.saveState()
    canvas.setFillColor(DARK); canvas.rect(0,H-1.2*cm,W,1.2*cm,fill=1,stroke=0)
    canvas.setFillColor(GREEN); canvas.rect(0,H-1.2*cm,0.4*cm,1.2*cm,fill=1,stroke=0)
    canvas.setFont("DVB",8); canvas.setFillColor(WH)
    canvas.drawString(0.7*cm,H-0.75*cm,"Bao cao ky thuat: He thong VLA-SONIC | Unitree G1")
    canvas.setFont("DV",7); canvas.setFillColor(G("#AAA"))
    canvas.drawRightString(W-M,H-0.75*cm,f"Trang {doc.page}")
    canvas.setFillColor(G("#EEE")); canvas.rect(0,0,W,0.8*cm,fill=1,stroke=0)
    canvas.setFillColor(GREEN); canvas.rect(0,0,W,0.07*cm,fill=1,stroke=0)
    canvas.setFont("DV",7); canvas.setFillColor(DGRAY)
    canvas.drawString(M,0.22*cm,
        "Nguon: github.com/NVIDIA/Isaac-GR00T | github.com/NVlabs/GR00T-WholeBodyControl | arXiv:2511.07820")
    canvas.drawRightString(W-M,0.22*cm,
        f"Ngay tao: {datetime.date.today().strftime('%d/%m/%Y')}")
    canvas.restoreState()

def cover_page(canvas,doc):
    canvas.saveState()
    canvas.setFillColor(DARK); canvas.rect(0,0,W,H,fill=1,stroke=0)
    canvas.setFillColor(GREEN); canvas.rect(0,0,0.6*cm,H,fill=1,stroke=0)
    canvas.rect(0,0,W,0.4*cm,fill=1,stroke=0)
    canvas.setFillColor(G("#0D2137"))
    canvas.circle(W-1.5*cm,H-1.5*cm,3.5*cm,fill=1,stroke=0)
    canvas.setFillColor(G("#0A1A2A"))
    canvas.circle(W-0.5*cm,H-3.5*cm,2.5*cm,fill=1,stroke=0)
    canvas.restoreState()

def pipeline_fig():
    PH=300; d=Drawing(TW,PH)
    d.add(Rect(0,0,TW,PH,fillColor=G("#FAFAFA"),strokeColor=G("#DDD"),strokeWidth=0.5))
    d.add(String(TW/2,PH-14,"Kien truc he thong VLA-SONIC tren robot Unitree G1",
                 fontName="DVB",fontSize=11,fillColor=DARK,textAnchor="middle"))
    # GPU block
    d.add(Rect(15,PH-100,TW-30,66,fillColor=G("#EEF8FF"),strokeColor=BLUE,
               strokeWidth=1,strokeDashArray=[4,2],rx=5,ry=5))
    d.add(String(20,PH-42,"GPU Machine - GR00T N1.7",fontName="DVI",fontSize=7,fillColor=BLUE))
    drw_box(d,28,PH-97,95,50,"VLM Backbone","Cosmos-Reason2-2B",fill=PURP)
    drw_box(d,138,PH-97,88,50,"Action Head","Flow Matching DiT",fill=PURP)
    drw_arrow(d,123,PH-72,138,PH-72,"",PURP,1.5)
    d.add(String(TW-30,PH-70,"GR00T N1.7",fontName="DVB",fontSize=7,fillColor=PURP,textAnchor="end"))
    # VLA inputs
    drw_box(d,28,PH-160,68,40,"RGB Camera","256x256x3",fill=TEAL)
    drw_box(d,108,PH-160,60,40,"Language","Task prompt",fill=TEAL)
    drw_box(d,180,PH-160,60,40,"State","43D joints",fill=TEAL)
    drw_arrow(d,62,PH-120,62,PH-97,"",TEAL); drw_arrow(d,138,PH-120,138,PH-97,"",TEAL)
    drw_arrow(d,210,PH-120,200,PH-97,"",TEAL)
    # VLA output
    drw_box(d,250,PH-97,80,50,"VLA Output","78D/step  40 steps",fill=RED)
    d.add(String(268,PH-104,"78D=64D+7D+7D",fontName="DV",fontSize=6,fillColor=RED))
    drw_arrow(d,226,PH-72,250,PH-72,"",RED,1.8)
    # ZMQ
    drw_box(d,TW-88,PH-95,72,46,"ZMQ","REQ/REP + PUB","port 5550/5556",fill=DGRAY)
    drw_arrow(d,330,PH-72,TW-88,PH-72,"ZMQ",DGRAY)
    # Onboard block
    d.add(Rect(15,12,TW-30,128,fillColor=G("#F5FFF0"),strokeColor=GREEN,
               strokeWidth=1,strokeDashArray=[4,2],rx=5,ry=5))
    d.add(String(20,133,"Robot Onboard - Jetson Orin",fontName="DVI",fontSize=7,fillColor=GREEN))
    # Obs history
    drw_box(d,28,18,165,46,"Observation History 10 frames",
            "joint pos/vel 290D  ang_vel 30D  gravity 30D  last_act 290D",
            fill=G("#34495E"))
    # SONIC Encoder
    drw_box(d,28,82,88,48,"SONIC Encoder","3 MLPs g1/teleop/smpl","->FSQ 64D token",fill=GREEN)
    # SONIC Decoder
    drw_box(d,132,82,82,48,"SONIC Decoder","MLP 8 layers","input 994D",fill=GREEN)
    drw_arrow(d,116,106,132,106,"",GREEN,1.5)
    # PD
    drw_box(d,230,82,68,48,"PD Control","29 joints","500 Hz",fill=ORANG)
    drw_arrow(d,214,106,230,106,"29D",ORANG,1.5)
    # Robot
    drw_box(d,314,82,62,48,"G1 Robot","29 body DOF","+14 hand",fill=DARK)
    drw_arrow(d,298,106,314,106,"torque",DARK,1.5)
    # history feedback
    drw_arrow(d,110,64,110,82,"",G("#34495E"),1.2)
    drw_arrow(d,172,82,172,64,"",G("#34495E"),1.2)
    # token from VLA
    drw_arrow(d,TW-52,PH-72,TW-52,124,"",RED,1.5)
    drw_arrow(d,TW-52,124,120,124,"64D token",RED,1.5)
    drw_arrow(d,120,124,120,106,"",RED,1.5)
    # hand direct
    drw_box(d,230,18,68,44,"Hand Motors","14 DOF direct","7D+7D",fill=G("#8E6914"))
    drw_arrow(d,TW-52,124,264,62,"14D hand",G("#8E6914"),1.2)
    return d


