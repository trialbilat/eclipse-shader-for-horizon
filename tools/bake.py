import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from numba import njit,prange
from PIL import Image
OUT=ROOT+'/shaders/tex/'
@njit(cache=True)
def bluenoise(N,seed):
    np.random.seed(seed); R=N//2; s2=2*1.9**2; L=np.zeros((N,N))
    for y in range(N):
        for x in range(N):
            dx=min(x,N-x); dy=min(y,N-y); L[y,x]=np.exp(-(dx*dx+dy*dy)/s2)
    E=np.zeros((N,N)); B=np.zeros((N,N),np.int8); rank=np.zeros((N,N),np.int64); K=N*N//10
    def upd(y0,x0,s):
        for y in range(N):
            for x in range(N): E[y,x]+=s*L[(y-y0)%N,(x-x0)%N]
    def tight():
        b=-1.;p=(0,0)
        for y in range(N):
            for x in range(N):
                if B[y,x] and E[y,x]>b: b=E[y,x];p=(y,x)
        return p
    def void():
        b=1e9;p=(0,0)
        for y in range(N):
            for x in range(N):
                if not B[y,x] and E[y,x]<b: b=E[y,x];p=(y,x)
        return p
    c=0
    while c<K:
        y,x=np.random.randint(N),np.random.randint(N)
        if not B[y,x]: B[y,x]=1; upd(y,x,1.); c+=1
    while True:
        a=tight(); B[a]=0; upd(a[0],a[1],-1.); b=void(); B[b]=1; upd(b[0],b[1],1.)
        if a==b: break
    B0=B.copy(); E0=E.copy()
    for r in range(K-1,-1,-1): a=tight(); B[a]=0; upd(a[0],a[1],-1.); rank[a]=r
    B[:]=B0; E[:]=E0
    for r in range(K,N*N): b=void(); B[b]=1; upd(b[0],b[1],1.); rank[b]=r
    return rank
def smooth_noise(N,cells,seed):
    r=np.random.default_rng(seed).random((cells,cells)); g=np.arange(N)*cells/N; i=g.astype(int); f=g-i; f=f*f*(3-2*f)
    A=lambda a,b:r[np.ix_((i+a)%cells,(i+b)%cells)]
    fy,fx=f[:,None],f[None]; return (A(0,0)*(1-fx)+A(0,1)*fx)*(1-fy)+(A(1,0)*(1-fx)+A(1,1)*fx)*fy
def caustic(N=256):
    r=np.random.default_rng(3); k=np.fft.fftfreq(N,1/N); kx,ky=np.meshgrid(k,k); K=np.hypot(kx,ky)
    amp=np.exp(-((K-7)/4.5)**2)*(K>0); h=np.fft.ifft2(amp*np.exp(2j*np.pi*r.random((N,N)))).real; h/=h.std()
    S=8; g=np.arange(N*S)/S; 
    from scipy.ndimage import map_coordinates,gaussian_filter
    gy=(np.roll(h,-1,0)-np.roll(h,1,0))/2; gx=(np.roll(h,-1,1)-np.roll(h,1,1))/2; Y,X=np.meshgrid(g,g,indexing='ij'); s=62
    px=X+s*map_coordinates(gx,[Y,X],order=1,mode='grid-wrap'); py=Y+s*map_coordinates(gy,[Y,X],order=1,mode='grid-wrap')
    H=np.histogram2d(py.ravel()%N,px.ravel()%N,bins=N,range=[[0,N],[0,N]])[0]/(S*S); H=gaussian_filter(H,.7,mode='wrap'); print('caustic mean',H.mean(),H.max()); return np.clip(H/5,0,1)
@njit(parallel=True,cache=True)
def worley(N,c,seed):
    np.random.seed(seed); P=np.random.random((c,c,c,3)); out=np.zeros((N,N,N))
    for z in prange(N):
        for y in range(N):
            for x in range(N):
                fx,fy,fz=x*c/N,y*c/N,z*c/N; ix,iy,iz=int(fx),int(fy),int(fz); m=9.
                for a in range(-1,2):
                    for b in range(-1,2):
                        for d in range(-1,2):
                            p=P[(iz+a)%c,(iy+b)%c,(ix+d)%c]; q=(iz+a+p[0]-fz)**2+(iy+b+p[1]-fy)**2+(ix+d+p[2]-fx)**2
                            if q<m: m=q
                out[z,y,x]=1-min(1.,m**.5)
    return out
@njit(parallel=True,cache=True)
def perlin(N,c,seed):
    np.random.seed(seed); G=np.random.normal(0,1,(c,c,c,3)); out=np.zeros((N,N,N))
    for z in prange(N):
        for y in range(N):
            for x in range(N):
                f=np.array([z*c/N,y*c/N,x*c/N]); i=np.floor(f).astype(np.int64); f=f-i; u=f**3*(f*(f*6-15)+10); s=0.
                for a in range(2):
                    for b in range(2):
                        for d in range(2):
                            g=G[(i[0]+a)%c,(i[1]+b)%c,(i[2]+d)%c]; w=(u[0] if a else 1-u[0])*(u[1] if b else 1-u[1])*(u[2] if d else 1-u[2])
                            s+=w*(g[0]*(f[0]-a)+g[1]*(f[1]-b)+g[2]*(f[2]-d))/np.sqrt((g**2).sum()+1e-9)
                out[z,y,x]=s
    return out
nm=lambda a:(a-a.min())/(a.max()-a.min())
def eq(a): r=np.argsort(np.argsort(a.ravel())).reshape(a.shape)/a.size; return r
if __name__=='__main__':
    bn=bluenoise(128,1); bn=np.tile((bn/bn.size*256).astype(np.uint8),(2,2))
    fb=lambda s:nm(sum(smooth_noise(256,8*2**o,s+o)*.5**o for o in range(5)))
    img=np.dstack([fb(1)*255,caustic()*255,bn,np.random.default_rng(9).random((256,256))*255]).astype(np.uint8); Image.fromarray(img,'RGBA').save(OUT+'noise.png',optimize=True)
    open(OUT+'noise.png.mcmeta','w').write('{"texture":{"blur":true,"clamp":false}}\n')
    N=64; p=perlin(N,4,1)+.5*perlin(N,8,2)+.25*perlin(N,16,3); p=nm(p); w=.6*worley(N,4,4)+.28*worley(N,8,5)+.12*worley(N,16,6)
    base=np.clip((p-(1-nm(w))*.62)/(1-(1-nm(w))*.62+1e-6),0,1); base=.55*eq(base)+.45*nm(base)
    det=.55*worley(N,8,7)+.3*worley(N,16,8)+.15*worley(N,24,9); det=nm(det)
    np.stack([base*255,det*255],-1).astype(np.uint8).tofile(OUT+'cloud.dat'); open(OUT+'cloud.dat.mcmeta','w').write('{"texture":{"blur":true,"clamp":false}}\n')
    v=np.hstack([img[...,0],img[...,1],img[...,2],np.kron((base[0]*255).astype(np.uint8),np.ones((4,4),np.uint8)),np.kron((det[0]*255).astype(np.uint8),np.ones((4,4),np.uint8))]); Image.fromarray(v).save('noise_prev.png')
