"""Dimension the face outwards from the lit rectangle. All widths are radial in mm."""
from build123d import Pos,RectangleRounded,loft,Polygon,extrude
RAISE=5.20
CX,CY=-9.5+1.65,6.-.7+RAISE
VIEW_W,VIEW_H,VIEW_R=71.30,47.50,1.75
PINK,CREAM,ROLLOVER=11.,13.5,5.
RECESS=.34
OUTER_R=10.5
BEZ_W,BEZ_H=VIEW_W+2*PINK,VIEW_H+2*PINK
def bead(z,offset=0):
    return Pos(CX,CY,z)*RectangleRounded(BEZ_W+2*offset,BEZ_H+2*offset,OUTER_R+offset)
def trim():
    rim=loft([bead(z,r) for z,r in ((4,-.45),(4.45,0),(8.2,0),(8.74,-.54),
                 (9.03,-.93),(9.25,-1.45),(9.32,-2.05))],ruled=True)
    # Keep the window at the measured position. The smaller lip rolls
    # into the same depth and retains a flat inner registration land.
    mouth=loft([Pos(CX,CY,z)*RectangleRounded(VIEW_W+2*a,VIEW_H+2*a,r)
              for z,a,r in ((3.8,0,1.75),(4.7,0,1.75),(5.10,.28,2.02),
              (5.6,1.,2.75),(7.65,4.95,6.24),(8.42,6.35,7.4),
              (9.,7.45,8.1),(9.23,7.95,8.4),(9.45,8.55,8.7))],ruled=True)
    up=extrude(Pos(CX,CY+29.25,3.85)*Polygon((-2.3,-1.5),(2.3,-1.5),(0,2.1),align=None),amount=.8)
    return (rim-mouth-up).clean()
def front(z,extra):
    # An offset corner arc keeps the same margin around both top corners.
    width=BEZ_W+2*(CREAM+extra)
    top=CY+BEZ_H/2+CREAM+extra
    bottom=6.-52.5-extra
    return Pos(CX,(top+bottom)/2,z)*RectangleRounded(width,top-bottom,OUTER_R+CREAM+extra)
def cross_section(z,cx,top,bottom,w,r):
    return Pos(-9.5+cx,6+(top-bottom)/2,z)*RectangleRounded(w,top+bottom,r)
def head(back):
    lip=[front(z,d) for z,d in ((7.6,0),(6.5,1.55),(5.15,2.89),(3.5,3.95),
                  (1.5,4.68),(-.35,4.98),(-1.5,5.0))]
    # Blend back onto the old speaker bay ahead of the driver's stop.
    rows=[(-4.,1.52,57.73,57.48,129.6,25.8),(-8.,1.22,57.65,57.45,128.,22.8),
          (-14.,.80,57.5,57.35,125.3,19.25),(-23.,.38,57.25,57.2,121.6,15.65)]
    return loft(lip+[cross_section(*t) for t in rows]+back,ruled=True)
def cavity(back):
    rows=[(1.2,1.65,54.,54.,123.3,24.55),(-4.,1.52,54.6,54.3,123.5,22.6),
          (-8.,1.22,54.6,54.45,122.,19.7),(-14.,.80,54.5,54.35,119.3,16.25),
          (-23.,.38,54.25,54.2,115.6,12.65)]
    return loft([cross_section(*t) for t in rows]+back,ruled=True)
