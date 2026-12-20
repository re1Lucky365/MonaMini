"""Underside cable entry. Coordinates x, d in mm with depth d = -Z.
The tray is open at the rear until the daisy cover is installed.
"""
import math
from build123d import Edge,Wire,Face,extrude
W=9.30
R=11.50
cx=-50.15
theta=math.atan2(3.,4.)
A=(cx+R,32.5)
B=(cx+R*(1-2*.8)+.75*(61.-(32.5+.6*R)),61.+.6*R)
end=B[0]+R
swell=3.
def arcpoint(origin,r,ang,sgn):
    return (origin[0]+sgn*r*math.cos(ang),origin[1]-sgn*r*math.sin(ang))
def profile_edges(half=W/2,y=-43.0,entry=True):
    # Constant true width through both bends, even on the 3:4 diagonal.
    # First and last tangents are parallel to the speaker slide direction.
    def loc(p):return (p[0],y,-p[1])
    def line(a,b):return Edge.make_line(loc(a),loc(b))
    def arc(a,m,b):return Edge.make_three_point_arc(loc(a),loc(m),loc(b))
    edges=[]
    for sign in (-1,1):
        t=sign*half
        p=lambda phi:arcpoint(A,R-t,phi,-1)
        q=lambda phi:arcpoint(B,R+t,phi,1)
        x=cx+t
        if sign==-1 and entry:
            # Radius where the new slot flows into the original 19 x 14 opening.
            edges.extend([line((x-1,20),(x-1,26)),arc((x-1,26),(x-1+math.sqrt(.5),27-math.sqrt(.5)),(x,27)),line((x,27),p(0))])
        else:edges.append(line((x,20),p(0)))
        edges.extend([arc(p(0),p(theta/2),p(theta)),line(p(theta),q(theta)),
                      arc(q(theta),q(theta/2),q(0)),line(q(0),(end+t,75.25))])
        if entry:
            edges.append(Edge.make_bezier(*[loc(pt) for pt in ((end+t,75.25),(end+t,78.0),(end+t+sign*1.5,79.25),(end+t+sign*swell,80.75))]))
            edges.append(line((end+t+sign*swell,80.75),(end+t+sign*swell,87)))
        else:edges.append(line((end+t,75.25),(end+t,87)))
    extra=swell if entry else 0
    edges.append(line((end-half-extra,87),(end+half+extra,87)))
    edges.append(line((cx-half-(1 if entry else 0),20),(cx+half,20)))
    return edges
def cut(half=W/2,y=-43.,bottom=-95.,entry=True):
    w=Wire.combine(profile_edges(half,y,entry))[0]
    assert w.is_closed
    return extrude(Face(w),amount=y-bottom,dir=(0,-1,0))
