"""Draws the Legion car numbers and saves them as odrl/static/legion.woff2. Needs: pip install fonttools brotli"""
import math
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
S=.3
R=lambda x0,y0,x1,y1,r:[(x0,y1,r),(x1,y1,r),(x1,y0,r),(x0,y0,r)]
six=[(0,700,90),(600,700,90),(600,475,25),(380,475,0),(380,540,12),(220,540,12),(220,430,0),(600,430,60),(600,0,90),(0,0,90)]
G={'0':[600,R(0,0,600,700,100),R(220,160,380,540,30)],
'1':[340,[(0,700,20),(340,700,20),(340,0,20),(100,0,20),(100,500,0),(0,500,20)]],
'2':[600,[(0,700,90),(600,700,90),(600,395,90),(300,175,0),(600,175,20),(600,0,20),(0,0,20),(0,235,70),(380,440,20),(380,540,12),(220,540,12),(220,450,20),(0,450,20)]],
'3':[600,[(0,700,90),(600,700,90),(600,395,30),(565,350,0),(600,305,30),(600,0,90),(0,0,90),(0,250,20),(220,250,20),(220,160,12),(380,160,12),(380,270,12),(250,270,20),(250,430,20),(380,430,12),(380,540,12),(220,540,12),(220,450,20),(0,450,20)]],
'4':[640,[(330,700,40),(570,700,20),(570,300,0),(640,300,20),(640,130,20),(570,130,0),(570,0,20),(340,0,20),(340,130,0),(0,130,20),(0,300,40)],[(345,300,0),(345,480,0),(205,300,0)]],
'5':[600,[(0,700,20),(600,700,20),(600,530,20),(220,530,0),(220,455,0),(600,455,90),(600,0,90),(0,0,90),(0,250,20),(220,250,20),(220,160,12),(380,160,12),(380,300,12),(0,300,20)]],
'6':[600,six,R(220,160,380,270,12)],
'7':[600,[(0,700,20),(600,700,20),(600,520,40),(285,0,20),(30,0,20),(345,530,0),(0,530,20)]],
'8':[600,[(0,700,90),(600,700,90),(600,395,30),(565,350,0),(600,305,30),(600,0,90),(0,0,90),(0,305,30),(35,350,0),(0,395,30)],R(220,160,380,270,12),R(220,430,380,540,12)],
'9':[600,[(600-x,700-y,r) for x,y,r in six],R(220,430,380,540,12)]}
area=lambda p:sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))
def draw(pen,pts,hole):
    if (area(pts)>0)!=hole: pts=pts[::-1]
    k=lambda x,y:(round(x+30+S*y),round(y))
    n=len(pts);out=[]
    for i,(x,y,r) in enumerate(pts):
        a,b=pts[i-1],pts[(i+1)%n]
        def to(q):
            d=math.hypot(q[0]-x,q[1]-y);t=min(r,d/2)/d;return k(x+(q[0]-x)*t,y+(q[1]-y)*t)
        out.append((to(a),k(x,y),to(b)) if r else (k(x,y),))
    pen.moveTo(out[0][0])
    for i,o in enumerate(out):
        if i:pen.lineTo(o[0])
        if len(o)>1:pen.qCurveTo(o[1],o[2])
    pen.closePath()
names=['.notdef']+['d'+c for c in G];gl={'.notdef':TTGlyphPen(None).glyph()};adv={'.notdef':(600,0)}
for c,(w,outer,*holes) in G.items():
    p=TTGlyphPen(None);draw(p,outer,False)
    for h in holes:draw(p,h,True)
    gl['d'+c]=p.glyph();adv['d'+c]=(w+75,30)
f=FontBuilder(1000,isTTF=True);f.setupGlyphOrder(names);f.setupCharacterMap({ord(c):'d'+c for c in G});f.setupGlyf(gl);f.setupHorizontalMetrics(adv)
f.setupHorizontalHeader(ascent=850,descent=-150);f.setupNameTable({'familyName':'ODRL Legion','styleName':'Regular'});f.setupOS2(sTypoAscender=850,sTypoDescender=-150,usWinAscent=850,usWinDescent=150);f.setupPost()
f.font.flavor='woff2';f.save('odrl/static/legion.woff2')
