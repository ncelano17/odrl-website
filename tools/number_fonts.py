"""Draws the teams' own car numbers and saves them in odrl/static. Needs: pip install fonttools brotli shapely"""
import math
from shapely import affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
R=lambda x0,y0,x1,y1,r:[(x0,y1,r),(x1,y1,r),(x1,y0,r),(x0,y0,r)]
six=[(0,700,90),(600,700,90),(600,475,25),(380,475,0),(380,540,12),(220,540,12),(220,430,0),(600,430,60),(600,0,90),(0,0,90)]
# Iron Legion: upright and wide, with thin round slots. The front digit sits on top of the one behind it (see stacked)
W,s=755,30
bend=lambda a,c,b,n=16:[tuple((1-k)**2*a[z]+2*k*(1-k)*c[z]+k*k*b[z] for z in(0,1))+(0,) for k in(i/n for i in range(n+1))]
waist=bend((W,490),(W,395),(702,367))+bend((702,367),(W,335),(W,265))[1:]
lwaist=[(W-x,y,0) for x,y,_ in waist][::-1]
six=[(0,700,170),(W,700,s),(W,526,10),(211,526,42),(211,440,42),(W,440,130),(W,0,190),(0,0,130)]
LEGION={'0':[W,[(0,700,170),(W,700,110),(W,0,190),(0,0,130)],R(211,175,560,526,43)],
'1':[370,[(0,700,40),(370,700,s),(370,0,s),(150,0,s),(150,526,0),(0,526,s)]],
'2':[W,[(0,700,170),(W,700,110),(W,271,140),(211,271,43),(211,175,43),(W,175,10),(W,0,s),(0,0,s),(0,440,130),(560,440,43),(560,526,43),(0,526,10)]],
'3':[W,[(0,700,185),(W,700,150),*waist,(W,0,190),(0,0,185),(0,274,8),(211,274,8),(211,175,18),(576,175,48),(576,271,48),(302,271,0),(302,440,0),(576,440,43),(576,526,43),(211,526,22),(211,446,8),(0,446,8)]],
'4':[W,[(0,700,s),(225,700,s),(225,440,43),(535,440,43),(535,700,s),(W,700,s),(W,0,s),(535,0,s),(535,271,0),(0,271,120)]],
'5':[W,[(0,700,s),(W,700,s),(W,526,10),(211,526,43),(211,440,43),(W,440,140),(W,0,190),(0,0,130),(0,175,10),(560,175,48),(560,271,48),(0,271,s)]],
'6':[W,six,R(211,175,560,271,46)],
'7':[W,[(0,700,s),(W,700,70),(W,470,100),(450,0,s),(200,0,s),(515,526,20),(0,526,s)]],
'8':[W,[(0,700,170),(W,700,110),*waist,(W,0,190),(0,0,130),*lwaist],R(211,175,565,271,46),R(211,440,565,526,42)],
'9':[W,[(W-x,700-y,r) for x,y,r in six],R(195,429,544,525,46)]}
six7=[(0,700,150),(640,700,130),(640,485,20),(440,485,20),(440,540,20),(200,540,40),(200,440,0),(640,440,130),(640,0,150),(0,0,150)]
SEVEN={'0':[540,R(0,0,540,700,150),R(175,160,365,540,35)],
'1':[310,[(0,700,20),(310,700,20),(310,0,20),(100,0,20),(100,480,0),(0,480,20)]],
'2':[640,[(0,700,120),(640,700,150),(640,265,90),(200,240,20),(200,160,0),(640,160,20),(640,0,20),(0,0,20),(0,405,120),(440,415,40),(440,540,40),(200,540,12),(200,450,20),(0,450,20)]],
'3':[640,[(0,700,120),(640,700,150),(640,395,60),(595,355,0),(640,315,60),(640,0,150),(0,0,150),(0,250,20),(200,250,20),(200,160,12),(440,160,40),(440,280,40),(240,280,20),(240,430,20),(440,430,40),(440,540,40),(200,540,12),(200,450,20),(0,450,20)]],
'4':[610,[(290,700,20),(550,700,20),(550,300,0),(610,300,20),(610,140,20),(550,140,0),(550,0,20),(340,0,20),(340,140,0),(0,140,20),(0,390,20)],[(345,300,0),(345,500,0),(170,300,0)]],
'5':[640,[(0,700,20),(640,700,20),(640,540,20),(200,540,0),(200,450,0),(640,450,150),(640,0,150),(0,0,150),(0,240,20),(200,240,20),(200,160,12),(440,160,40),(440,295,40),(0,295,20)]],
'6':[640,six7,R(200,160,440,290,40)],
'7':[640,[(0,700,20),(620,700,20),(640,530,20),(300,0,20),(85,0,20),(420,520,0),(0,520,20)]],
'8':[640,[(0,700,150),(640,700,150),(640,395,60),(595,355,0),(640,315,60),(640,0,150),(0,0,150),(0,315,60),(45,355,0),(0,395,60)],R(200,160,440,285,40),R(200,425,440,540,40)],
'9':[640,[(640-x,700-y,r) for x,y,r in six7],R(200,410,440,540,40)]}
# Brush: each digit is a few pen strokes. "~" is a smooth curve through the points, "o" a closed one, "-" straight lines, "_" a thin line.
six=[(385,650),(265,610),(140,490),(75,320),(80,140),(200,45),(335,95),(375,235),(325,355),(215,385),(105,310)]
oval=lambda x,y,rx,ry:[(x+rx*math.cos(a*math.pi/6),y+ry*math.sin(a*math.pi/6)) for a in range(12)]
BRUSH={'0':[440,('o',oval(220,350,150,305))],
'1':[330,('-',[(190,645),(190,45)]),('_',[(65,30),(320,30)]),('_',[(190,640),(70,575)])],
'2':[450,('~',[(80,505),(115,610),(230,655),(345,600),(355,480),(255,320),(130,170),(70,50)]),('_',[(60,45),(350,45),(395,150)])],
'3':[440,('_',[(70,545),(95,645),(390,655)]),('-',[(375,640),(215,415)]),('~',[(205,410),(310,400),(370,295),(340,130),(215,45),(95,65),(60,165)])],
'4':[480,('-',[(320,640),(320,45)]),('_',[(320,655),(50,240),(470,240)]),('_',[(215,30),(425,30)])],
'5':[450,('_',[(135,645),(400,650),(425,690)]),('-',[(130,630),(105,400)]),('~',[(105,390),(210,425),(330,385),(375,260),(325,110),(205,45),(85,65),(50,165)])],
'6':[440,('~',six)],
'7':[430,('_',[(55,530),(85,645),(410,655)]),('~',[(385,640),(275,450),(190,250),(160,45)])],
'8':[440,('o',oval(225,515,120,140)),('o',oval(215,205,150,160))],
'9':[440,('~',[(70,150),(95,70),(190,50),(300,130),(365,290),(375,480),(340,600),(235,655),(115,600),(75,470),(125,345),(230,320),(335,390)])]}
def curve(p,closed):
    q=p[-1:]+p+p[:2] if closed else p[:1]+p+p[-1:]
    out=[]
    for a,b,c,d in zip(q,q[1:],q[2:],q[3:]):
        for i in range(12):
            u=i/12;out.append(tuple(.5*(2*B+(C-A)*u+(2*A-5*B+4*C-D)*u*u+(3*B-A-3*C+D)*u**3) for A,B,C,D in zip(a,b,c,d)))
    return out+[out[0] if closed else p[-1]]
def brush(strokes):
    """A flat pen, wider than it is tall, moved along each stroke."""
    parts=[]
    for kind,p in strokes:
        p=[(x*1.18,y) for x,y in p]
        w,h=(48,40) if kind=='_' else (74,42)
        line=LineString(curve(p,kind=='o') if kind in '~o' else p)
        parts.append(affinity.scale(affinity.scale(line,1/w,1/h,origin=(0,0)).buffer(1,quad_segs=2),w,h,origin=(0,0)))
    g=unary_union(parts).buffer(-6).buffer(12).buffer(-6).simplify(1.2)
    ring=lambda r:[(x,y,0) for x,y in list(r.coords)[:-1]]
    return [ring(g.exterior)]+[ring(r) for r in g.interiors]
BRUSH={c:[round(w*1.18),*brush(s)] for c,(w,*s) in BRUSH.items()}
# Redline: leans back, sharp corners at the bottom right. a, b: the sides of the holes
a,b=195,365
RED={'0':[560,[(0,700,110),(560,700,110),(560,0,8),(0,0,110)],R(a,155,b,545,8)],
'1':[320,[(0,700,8),(320,700,8),(320,0,8),(80,0,8),(80,540,0),(0,540,8)]],
'2':[560,[(0,700,110),(560,700,110),(560,440,70),(290,160,0),(560,160,8),(560,0,8),(0,0,8),(0,215,70),(b,470,30),(b,545,0),(a,545,0),(a,445,8),(0,445,8)]],
'3':[560,[(0,700,110),(560,700,110),(560,408,8),(450,354,0),(560,325,8),(560,0,8),(0,0,110),(0,225,8),(a,225,8),(a,155,8),(b,155,8),(b,295,8),(150,295,8),(150,425,8),(b,425,8),(b,545,8),(a,545,8),(a,480,8),(0,480,8)]],
'4':[640,[(260,700,8),(540,700,8),(540,330,0),(640,330,8),(640,190,8),(540,190,0),(540,0,8),(320,0,8),(320,190,0),(110,190,8),(0,300,8)],[(170,330,0),(330,330,0),(330,555,0)]],
'5':[560,[(0,700,8),(560,700,8),(560,540,8),(a,540,0),(a,465,0),(560,480,140),(560,0,8),(0,0,110),(0,250,8),(a,225,8),(a,155,8),(b,155,8),(b,335,8),(a,335,8),(a,285,8),(0,320,8)]],
'6':[560,[(95,700,8),(335,700,8),(225,440,0),(560,440,110),(560,0,8),(0,0,110),(0,400,30)],R(a,155,b,310,8)],
'7':[560,[(0,700,8),(560,700,8),(560,540,10),(395,0,8),(160,0,8),(320,540,0),(0,540,8)]],
'8':[560,[(0,700,110),(560,700,110),(560,408,8),(450,354,0),(560,325,8),(560,0,8),(0,0,110),(0,325,8),(110,354,0),(0,408,8)],R(a,155,b,290,8),R(a,420,b,545,8)],
'9':[560,[(0,700,110),(560,700,110),(560,0,8),(0,0,110),(0,225,8),(a,225,8),(a,155,8),(b,155,8),(b,290,8),(0,290,110)],R(a,425,b,545,8)]}
# Thunderbolt: tall and tight, round only at the top left and bottom right
a,b=160,335
bolt6=[(0,700,110),(490,700,6),(490,500,6),(b,500,6),(b,585,6),(a,585,6),(a,410,20),(490,410,90),(490,0,110),(0,0,6)]
BOLT={'0':[490,[(0,700,110),(490,700,6),(490,0,110),(0,0,6)],R(a,120,b,580,6)],
'1':[230,R(0,0,230,700,6)],
'2':[490,[(0,700,110),(490,700,6),(490,290,110),(a,290,0),(a,115,6),(b,115,6),(b,200,6),(490,200,6),(490,0,6),(0,0,6),(0,410,90),(b,410,20),(b,585,6),(a,585,6),(a,500,6),(0,500,6)]],
'3':[490,[(0,700,110),(490,700,6),(490,395,90),(400,353,0),(490,348,6),(490,0,110),(0,0,6),(0,200,6),(a,200,6),(a,115,6),(b,115,6),(b,290,6),(130,290,6),(130,410,6),(b,410,20),(b,585,6),(a,585,6),(a,500,6),(0,500,6)]],
'4':[560,[(180,700,60),(490,700,6),(490,290,0),(560,290,6),(560,155,6),(490,155,0),(490,0,6),(305,0,6),(305,155,0),(0,155,6),(0,330,20)],[(145,290,0),(320,290,0),(320,590,0)]],
'5':[490,[(0,700,6),(490,700,6),(490,500,6),(b,500,6),(b,585,6),(a,585,6),(a,410,0),(490,410,90),(490,0,110),(0,0,6),(0,200,6),(a,200,6),(a,115,6),(b,115,6),(b,290,20),(0,290,60)]],
'6':[490,bolt6,R(a,115,b,290,6)],
'7':[490,[(0,700,6),(490,700,6),(490,540,30),(200,0,6),(0,0,6),(285,535,0),(0,535,6)]],
'8':[490,[(0,700,110),(490,700,6),(490,405,80),(400,355,0),(490,348,6),(490,0,110),(0,0,6),(0,305,80),(90,353,0),(0,360,6)],R(a,115,b,290,6),R(a,410,b,585,6)],
'9':[490,[(490-x,700-y,r) for x,y,r in bolt6],R(a,410,b,585,6)]}
# High Voltage and Midnight Mission: a round pen with flat ends. "=" is a filled shape
def pen(strokes,w,h,wide):
    parts=[]
    for kind,p in strokes:
        if kind=='=': parts.append(Polygon(p)); continue
        line=LineString(curve(p,kind=='o') if kind in '~o' else p)
        shape=affinity.scale(affinity.scale(line,1/w,1/h,origin=(0,0)).buffer(1,quad_segs=8,cap_style='round' if kind=='o' else 'flat'),w,h,origin=(0,0))
        parts.append(shape.intersection(box(0,0,wide,700)))
    g=unary_union(parts).buffer(4,join_style='mitre').buffer(-4,join_style='mitre').simplify(1.2)
    ring=lambda r:[(x,y,0) for x,y in list(r.coords)[:-1]]
    return [ring(g.exterior)]+[ring(r) for r in g.interiors if Polygon(r).area>400]
turn=lambda w,s:[(k,[(w-x,700-y) for x,y in p]) for k,p in s]
volt6=[('~',[(480,760),(360,650),(230,520),(130,380),(86,220)]),('o',oval(240,210,155,138))]
VOLT={'0':[490,('o',oval(245,350,163,278))],
'1':[330,('=',[(40,700),(330,700),(330,0),(155,0),(155,560),(40,560)])],
'2':[470,('~',[(55,480),(95,595),(225,628),(350,580),(355,455),(255,300),(110,120),(20,-30)]),('=',[(0,0),(450,0),(450,145),(150,145),(0,60)])],
'3':[460,('~',[(35,560),(125,612),(235,628),(335,580),(335,460),(250,390),(150,375)]),('~',[(150,370),(290,365),(375,235),(310,105),(190,72),(20,115)])],
'4':[520,('=',[(270,700),(470,700),(470,280),(520,280),(520,140),(470,140),(470,0),(300,0),(300,140),(0,140),(0,270)]),('x',[(165,280),(305,280),(305,480)])],
'5':[460,('=',[(75,700),(440,700),(440,555),(215,555),(205,440),(50,330)]),('~',[(120,390),(250,400),(365,330),(370,190),(280,85),(160,72),(10,120)])],
'6':[480,*volt6],
'7':[450,('=',[(0,700),(450,700),(450,590),(215,0),(30,0),(255,550),(0,550)])],
'8':[470,('o',oval(235,520,125,110)),('o',oval(235,208,153,138))],
'9':[480,*turn(480,volt6)]}
mission6=[('~',[(420,640),(300,600),(180,510),(105,370),(85,220)]),('o',oval(235,215,150,145)),('=',[(330,690),(620,722),(410,560),(330,560)]),('=',[(230,20),(210,-60),(330,55)])]
MISSION={'0':[480,('o',oval(245,350,170,280)),('=',[(340,650),(490,722),(440,570)]),('=',[(270,20),(250,-60),(360,60)])],
'1':[330,('=',[(110,640),(330,715),(330,0),(120,0),(120,520),(-60,560)])],
'2':[470,('~',[(75,470),(105,590),(230,628),(345,580),(350,455),(255,310),(115,125),(20,-30)]),('=',[(0,0),(430,0),(475,175),(160,140),(0,60)])],
'3':[460,('~',[(55,510),(120,600),(235,628),(330,580),(330,460),(250,390),(150,375)]),('~',[(150,370),(285,365),(368,235),(305,105),(190,74),(65,165)]),('=',[(300,680),(480,722),(400,590)]),('=',[(230,20),(210,-60),(330,55)])],
'4':[560,('=',[(250,680),(480,725),(440,335),(640,275),(440,205),(430,0),(230,0),(250,170),(0,170),(0,280)]),('x',[(150,300),(265,300),(275,480)])],
'5':[460,('=',[(80,690),(400,690),(590,725),(400,545),(215,545),(215,440),(80,330)]),('~',[(120,390),(250,405),(360,335),(365,195),(285,90),(180,72),(60,170)]),('=',[(230,20),(210,-60),(330,55)])],
'6':[470,*mission6],
'7':[450,('=',[(40,650),(490,725),(470,590),(230,0),(20,0),(250,535),(-10,510)])],
'8':[480,('o',oval(238,520,132,112)),('o',oval(235,208,160,140)),('=',[(300,680),(480,722),(400,590)]),('=',[(230,20),(210,-60),(330,55)])],
'9':[470,('o',oval(235,485,150,145)),('~',[(385,480),(365,330),(290,190),(170,100),(50,60)]),('=',[(130,150),(-140,-15),(140,0),(250,60),(230,150)])]}
def penned(G,w,h):
    out={}
    for c,(width,*s) in G.items():
        out[c]=[width,*pen([x for x in s if x[0]!='x'],w,h,width)]+[[(x,y,0) for x,y in p] for k,p in s if k=='x']
    return out
area=lambda p:sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))
def draw(pen,pts,hole,S,X):
    if (area(pts)>0)!=hole: pts=pts[::-1]
    k=lambda x,y:(round(x+X+S*y),round(y))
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
def shape(glyph):
    """The solid outline of a digit, holes ignored."""
    xy,ends,_=glyph.getCoordinates(None);start,parts=0,[]
    for e in ends: parts.append(Polygon(xy[start:e+1]).buffer(0));start=e+1
    return max(parts,key=lambda p:p.area)
def pairs(shapes,adv,low):
    """How far to move the second digit of each pair so every pair looks equally far apart.
    LETTER is the letter-spacing in site.css. No pair ends up closer than low or looser than 134."""
    LETTER,EVEN,rows=60,150,range(40,700,30)
    side=lambda s,i,none:[none if c.is_empty else c.bounds[i] for c in (s.intersection(LineString([(-999,y),(1999,y)])) for y in rows)]
    right={c:side(s,2,None) for c,s in shapes.items()};left={c:side(s,0,None) for c,s in shapes.items()};out={}
    for a in shapes:
        for b in shapes:
            w=adv['d'+a][0]+LETTER;gaps=[w+l-r for r,l in zip(right[a],left[b]) if r is not None and l is not None]
            look=lambda k:sum(min(g+k,260) for g in gaps)/len(gaps)
            near=lambda k:shapes[a].distance(affinity.translate(shapes[b],w+k,0))
            k=next((k for k in range(200,-400,-2) if look(k)<=EVEN),0)
            while near(k)<low: k+=2
            while near(k)>134: k-=2
            out[a,b]=k
    return out
def solid(w,outer,*holes,S,X):
    """A digit as it is drawn, round corners included."""
    def ring(pts):
        n=len(pts);out=[]
        for i,(x,y,r) in enumerate(pts):
            def to(q):
                d=math.hypot(q[0]-x,q[1]-y);k=min(r,d*.72)/d;return x+(q[0]-x)*k,y+(q[1]-y)*k
            out+=[q[:2] for q in bend(to(pts[i-1]),(x,y),to(pts[(i+1)%n]))] if r else [(x,y)]
        return [(x+X+S*y,y) for x,y in out]
    return Polygon(ring(outer),[ring(h) for h in holes]).buffer(0)
def stacked(G,S,X,over,gap):
    """Every pair as one shape: the front digit covers `over` of the back one, with a gap between them."""
    solids={c:solid(*d,S=S,X=X) for c,d in G.items()};out={}
    for a,back in solids.items():
        for b,front in solids.items():
            rows=[(back.intersection(l),front.intersection(l)) for l in (LineString([(-999,y),(1999,y)]) for y in range(10,700,15))]
            cover=min(over,45) if a=='1' else min(over,55) if a=='4' or b=='1' else over
            step=max(p.bounds[2]-q.bounds[0] for p,q in rows if not p.is_empty and not q.is_empty)-cover
            top=affinity.translate(front,step,0)
            under=back.difference(top.buffer(55).buffer(-55).buffer(gap))
            shapes=[g for g in [*getattr(under,'geoms',[under]),top] if g.area>1500]
            out[a+b]=(round(step+G[b][0]+75),shapes)
    return out
def font(name,G,S,X,low=112,stack=None):  # S: slant, X: space before each digit
    names=['.notdef']+['d'+c for c in G];gl={'.notdef':TTGlyphPen(None).glyph()};adv={'.notdef':(600,0)}
    for c,(w,outer,*holes) in G.items():
        p=TTGlyphPen(None);draw(p,outer,False,S,X)
        for h in holes:draw(p,h,True,S,X)
        gl['d'+c]=p.glyph();adv['d'+c]=(w+75,30)
    if stack:
        def place(n,shapes,w):
            p=TTGlyphPen(None)
            for g in shapes:
                g=g.simplify(.4)
                for r,hole in [(g.exterior,False),*((h,True) for h in g.interiors)]: draw(p,[(x,y,0) for x,y in list(r.coords)[:-1]],hole,0,0)
            gl[n]=p.glyph();adv[n]=(w,0)
        for c,d in G.items(): place('d'+c,[solid(*d,S=S,X=X)],d[0]+75)
        for tag,(over,gap) in stack.items():
            for ab,(w,shapes) in stacked(G,S,X,over,gap).items(): names.append(f'd{ab}.{tag}');place(names[-1],shapes,w)
    f=FontBuilder(1000,isTTF=True);f.setupGlyphOrder(names);f.setupCharacterMap({ord(c):'d'+c for c in G});f.setupGlyf(gl);f.setupHorizontalMetrics({n:(w,getattr(f.font['glyf'][n],'xMin',0)) for n,(w,_) in adv.items()})
    f.setupHorizontalHeader(ascent=850,descent=-150);f.setupNameTable({'familyName':'ODRL '+name,'styleName':'Regular'});f.setupOS2(sTypoAscender=850,sTypoDescender=-150,usWinAscent=850,usWinDescent=150);f.setupPost()
    if stack: f.addOpenTypeFeatures(''.join(f'feature {tag} {{\n'+''.join(f'sub d{a} d{b} by d{a}{b}.{tag};\n' for a in G for b in G)+f'}} {tag};\n' for tag in stack))
    else:
        kern=pairs({c:shape(f.font['glyf']['d'+c]) for c in G},adv,low)
        f.addOpenTypeFeatures('feature kern {\n'+''.join(f'pos d{a} d{b} {k};\n' for (a,b),k in kern.items() if k)+'} kern;')
    f.font.flavor='woff2';f.save(f'odrl/static/{name}.woff2')
LEGION={c:[round(w*1.1),*[[(x*1.1,y,r) for x,y,r in ring] for ring in rings]] for c,(w,*rings) in LEGION.items()}
font('legion',LEGION,0,37,stack={'ss01':(105,25),'liga':(5,62)})  # ss01: the full overlap for big numbers; liga: a lighter one that reads when small
font('seven',SEVEN,-.42,185)
font('brush',BRUSH,.45,-120)
font('redline',RED,-.3,140)
font('bolt',BOLT,.32,-75)
font('volt',penned(VOLT,82,72),.25,-50)
font('mission',penned(MISSION,84,74),.28,-60,96)
