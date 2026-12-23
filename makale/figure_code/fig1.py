from lib import *
s=S(1000,548)
def hdr(y,cols):
    for x,w,t in cols:s.T(x+w/2,y,t,14,600,MUT,'m');s.L(x,y+8,x+w,y+8,HAIR,1)
def seal(x,y,c,l,r=7.5):
    s.C(x,y,r,'#fff',c,1.2);s.T(x,y+3.7,l,10.5,700,c,'m')
def doc(x,y,w=34,h=42,c=INK,lines=3,fill='#fff'):
    f=9;s.P(f'M{x} {y}H{x+w-f}L{x+w} {y+f}V{y+h}H{x}Z',c,1.1,fill);s.P(f'M{x+w-f} {y}V{y+f}H{x+w}',c,1.1)
    for i in range(lines):s.L(x+6,y+14+i*6,x+w-(6 if i<lines-1 else 14),y+14+i*6,'#9AA5B0',1.1)
def stack(x,y,n=3,**k):
    for i in range(n-1,0,-1):
        o=i*4;w,h=34,42;s.P(f'M{x+o} {y-o}H{x+w-9+o}L{x+w+o} {y+9-o}V{y+h-o}H{x+o}Z',INK,1,'#fff')
    doc(x,y,**k)
def ref(x,y,kind,w=108,h=44):
    c,t,ic,l=(PUB,PUBt,'building-2','Publisher') if kind=='P' else (NIST,NISTt,'landmark','NIST')
    s.R(x,y,w,h,t,c,1.1,5);s.I(ic,x+22,y+h/2,23,c,1.25);s.T(x+41,y+h/2+5,l,14.5,600,c)
def card(x,y,w,h,fill='#fff',c='#8C97A2',sw=1,r=5,dash=None):s.R(x,y,w,h,fill,c,sw,r,dash)
SEV=['#E9EDF1','#C3CCD5','#8894A1','#46525F']
def chips(x,y,hi=2,z=11):
    for i in range(4):
        s.R(x+i*(z+3),y,z,z,SEV[i],INK if i==hi else '#8C97A2',1.4 if i==hi else .7,2)
def sig(x,y,c=LR,k=1): # logistic curve glyph
    s.P(f'M{x-13*k} {y-11*k}V{y+11*k}H{x+13*k}','#8C97A2',1);s.P(f'M{x-11*k} {y+8*k}C{x+1*k} {y+8*k} {x-1*k} {y-8*k} {x+11*k} {y-8*k}',c,1.6)
def net(x,y,c=PHI,k=1):
    A=[(-12,-7),(-12,7)];B=[(0,-10),(0,0),(0,10)];Q=[(12,-5),(12,5)]
    for a in A:
        for b in B:s.L(x+a[0]*k,y+a[1]*k,x+b[0]*k,y+b[1]*k,c,.7)
    for b in B:
        for q in Q:s.L(x+b[0]*k,y+b[1]*k,x+q[0]*k,y+q[1]*k,c,.7)
    for p in A+B+Q:s.C(x+p[0]*k,y+p[1]*k,2.5*k,'#fff',c,1.1)
def dual(x,y,w,h):
    s.P(f'M{x} {y}H{x+w}L{x} {y+h}Z',fill=PUB);s.P(f'M{x+w} {y}V{y+h}H{x}Z',fill=NIST)
# ---------------- (a)
s.T(6,24,'(a)',17,700)
hdr(24,[(44,164,'Records'),(246,166,'Fixed predictions'),(450,158,'Output rule'),(660,108,'Reference'),(822,172,'Contrast')])
stack(52,60);(s.C(90,99,10.5,'#fff'),s.I('badge-check',90,99,20,INK,1.2))
s.T(112,75,'36,325',17,600);s.T(112,93,'CVE-2024 IDs',14,400,MUT)
s.A([(71,112),(71,146)])
s.I('funnel',90,128,15,MUT,1.1)
stack(52,160);seal(82,199,PUB,'P');seal(96,199,NIST,'N')
s.T(112,175,'12,876',17,600);s.T(112,193,'dual-scored',14,400,MUT)
# models
card(246,48,166,176,NEUt,'#8C97A2',1,6,'4 3')
s.R(383,38,0,0);s.C(398,50,12,'#fff','#8C97A2',1);s.I('lock',398,49.5,13,INK,1.2)
card(262,66,134,62,'#fff',LR,1.1);sig(290,97);s.T(316,102,'LR',16,600,LR)
card(262,146,134,62,'#fff',PHI,1.1);net(290,177);s.T(316,174,'Phi',16,600,PHI);s.T(316,190,'LoRA',14,400,MUT)
s.A([(208,182),(227,182),(227,136),(244,136)])
# output rule
card(450,56,158,66);s.I('tag',471,89,20,INK,1.2);s.T(490,84,'Direct class',14.5,600);chips(491,94)
card(450,142,158,82)
s.T(460,161,'Formula class',14.5,600)
M=['AV','AC','PR','UI','S','C','I','A']
for i,m in enumerate(M):
    x=460+(i%4)*21;y=170+(i//4)*21;s.R(x,y,19,19,'#fff','#8C97A2',.9,2);s.T(x+9.5,y+13.6,m,11.5,600,INK,'m')
s.A([(544,190),(560,190)],sw=1)
for i in range(4):
    s.R(566+(i%2)*15,176+(i//2)*15,12,12,SEV[i],INK if i==2 else '#8C97A2',1.4 if i==2 else .7,2)
s.A([(412,136),(431,136),(431,89),(448,89)]);s.A([(412,136),(431,136),(431,183),(448,183)])
# reference
ref(660,68,'P');ref(660,168,'N')
s.A([(608,89),(632,89),(632,136),(645,136)],head=False);s.A([(608,183),(632,183),(632,136),(645,136)],head=False)
s.A([(638,136),(645,136),(645,90),(658,90)],PUB);s.A([(638,136),(645,136),(645,190),(658,190)],NIST)
# contrast: slope glyph
X0,X1=862,930
s.L(X0,48,X0,162,PUB,1.1);s.L(X1,48,X1,162,NIST,1.1)
yy=lambda v:160-(v-44)*3.85
for c,p,n in((LR,49.2,68.92),(PHI,46.26,72.10)):
    s.L(X0,yy(p),X1,yy(n),c,1.7);
    for x,v in((X0,p),(X1,n)):s.C(x,yy(v),3.4,'#fff',c,1.6)
s.T(X0-7,yy(49.2)+2,'LR',14,600,LR,'e');s.T(X0-7,yy(46.26)+9,'Phi',14,600,PHI,'e')
s.T(X0,178,'P',14,700,PUB,'m');s.T(X1,178,'N',14,700,NIST,'m')
a,b=yy(72.1),yy(68.92);s.P(f'M{X1+8} {a}H{X1+13}V{b}H{X1+8}',DEL,1.2)
s.T(X1+18,(a+b)/2+5,'gap',14,400,DEL)
a,b=yy(49.2),yy(46.26);s.P(f'M{X0+7} {a+1}H{X0+12}V{b}H{X0+7}',DEL,1.2)
s.runs(X1+19,122,[('Δ',700,DEL)],19)
s.T(X1+33,121,'shift',14,400,DEL)
s.A([(768,90),(792,90),(792,136),(818,136)]);s.A([(768,190),(792,190),(792,136),(818,136)],head=False)
for x,ic,l in((838,'split','mix / content'),(0,'',''),(0,'','')):
    pass
for x,ic,l in((848,'split','Class mix'),(910,'component','Metrics'),(966,'list-checks','Budget')):
    s.I(ic,x,203,18,INK,1.2);s.T(x,227,l,14,400,MUT,'m')
# divider
s.L(6,250,994,250,HAIR,1)
# ---------------- (b)
o=276
s.T(6,o,'(b)',17,700)
hdr(o,[(44,164,'Training records'),(246,166,'Trained models'),(450,158,'Test records'),(660,108,'Reference'),(822,172,'Contrast')])
stack(52,322);s.T(112,337,'46,748',17,600);s.T(112,355,'2021–2025',14,400,MUT)
s.A([(66,368),(66,420)],PUB);s.A([(76,368),(76,396),(167,396),(167,420)],NIST)
for x,c,t,l in((48,PUB,PUBt,'Publisher'),(130,NIST,NISTt,'NIST')):
    s.R(x,422,74,64,t,c,1.1,5);s.I('tag',x+37,443,21,c,1.25);s.T(x+37,473,l,14.5,600,c,'m')
s.T(126,506,'same texts, two label sets',14,400,MUT,'m')
# zero-shot (top) and trained grid
card(246,300,166,52,'#fff','#8C97A2',1,6,'4 3');s.I('bot',275,325,25,INK,1.2);s.T(300,322,'4 LLMs',15,600);s.T(300,340,'zero-shot',14,400,MUT)
G=372
card(246,G,166,164,NEUt,'#8C97A2',1,6)
s.T(374,G+20,'P',14,700,PUB,'m');s.T(397,G+20,'N',14,700,NIST,'m')
for i,(n) in enumerate(['LR','RoBERTa','SecureBERT','ModernBERT']):
    y=G+40+i*32+(4 if i else 0)
    c=LR if i==0 else PHI
    if i==0:sig(263,y,LR,.58)
    else:net(263,y,PHI,.58)
    s.T(276,y+5,n,14,600,c)
    for x,k,q in((374,PUB,PUBt),(397,NIST,NISTt)):
        s.R(x-8.5,y-8.5,17,17,q,k,1.1,3)
        if i==0:s.C(x,y,2.3,k)
        else:
            for dx,dy in((-3.6,2.4),(3.6,2.4),(0,-3.6)):s.C(x+dx,y+dy,1.7,k)
s.L(255,G+58,403,G+58,HAIR,1)
s.A([(204,454),(244,454)])
# tests
card(450,300,158,112)
s.I('calendar-days',470,320,19,INK,1.2);s.T(486,325,'Jan–Sep 2026',14.5,600)
W=138;s.R(460,340,W,20,PUBt,PUB,1,2);w=W*.13
dual(460,340,w,20)
s.P(f'M{460} {364}L{460} {376}M{460+w} {364}L{496} {376}',MUT,.9)
s.T(460,390,'5,178',15,600,INK);s.T(460,405,'dual',14,400,MUT)
s.T(598,390,'39,916',15,600,PUB,'e');s.T(598,405,'publisher',14,400,MUT,'e')
card(450,436,158,58);s.I('calendar-days',470,456,19,INK,1.2);s.T(486,461,'Oct–Nov 2026',14.5,600)
dual(486,470,12,12);s.runs(503,481,[('625 ',600,INK),('dual',400,MUT)],14.5)
s.A([(412,326),(448,326)],dash='4 3')
s.A([(412,454),(431,454),(431,384),(448,384)]);s.A([(412,454),(431,454),(431,465),(448,465)])
ref(660,336,'P');ref(660,436,'N')
s.A([(608,356),(632,356),(632,406),(645,406)],head=False);s.A([(608,465),(632,465),(632,406),(645,406)],head=False)
s.A([(638,406),(645,406),(645,358),(658,358)],PUB);s.A([(638,406),(645,406),(645,458),(658,458)],NIST)
# contrasts
s.A([(768,358),(792,358),(792,406),(818,406)]);s.A([(768,458),(792,458),(792,406),(818,406)],head=False)
Y=[322,378,434,490]
for y,t,u in zip(Y,['Label source','Architecture','Content gap','Coverage'],['N- vs P-trained','encoder vs LR','LLMs vs LR','dual vs pub.-only']):
    s.R(822,y-20,172,46,'#fff',DEL if 0 else '#8C97A2',1,5);s.T(872,y+0,t,14.5,600);s.T(872,y+16,u,14,400,MUT)
def sq(x,y,k,t):s.R(x-7.5,y-7.5,15,15,t,k,1.1,3)
sq(836,325,NIST,NISTt);sq(856,325,PUB,PUBt)
net(838,381,PHI,.62);sig(858,381,LR,.55)
s.I('bot',837,436,18,INK,1.2);s.L(846,437,850,437,MUT,1);sig(859,437,LR,.55)
s.R(828,487,36,12,PUBt,PUB,1,2);dual(828,487,7,12)
s.save('fig1')
