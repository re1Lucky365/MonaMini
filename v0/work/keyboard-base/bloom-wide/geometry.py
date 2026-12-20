"""Dimension the face outwards from the lit rectangle. All widths are radial in mm."""
from build123d import Pos,RectangleRounded,loft,Polygon,extrude
RAISE=5.20
CX,CY=-9.5+1.65,6.-.7+RAISE
VIEW_W,VIEW_H,VIEW_R=71.30,47.50,1.75
PINK,CREAM,ROLLOVER=11.,20.,4.5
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
# Keep the viewing aperture and pink insert. The cream corner is independent
# of the pink one so the extra front width does not scale the radius back up.
FRONT_R=11.5
def front(z,extra):
    width=BEZ_W+2*(CREAM+extra)
    top=CY+BEZ_H/2+CREAM+extra
    bottom=6.-53.-extra
    return Pos(CX,(top+bottom)/2,z)*RectangleRounded(width,top-bottom,FRONT_R+extra)
def cross_section(z,cx,top,bottom,w,r):
    return Pos(-9.5+cx,6+(top-bottom)/2,z)*RectangleRounded(w,top+bottom,r)
def head(back):
    from math import sin,cos,pi
    lip=[front(-1.5+9.1*cos(i*pi/32), ROLLOVER*sin(i*pi/32)) for i in range(17)]
    # A continuous retreat to the inset lid. Heights and offsets match the
    # original lower rails through the entire loaded speaker path.
    rows=[(-4.,1.59,63.55,57.48,141.68,15.96),(-8.,1.48,62.73,57.45,140.05,15.68),
          (-14.,1.28,61.03,57.35,137.4,15.15),(-23.,1.,58.52,57.2,133.5,14.32),
          (-31.,.78,57.4,57.05,130.06,13.6),(-38.,.6,57.2,57.,127.25,13.0),
          (-62.,.15,57.,57.,118.45,10.85),(-76.,0.,57.,57.,115.1,9.98)]
    return loft(lip+[cross_section(*t) for t in rows]+back,ruled=True)
def cavity(back):
    # Bring the hollow interior out with the sides, keeping the grille slots short.
    rows=[(1.2,1.65,60.32,54.,135.5,12.45),(-4.,1.59,60.4,54.3,135.5,12.85),
          (-8.,1.48,59.65,54.45,133.95,12.65),(-14.,1.28,57.94,54.35,131.3,12.1),
          (-23.,1.,55.4,54.2,127.4,11.32),(-31.,.78,54.37,54.1,124.05,10.6),
          (-38.,.6,54.25,54.1,121.35,10.05),(-62.,.15,54.3,54.3,112.65,7.95),
          (-76.,0.,54.3,54.3,109.46,7.15)]
    return loft([cross_section(*t) for t in rows]+back,ruled=True)
