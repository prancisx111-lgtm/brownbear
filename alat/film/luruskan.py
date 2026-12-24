"""luruskan.py <rata> <cat> <keluar> "y_mesh:y_cat,..." : lukisan ditarik supaya siluetnya pas dengan bentuk 3D.
Baris dipetakan lewat titik kunci, lalu tiap ruas siluet pada baris itu dipetakan lurus."""
import cv2,numpy as np,sys,os
a=cv2.imread(sys.argv[1]); b=cv2.imread(sys.argv[2]); H,W=a.shape[:2]; s=2; b=cv2.resize(b,(W*s,H*s),interpolation=cv2.INTER_LANCZOS4)
A=(a.min(2)<236).astype('u1'); g=cv2.GaussianBlur(b,(0,0),2).min(2); B=(g<205).astype('u1')
B=cv2.morphologyEx(B,cv2.MORPH_CLOSE,np.ones((25,25),'u1')) if len(sys.argv)<=5 else B
def besar(m):
    n,l,st,_=cv2.connectedComponentsWithStats(m); return np.isin(l,[i for i in range(1,n) if st[i,4]>m.size*.002]).astype('u1')
A,B=besar(A),besar(B)
def ruas(r,mn):
    d=np.diff(np.r_[0,r,0].astype(int)); o=[[i,j] for i,j in zip(np.nonzero(d>0)[0],np.nonzero(d<0)[0]) if j-i>=mn]
    k=[]
    for i,j in o:
        if k and i-k[-1][1]<mn: k[-1][1]=j
        else: k.append([i,j])
    return k
ya,yb=np.nonzero(A.any(1))[0][[0,-1]],np.nonzero(B.any(1))[0][[0,-1]]/s
K=[(ya[0],yb[0])]+[tuple(map(float,q.split(':'))) for q in sys.argv[4].split(',') if q]+[(ya[1],yb[1])]; K=sorted(K); print(K)
mx=np.zeros((H,W),'f4'); my=np.zeros((H,W),'f4'); sebelum=None; tepi=[]
for y in range(H):
    v=np.interp(y,[k[0] for k in K],[k[1] for k in K]); my[y]=v*s; ra=ruas(A[y],8); rb=ruas(B[min(H*s-1,max(0,int(round(v*s))))],16)
    if ra and rb and len(ra)==len(rb): p=np.array(ra,float).ravel(); q=np.array(rb,float).ravel()/s
    elif ra and rb: p=np.array([ra[0][0],ra[-1][1]],float); q=np.array([rb[0][0],rb[-1][1]],float)/s
    else: p=np.array([0,W]); q=p
    x=np.arange(W); f=np.interp(x,p,q); f=np.where(x<p[0],x-p[0]+q[0],np.where(x>p[-1],x-p[-1]+q[-1],f)); mx[y]=f*s
geser=mx-np.arange(W)*s
geser=cv2.blur(geser,(1,15)); mx=(geser+np.arange(W)*s).astype('f4')
# keluaran resolusi dua kali
MX=cv2.resize(mx,(W*s,H*s),interpolation=cv2.INTER_LINEAR); MY=cv2.resize(my,(W*s,H*s),interpolation=cv2.INTER_LINEAR)
o=cv2.remap(b,MX,MY,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); m=cv2.remap(B,MX,MY,cv2.INTER_NEAREST)
m=cv2.erode(m,np.ones((3,3)),iterations=9)
# kain dirembeskan ke luar tepi supaya putih latar tidak ikut
k=o.astype('f4')*m[...,None]; w=m.astype('f4'); isi=o.astype('f4').copy(); ada=w.copy()
for r in (3,7,15,31,63):
    kb=cv2.GaussianBlur(k,(0,0),r); wb=cv2.GaussianBlur(w,(0,0),r); t=(ada<.5)&(wb>.02); isi[t]=(kb/np.maximum(wb,1e-4)[...,None])[t]; ada[t]=1
cv2.imwrite(sys.argv[3],np.clip(isi,0,255).astype('u1'))
A2=cv2.resize(A,(W*s,H*s),interpolation=cv2.INTER_NEAREST); c=o.copy(); c[cv2.Canny(A2*255,50,100)>0]=(0,0,255)
dbg=os.environ.get('LURUS','/tmp/lurus.png')
cv2.imwrite(dbg,np.resize(np.hstack([c,isi.astype('u1')]),(H*2,W*2)) if False else cv2.resize(np.hstack([c,isi.astype('u1')]),(W*2,H),interpolation=cv2.INTER_AREA))
