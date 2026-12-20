from vents import *
from shapely.geometry import LineString
from itertools import combinations
for style in choices:
    openings=[]
    for x,y,l,w,a in pattern(style):
        dx,dy=(l-w)/2*cos(a*pi/180),(l-w)/2*sin(a*pi/180)
        openings.append(LineString([(x-dx,y-dy),(x+dx,y+dy)]).buffer(w/2, resolution=80))
    web=min(a.distance(b) for a,b in combinations(openings,2))
    horizontal=max(max(abs(q.bounds[2]),abs(q.bounds[0])) for q in openings)
    print(style,'web',round(web,3),'mm, max extent',round(horizontal,3),'mm, area',round(area(style)),'mm^2')
    assert web>=1.25 and horizontal<23
