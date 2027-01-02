"""Fixed briefs and physical geometry. All lengths are in millimetres."""
from core6 import Image,normalize,np,math,check
from PIL import ImageDraw
from dataclasses import dataclass

@dataclass(frozen=True)
class Brief:
    code:str
    family:str
    mode:str
    initial:tuple
    art:tuple
    control:bool
    colour:str

NAMES={'Dial':['horizontal shift','vertical shift','alternating radius','marker scale'],
       'Vent':['bank shift','centre drift','slot taper','slot rhythm'],
       'Vessel':['lower body','waist','shoulder','neck']}
COLOURS={'Dial':'#bc643f','Vent':'#217876','Vessel':'#4c6d9c'}
def briefs():
    for fam,code in [('Dial','D'),('Vent','G'),('Vessel','V')]:
        goals={'Dial':[(0,0,0,3),(0,0,3,7),(-3,1,-2,0),(2,-3,1,-2),(5,0,0,4)],
               'Vent':[(0,0,0,-1),(0,0,0,6),(-3,1,6,0),(0,2,-4,-4),(2,0,7,2)],
               'Vessel':[(4,9,3,-6),(0,-5,9,2),(8,5,0,-3),(-4,-2,6,9),(7,-4,4,-5)]}[fam]
        starts=[(-9,8,9,-8),(8,-7,-7,0),(7,-9,10,7),(-8,9,-6,9),goals[-1]]
        for j,(start,goal) in enumerate(zip(starts,goals)):
            yield Brief(f'{code}{j+1}',fam,'brief',start,goal,j==4,COLOURS[fam])
        if fam!='Vessel':
            for j,start in enumerate([(9,-5,2,-3),(-8,4,-6,5),(0,0,0,1)]):
                if fam=='Vent' and j<2:start=(start[0],start[1],7 if j==0 else -6,start[3])
                yield Brief(f'{code}M{j+1}',fam,'mirror',start,(),j==2,COLOURS[fam])

def plate(family,q):
    # Outline, circular holes and vertical capsule cut-outs (x,y,total length,width).
    a,b,c,d=q
    if family=='Dial':
        holes=[(0.,0.,4.1)]
        for i in range(12):
            ang=math.pi*i/6
            r=34.+(-1)**i*c*.36
            radius=(4.25 if i%3==0 else 2.7)+.09*d
            holes.append((r*math.cos(ang)+a*.39,r*math.sin(ang)+b*.39,radius))
        return 51.,holes,[]
    outline=[(-52,-28),(-46,-34),(46,-34),(52,-28),(52,28),(46,34),(-46,34),(-52,28)]
    holes=[(x,y,2.1) for x in (-45.,45.) for y in (-26.,26.)]
    slots=[]
    for i in range(-4,5):
        h=46.-1.12*i*i+.24*c*i+.52*d*(-1)**i
        slots.append((9*i+.30*a,.36*b,h,5.6))
    return outline,holes,slots

def profile(q):
    # Fixed opening, base and cavity. Only the exterior changes.
    return [(26.,0.)]+[(28.+.69*v,z) for v,z in zip(q,(14.,31.,49.,66.))]+[(23.,80.)]

def picture(family,q):
    # Analytic orthographic preview. No hidden target geometry is passed to the search.
    size=540
    im=Image.new('L',(size,size))
    draw=ImageDraw.Draw(im)
    def xy(x,y):return round(270+4.8*x),round(270-4.8*y)
    def circle(x,y,r,fill):
        draw.ellipse([xy(x-r,y+r),xy(x+r,y-r)],fill=fill)
    if family=='Vessel':
        path=profile(q)
        draw.polygon([xy(x,y-40) for x,y in path]+[xy(-x,y-40) for x,y in reversed(path)],fill=255)
    else:
        outline,holes,slots=plate(family,q)
        if family=='Dial':circle(0,0,outline,255)
        else:draw.polygon([xy(*v) for v in outline],fill=255)
        for x,y,r in holes:circle(x,y,r,0)
        for x,y,h,w in slots:
            draw.rounded_rectangle([xy(x-w/2,y+h/2),xy(x+w/2,y-h/2)],radius=round(2.4*w),fill=0)
    return normalize(im)

def accepted(fam,q):
    if len(q)!=4 or max(map(abs,q))>10:return False
    if fam=='Vessel':
        path=profile(q)
        return min(r for r,z in path)>=21 and all(abs(x-u)<=.82*(v-y) for (x,y),(u,v) in zip(path,path[1:]))
    outline,holes,slots=plate(fam,q)
    if fam=='Dial':
        return (all(math.hypot(x,y)+r<=49 for x,y,r in holes) and
                all(math.hypot(x-u,y-v)>=r+s+2 for i,(x,y,r) in enumerate(holes) for u,v,s in holes[:i]))
    return (all(abs(y)+h/2<=32 and abs(x)+w/2<=44 and h>=w+2 for x,y,h,w in slots) and
            all(math.hypot(x-u,max(0.,abs(y-v)-(h-w)/2))>=w/2+r+2
                for x,y,h,w in slots for u,v,r in holes))
