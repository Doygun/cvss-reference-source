from lib import *
import csv,math
R=os.environ.get('RESULTS',os.path.join(HERE,'..','..','results'))+'/'  # repo results folder
rows=lambda f:list(csv.DictReader(open(R+f,encoding='utf8')))
sg=lambda v,n=2:('+' if v>0 else '−' if v<0 else '')+f'{abs(v):.{n}f}'
mn=lambda v:str(v).replace('-','−')
def TB(s,x,y,t,size,w,c,an='m'):
    W=tw(t,size,w);x0=x-(W/2 if an=='m' else W if an=='e' else 0);s.R(x0-1.5,y-12,W+3,15,'#fff');s.T(x,y,t,size,w,c,an)
def whisk(s,x0,x1,y,c,sw=1.5,h=3.5):
    s.L(x0,y,x1,y,c,sw)
    for x in(x0,x1):s.L(x,y-h,x,y+h,c,sw)
def mark(s,x,y,kind,c,r=4.6):
    if kind=='f':s.C(x,y,r,c,'#fff',1.2)
    elif kind=='o':s.C(x,y,r-.4,'#fff',c,1.6)
    elif kind=='sq':s.R(x-r+.4,y-r+.4,2*r-.8,2*r-.8,'#fff',c,1.6)
def srcmark(s,k,x,y,r=4.8):
    if k=='P':mark(s,x,y,'sq',PUB,r)
    else:mark(s,x,y,'f',NIST,r+.3)
def icon_src(s,k,x,y,z=19):s.I('building-2' if k=='P' else 'landmark',x,y,z,PUB if k=='P' else NIST,1.2)
def mix(c,t):
    a=[int(c[i:i+2],16) for i in(1,3,5)];return '#'+''.join(f'{round(255+(v-255)*t):02X}' for v in a)
def dirlab(s,x,y,t,d,c):
    """direction cue with small arrow; d l/r ; x = zero line"""
    if d=='r':s.A([(x+8,y-4.5),(x+30,y-4.5)],c,1.2);s.T(x+35,y,t,14,400,c)
    else:s.A([(x-8,y-4.5),(x-30,y-4.5)],c,1.2);s.T(x-35,y,t,14,400,c,'e')
def sig(s,x,y,c=LR,k=1):
    s.P(f'M{x-13*k} {y-11*k}V{y+11*k}H{x+13*k}','#8C97A2',1);s.P(f'M{x-11*k} {y+8*k}C{x+1*k} {y+8*k} {x-1*k} {y-8*k} {x+11*k} {y-8*k}',c,1.5)
def net(s,x,y,c=PHI,k=1):
    A=[(-12,-7),(-12,7)];B=[(0,-10),(0,0),(0,10)];Q=[(12,-5),(12,5)]
    for a in A:
        for b in B:s.L(x+a[0]*k,y+a[1]*k,x+b[0]*k,y+b[1]*k,c,.7)
    for b in B:
        for q in Q:s.L(x+b[0]*k,y+b[1]*k,x+q[0]*k,y+q[1]*k,c,.7)
    for p in A+B+Q:s.C(x+p[0]*k,y+p[1]*k,2.5*k,'#fff',c,1.1)
T=['NONE','LOW','MEDIUM','HIGH','CRITICAL']
# ================= fig2
M=[[0]*5 for _ in T]
for x in rows('paired_cases.csv'):M[T.index(x['publisher_tier'])][T.index(x['nist_tier'])]+=1
M=[r[1:] for r in M];N=sum(map(sum,M));assert N==12876
s=S(560,456);X,Y,W,H=118,106,80,46
rs=[sum(r) for r in M];cs=[sum(M[i][j] for i in range(5)) for j in range(4)]
SAME='#4A5562'
s.I('landmark',X+2*W-26,14,19,NIST,1.2);s.T(X+2*W-12,19,'NIST',15,600,NIST)
mx=max(rs+cs)
for j in range(4):
    h=cs[j]/mx*44;s.R(X+j*W+14,Y-6-h,W-28,h,NISTt,NIST,1);s.T(X+j*W+W/2,Y-11-h,f'{cs[j]:,}',14,400,NIST,'m')
for i in range(5):
    s.T(X-10,Y+i*H+H/2+5,T[i].title(),15,400,INK,'e')
    w=rs[i]/mx*58;s.R(X+4*W+6,Y+i*H+11,max(w,1),H-22,PUBt,PUB,1);s.T(X+4*W+11+w,Y+i*H+H/2+5,f'{rs[i]:,}',14,400,PUB)
    for j in range(4):
        v=M[i][j];c=SAME if i==j+1 else NIST if j+1>i else PUB
        t=(math.sqrt(v/4340))*.88+.03 if v else 0
        s.R(X+j*W+1,Y+i*H+1,W-2,H-2,mix(c,t) if v else '#fff','#fff' if v else HAIR,.8,2)
        if i==j+1:s.R(X+j*W+2,Y+i*H+2,W-4,H-4,'none',INK,1.5,2)
        s.T(X+j*W+W/2,Y+i*H+H/2+5.5,f'{v:,}',16,600 if v>=300 else 400,'#fff' if t>.8 or (i==j+1 and t>.6) else INK,'m')
for j in range(4):s.T(X+j*W+W/2,Y+5*H+20,T[j+1].title(),15,400,INK,'m')
s.I('building-2',18,Y+2.5*H+42,19,PUB,1.2);s.T(23,Y+2.5*H+26,'Publisher',15,600,PUB,rot=-90)
up=sum(M[i][j] for i in range(5) for j in range(4) if j+1>i);dn=N-up-sum(M[i+1][i] for i in range(4));sm=N-up-dn
assert(up,dn,sm)==(4088,1550,7238)
y=Y+5*H+48;bx=X;bw=4*W;x=bx
for v,c,t in((dn,PUB,.62),(sm,SAME,.62),(up,NIST,.62)):
    w=bw*v/N;s.R(x+.7,y,w-1.4,13,mix(c,t),r=1.5);x+=w
s.T(bx+bw*dn/N/2,y+32,f'{dn:,}',15,600,PUB,'m');s.T(bx+bw*(dn+sm/2)/N,y+32,f'{sm:,}',15,600,SAME,'m');s.T(bx+bw*(1-up/N/2),y+32,f'{up:,}',15,600,NIST,'m')
s.T(bx+bw*dn/N/2-6,y+50,'Publisher higher',14,400,MUT,'m');s.T(bx+bw*(dn+sm/2)/N+10,y+50,'Same class',14,400,MUT,'m');s.T(bx+bw*(1-up/N/2)+6,y+50,'NIST higher',14,400,MUT,'m')
s.save('fig2')
# ================= fig3
s=S(1000,316)
def slope(ox,lab,ic,lr,ph):
    x0,x1=ox+92,ox+222;ya=lambda v:270-(v-42)*7
    s.T(ox-2,20,lab,17,700)
    if ic=='tag':s.I('tag',ox+40,15,19,INK,1.2);s.T(ox+55,20,'Direct class',15,600)
    else:s.I('binary',ox+40,15,19,INK,1.2);s.T(ox+55,20,'Formula class',15,600)
    for v in(45,50,55,60,65,70):s.L(x0,ya(v),x1,ya(v),GRID,1);s.T(x0-58,ya(v)+5,str(v),14,400,MUT,'e')
    s.L(x0,46,x0,270,PUB,1.2);s.L(x1,46,x1,270,NIST,1.2)
    for c,(p,n) in((LR,lr),(PHI,ph)):s.L(x0,ya(p),x1,ya(n),c,2)
    for c,(p,n) in((LR,lr),(PHI,ph)):
        mark(s,x0,ya(p),'o',c);mark(s,x1,ya(n),'o',c)
    for k,x,an,dx,(a,b) in((0,x0,'e',-9,(lr[0],ph[0])),(1,x1,'s',9,(lr[1],ph[1]))):
        ys=[ya(a),ya(b)]
        if abs(ys[0]-ys[1])<18:
            m=(ys[0]+ys[1])/2;d=9 if ys[0]<ys[1] else -9;ys=[m-d,m+d]
        s.T(x+dx,ys[0]+5,('LR ' if k else '')+f'{a:.2f}',14.5,600,LR,an);s.T(x+dx,ys[1]+5,('Phi ' if k else '')+f'{b:.2f}',14.5,600,PHI,an)
    icon_src(s,'P',x0-33,292,18);s.T(x0-20,297,'Publisher',14.5,600,PUB);icon_src(s,'N',x1-16,292,18);s.T(x1-3,297,'NIST',14.5,600,NIST)
    s.T(ox-3,158,'Class agreement (%)',15,400,INK,'m',rot=-90)
    return x0,x1,ya
sc={r['system'] if 'system' in r else list(r.values())[0]:r for r in rows('system_comparison.csv')}
a=slope(20,'(a)','tag',(49.20,68.92),(46.26,72.10))
b=slope(346,'(b)','bin',(44.52,69.25),(46.27,72.12))
for x0,x1,ya,l,p in((*a,(49.2,68.92),(46.26,72.1)),(*b,(44.52,69.25),(46.27,72.12))):
    pass
# model key
for ox in(20,330):
    pass
# panel c
ox=656;s.T(ox,20,'(c)',17,700)
Z=lambda v:ox+108+(v+4)*16
for v in range(-4,11,2):
    s.L(Z(v),52,Z(v),262,GRID if v else MUT,1 if v else 1.2);s.T(Z(v),281,mn(v),14,400,MUT,'m')
s.T((Z(-4)+Z(10))/2,303,'Phi − LR (pp)',15,400,INK,'m')
dirlab(s,Z(0),42,'LR','l',LR);dirlab(s,Z(0),42,'Phi','r',PHI)
for y,ic,n,p,q,d in((88,'tag','Direct',-2.94,3.18,'6.12'),(156,'binary','Formula',1.76,2.87,'1.12'),(224,'sigma','Macro F1',.81,8.42,'7.61')):
    s.I(ic,ox+12,y,19,INK,1.2);s.T(ox+27,y+5,n,15,600)
    s.L(Z(p),y,Z(q),y,'#8C97A2',2);srcmark(s,'P',Z(p),y);srcmark(s,'N',Z(q),y)
    if q-p<2:
        TB(s,Z(p)+2,y-12,sg(p),14.5,600,PUB,'e');TB(s,Z(q)-2,y-12,sg(q),14.5,600,NIST,'s')
    else:TB(s,Z(p),y-12,sg(p),14.5,600,PUB,'m');TB(s,Z(q),y-12,sg(q),14.5,600,NIST,'m')
    m=(Z(p)+Z(q))/2;s.P(f'M{Z(p)} {y+10}V{y+15}H{Z(q)}V{y+10}',INK,1);TB(s,m,y+30,'Δ '+d,14.5,600,INK,'m')
s.save('fig3')
# ================= fig4
s=S(1000,350);cap=rows('rev/capacity_curve_10k.csv')
for ref,ox,k in(('publisher',70,'P'),('nist',552,'N')):
    c=PUB if k=='P' else NIST;r=[x for x in cap if x['reference']==ref]
    X=lambda v:ox+(v-10)/60*400;Yy=lambda v:172-v*15.2
    for v in(-8,-4,0,4,8):
        s.L(ox,Yy(v),ox+400,Yy(v),GRID if v else MUT,1 if v else 1.2);s.T(ox-9,Yy(v)+5,mn(v),14,400,MUT,'e')
    f=[100*float(x['capacity_fraction']) for x in r];d,l,h=[[100*float(x[n]) for x in r] for n in('difference','cluster_low','cluster_high')]
    s.P('M'+'L'.join(f'{X(a):.2f} {Yy(b):.2f}' for a,b in list(zip(f,h))+list(zip(f,l))[::-1])+'Z',fill=c,op=.11)
    for q in(h,l):s.P('M'+'L'.join(f'{X(a):.2f} {Yy(b):.2f}' for a,b in zip(f,q)),c,.8,op=None)
    for bud,cc in((6370,LR),(7255,PHI)):
        x=X(100*bud/12876);s.L(x,42,x,Yy(-8),cc,1.3,'4 3')
    x1,x2=X(6370/128.76),X(7255/128.76)
    sig(s,x1-60,22,LR,.6);s.T(x1-47,27,'6,370',14.5,600,LR);net(s,x2+6,22,PHI,.66);s.T(x2+20,27,'7,255',14.5,600,PHI)
    s.P(f'M{x1-22} {32}L{x1} {42}',LR,1);s.L(x2,33,x2,42,PHI,1)
    s.P('M'+'L'.join(f'{X(a):.2f} {Yy(b):.2f}' for a,b in zip(f,d)),c,2)
    for a,b,lo,hi in zip(f,d,l,h):
        if lo>0 or hi<0:s.C(X(a),Yy(b),4.8,c,'#fff',1.2)
        else:s.C(X(a),Yy(b),3.7,'#fff',c,1.6)
    icon_src(s,k,ox+12,20,21);s.T(ox+27,26,'Publisher' if k=='P' else 'NIST',16,600,c)
    for v in range(10,71,10):s.L(X(v),Yy(-8),X(v),Yy(-8)+4,MUT,1);s.T(X(v),Yy(-8)+19,str(v),14,400,MUT,'m')
    s.T(ox+200,Yy(-8)+43,'Review budget (% of CVEs)',15,400,INK,'m')
    # labels at budgets
    for i,dy,dx,an in((4,-12,-7,'e'),(6,17,9,'s')):s.T(X(f[i])+dx,Yy(d[i])+dy+(26 if (k=='N' and i==4) else 17 if k=='N' else 0),sg(d[i]),14.5,600,c,an)
    if k=='P':
        s.T(18,172,'Miss rate, Phi − LR (pp)',15,400,INK,'m',rot=-90)
    xx=ox+8
    s.A([(xx,Yy(5.7)),(xx,Yy(7.3))],LR,1.2);s.T(xx+9,Yy(5.8),'LR misses fewer',14,400,LR)
    s.A([(xx,Yy(-5.9)),(xx,Yy(-7.5))],PHI,1.2);s.T(xx+9,Yy(-7.1),'Phi misses fewer',14,400,PHI)
s.save('fig4')
# ================= fig5
nm=dict(privileges_required=('Privileges Required','PR','key-round'),confidentiality=('Confidentiality','C','eye-off'),availability=('Availability','A','server'),attack_complexity=('Attack Complexity','AC','puzzle'),attack_vector=('Attack Vector','AV','route'),integrity=('Integrity','I','fingerprint'),user_interaction=('User Interaction','UI','mouse-pointer-click'),scope=('Scope','S','expand'))
c5=sorted([x for x in rows('component_groups.csv') if x['component_group'] in nm],key=lambda x:-int(x['gap_change_correct_count']))
assert sum(int(x['gap_change_correct_count']) for x in c5)==356
s=S(1000,440);y0=64;dy=40
B0=228;Bn=lambda n:n/1098*92
Zx=lambda v:520+(v+20)*1.52;Zx=lambda v:535+v*1.45
NX=lambda v:790+v*.92
s.T(B0,24,'CVEs',14.5,600,MUT);s.T(Zx(0)-2,24,'Phi − LR, correct predictions',14.5,600,MUT,'m');s.T(NX(65),24,'Net contribution',14.5,600,MUT,'m')
for a,b in((8,206),(B0,346),(Zx(-110)-14,Zx(60)+14),(NX(-30)-32,992)):s.L(a,34,b,34,HAIR,1)
bot=y0+8*dy-14
for v in(-100,-50,0,50):s.L(Zx(v),44,Zx(v),bot,GRID if v else MUT,1 if v else 1.2);s.T(Zx(v),bot+18,mn(v),14,400,MUT,'m')
for v in(0,50,100,150):s.L(NX(v),44,NX(v),bot,GRID if v else MUT,1 if v else 1.2);s.T(NX(v),bot+18,mn(v),14,400,MUT,'m')
for i,x in enumerate(c5):
    n,ab,ic=nm[x['component_group']];y=y0+i*dy
    if i:s.L(8,y-dy/2,992,y-dy/2,'#EEF1F4',1)
    g=int(x['gap_change_correct_count']);p,q=int(x['phi_minus_lr_correct_publisher']),int(x['phi_minus_lr_correct_nist']);assert q-p==g
    s.C(23,y,14.5,NEUt,'#8C97A2',.9);s.I(ic,23,y,17,INK,1.2);s.T(46,y+5,n,15,600);s.T(206,y+5,ab,14,400,MUT,'e')
    s.R(B0,y-6,Bn(int(x['n'])),12,'#DCE2E8','#8C97A2',.8,1.5);s.T(B0+Bn(int(x['n']))+6,y+5,f"{int(x['n']):,}",14,400,INK)
    d=1 if q>p else -1
    if abs(Zx(q)-Zx(p))>28:s.L(Zx(p),y,Zx(q)-d*10,y,'#8C97A2',1.6);s.head(Zx(q)-d*6,y,'r' if d>0 else 'l','#6B7783',6)
    else:s.L(Zx(p),y,Zx(q),y,'#8C97A2',1.6)
    srcmark(s,'P',Zx(p),y,4.6);srcmark(s,'N',Zx(q),y,4.6)
    TB(s,Zx(p)-d*9,y+5,sg(p,0),14,400,PUB,'e' if d>0 else 's');s.T(Zx(q)+d*9,y+5,sg(q,0) if q else '0',14,400,NIST,'s' if d>0 else 'e')
    c=PHI if g>0 else LR;a,b=sorted((NX(0),NX(g)));s.R(a,y-7,b-a,14,mix(c,.78),r=1.5)
    s.T(NX(g)+(6 if g>0 else -6),y+5,sg(g,0),15,600,c,'s' if g>0 else 'e')
srcmark(s,'P',Zx(-55),bot+42);s.T(Zx(-55)+10,bot+47,'Publisher',14.5,400,PUB);srcmark(s,'N',Zx(12),bot+42);s.T(Zx(12)+11,bot+47,'NIST',14.5,400,NIST)
dirlab(s,NX(0),bot+45,'LR','l',LR);dirlab(s,NX(0),bot+45,'Phi','r',PHI)
s.save('fig5')
# ================= fig6
E6={n:[None]*4 for n in('RoBERTa','SecureBERT','ModernBERT')}
for r in rows('rev/E2021_2025/encoder_lr_shift.csv'):
    # Preserve the published geometry. The source CSV retains four decimals.
    E6[r['encoder']][2*r['period'].startswith('Oct')+(r['training_source']=='nist')]=tuple(round(float(r[k]),2) for k in('shift','low','high'))
s=S(1000,376)
for pn,ox,lab,t,nn in((0,150,'(a)','Jan–Sep 2026','5,178'),(1,604,'(b)','Oct–Nov 2026','625')):
    X=lambda v:ox+(v+10)*9.6
    s.T(ox-4 if pn else 6,22,lab,17,700);bx=ox+34 if pn else ox+4
    s.I('calendar-days',bx+8,16,19,INK,1.2);s.runs(bx+24,22,[(t+'  ',600,INK),(nn+' CVEs',400,MUT)],15.5)
    for v in(-10,-5,0,5,10,15,20,25):
        s.L(X(v),66,X(v),302,GRID if v else MUT,1 if v else 1.2)
        if v%10==0:s.T(X(v),320,mn(v),14,400,MUT,'m')
    dirlab(s,X(0),56,'LR gains','l',LR);dirlab(s,X(0),56,'Encoder gains','r',PHI)
    for i,(n,v) in enumerate(E6.items()):
        y=92+i*78
        if i:s.L(8 if not pn else X(-10),y-25,X(25)+44,y-25,HAIR,1)
        if not pn:net(s,20,y+14,PHI,.85);s.T(38,y+19,n,15.5,600,PHI)
        for j,k in enumerate('PN'):
            m,l,h=v[pn*2+j];yy=y+j*29;c=PUB if k=='P' else NIST
            whisk(s,X(l),X(h),yy,c);srcmark(s,k,X(m),yy);s.T(X(25)+44,yy+5,sg(m),14.5,600,c,'e')
    s.T(X(7.5),343,'Shift in encoder − LR gap (pp, 95% CI)',15,400,INK,'m')
srcmark(s,'P',372,360);s.T(383,365,'Publisher-trained',14.5,400,PUB);srcmark(s,'N',520,360);s.T(532,365,'NIST-trained',14.5,400,NIST)
s.save('fig6')
# ================= fig7
def inter(f,c):
    r=next(x for x in rows(f) if x['cohort']==c);return tuple(100*float(r[k]) for k in('interaction','cluster_low','cluster_high'))
ps=[r for r in rows('review/publisher_sensitivity.csv') if r['cohort']=='paired_cases.csv'][1]
enc=lambda f:{r['kodlayici']:tuple(float(r[k]) for k in('etk','etk_alt','etk_ust')) for r in rows(f) if r['kume']=='tum'}
EN,E4=enc('rev/E2021_2025/colab/deneyB.csv'),enc('colab/deneyB.csv')
RP={r['model']:tuple(float(r[k]) for k in('interaction','low','high')) for r in rows('rev/E2021_2025/replication/replication_encoders.csv')}
K=[('roberta-base','RoBERTa'),('SecureBERT','SecureBERT'),('ModernBERT-base','ModernBERT')]
G=[('2024 IDs','12,876 test','files',[('Phi vs LR',inter('review/paired_interaction.csv','paired_cases.csv'),1),('without VulDB',(100*(float(ps['n_gap'])-float(ps['p_gap'])),100*float(ps['interaction_low']),100*float(ps['interaction_high'])),0)]),
('Jan–Sep 2026','46,748 training','database',[('LR',inter('rev/E2021_2025/review/paired_interaction.csv','temporal_cases.csv'),1)]+[(n,EN[k],1) for k,n in K]),
('Jan–Sep 2026','11,096 training','database',[('LR',inter('review/paired_interaction.csv','temporal_cases.csv'),0)]+[(n,E4[k],0) for k,n in K]),
('Oct–Nov 2026','46,748 training','calendar-days',[('LR',RP['LR'],0)]+[(n,RP[k],0) for k,n in K])]
s=S(1000,506);X=lambda v:350+(v+5)*7.05
yt=34;st=27;gp=14;y=yt;tot=yt+14*st+3*gp
for v in range(0,61,10):s.L(X(v),yt-8,X(v),tot-2,GRID if v else MUT,1 if v else 1.2);s.T(X(v),tot+17,mn(v),14,400,MUT,'m')
s.T(X(30),tot+41,'Interaction Δ (pp, 95% CI)',15,400,INK,'m')
s.T(868,16,'Δ',15,600,MUT,'e');s.T(990,16,'95% CI',14.5,600,MUT,'e')
for gi,(a,b,ic,it) in enumerate(G):
    h=len(it)*st
    if gi:s.L(8,y-gp/2,992,y-gp/2,HAIR,1)
    cy=y+h/2;s.C(24,cy,16,NEUt,'#8C97A2',.9);s.I(ic,24,cy,18,INK,1.2);s.T(48,cy-2,a,15,600);s.T(48,cy+16,b,14,400,MUT)
    s.P(f'M{180} {y+4}H{175}V{y+h-4}H{180}','#8C97A2',1)
    for n,(m,l,u),main in it:
        yy=y+st/2
        if n=='LR':sig(s,199,yy,LR,.6);s.T(215,yy+5,n,15,600,LR)
        elif n=='without VulDB':s.I('funnel',199,yy,15,MUT,1.1);s.T(215,yy+5,n,15,400,MUT)
        else:net(s,199,yy,PHI,.66);s.T(215,yy+5,n,15,600,PHI)
        whisk(s,X(l),X(u),yy,INK if main else '#7C8894',1.6 if main else 1.3)
        mark(s,X(m),yy,'f' if main else 'o',INK if main else '#5A6672',5)
        s.T(868,yy+5,f'{m:.2f}',14.5,600 if main else 400,INK,'e');s.T(990,yy+5,mn(f'{l:.2f}')+' to '+f'{u:.2f}',14,400,MUT,'e');y+=st
    y+=gp
mark(s,24,tot+36,'f',INK,5);s.T(35,tot+41,'Main',14.5);mark(s,88,tot+36,'o','#5A6672',5);s.T(99,tot+41,'Sensitivity, replication',14.5)
s.save('fig7')
# ================= fig8
d=rows('rev/E2021_2025/colab/deneyA.csv')
nl=[('trained_publisher','LR','P'),('trained_nist','LR','N'),('Phi-3.5-mini-instruct','Phi-3.5-mini',0),('Qwen2.5-7B-Instruct','Qwen2.5-7B',0),('Qwen3-8B','Qwen3-8B',0),('phi-4','phi-4',0)]
s=S(1000,404);X=lambda v:300+(v+9)*15.6;top=46;st=48;bot=top+6*st+12
s.R(X(-9),top-6,X(0)-X(-9),bot-top+6,PUBt,op=.75);s.R(X(0),top-6,X(26)-X(0),bot-top+6,NISTt,op=.75)
for v in range(-5,26,5):s.L(X(v),top-6,X(v),bot,'#DDE3E9' if v else MUT,1 if v else 1.2);s.T(X(v),bot+18,mn(v),14,400,MUT,'m')
dirlab(s,X(0),27,'Publisher','l',PUB);dirlab(s,X(0),27,'NIST','r',NIST)
s.T(X(8.5),bot+42,'Content gap (pp, 95% CI)',15,400,INK,'m')
s.T(910,16,'All',14.5,600,MUT,'e');s.T(992,16,'No VulDB',14.5,600,MUT,'e');s.L(870,24,992,24,HAIR,1)
for i,(k,n,t) in enumerate(nl):
    y=top+st/2+i*st+(12 if i>1 else 0)
    if t:
        c=PUB if t=='P' else NIST;sig(s,140,y,LR,.75);s.T(158,y+5,'LR',15.5,600,LR)
        s.I('tag',194,y,16,c,1.2);s.T(207,y+5,'Publisher' if t=='P' else 'NIST',15,400,c)
    else:s.I('bot',140,y-1,20,INK,1.2);s.T(158,y+5,n,15.5,600)
    for sset,dy,mk,c,vx in(('test2026',-8,'f',INK,910),('test2026-VulDB',8,'o','#5A6672',992)):
        r=next(x for x in d if x['kume']==sset and x['model']==k);m,l,u=(float(r['fark_icerik'+z]) for z in('','_alt','_ust'))
        whisk(s,X(l),X(u),y+dy,c,1.6 if mk=='f' else 1.4);mark(s,X(m),y+dy,mk,c,5)
        s.T(vx,y+5,f'{m:.2f}',14.5,600 if mk=='f' else 400,INK,'e')
ys=top+2*st+6;s.L(8,ys,992,ys,HAIR,1)
for a,b,t,ic in((top+4,top+2*st-4,'Trained','database'),(top+2*st+18,bot-6,'Zero-shot','cpu')):
    m=(a+b)/2;s.I(ic,50,m-10,22,INK,1.2);s.T(50,m+18,t,15,400,MUT,'m');s.P(f'M112 {a}H107V{b}H112','#8C97A2',1)
mark(s,26,bot+37,'f',INK,5);s.T(37,bot+42,'All records',14.5);mark(s,126,bot+37,'o','#5A6672',5);s.T(137,bot+42,'Without VulDB',14.5)
s.save('fig8')
# ================= fig9
s=S(1000,378)
def half(x,y,r=5.2):
    s.P(f'M{x} {y-r}A{r} {r} 0 0 0 {x} {y+r}Z',fill=PUB);s.P(f'M{x} {y-r}A{r} {r} 0 0 1 {x} {y+r}Z',fill=NIST);s.C(x,y,r,'none','#fff',.8)
s.T(6,22,'(a)',17,700);s.I('files',50,16,20,INK,1.2);s.runs(66,22,[('39,916 ',600,INK),('CVEs',400,MUT)],16)
cx,cy,z=44,50,25
for i in range(100):
    x=cx+(i%10)*z;y=cy+(i//10)*z
    if i<13:
        s.P(f'M{x} {y}H{x+20}L{x} {y+20}Z',fill=PUB);s.P(f'M{x+20} {y}V{y+20}H{x}Z',fill=NIST)
    else:s.R(x,y,20,20,PUBt,mix(PUB,.5),.9,1.5)
yy=cy+10*z+18
s.P(f'M45 {yy-5}H55L45 {yy+5}Z',fill=PUB);s.P(f'M55 {yy-5}V{yy+5}H45Z',fill=NIST);s.runs(62,yy+5,[('5,178 ',600,INK),('both, 13.0%',400,MUT)],15)
s.R(45,yy+17,10,10,PUBt,PUB,1,1);s.runs(62,yy+27,[('34,738 ',600,INK),('publisher only, 87.0%',400,MUT)],15)
s.L(334,8,334,364,HAIR,1)
s.T(352,22,'(b)',17,700)
cov=rows('rev/E2021_2025/colab/deneyB_kapsam.csv')
def g(k,e):
    q={r['nist_var']:float(r['uyum']) for r in cov if r['kodlayici']==k and r['etiket']==e};return q['True'],q['False']
D=[('P',[('LR',(53.28,57.57),4.29)]+[(n,g(k,'p'),None) for k,n in K]),('N',[('LR',(41.46,52.30),10.84)]+[(n,g(k,'n'),None) for k,n in K])]
X=lambda v:590+(v-38)*12
s.T(940,20,'Gap',14.5,600,MUT,'m')
half(X(38.5),15);s.T(X(38.5)+10,20,'Both sources',14.5,400);s.C(X(48.5),15,4.3,'#fff',PUB,1.6);s.T(X(48.5)+10,20,'Publisher only',14.5,400)
for v in range(40,65,5):s.L(X(v),38,X(v),326,GRID,1);s.T(X(v),344,str(v),14,400,MUT,'m')
s.T(X(50.5),366,'Agreement with the publisher (%)',15,400,INK,'m')
for gi,(t,it) in enumerate(D):
    y0=56+gi*146;c=PUB if t=='P' else NIST
    if gi:s.L(352,y0-19,992,y0-19,HAIR,1)
    m=y0+1.5*33;s.I('tag',392,m-12,22,c,1.25);s.T(392,m+17,'Publisher' if t=='P' else 'NIST',15,600,c,'m');s.T(392,m+34,'labels',14,400,MUT,'m')
    s.P(f'M442 {y0-10}H437V{y0+3*33+10}H442','#8C97A2',1)
    for i,(n,(a,b),gap) in enumerate(it):
        y=y0+i*33
        if n=='LR':sig(s,462,y,LR,.66);s.T(480,y+5,n,15.5,600,LR)
        else:net(s,462,y,PHI,.72);s.T(480,y+5,n,15.5,600,PHI)
        s.L(X(a),y,X(b),y,'#8C97A2',2);half(X(a),y,5.6);s.C(X(b),y,4.5,'#fff',PUB,1.7)
        s.T(X(a)-10,y+5,f'{a:.2f}',14,400,MUT,'e');s.T(X(b)+10,y+5,f'{b:.2f}',14,400,MUT)
        q=gap if gap else b-a;s.T(965,y+5,f'−{q:.2f}',15,600,INK,'e')
s.save('fig9')
