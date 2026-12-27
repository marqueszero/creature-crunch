# Inspect enlarged original and new crops side by side.
#   ver.py OUTPUT.png scene:i[,x0,y0,x1,y1] …
import sys,json,time; import os
import numpy as np; from PIL import Image, ImageDraw; from recorta import desenho; import desenha, mede
from multiprocessing import Pool
def bg(i,s,m):
    b=Image.new('RGB',i.size,(127,158,190)); b.paste(i,(0,0),i); return b.resize((max(1,int(i.width*s)),max(1,int(i.height*s))),m)
def f(a):
    c,i=a; im=np.array(desenho(c,i)[0]); t=time.process_time(); o,d=desenha.desenha(im,desenha.paleta_cena(c)); t=time.process_time()-t
    m=mede.fidelidade(im,o); p=mede.pecas(im,o,d); return a,(o,dict(t=round(t,1),media=round(m['media'],4),muito=round(m['muito'],4),**p),d['emendas'])
def monta(P,D,larg=1000,alto=900,cols=1):
    L=[]
    for c,i,b in P:
        g=desenho(c,i)[0]; b=b or [0,0,g.width,g.height]; x0,y0,x1,y1=b; s=min(larg/(x1-x0),alto/(y1-y0))
        A=bg(g.crop(b),s,0); B=bg(Image.fromarray(D[c,i][0]).crop([int(z*4.5) for z in b]),s/4.5,3)
        q=Image.new('RGB',(A.width+B.width+12,max(A.height,B.height)+4)); q.paste(A,(0,0)); q.paste(B,(A.width+4,0)); ImageDraw.Draw(q).text((4,4),f'{c}:{i}',fill=(255,255,0)); L.append(q)
    W=larg*2*cols+20*cols; x=y=h=0; T=[]
    for q in L:
        if x+q.width>W: x=0;y+=h;h=0
        T.append((x,y)); x+=q.width; h=max(h,q.height)
    W=max(p[0]+q.width for p,q in zip(T,L)); o=Image.new('RGB',(W,y+h))
    for p,q in zip(T,L): o.paste(q,p)
    return o
if __name__=='__main__':
    P=[]
    for a in sys.argv[2:]:
        if a.startswith('--'): continue
        c,b=a.rsplit(':',1); v=list(map(int,b.split(','))); P.append((c,v[0],v[1:]))
    k=dict(a[2:].split('=') for a in sys.argv[2:] if a.startswith('--'))
    ch=sorted({(c,i) for c,i,_ in P}); [desenha.paleta_cena(c) for c in {c for c,_ in ch}]
    with Pool(min(int(os.environ.get('CC_JUNTOS',4)),len(ch))) as p: D=dict(p.map(f,ch,1))
    for q in ch: print(q,json.dumps(D[q][1:],ensure_ascii=False)[:600])
    monta(P,D,int(k.get('larg',1000)),int(k.get('alto',900)),int(k.get('cols',1))).save(sys.argv[1])
