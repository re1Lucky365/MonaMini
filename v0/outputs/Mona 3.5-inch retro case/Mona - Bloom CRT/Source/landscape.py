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
