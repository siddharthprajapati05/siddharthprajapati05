"""Generate grayscale, looping README artwork. Requires Pillow and scipy."""
from pathlib import Path
import math, random, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.spatial import Delaunay
ROOT=Path(__file__).resolve().parents[1]; A=ROOT/'assets'; A.mkdir(exist_ok=True)
W=1100; rng=random.Random(51)
FONT=os.environ.get('PROFILE_FONT_DIR','/usr/share/fonts/truetype/dejavu')
def font(n,b=False,mono=False):
    return ImageFont.truetype(str(Path(FONT)/('DejaVuSansMono.ttf' if mono else 'DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf')),n)
def text(d,x,y,s,n=16,c=235,b=False,mono=False): d.text((x,y),s,font=font(n,b,mono),fill=c)
def glow(im,layer,r=6):
    from PIL import ImageChops
    return ImageChops.lighter(ImageChops.lighter(im,layer.filter(ImageFilter.GaussianBlur(r))),layer)
def base(h):
    im=Image.new('L',(W,h),6); d=ImageDraw.Draw(im)
    for x in range(0,W,32): d.line((x,0,x,h),fill=12)
    for y in range(0,h,32): d.line((0,y,W,y),fill=12)
    return im
def panel(d,box):
    d.rounded_rectangle(box,14,fill=13,outline=83,width=1)
# Side-view brain outline; sample a mesh within the contour.
outline=[(18,112),(14,82),(27,55),(48,39),(77,23),(106,18),(136,22),(157,32),(184,30),(208,44),(227,65),(238,91),(235,119),(220,139),(194,151),(177,144),(164,162),(147,160),(131,144),(115,149),(89,145),(63,147),(42,133)]
mask=Image.new('1',(255,180)); ImageDraw.Draw(mask).polygon(outline,fill=1)
points=outline+[(x,y) for x,y in [(rng.randrange(15,240),rng.randrange(20,163)) for _ in range(105)] if mask.getpixel((x,y))]
tri=Delaunay(points); edges=set()
for a,b,c in tri.simplices:
    for i,j in [(a,b),(b,c),(c,a)]:
        if mask.getpixel((int((points[i][0]+points[j][0])/2),int((points[i][1]+points[j][1])/2))): edges.add(tuple(sorted((int(i),int(j)))))
edges=sorted(edges); stars=[(rng.randrange(W),rng.randrange(305),rng.random()) for _ in range(75)]
lines=['I train and fine-tune AI models','I build AI-powered applications','I ship full-stack products end to end','Passionate about ML, GenAI and clean code']
frames=[]; N=80
for k in range(N):
    t=k/N*2*math.pi; im=base(330); d=ImageDraw.Draw(im); layer=Image.new('L',im.size); l=ImageDraw.Draw(layer)
    d.rounded_rectangle((5,5,W-6,324),18,outline=65,width=1)
    for x,y,p in stars:
        q=int(22+40*(.5+.5*math.sin(t+p*8))); d.point((x,y),fill=q)
    # Orbital rings and wireframe
    for r in range(3):
        x0=35-r*9; x1=280+r*9; yy=263+r*4
        d.ellipse((x0,yy-13,x1,yy+13),outline=75-r*13,width=1)
        a=t+r*1.6; px=(x0+x1)/2+(x1-x0)/2*math.cos(a); py=yy+13*math.sin(a); l.ellipse((px-3,py-3,px+3,py+3),fill=255)
    def p(i):
        x,y=points[i]; return (x+32, y+48+3*math.sin(t+x/120))
    for i,j in edges:
        x,y=p(i); xx,yy=p(j); v=int(46+65*(.5+.5*math.sin(t*2+x/45+y/72)))
        d.line((x,y,xx,yy),fill=v,width=1)
    for i in range(len(points)):
        x,y=p(i); a=.5+.5*math.sin(t*2+i*.83); r=1+1.8*a
        l.ellipse((x-r,y-r,x+r,y+r),fill=int(100+155*a))
    for i,j in edges[::13]:
        x,y=p(i); xx,yy=p(j); f=(k/N*3+i*.13)%1; px=x+(xx-x)*f; py=y+(yy-y)*f
        l.ellipse((px-2,py-2,px+2,py+2),fill=255)
    d.line([(160,207),(151,229),(157,250)],fill=145,width=2)
    # Animated point wave on the right, kept away from the text.
    for i in range(28):
        for j in range(12):
            x=890+i*7+j*2; y=165+j*6+29*math.sin(i/6+t+j*.16)
            r=1 if (i+j)%5 else 2; d.ellipse((x-r,y-r,x+r,y+r),fill=40+int(120*(1-j/13)))
    text(d,330,27,'N E U R A L   /   O B S I D I A N',14,146,mono=True)
    text(d,326,58,'Siddharth Prajapati',44,255,True)
    text(d,330,119,'AI / ML Enthusiast  |  Full-Stack Developer',21,208)
    d.line((330,156,859,156),fill=55,width=1)
    active=min(3,k//20); stage=k%20; count=min(len(lines[active]),int((stage+1)/14*len(lines[active])))
    for i,s in enumerate(lines):
        if i<active: v=190; s2=s
        elif i==active: v=255; s2=s[:count]+(' ▏' if stage%5<3 else '')
        else: v=67; s2=s
        text(d,333,172+i*29,'> '+s2,17,v,mono=True)
    text(d,34,299,'01  /  NEURAL CORE',12,144,mono=True); text(d,877,299,'SIGNAL / ONLINE',12,170,mono=True)
    im=glow(im,layer,6); frames.append(im.convert('P',palette=Image.Palette.ADAPTIVE,colors=64))
frames[0].save(A/'hero.gif',save_all=True,append_images=frames[1:],duration=90,loop=0,optimize=True,disposal=1)
frames[60].convert('L').save(A/'hero-preview.png')
# Three cards with a moving white edge pulse. Full original bio/skills also remain in README text.
frames=[]
for k in range(40):
    im=base(252); d=ImageDraw.Draw(im); l=Image.new('L',im.size); g=ImageDraw.Draw(l)
    boxes=[(5,5,369,246),(378,5,723,246),(732,5,1094,246)]
    for j,(x,y,xx,yy) in enumerate(boxes):
        panel(d,(x,y,xx,yy)); f=(k/40+j*.22)%1; xxp=x+18+f*(xx-x-36)
        g.line((max(x+12,xxp-25),y+1,min(xx-12,xxp+25),y+1),fill=240,width=2)
        g.ellipse((xxp-2,y-1,xxp+2,y+3),fill=255)
    text(d,24,21,'01 / ABOUT ME',18,250,True); text(d,397,21,'02 / FEATURED STRENGTHS',17,250,True); text(d,751,21,'03 / SKILLS',18,250,True)
    for x,xx in [(24,349),(397,703),(751,1075)]: d.line((x,54,xx,54),fill=55)
    for i,s in enumerate(['AI/ML enthusiast and full-stack','developer who loves taking an idea','all the way from a trained model','to a working product.','','Debugging feels like solving','a mystery.']): text(d,24,69+i*23,s,17,195 if i>3 else 235)
    for i,s in enumerate(['LLM fine-tuning / LoRA / PEFT','RAG & vector search','Computer vision & GenAI','Full-stack product development','Baseline vs. improved evaluation']): text(d,397,72+i*31,'+  '+s,16,230,mono=False)
    chips=['Python','Java','C++','TypeScript','JavaScript','SQL','PyTorch','TensorFlow','LangChain','OpenCV','FastAPI','React','Node.js','PostgreSQL','Docker','AWS']
    x,y=751,69
    for s in chips:
        w=int(d.textlength(s,font=font(14)))+20
        if x+w>1074: x=751;y+=31
        d.rounded_rectangle((x,y,x+w,y+24),10,fill=24,outline=92); text(d,x+10,y+3,s,14,236); x+=w+7
    text(d,751,218,'FULL STACK / EXPAND BELOW',12,145,mono=True)
    im=glow(im,l,7); frames.append(im.convert('P',palette=Image.Palette.ADAPTIVE,colors=64))
frames[0].save(A/'overview.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=True,disposal=1)
frames[8].convert('L').save(A/'overview-preview.png')
