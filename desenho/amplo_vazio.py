"""Buraquinho do recorte de 1996 (até 10 pontos vazios no meio do desenho) que o ampliador contornou de preto, como se fosse traço.
Uso: [CC_JUNTOS=3] amplo_vazio.py PACOTE Cena …      → uma linha por cena: desenho(x,y)nPONTOS:quanto escureceu. De 0,25 para cima, olhe."""
import sys, os
import numpy as np, multiprocessing as mp
from PIL import Image
from scipy import ndimage as ndi
from amplo_folhas import unicos
from amplo_some import abre, K
from pacote4k import peca
def um(t):
    pac,c,L=t; u=abre(pac,c); S=[]
    for i in L:
        r=u(i); o,x,y=peca(c,i)
        if r is None or min(o.shape[:2])<8: continue
        a=o[...,3]; h=(a<215)&ndi.binary_fill_holes(a>=215)
        if not h.any(): continue
        G,n=ndi.label(h,np.ones((3,3))); g,X,Y=np.asarray(r[0]).astype(int),r[1],r[2]; N=4; yy=((np.arange(o.shape[0]*N)+.5)*K/N+y*K-Y).astype(int); xx=((np.arange(o.shape[1]*N)+.5)*K/N+x*K-X).astype(int); p=g[yy.clip(0,g.shape[0]-1)][:,xx.clip(0,g.shape[1]-1)].copy(); p[(yy<0)|(yy>=g.shape[0])]=0; p[:,(xx<0)|(xx>=g.shape[1])]=0
        for j,s in enumerate(ndi.find_objects(G),1):
            T=int((G[s]==j).sum())
            if T>10: continue
            m=ndi.binary_dilation(G==j,np.ones((3,3)),iterations=1); q=o[...,:3].astype(int).max(-1); ring=ndi.binary_dilation(m)&~(G==j)&(a>200)
            esc96=float((q[ring]<90).mean()) if ring.any() else 1
            M=np.repeat(np.repeat(m,4,0),4,1); esc=float(((p[...,:3].max(-1)<90)|(p[...,3]<150))[M].mean()); d96=float((((q<90)|(a<130)))[m].mean())
            if esc-d96>.12: S.append((round(esc-d96,2),i,T,s[1].start,s[0].start))
    return c,S
if __name__=='__main__':
    pac,*C=sys.argv[1:]
    with mp.get_context('spawn').Pool(int(os.environ.get('CC_JUNTOS',3))) as p:
        R={c:[] for c in C}
        for c,S in p.imap_unordered(um,[(pac,c,sorted(set(unicos(c).values()))[k::4]) for c in C for k in range(4)]): R[c]+=S
        for c in C: L=sorted(R[c],reverse=True); print(c,len(L),'em',len({f[1] for f in L}),' '.join(f'{f[1]}({f[3]},{f[4]})n{f[2]}:{f[0]}' for f in L[:30]),flush=True)
