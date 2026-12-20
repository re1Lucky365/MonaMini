"""Make the alternative face-up daisy cover only. Never write the housing or a combined project."""
from build import *
from vents import pattern
from zipfile import ZipFile
import hashlib,subprocess,shutil
name='04B Daisies - outside up - 3mm holes'
def make_back():
    # Keep the complete appearance, recess, seat height and wire entry. Only
    # the two speaker frame ends need a pocket behind the cover. A narrow
    # crosswise bridge closes the inside of each 5.5 mm channel.
    p=skin([(-85.5,109.8,114.,7.4),(-85.2,110.4,114.6,7.7),(-80.75,110.4,114.6,7.7)])
    for sign in (-1,1):
        p-=box(*sorted((X+sign*47.75,X+sign*53.25)),Y-53.55,Y+53.55,-82.5,-80)
    # The six original seats have 1.5 mm of plastic below the heads.
    cuts=[]
    for x,y in rearfix:
        cuts.append(cy(x,y,-86.,-82.25,3.15))
        cuts.append(cy(x,y,-86.,-80.,mount_bore/2))
    for u,v,l,w,a in pattern('Daisies'):
        cuts.append(cy(X+u,Y+v,-86,-80,w/2) if l==w else slot(X+u,Y+v,-86,-80,l,w,a))
    opening=cy(-38.5,-47.45,-86.,-80.,3.20)+box(-41.3,-35.7,-53.,-47.45,-86.,-80.)
    return p.cut(*cuts,opening).clean()
def slice_faceup():
    # The silhouette and the normal to the outer surface are reversed by a
    # rigid 180 degree rotation about X. This keeps the cable corner correct.
    q=tmp/'daisy';q.mkdir(exist_ok=True,parents=True)
    stl=out/'Print'/(name+'.stl')
    preset=tall/'Cream monitor shell and bezel'
    cli='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
    d=json.loads((preset/'process.json').read_text())
    d.update(enable_support='0',raft_layers='0',brim_type='no_brim',
             wall_loops='4',sparse_infill_density='15%',elefant_foot_compensation='0.17',
             outer_wall_speed=['55']*3,bridge_speed=['25']*3,bridge_angle='180',
             top_shell_layers='7',top_surface_speed=['42']*3,top_surface_pattern='monotonicline')
    (q/'process.json').write_text(json.dumps(d))
    cmd=[cli,'--datadir',str(q/'config'),'--load-settings',str(preset/'machine.json')+';'+str(q/'process.json'),
        '--load-filaments',str(preset/'filament.json'),'--filament-colour','#F5DEB8','--orient','0','--arrange','1',
        '--slice','0','--outputdir',str(q),'--export-3mf',name+'.3mf',str(stl)]
    with (q/'slicer.log').open('w') as log:
        subprocess.run(cmd,cwd=q,stdout=log,stderr=subprocess.STDOUT,check=True)
    res=json.loads((q/'result.json').read_text())
    assert res['return_code']==0 and len(res['sliced_plates'])==1
    plate=res['sliced_plates'][0]
    assert not plate['warning_message'] and len(plate['objects'])==1
    print('Sliced',round(plate['total_predication']/60,1),'min,',round(plate['filaments'][0]['total_used_g'],2),'g')
    with ZipFile(q/(name+'.3mf')) as z:
        assert z.testzip() is None
        cfg=json.loads(z.read('Metadata/project_settings.config'))
        assert cfg['enable_support']=='0' and cfg['raft_layers']=='0' and cfg['brim_type']=='no_brim'
        assert cfg['wall_loops']=='4' and cfg['layer_height']=='0.16' and cfg['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle'
        assert cfg['top_surface_pattern']=='monotonicline' and cfg['top_surface_speed'][0]=='42' and cfg['top_shell_layers']=='7'
        g=z.read('Metadata/plate_1.gcode')
        assert b'; FEATURE: Support' not in g and b'; FEATURE: Brim' not in g and b'; FEATURE: Top surface' in g
        assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
        (q/'plate.png').write_bytes(z.read('Metadata/plate_1.png'))
    preserve_settings(q)

def preserve_settings(q):
    # Mark the project overrides explicitly so reopening it retains the finish.
    with ZipFile(q/(name+'.3mf')) as source,ZipFile(q/'checked.3mf','w') as dst:
        for item in source.infolist():
            b=source.read(item)
            if item.filename=='Metadata/project_settings.config':
                cfg=json.loads(b)
                keys=set(cfg['different_settings_to_system'][0].split(';'))
                keys.update('enable_support raft_layers brim_type wall_loops sparse_infill_density elefant_foot_compensation outer_wall_speed bridge_speed bridge_angle top_shell_layers top_surface_speed top_surface_pattern'.split())
                cfg['different_settings_to_system'][0]=';'.join(sorted(keys-{''}))
                b=json.dumps(cfg,indent=4).encode()
            dst.writestr(item,b)
    with ZipFile(q/'checked.3mf') as check:
        assert check.testzip() is None
        assert hashlib.md5(check.read('Metadata/plate_1.gcode')).hexdigest()==check.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
    shutil.copyfile(q/'checked.3mf',out/'Print'/(name+'.3mf'))
if __name__=='__main__':
    save('faceup',make_back(),name,Rot(X=180))
    if '--slice' in sys.argv:slice_faceup()
