"""Supplementary fit checks. mm in the tilted monitor coordinates.
See Start here for how to interpret the numbers. The head centre pitch is 17.9.
Photo scale is derived from the lit display in the original fit check, so allow parallax.
"""
from assembly import *
import assembly
# USB socket planes and their measured-to-photo envelopes.
mic_fit=box(-54.5-12.8,-54.5,5.3-8.8,5.3+8.8,-20.4,-2.4)
original=box(-54.5-29.5,-54.5,-12.6-6.6,-12.6+6.6,-20.8,-10.8)
# Use the bottom pair's rear socket and a side-exit moulding aimed down the long edge.
low=box(-54.5-15,-54.5,-12.6-7.75,-12.6+7.75,-21.05,-10.55)
paths=[('stock straight plug',original),('low side exit',low)]
solids=[body,carrier,pcb,glass,*frames,*speakers,*amps,ring,panel]
for name,p in paths:
    for s in solids:clear(name,s,p)
    clear('neighbouring mic',mic_fit,p)
    for dist in (0,4,8,12,16,21,26,34):
        clear('through left window',body,Pos(-dist,0,0)*p)
        clear('mic during plug entry',mic_fit,Pos(-dist,0,0)*p)
        clear('mic entry above plug',Pos(-dist,0,0)*mic_fit,p)
    print(name,'nominal shoulder gap',round(mic_fit.bounding_box().min.Y-p.bounding_box().max.Y,2),'mm')
clear('stock with oversize mic',original,mic)
# An envelope for a 4 mm OD cable with a lateral offset of 4.5 mm across 22 mm.
# The gentle S begins below the moulding. Each block contains the whole segment.
chase=[box(-66.5,-58,-42.8,-20.35,-18.05,-13.55),box(-62.5,-58,-85,-42.8,-18.05,-13.55)]
for p in chase:
    for s in solids:clear('cable',s,p)
    for s in (keyboard,floor):clear('cable in keyboard',s,mount*p)
    clear('latch to cable',p,Pos(0,-26,0)*lock)
print('4 mm cable path to keyboard, including the shift to the foot and the latch, clear.')
# Outside wall at the two port midplanes, extending across the cutout.
for z in [-20.8,-15.8,-10.8]:
    half=67.55+(z+14.8)*(67.55-62.9)/18 if z < -14.8 else 68.1+(z+10)*.55/4.8
    print('z',z,'available to outer contour',round(half-45,2),'straight plug beyond',round(29.5-(half-45),2),'mm')
print('Additional geometric tests',assembly.count)
