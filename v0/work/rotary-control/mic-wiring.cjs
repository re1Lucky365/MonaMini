const fs=require('fs'),{Resvg}=require('@resvg/resvg-js')
const dir='outputs/Keypad/Mona - INMP441 wiring'
let art='<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="1020" viewBox="0 0 1120 1020">'
const ink='#222338',muted='#535665',cream='#fffaf2',plum='#733f64',steel='#384355',red='#bd254c',blue='#0468b1',orange='#a94a00',green='#007861'
function t(x,y,v,n=24,c=ink,b=false,a='start'){art+='<text x="'+x+'" y="'+y+'" font-family="Arial" font-size="'+n+'" font-weight="'+(b?'bold':'normal')+'" fill="'+c+'" text-anchor="'+a+'">'+v+'</text>'}
function r(x,y,w,h,k,c){art+='<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+k+'" fill="'+c+'"/>'}
function d(x,y,k,c){art+='<circle cx="'+x+'" cy="'+y+'" r="'+k+'" fill="'+c+'"/>'}
function p(x,y,X,Y,w,c){art+='<path d="M'+x+' '+y+'L'+X+' '+Y+'" stroke-width="'+w+'" stroke="'+c+'" stroke-linecap="round"/>'}
r(0,0,1120,1020,0,cream)
t(45,61,'Mona   /   One INMP441 microphone',43,ink,true)
t(46,106,'Pico 2  •  Unplug power first  •  Chip facing you, USB at the top',27,muted)
r(46,163,322,796,24,'#166152')
r(140,135,134,66,9,'#cdd3d8');r(151,139,112,9,3,'#687983')
t(207,183,'USB',24,ink,true,'middle')
r(118,258,86,52,5,'#bcc6cb');r(136,262,50,44,9,'#fbf7e9')
t(161,334,'BOOTSEL',16,'#e0ede4',true,'middle')
r(137,499,140,140,9,'#192937')
t(207,577,'RP2350',23,'#e1f5ea',true,'middle')
t(207,766,'PICO 2',30,'#cfe8d9',true,'middle')
for(let i=0;i<3;i++)d(175+i*32,931,7,'#dfd6aa')
const sig={38:['GND','L/R',plum],36:['3V3(OUT)','VDD',red],29:['GP22','SD',blue],28:['GND','GND',steel],27:['GP21','WS',green],26:['GP20','SCK',orange]}
t(397,157,'PIN',17,muted,true);t(479,157,'PICO LABEL',17,muted,true);t(820,157,'MIC LABEL',17,muted,true)
for(let i=0;i<20;i++){
 let y=192+i*38,j=40-i,sel=sig[j]
 d(69,y,8,'#b7d5c3');d(345,y,8,'#b7d5c3')
 if(sel){
  const [gp,lab,c]=sel
  d(345,y,15,'#fff');d(345,y,11,c);p(357,y,389,y,4,c)
  t(398,y+9,j,27,c,true);t(478,y+9,gp,27,c,true)
  p(647,y,808,y,4,c);d(808,y,6,c)
  t(830,y+9,lab,27,c,true)
 } else {
  t(401,y+7,j,20,'#89857e');if(j===37)t(479,y+7,'3V3_EN   •   skip',20,muted)
  if(j===30)t(479,y+7,'RUN   •   skip',20,muted)
  if(j===25)t(479,y+7,'GP19   •   skip',20,muted)
 }
}
r(479,384,594,145,17,'#fce9e7')
t(500,422,'Share pin 36 with the knob',26,red,true)
t(500,461,'Join VDD to the knob’s 3.3 V supply.',23)
t(500,498,'Keep it off VBUS, VSYS and 3V3_EN.',23)
r(479,785,594,173,17,'#eee7f2')
t(500,828,'Two ground jumpers, no splitter',25,plum,true)
t(500,868,'Use 38 for L/R and 28 for GND.',23)
t(500,904,'If 38 is taken, use another free GND.',23)
t(500,937,'Leave the tiny sound hole clear.',22,muted)
t(47,993,'Match the printed labels on your mic. This list follows the Pico pin order.',21,muted)
art+='</svg>'
fs.writeFileSync(dir+'.svg',art)
fs.writeFileSync(dir+'.png',new Resvg(art,{font:{loadSystemFonts:true},fitTo:{mode:'width',value:1344}}).render().asPng())
