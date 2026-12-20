from pathlib import Path
import json, subprocess
from PIL import Image, ImageDraw, ImageFont

here=Path(__file__).resolve().parent
out=here.parents[1]/'outputs/Mona 3.5-inch retro case/Keyboard animation'
bold='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
regular='/System/Library/Fonts/Supplemental/Arial.ttf'
def font(f,s):return ImageFont.truetype(f,s)
title=font(bold,24);note=font(regular,18);label=font(bold,19);sub=font(regular,16)
fg='#3c3431'; muted='#645951'; line='#a7654e'; bg='#f7f3ed'
marks=json.loads((here/'labels.json').read_text())
def lead(draw,target,y,text,detail):
    x0,y0=target
    draw.line([(x0,y0),(559,y0),(601,y),(621,y)], fill=line,width=2)
    draw.ellipse((x0-4,y0-4,x0+4,y0+4),fill='#be7153',outline='#fff2e1',width=1)
    draw.text((635,y-15),text,font=label,fill=fg)
    draw.text((635,y+10),detail,font=sub,fill=muted)
def frame(n):
    with Image.open(here/'frames'/f'{n:04d}.png') as im:
        canvas=Image.new('RGB',(960,708),bg);canvas.paste(im.convert('RGB'),(0,0))
    d=ImageDraw.Draw(canvas)
    if n<69:
        a='Seat the switches';b='Each housing slides into its own square opening.'
    elif n<123:
        a='How the switch stays in';b='Side section through the front-left switch. The opening widens underneath.'
        if n>=100:
            lead(d,marks['Flange'],318,'Switch flange','Rests on the top face')
            lead(d,marks['Clip'],475,'Spring clip','Catches under the 1.5 mm lip')
    elif n<180:
        a='Fit the keycaps';b='The socket in each keycap slides onto the blue cross-shaped stem.'
    elif n<347:
        a='Press and release';b='The stem and keycap move together. The clipped housing stays seated.'
    else:
        a='Assembled keyboard';b='Eight switches and eight 1u keycaps in the cream keyboard shell.'
    d.rectangle((0,620,959,621),fill='#ddd3c7')
    d.text((29,633),a,font=title,fill=fg)
    d.text((30,668),b,font=note,fill=muted)
    return canvas
# Write a full resolution H.264 movie and a lightweight inline animation from the same frames.
movie=out/'Mona keyboard in motion.mp4'
cmd=['ffmpeg','-y','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','960x708','-framerate','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
    for n in range(1,361):
        picture=frame(n)
        if n==111:picture.save(out/'Switch ledge close-up.png')
        proc.stdin.write(picture.tobytes())
    proc.stdin.close()
    assert proc.wait()==0
gif=out/'Keyboard assembly preview.gif'
subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',str(movie),'-filter_complex','fps=10,scale=640:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle','-loop','0',str(gif)],check=True)
