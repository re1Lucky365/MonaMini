"""Round the keyboard footprint and add one enclosed speaker behind the GPIO LCD carrier."""
from math import radians, tan
from build123d import Align, Axis, Pos, Rot, export_stl, fillet

def soften(c, base, *, inset_width=91., inset_offset=0.):
    # The new rounded corners need their own skin so the electronics cavity stays closed.
    x0,x1=c.MID-c.CASE_W/2,c.MID+c.CASE_W/2
    knee=23.+54*tan(radians(15))
    outside=c.side_prism(x0,x1,[(0,2.8),(116,2.8),(116,29),(62,29),(54,knee),(0,23)])
    outside=fillet(outside.edges().filter_by(Axis.X),2.8)
    outside=fillet([e for e in outside.edges() if abs(e.center().X-c.MID)>c.CASE_W/2-.1],1.8)
    outline=c.rounded(c.CASE_W,116,13,c.MID,58,2.8,41)
    inside=c.rounded(c.CASE_W-5.6,110.4,10.2,c.MID,58,2.7,42)
    corners=(outline-inside) & outside
    # Only add material around the four corners, preserving the existing straight-wall ports.
    for cx in (x0+6.5,x1-6.5):
        for cy in (6.5,109.5):
            base+=corners & c.box(cx-6.51,cx+6.51,cy-6.51,cy+6.51,2.7,41)
    base=base & outline
    center=c.MID+inset_offset
    groove=c.rounded(inset_width,43.6,5.5,center,26.525,-.65,.05)-c.rounded(inset_width-2.4,41.2,4.3,center,26.525,-1,1)
    return base-c.DECK*groove

def make_rear(c,lid):
    mid=c.MID
    # +Z points toward the glass. The grille is the rearmost printed face.
    cap=Pos(mid,0,0)*c.profile([(-85,132,78,10),(-82.8,134,80,11),(-61,134,80,11),(-54.6,127,75,6)])
    inner=Pos(mid,0,0)*c.profile([(-82.2,126.5,72.5,8.0),(-80,128.4,74.4,8.2),(-61,128.4,74.4,8.2),(-54.4,119.2,65.2,3.)])
    cap-=inner
    # Four screw tabs share the front carrier holes. Their drivers enter through the back.
    for x in (-68.5,49.5):
        for y in (-30.5,30.5):
            cap+=c.cylinder(x,y,-58.,-54.6,4.2)
            cap-=c.cylinder(x,y,-58.1,-54.,1.48)
            cap-=c.cylinder(x,y,-86,-58.,3.3)
    for i in range(-9,10):
        cap-=c.rounded(2.9,29.,1.4,mid+i*4.6,0,-86,-81.)
    # Low end/side stops, with rim supports at the rear grille.
    for sign in (-1,1):
        x=mid+sign*51.7
        cap+=c.box(x-.9,x+.9,-14,14,-82.4,-67.)
        y=sign*23.9
        cap+=c.box(mid-35,mid+35,y-.7,y+.7,-82.4,-67.)
        y=sign*21.0
        cap+=c.box(mid-44,mid+44,y-.9,y+.9,-82.35,-79.3)
        x=mid+sign*45.25
        cap+=c.box(x-.6,x+.6,-13,13,-82.35,-79.3)
    for x in (mid-30.,mid+30.):
        for y in (-25.2,25.2):
            cap-=c.rounded(4.6,2.4,1.,x,y,-86,-80.9)
    # Additional vents bypass the enclosed speaker and lead back to the Pi carrier vents.
    for y in (-28.3,28.3):
        for x in (mid-37,mid-18.5,mid,mid+18.5,mid+37):
            cap-=c.rounded(12,2.6,1.2,x,y,-86,-80.5)
    # A generous speaker-plug passage and an insulating tape pad inside the carrier.
    lid-=c.rounded(17.,10.,2.,-50.,-19.,-56,-51.)
    lid+=c.rounded(22.,20.,2.,-51.,14.,-52.25,-50.5)
    return cap,lid

def verify_upper(c,clear,overlap,parts,holes):
    shell,floor,pod,trim,lid,cap=parts
    panel=c.PANEL
    for i,a in enumerate(parts):
        for b in parts[i+1:]:
            clear('printed assembly',a,b)
    speaker=c.box(c.MID-50,c.MID+50,-22.5,22.5,-79.3,-58.3)
    amp=c.box(-61.,-41.,5.,23.,-50.5,-36.5)
    glass=c.rounded(86,57,1,c.LCD_X,c.LCD_Y,-2.4,-1.2)
    pcb=c.box(-46.5,38.5,-28.,28.,c.PI_UNDER,c.PI_UNDER+1.6)
    # Include the GPIO socket and forward component envelope between the two boards.
    stack=c.box(-46.5,38.5,-28,28,c.PI_UNDER+1.6,-2.4)
    mic=c.box(-67.5,-49.5,-12,10,c.PI_UNDER+.8,c.PI_UNDER+18.8)
    for title,item in [('3.5-inch glass',glass),('Pi PCB',pcb),('Pi/display stack',stack),
        ('USB microphone',mic),('rear speaker',speaker),('class D amp',amp),
        
        ('microSD path',c.box(37,78,-8,8,c.PI_UNDER-4,c.PI_UNDER-.5))]:
        for part in parts:
            clear(title,panel*item,part)
    for a in (glass,pcb,stack,mic,amp):
        clear('speaker behind electronics',speaker,a)
    for x,y in holes:
        shim=c.cylinder(x,y,c.PI_UNDER-3,c.PI_UNDER,3.2)-c.cylinder(x,y,-30,-24,1.4)
        for part in parts:
            clear('3 mm Pi standoff',panel*shim,part)
    # Check the speaker can be set into the open rear cup and the lead passes the carrier.
    clear('speaker installation from front of cap',cap,panel*c.box(c.MID-50,c.MID+50,-22.5,22.5,-79.3,-44))
    clear('rear LCD loading',pod,panel*c.rounded(86.,57.,1.2,c.LCD_X,c.LCD_Y,-78,-1.2))
    clear('amp harness through carrier',lid,panel*c.box(-56.,-44.,-22.,-16.,-60.,-48.))
    print('Rear box openings, speaker loading, Pi standoffs, LCD stack, mic, microSD, upper plugs, amp, and six printed parts verified',flush=True)

def add_ports_and_trim(c,pod,trim):
    # Restore the top-band skin in the former universal opening, then key its ports
    # to the rotated Pi 5 drawing: x=38.5-xDrawing, y=28-yDrawing.
    skin=c.wide([(-52,107,72,6),(-37,115,80,7),(-2,115,80,7),(0,112,77,6)])
    skin-=c.wide([(-53,101.3,66.4,4),(-37,109.4,74.4,4.2),(-2.8,109.4,74.4,4.2)])
    pod+=skin & c.box(-28.05,48.05,32.,42.,-40.1,-9.9)
    # Dedicated left-hand portals. USB-A stacks are doubles, and the Ethernet
    # portal is deeper toward the latch. Each permits the full plug approach.
    pod-=c.shell_port(-1,-19.,-16.,17.0,24.,1.8)
    pod-=c.shell_port(-1,-1.1,-16.,16.4,24.,1.8)
    pod-=c.shell_port(-1,17.8,-16.5,19.0,27.,2.2)
    # A common USB-C/HDMI cable bay admits wide plug mouldings side by side.
    from build123d import Plane, RectangleRounded, extrude
    tool=Plane.XZ*Pos(12.9,-21.4)*RectangleRounded(47.6,16.8,2.2)
    pod-=Pos(0,31.5,0)*extrude(tool,amount=18,dir=(0,1,0))
    # Finger extension beyond the board end gives purchase on the microSD edge.
    pod-=c.shell_port(1,0,-27.,32.,22.,3.2)
    # The shell stays cream. A 1.35 mm pink line and an orange badge print separately.
    trim-=c.rounded(91.4,62.4,4.2,c.LCD_X,c.LCD_Y,.92,3)
    ring=c.rounded(90.9,61.9,4.0,c.LCD_X,c.LCD_Y,.92,1.92)
    ring-=c.rounded(88.15,59.15,2.65,c.LCD_X,c.LCD_Y,0,3)
    badge=c.rounded(18,5.4,1.1,30,-34.45,1.8,3.55)
    for x in (24.,36.):
        badge+=c.cylinder(x,-33.,.08,1.85,.78)
        trim-=c.cylinder(x,-33.,-.15,2,.99)
    return pod,trim,ring,badge

def verify_ports(c,clear,printed):
    # Plugs travel all the way from outside to their real receptacle plane.
    for name, env in port_probes(c):
        for part in printed:
            clear(name,c.PANEL*env,part)
    print('Connector checks: four USB-A plug paths, RJ45 and latch, USB-C, both micro-HDMI and microSD',flush=True)

def port_probes(c):
    probes=[]
    for y in (-19.,-1.1):
        for z in (-19.8,-11.8):
            probes.append(('USB-A',c.box(-95,-49.3,y-7.7,y+7.7,z-3.4,z+3.4)))
    probes.append(('Ethernet',c.box(-95,-49.3,9.6,26.,-24.6,-10.5)))
    probes.append(('Ethernet latch',c.box(-86,-49.3,14.8,20.8,-10.5,-6.5)))
    for name,x,half in [('USB-C',27.3,7.2),('HDMI 0',12.7,6.3),('HDMI 1',-.7,6.3)]:
        probes.append((name,c.box(x-half,x+half,29.,78.,-25.5,-17.0)))
    probes.append(('microSD pinch',c.box(37.5,83.,-9.,9.,-30.,-25.7)))
    return probes
