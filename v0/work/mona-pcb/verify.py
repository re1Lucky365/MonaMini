"""Read the KiCad output back. Check topology, minimum clearances and firmware wiring before pours."""
from kiutils.board import Board
from shapely.geometry import Point, LineString, Polygon
from shapely.strtree import STRtree
from collections import defaultdict
from layout import OUT, PADS, PARTS, PROFILE
import networkx as nx

b=Board().from_file(str(OUT/'Mona A0.kicad_pcb'))
assert len(b.footprints)==14 and len(b.zones)==2
names={n.number:n.name for n in b.nets}
nodes=[]
pads={}
drills=[]
copper=[]
def obj(net,geom,side='both'):
    nodes.append((net,side))
    copper.append(geom)
def pt(p):
    return round(p.X-100,5),round(p.Y-75,5)
readback=[]
for fp in b.footprints:
    ref=fp.graphicItems[0].text
    x,y=pt(fp.position)
    assert fp.layer==PARTS[ref][3]+'.Cu'
    for p in fp.pads:
        u,v=round(x+p.position.X,4),round(y+p.position.Y,4)
        pad=Point(u,v)
        name=p.net.name if p.net else ''
        drill=p.drill.diameter
        if name or p.number:
            assert p.size.X-drill>=.55
            pads[ref+'.'+p.number]=name
        drills.append(pad.buffer(drill/2))
        readback.append((ref,p.number,name,u,v,p.size.X,drill))
        obj(name,pad.buffer(p.size.X/2,quad_segs=48))
assert readback==PADS
# Independent signal expectations from the Pico 2 pinout and the two mono modules.
for i,n in enumerate([5,4,2,1,10,9,7,6],1):
    assert pads[f'SW{i}.1']==pads[f'U1.{n}'] and pads[f'SW{i}.2']=='GND'
for ref, pins in [('U2',[19,16,17]), ('U3',[24,21,22])]:
    assert [pads[ref+'.'+str(i)] for i in (1,2,3,4)]==['AMP_5V','GND','','']
    for i,m in enumerate(pins,5):assert pads[f'{ref}.{i}']==pads[f'U1.{m}']
for ref, pins in [('J1',[3,36,15,14,12]),('J2',[36,28,29,27,26,38])]:
    for i,m in enumerate(pins,1):assert pads[f'{ref}.{i}']==pads[f'U1.{m}']
assert not pads['U1.40'] and not pads['U1.39'] and pads['J3.2']=='AMP_5V'
for item in b.traceItems:
    if hasattr(item,'start'):
        assert item.width>=.2
        geom=LineString([pt(item.start),pt(item.end)])
        assert geom.length>.0001
        obj(names[item.net],geom.buffer(item.width/2,quad_segs=24),item.layer)
    else:
        c=Point(pt(item.position))
        drills.append(c.buffer(item.drill/2))
        obj(names[item.net],c.buffer(item.size/2,quad_segs=48))
g=nx.Graph()
index=STRtree(copper)
by_net=defaultdict(set)
outline=Polygon(PROFILE)
gap=edge=100
for i,geom in enumerate(copper):
    assert outline.contains(geom)
    edge=min(edge,geom.distance(outline.boundary))
    net,layer=nodes[i]
    if net:
        g.add_node(i)
        by_net[net].add(i)
    for j in index.query(geom.buffer(.6)):
        if j<=i:continue
        other,L=nodes[j]
        if layer!=L and 'both' not in (layer,L):continue
        dist=geom.distance(copper[j])
        if net and net==other:
            if dist<1e-7:g.add_edge(i,j)
        else:
            gap=min(gap,dist)
            assert dist>=.1999, (net,other,i,j,dist,geom.bounds,copper[j].bounds)
assert edge>=.35
for name,ids in by_net.items():
    assert nx.is_connected(g.subgraph(ids)), name
holes=min(h.distance(k) for i,h in enumerate(drills) for k in drills[i+1:])
assert holes>=.25
report=f"""Mona A0  /  Engineering prototype
Standalone KiCad file parsed with KiUtils, tested with Shapely and NetworkX.
{len(b.footprints)} footprints, {len(PADS)} component holes, {len(drills)-len(PADS)} through vias.
{len(by_net)} nets connected by explicit copper, before ground fills. No open or short found in this check.
Minimum measured gap between different copper nets or NPTH edges {gap:.3f} mm.
Board edge to copper or hole {edge:.3f} mm. Hole separation {holes:.3f} mm.
Eight key nets, encoder signals, stereo I2S groups, mic port and separate amplifier input matched.
This check omits refill, signal integrity, thermal limits, sequence, solder mask, legend and real parts.
KiCad native DRC, schematic review, actual fit and bench test outstanding. Do not order from this draft.
"""
print(report)
(OUT/'Electrical checks.txt').write_text(report)
