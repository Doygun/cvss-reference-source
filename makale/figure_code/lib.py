import re,os
from html import escape
from fontTools.ttLib import TTFont
HERE=os.path.dirname(os.path.abspath(__file__))+'/'
_c={}
def _f(w,it):
    if w not in _c:
        f=TTFont(HERE+f'fonts/s{w}.ttf');_c[w]=(f.getBestCmap(),f['hmtx'].metrics,f['head'].unitsPerEm)
    return _c[w]
def tw(s,size,w=400,it=False):
    c,m,u=_f(w,it);return sum(m[c[ord(ch)]][0] for ch in s)*size/u
INK='#1F2933';MUT='#5A6672';HAIR='#C9D0D7';GRID='#E6EAEE'
PUB='#B8501C';NIST='#1D5FA8';PHI='#0E9480';LR='#4A5562';DEL='#1F2933'
PUBt='#FBF1EB';NISTt='#EDF3FA';PHIt='#EAF6F4';DELt='#F3F5F7';NEUt='#F6F8F9'
ICON=HERE+'icons/'
class S:
    def __init__(s,w,h):s.w,s.h,s.o=w,h,[]
    def a(s,x):s.o.append(x)
    def T(s,x,y,t,size=14,w=400,c=INK,an='s',it=False,rot=None):
        W=tw(t,size,w,it);x0=x-(W/2 if an=='m' else W if an=='e' else 0)
        r=f' transform="rotate({rot} {x} {y})"' if rot is not None else ''
        s.a(f'<text x="{x0:.2f}" y="{y:.2f}" font-family="\'Source Sans 3\'" font-size="{size}" font-weight="{w}"{" font-style=%sitalic%s"%(chr(34),chr(34)) if it else ""} fill="{c}"{r}>{escape(t)}</text>');return W
    def runs(s,x,y,rs,size=14,an='s'):
        W=sum(tw(t,size,w,False) for t,w,c in rs);x-= W/2 if an=='m' else W if an=='e' else 0
        for t,w,c in rs:
            st=t.lstrip(' ');lead=tw(t,size,w)-tw(st,size,w)
            s.T(x+lead,y,st.rstrip(' '),size,w,c);x+=tw(t,size,w)
    def R(s,x,y,w,h,fill='none',st='none',sw=1,r=0,dash=None,op=None):
        s.a(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{fill}"'+(f' stroke="{st}" stroke-width="{sw}"' if st!='none' else '')+(f' stroke-dasharray="{dash}"' if dash else '')+(f' fill-opacity="{op}"' if op else '')+'/>')
    def L(s,x1,y1,x2,y2,c=MUT,sw=1,dash=None,cap='butt'):
        s.a(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c}" stroke-width="{sw}" stroke-linecap="{cap}"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    def C(s,x,y,r,fill='#fff',st='none',sw=1):
        s.a(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}"'+(f' stroke="{st}" stroke-width="{sw}"' if st!='none' else '')+'/>')
    def P(s,d,c='none',sw=1,fill='none',dash=None,op=None):
        s.a(f'<path d="{d}" fill="{fill}"'+(f' fill-opacity="{op}"' if op else '')+(f' stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"' if c!='none' else '')+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    def head(s,x,y,d='r',c=MUT,z=6):
        k=z*.42
        p={'r':f'M{x} {y}L{x-z} {y-k}L{x-z} {y+k}Z','l':f'M{x} {y}L{x+z} {y-k}L{x+z} {y+k}Z','d':f'M{x} {y}L{x-k} {y-z}L{x+k} {y-z}Z','u':f'M{x} {y}L{x-k} {y+z}L{x+k} {y+z}Z'}[d]
        s.P(p,fill=c)
    def A(s,pts,c=MUT,sw=1.1,r=7,head=True,dash=None):
        d=f'M{pts[0][0]} {pts[0][1]}'
        n=len(pts);last=pts[-1];pv=pts[-2]
        dr=('r' if last[0]>pv[0] else 'l') if last[1]==pv[1] else ('d' if last[1]>pv[1] else 'u')
        off={'r':(-5,0),'l':(5,0),'d':(0,-5),'u':(0,5)}[dr] if head else (0,0)
        for i in range(1,n-1):
            (x0,y0),(x,y),(x2,y2)=pts[i-1],pts[i],pts[i+1]
            u=lambda a,b:((b[0]-a[0]),(b[1]-a[1]))
            def st(p,q,k):
                dx,dy=u(p,q);l=max(abs(dx)+abs(dy),.01);return p[0]+dx/l*k,p[1]+dy/l*k
            k=min(r,(abs(x-x0)+abs(y-y0))/2,(abs(x-x2)+abs(y-y2))/2)
            p1=st((x,y),(x0,y0),k);p2=st((x,y),(x2,y2),k)
            d+=f'L{p1[0]:.2f} {p1[1]:.2f}Q{x} {y} {p2[0]:.2f} {p2[1]:.2f}'
        d+=f'L{last[0]+off[0]} {last[1]+off[1]}'
        s.P(d,c,sw,dash=dash)
        if head:s.head(last[0],last[1],dr,c)
    def I(s,name,x,y,z=24,c=INK,sw=1.25):
        """icon centred at x,y; sw = final stroke px"""
        t=open(ICON+name+'.svg',encoding='utf8').read();body=re.search(r'<svg[^>]*>(.*)</svg>',t,re.S).group(1).strip()
        body=body.replace('currentColor',c);k=z/24
        s.a(f'<g id="icon/{name}" transform="translate({x-z/2:.2f} {y-z/2:.2f}) scale({k:.4f})" fill="none" stroke="{c}" stroke-width="{sw/k:.3f}" stroke-linecap="round" stroke-linejoin="round">{re.sub(chr(10)+" *","",body)}</g>')
    def save(s,name):
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}"><rect width="{s.w}" height="{s.h}" fill="#FFFFFF"/>'+'\n'.join(s.o)+'</svg>'
        os.makedirs(f'{HERE}svg',exist_ok=True);open(f'{HERE}svg/{name}.svg','w',encoding='utf8').write(svg)
