"""Cut lists shared by the CAD plates and the rear elevation, in millimetres."""
from math import pi, sin, cos, sqrt
choices=('Daisies','Pixel heart','Sunset')
selected=choices[0]
def pattern(style):
    v=[]
    def dot(x,y,w):v.append((x,y,w,w,0))
    if style=='Daisies':
        for u,w,phi in [(-11.6,24,0),(11.6,24,0),(0,0,30),(-11.6,-24,0),(11.6,-24,0)]:
            dot(u,w,3.7)
            for j in range(6):
                a=j*60+phi
                v.append((u+6.8*cos(a*pi/180),w+6.8*sin(a*pi/180),7.1,3.35,a))
        for sy in (-1,1):
            for su in (-1,1):
                dot(su*17,sy*7.2,3.8)
                dot(su*6,sy*38,3.8)
            dot(0,sy*40,3.1)
    elif style=='Pixel heart':
        rows=['011000110','111101111','111111111','111111111','011111110','001111100','000111000','000010000']
        for i,row in enumerate(rows):
            for j,c in enumerate(row):
                if c=='1':dot((j-4)*5.2,(3.5-i)*5.2,3.65)
        for sign in (-1,1):
            for j in range(3):v.append((0,sign*(28+j*5.9),[33,21,9][j],2.9,0))
    elif style=='Sunset':
        for j in range(4):
            h=j*5.4
            v.append((0,3+h,3.1+2*sqrt(19.5**2-h*h),3.1,0))
        for j,w in enumerate((44,39,32,23,13)):v.append((0,-3.1-5.6*j,w,3.0,0))
        for ang in range(30,151,20):
            a=ang*pi/180
            v.append((22.75*cos(a),4+30.5*sin(a),7,2.9,ang))
    else:raise ValueError(style)
    return v
def area(style):
    return sum((l-w)*w+pi*w*w/4 for x,y,l,w,a in pattern(style))
if __name__=='__main__':
    for style in choices:print(style,len(pattern(style)),round(area(style)))
