from pathlib import Path
import sys,importlib.util
here=Path(__file__).resolve().parent
base=here.parent
qa=base/'checks/integrated-crt'
out=here.parents[2]/'outputs/Mona 3.5-inch retro case/Mona - integrated CRT keyboard'
spec=importlib.util.spec_from_file_location('bambu_plate',base/'left-knob/slice.py')
slicer=importlib.util.module_from_spec(spec)
spec.loader.exec_module(slicer)
slicer.qa=qa
slicer.out=out
if sys.argv[1]=='shell':
    slicer.plate('Print the integrated keyboard',[out/'01 Keyboard with integral monitor cradle.stl'],'#F1DFC6',True)
elif sys.argv[1]=='floor':
    slicer.plate('Keyboard bottom plate - no Pico posts',[out/'02 Inset floor - no Pico posts.stl'],'#F1DFC6',False)
else:
    slicer.plate('Test the integrated cradle',
                 [qa/'Sample keyboard cradle.stl',qa/'Sample monitor socket.stl',out/'Orange sliding latch.stl'],
                 '#F1DFC6',True)
