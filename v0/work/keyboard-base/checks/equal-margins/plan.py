from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from pathlib import Path
out=Path(__file__).resolve().parent/'Keyboard layout comparison.pdf'
c=Canvas(str(out),pagesize=A4)
c.setTitle('Mona · Keyboard spacing study')
c.setAuthor('Mona')
def col(s): return HexColor(s)
ink='#302D2A'; sub='#5B534F'; pale='#FFF3D9'; edge='#8D7860'; pink='#F4CCD4'; orange='#F8965D'
def txt(x,y,s,pt=10,font='Helvetica',color=ink):
    c.setFont(font,pt);c.setFillColor(col(color));c.drawString(x*mm,y*mm,s)
def rr(x,y,w,h,r,fill,stroke,lw=.5):
    c.setStrokeColor(col(stroke));c.setFillColor(col(fill));c.setLineWidth(lw)
    c.roundRect(x*mm,y*mm,w*mm,h*mm,r*mm,fill=1,stroke=1)
def line(x,y,xx,yy,color,lw=.6):
    c.setStrokeColor(col(color));c.setLineWidth(lw);c.line(x*mm,y*mm,xx*mm,yy*mm)
def diagram(base,offset,dial_x,mark=False):
    ox=36.5+78
    rr(36.5,base,137,54,7,pale,edge,.8)
    # Display the upper faces of the caps and their full-width skirts.
    for row,(y,shift) in enumerate(zip([17,36.05],offset)):
        for i in range(4):
            cx=ox-42.5+i*22+shift
            fill=pink if (row,i)==(0,0) else orange if (row,i)==(1,3) else '#FFFDF7'
            rr(cx-8.95,base+y-8.95,17.9,17.9,1.65,fill,edge,.8)
            rr(cx-6.7,base+y-5.8,13.4,12.8,1.45,fill,'#B7A391',.45)
    if dial_x is not None:
        x=ox+dial_x; y=base+26.525
        c.setFillColor(col(orange));c.setStrokeColor(col('#9D5332'));c.setLineWidth(.9)
        c.circle(x*mm,y*mm,9.8*mm,fill=1,stroke=1)
        if mark:
            for xa,xb in [(36.5,ox-57.5-8.95),(x+9.8,173.5)]:
                yy=base+48.5
                line(xa,yy,xb,yy,'#AD4A29',.8)
                for xx in (xa,xb):line(xx,yy-1.15,xx,yy+1.15,'#AD4A29',.8)
                c.setFillColor(col('#924326'));c.setFont('Helvetica-Bold',7.5)
                c.drawCentredString((xa+xb)*mm/2,(yy+1.8)*mm,'11.55')
txt(20,274,'Mona keyboard',26,'Helvetica-Bold')
txt(20,265,'Full-size layout study for the 3.5-inch case',12,color=sub)
line(20,258,190,258,'#CCC2AD')
txt(22,247,'Previous knob position',16,'Helvetica-Bold')
txt(22,240,'11.55 mm on the left and 5.25 mm on the right.',10,color=sub)
diagram(177,(-11,-15),43.95)
txt(36.5,170,'Front edge is towards you in both views.',9,color=sub)
txt(22,150,'Matching outer margins',16,'Helvetica-Bold')
txt(22,143,'The shaft moves 6.30 mm towards the keys. Both outside margins are 11.55 mm.',10,color=sub)
diagram(81,(-11,-15),37.65,True)
txt(36.5,74,'Shown with 17.9 mm keycaps. An 18.5 mm cap still has at least 6.1 mm beside the dial.',9,color=sub)
line(20,61,190,61,'#CCC2AD')
txt(22,51,'Try it with your keycaps',13,'Helvetica-Bold')
txt(22,43,'Print on A4 at 100% (Actual Size). Check the line below with a ruler.',10,color=sub)
txt(22,36,'Place your caps on the outlines, then try reaching from the rightmost key to the dial.',10,color=sub)
line(22,22,72,22,ink,1);line(22,20.5,22,23.5,ink,.8);line(72,20.5,72,23.5,ink,.8)
txt(76,21,'50 mm',9)
c.showPage();c.save()
