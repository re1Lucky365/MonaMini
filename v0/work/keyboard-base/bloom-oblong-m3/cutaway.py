from build import *
# Show 68% of the shell to expose the board stack on the port side.
window=box(X-21.,X+85.,-90.,95.,-110.,24.)
pieces=[]
for obj in ['body','ring']:
    clipped=import_brep(tmp/'data'/(obj+'.brep')) & window
    assert clipped.is_valid
    export_stl(mount*clipped,tmp/'render'/(obj+'_cut.stl'),tolerance=.025,angular_tolerance=.1)
