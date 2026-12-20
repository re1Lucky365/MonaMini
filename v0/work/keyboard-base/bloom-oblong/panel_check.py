from assembly import *
from vents import *
for name,p in zip(choices,(panel,get('option1'),get('option2'))):
    for ob in [body,*speakers,*frames, *cover_screws, *screws]:
        clear(('cover',name),p,ob)
    for x,y in rearfix:
        clear('head',p,cy(x,y,-85.5,-82.8,2.5))
        clear('shank',p,cy(x,y,-82.8,-79.8,1.25))
        clear('pilot',body,cy(x,y,-79.8,-69.15,1.04))
    print(name,'final six holes and speaker clearances confirmed')
