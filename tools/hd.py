"""Eclipse Textures: original 32x32 pixel-art block textures in the vanilla spirit, with LabPBR maps. Everything is procedural."""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import os,sys,json,math,numpy as np
from PIL import Image
S=64; R=ROOT+'/texture-pack/'; A=R+'assets/minecraft/textures/block/'; OUT={}
Y,X=np.mgrid[0:S,0:S].astype(float)
rg=np.random.default_rng
def hx(s): return np.array([[int(c[i:i+2],16) for i in (0,2,4)] for c in s.split()],float)
def nz(a): return (a-a.min())/(np.ptp(a)+1e-9)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def vn(seed,fx,fy,x=X,y=Y):
    g=rg(seed).random((fy,fx)); u=x*fx/S; v=y*fy/S; i=np.floor(u).astype(int); j=np.floor(v).astype(int); f=lambda t:t*t*t*(t*(t*6-15)+10); a,b=f(u-i),f(v-j); q=lambda m,n:g[m%fy,n%fx]
    return (q(j,i)*(1-a)+q(j,i+1)*a)*(1-b)+(q(j+1,i)*(1-a)+q(j+1,i+1)*a)*b
def fbm(seed,fx,fy=None,o=4,g=.5,x=X,y=Y):
    fy=fy or fx; s=0; w=1
    for k in range(o):
        if fx<=S and fy<=S: s=s+w*vn(seed+k*17,min(fx,S),min(fy,S),x,y)
        fx*=2; fy*=2; w*=g
    return nz(s)
def grain(seed): return rg(seed).random((S,S))
def blur(a,r):
    k=np.exp(-np.arange(-3*r,3*r+1)**2/(2.*r*r)); k/=k.sum()
    for ax in(0,1): a=sum(w*np.roll(a,i-3*r,ax) for i,w in enumerate(k))
    return a
def voro(seed,nx,ny=None,jit=.85,x=X,y=Y,sx=1,sy=1):
    ny=ny or nx; r=rg(seed); j=r.random((ny,nx,2))-.5; px=((np.arange(nx)+.5)[None,:]+j[...,0]*jit)*S/nx; py=((np.arange(ny)+.5)[:,None]+j[...,1]*jit)*S/ny; px,py=px.ravel(),py.ravel()
    dx=(x[...,None]-px+S*1.5)%S-S/2; dy=(y[...,None]-py+S*1.5)%S-S/2; d=np.hypot(dx*sx,dy*sy); o=np.argsort(d,-1); f=np.take_along_axis(d,o[...,:2],-1); i=o[...,0]
    return f[...,0],f[...,1],i,np.take_along_axis(dx,i[...,None],-1)[...,0],np.take_along_axis(dy,i[...,None],-1)[...,0]
def ramp(t,c): c=hx(c) if isinstance(c,str) else np.array(c,float); t=np.clip(t,0,1)*(len(c)-1); i=np.minimum(t.astype(int),len(c)-2); f=(t-i)[...,None]; return c[i]*(1-f)+c[i+1]*f
def mul(c,m): return c*np.asarray(m)[...,None]
def mixc(a,b,m): m=np.asarray(m)[...,None]; return a*(1-m)+np.asarray(b,float)*m
P=32 # final size: twice vanilla, still clearly pixels
# average colours people know from the game, so every block reads as itself at a glance
MEAN={k:v for k,v in (l.split(':') for l in """stone:7e7e7e deepslate:505053 deepslate_top:575759 tuff:6c6d66 calcite:dfe0dc blackstone:2a242a andesite:888889 diorite:bdbcbd granite:956756 polished_andesite:848786 polished_diorite:c1c1c3 polished_granite:9a6b59 smooth_stone:9f9f9f cobblestone:807f7f mossy_cobblestone:6f785f cobbled_deepslate:4d4d51 gravel:847f7e stone_bricks:7b7a7b mossy_stone_bricks:747a6a cracked_stone_bricks:777677 deepslate_bricks:474747 deepslate_tiles:373738 nether_bricks:2d171b end_stone_bricks:dbe0a3 bricks:976254 mud_bricks:8a684f dirt:876144 coarse_dirt:78563c clay:a1a6b3 grass_block_side:7f6c42 snow:f9fefe podzol_top:5c4018 podzol_side:7b5939 dirt_path_top:957a42 sand:dcd0a4 red_sand:be6721 sandstone:d9cc9c red_sandstone:bb631d soul_sand:513e33 soul_soil:4c3a2f netherrack:622726 end_stone:dcdf9f obsidian:100b19 packed_ice:8eb4fa blue_ice:74a8fd quartz_block_side:ece6df basalt_side:49494e basalt_top:515156 oak_planks:a2834f spruce_planks:735531 birch_planks:c0af7a jungle_planks:a07451 acacia_planks:a85b33 dark_oak_planks:432c15 mangrove_planks:763631 cherry_planks:e3b3ad pale_oak_planks:e4dad9 crimson_planks:653147 warped_planks:2c6963 oak_log:6e5633 spruce_log:3b2611 birch_log:d9d7d3 jungle_log:56441a acacia_log:676157 dark_oak_log:3d2f1a mangrove_log:554329 cherry_log:37212c pale_oak_log:584e4c oak_log_top:98793f spruce_log_top:6d5030 birch_log_top:c2b18a iron_block:dcdcdc gold_block:f7d13e diamond_block:63eee5 emerald_block:2bcc58 lapis_block:1f448c redstone_block:b01906 coal_block:101010 copper_block:c16c50 netherite_block:433d40 amethyst_block:8662bf glowstone:ac8354 hay_block_side:a68926 hay_block_top:a68b0d terracotta:985e44 cherry_leaves:e5adc3 azalea_leaves:5b7230""".split())}
def pix(a): return a.reshape(P,S//P,P,S//P,*a.shape[2:]).mean((1,3))
def quant(c,k):
    im=Image.fromarray(np.clip(c+.5,0,255).astype(np.uint8)); return np.asarray(im.quantize(k,method=Image.Quantize.MEDIANCUT,kmeans=4,dither=Image.Dither.NONE).convert('RGB')).astype(float)
def save(n,c,h,sm=.2,dp=.5,ns=5.,f0=10,al=None,em=None,sss=0,aok=1.2,k=None):
    """averages to P pixels, then flattens to a small palette and a few height steps: crisp pixels, no photo noise"""
    full=lambda a:np.broadcast_to(np.asarray(a,float),(S,S)); al=None if al is None else pix(full(al))>.46; c=pix(np.asarray(c,float)); h=pix(np.clip(full(h),0,1)); sm=pix(full(sm)); f0=full(f0)[::S//P,::S//P]; em=None if em is None else pix(full(em))
    w=np.ones((P,P),bool) if al is None else al; m=c[w].mean(0); c=m+(c-m)*1.22
    if n in MEAN: t=hx(MEAN[n])[0]; c=t+(c-m)*np.clip(t.mean()/max(m.mean(),1),.6,1.7)
    t=c[w].mean(0); hi=np.maximum((c[w]-t).max(0),1e-3); c=t+np.where(c>t,(c-t)*np.minimum(1,(250-t)/hi),c-t)
    if al is not None: c[~al]=t
    many=any(q in n for q in('ore','mossy','grass_block_side','grass_block_snow','podzol_side','path_side','hay','flowering')); c=quant(c,k or (12 if many else 20 if n=='bookshelf' else 6 if n.endswith(('_concrete','_terracotta','_wool')) else 7))
    h=np.round(h*7)/7; gx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5; N=np.stack([-gx*ns*.55,-gy*ns*.55,np.ones_like(h)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)
    ao=np.clip(1-aok*.8*np.clip(blur(h,1)-h,0,1),.35,1); b=lambda a:np.clip(np.broadcast_to(a,(P,P))*255+.5,0,255).astype(np.uint8); sm=np.round(sm*24)/24
    a=np.full((P,P),255,np.uint8) if al is None else np.where(al,255,0).astype(np.uint8)
    OUT[n]=(np.dstack([np.clip(c+.5,0,255).astype(np.uint8),a]),np.dstack([b(N[...,0]*.5+.5),b(N[...,1]*.5+.5),b(ao),np.maximum(b(1-(1-h)*dp*.55),1)]),np.dstack([np.maximum(b(sm),1),np.clip(f0,1,255).astype(np.uint8),np.full((P,P),sss,np.uint8),np.full((P,P),255,np.uint8) if em is None else np.clip(em*254,0,254).astype(np.uint8)]))
# ------------------------------------------------------------------ stone family
def rock(seed,cols,crack=.6,strat=0,f=3):
    wx=X+(fbm(seed+9,4,o=2)-.5)*9; wy=Y+(fbm(seed+8,4,o=2)-.5)*9
    n=fbm(seed,f,f+strat*2,o=5,g=.58,x=wx,y=wy); m=fbm(seed+1,9,9+strat*8,o=3); s=grain(seed+2)
    r=np.abs(fbm(seed+3,3,3+strat,o=4,x=wx,y=wy)-.5); c=(1-ss(0,.022,r))*ss(.42,.60,fbm(seed+4,3,o=2))*crack
    f1,f2,i,_,_=voro(seed+5,5,x=wx,y=wy); fac=rg(seed+6).random(25)[i] # broad chipped facets
    t=np.clip(.44*n+.24*m+.12*s+.20*fac,0,1); t=nz(t); h=np.clip(.55+.30*n+.10*m+.12*(fac-.5)+.04*s-c*.55,0,1)
    return mul(ramp(t,cols),(1-c*.42)*(.93+.14*h)),h,t
STONE='60605f 6d6d6c 7a7a79 868685 939391'
DEEP='2b2b30 38383d 454549 535357 646468'
def cobble(seed,cols,n=4,gap=2.3,mort='33322f 47453f',moss=0,rnd=1.):
    wx=X+(fbm(seed+9,5,o=3)-.5)*8; wy=Y+(fbm(seed+8,5,o=3)-.5)*8; f1,f2,i,dx,dy=voro(seed,n,x=wx,y=wy,jit=.8); r=rg(seed+1); k=n*n; e=f2-f1
    d=ss(gap*.25,gap*2.6,e); dome=np.sqrt(np.clip(d,0,1))*(1-.25*rnd*np.clip(f1/(S/n*.75),0,1)**2); tone=r.random(k)[i]; tilt=((r.random((k,2))-.5)[i]*np.stack([dx,dy],-1)).sum(-1)/(S/n)
    det=fbm(seed+3,8,o=4,g=.6); h=np.clip(.10+.72*dome+.14*(det-.5)+.18*tilt*d,0,1); t=np.clip(.28+.40*tone+.38*(det-.5)+.10*(grain(seed+4)-.5)+.12*tilt,0,1)
    c=mul(ramp(t,cols),.72+.34*dome); c=mixc(c,ramp(det,mort),1-ss(gap*.2,gap*.95,e)); m=0
    if moss: m=ss(.50,.62,fbm(seed+5,4,o=4)*.75+.25*(1-dome)); g=grain(seed+6); c=mixc(c,ramp(.6*g+.4*det,'33471b 4a6326 5f7d31 789743'),m*.92); h=np.clip(h+m*.10*g,0,1)
    return c,h,d,m
def lay(bw,bh,off=.5,gap=1.6,seed=0,rough=1.2):
    x=X+(fbm(seed+31,8,o=3)-.5)*rough*2; y=Y+(fbm(seed+32,8,o=3)-.5)*rough*2; row=np.floor(y/bh).astype(int); xx=x+(row%2)*off*bw; col=np.floor(xx/bw).astype(int); u=xx-col*bw; v=y-row*bh
    d=np.minimum(np.minimum(u,bw-u),np.minimum(v,bh-v)); i=(row%(S//bh))*(S//bw)+col%(S//bw); return d,i,u/bw,v/bh
def brick(seed,cols,mort,bw=32,bh=32,gap=1.6,bev=3.2,rough=1.,var=.5,detail=.34,sm=.22,crack=0,moss=0):
    d,i,u,v=lay(bw,bh,seed=seed,rough=rough); r=rg(seed+2).random(256)[i]; det=fbm(seed+3,6,o=5,g=.6); e=ss(gap*.55,gap+bev,d); in_=ss(gap*.5,gap*1.05,d)
    k=np.zeros((S,S))
    if crack: q=np.abs(fbm(seed+12,3,o=4)-.5); k=(1-ss(0,.03,q))*in_
    h=np.clip(.12+.70*e**.6+.16*(det-.5)+.05*(r-.5)-k*.45,0,1); t=np.clip(.5+var*(r-.5)+detail*(det-.5)*1.6+.10*(grain(seed+4)-.5),0,1)
    c=mul(ramp(t,cols),(.80+.24*e)*(1-.45*k)*(1.06-.10*v)); c=mixc(ramp(det,mort),c,in_)
    if moss: m=ss(.50,.62,fbm(seed+5,4,o=4)*.7+.3*(1-e)); g=grain(seed+6); c=mixc(c,ramp(.6*g+.4*det,'33471b 4a6326 5f7d31 789743'),m*.9); h=np.clip(h+m*.1*g,0,1)
    return c,h,in_*sm
def polished(seed,cols,gen,sm=.62):
    c,h,_=gen; d=np.minimum(np.minimum(X+.5,S-X-.5),np.minimum(Y+.5,S-Y-.5)); e=ss(.3,3.0,d); c=mul(c,.72+.30*e); return c,np.clip(.25+.70*e+.05*h,0,1),sm*(.85+.15*e)
def speck(seed,base,spots,n=11,dens=.45): # granite, diorite, andesite: interlocking crystals
    c,h,t=rock(seed,base,.35); w=(fbm(seed+21,6,o=2)-.5)*6
    for k,(col,p) in enumerate(spots): f1,f2,i,_,_=voro(seed+30+k,n+k*3,x=X+w,y=Y-w); m=(rg(seed+40+k).random((n+k*3)**2)[i]<p)*ss(.2,1.5,f2-f1); c=mixc(c,np.array(col)*(.9+.2*grain(seed+50+k))[...,None],m*.85); h=np.clip(h+.08*m,0,1)
    return c,h,t
def ground(seed,cols,peb=.05,pc='7d766c 948d82',f=9):
    n=fbm(seed,f,o=3,g=.7); g2=np.kron(rg(seed+1).random((P,P)),np.ones((S//P,S//P))); g4=vn(seed+4,P//2,P//2); t=nz(.42*n+.34*g2+.24*g4); r=rg(seed+3); m=np.zeros((S,S)); q=S//P
    for _ in range(int(peb*150)): x,y=r.integers(0,P,2)*q; w=r.integers(1,3)*q; m[y:y+q,x:x+w]=1; m[y+q:y+2*q,x:x+q]=np.maximum(m[y+q:y+2*q,x:x+q],r.random()<.4)
    return mixc(ramp(t,cols),ramp(g2,pc),m),np.clip(.35+.5*t+.15*m,0,1)
DIRT='46301d 5a3f28 6d4d32 7e5b3d 916c4b'
def strokes(seed,n,L,W=1.2,ang=None,area=None): # short grass blades seen from above
    r=rg(seed); h=np.zeros((S,S)); t=np.zeros((S,S)); hgt=np.sort(r.random(n))
    for k in range(n):
        x,y=r.random(2)*S; a=r.random()*2*math.pi if ang is None else ang+r.normal()*.35; l=r.uniform(*L); b=r.random(); cu=r.normal()*.05
        for q in np.arange(0,l,.7):
            i,j=int(x)%S,int(y)%S; f=q/l; z=hgt[k]*(.55+.45*f)
            if z>=h[j,i]-.08: h[j,i]=max(h[j,i],z); t[j,i]=np.clip(.16+.50*f+.34*b*(.4+.6*f),0,1)*(.55+.45*hgt[k])
            x+=math.cos(a); y+=math.sin(a); a+=cu
    return h,t
# ------------------------------------------------------------------ wood
def wood(seed,cols,rows=4,vert=False):
    r=rg(seed); bh=S//rows; row=np.floor(Y/bh).astype(int); v=Y-row*bh; c=np.zeros((S,S,3)); H=np.zeros((S,S)); G=np.zeros((S,S))
    seam=r.integers(6,58,rows); knot=[(r.random()*S,r.uniform(.3,.7)*bh,r.random()<.0) for _ in range(rows)]; tone=r.random(rows); tone=(tone-tone.mean())*.9
    for k in range(rows):
        kx,ky,on=knot[k]; dx=(X-kx+S*1.5)%S-S/2; dy=v-ky; bend=on*np.exp(-(dx/8.)**2-(dy/(bh*.45))**2)*np.sign(dy+.01)*5.; yy=Y-bend+(vn(seed+k*7+3,3,2)-.5)*5
        fine=vn(seed+k*7,5,64,x=X,y=yy)*.55+vn(seed+k*7+1,9,32,x=X,y=yy)*.45; big=vn(seed+k*7+2,2,12,x=X,y=yy); g=.45*nz(big)+.55*nz(fine)
        kn=on*(1-ss(1.2,3.6,np.hypot(dx*.75,dy*1.15))); pore=ss(.80,.93,vn(seed+k*7+5,10,64)); t=np.clip(.50+tone[k]*.30+(g-.5)*.70-pore*.16,0,1); cc=mul(ramp(t,cols),1-.55*kn)
        sd=np.minimum(np.abs(X-seam[k]),S-np.abs(X-seam[k])); d=np.minimum(np.where(v<bh/2,9,bh-v-.5),sd*1.35+.2); e=.18+.82*ss(.9,2.3,d); nail=0
        cc=mul(cc,.36+.66*e); cc=mixc(cc,[58,54,50],np.clip(nail,0,1)*.75); m=row==k; c[m]=cc[m]; H[m]=np.clip(.10+.66*e+.20*(g-.5)-.12*pore+.08*tone[k]-.25*kn+.12,0,1)[m]; G[m]=(g*e)[m]
    if vert: c,H,G=[np.swapaxes(a,0,1) for a in(c,H,G)]
    return c,H,.26+.16*G
def stripped(seed,cols):
    x=X+(vn(seed+3,2,3)-.5)*5; fine=vn(seed,64,4,x=x)*.5+vn(seed+1,28,3,x=x)*.5; big=vn(seed+2,9,2,x=x); g=.4*nz(big)+.6*nz(fine); p=ss(.80,.95,vn(seed+5,64,8)); return mul(ramp(np.clip(g*.85+.08-p*.3,0,1),cols),1),np.clip(.6+.35*(g-.5)-p*.25,0,1),.28+.12*g
def bark(seed,cols,fx=8,deep=1.):
    fx=int(fx*1.9); x=X+(fbm(seed+3,4,4,o=3)-.5)*3; n=.8*vn(seed,fx,3,x=x)+.2*vn(seed+11,fx*2,7); q=np.abs(n*2-1); w=np.abs(vn(seed+1,fx,6,x=x)*2-1); br=ss(.80,.92,vn(seed+6,fx,12,x=x)) # plates split by grooves
    ridge=.25+.75*ss(.02,.34,q)*(.7+.3*ss(.0,.35,w)); det=fbm(seed+4,14,7,o=3,g=.6); h=np.clip(.06+.70*ridge*(1-.25*br)+.24*(det-.5)+.10,0,1); t=np.clip(.10+.62*ridge*(1-.18*br)+.30*(det-.5)+.12*vn(seed+7,3,3),0,1); return mul(ramp(t,cols),.66+.42*h),h,.12+.10*ridge
def birch(seed):
    n=fbm(seed,3,9,o=4); c=ramp(.35+.65*n,'b9b4a8 cfcbc0 dedbd2 ebe9e3'); h=.72+.12*n; r=rg(seed)
    for _ in range(26):
        x,y,w,q=r.random()*S,r.random()*S,r.uniform(3,13),r.uniform(.5,1.5); dx=(X-x+S*1.5)%S-S/2; dy=(Y-y+S*1.5)%S-S/2; m=ss(1.15,.6,np.hypot(dx/w,dy/q)); c=mixc(c,[46,42,38],m*.88); h=h-.35*m
    for _ in range(3): x,y=r.random(2)*S; dx=(X-x+S*1.5)%S-S/2; dy=(Y-y+S*1.5)%S-S/2; d=np.hypot(dx/6,dy/4.2)+.25*(n-.5); m=ss(1.1,.7,d); c=mixc(c,ramp(n,'1f1b18 3d352e'),m*.9); h=h-.45*m
    pe=ss(.62,.75,fbm(seed+7,2,12,o=3)); return mixc(c,[196,168,132],pe*.28),np.clip(h,0,1),.30
def rings(seed,cols,bcols,strip=False):
    x,y=X-31.5+(fbm(seed,3,o=3)-.5)*5,Y-31.5+(fbm(seed+1,3,o=3)-.5)*5; rad=(np.abs(x)**3.2+np.abs(y)**3.2)**(1/3.2); an=np.arctan2(y,x); w=rad+1.1*np.sin(an*3+seed)+.8*np.sin(an*7); p=.5+.5*np.cos(w*2*math.pi/3.7); rr=ss(.15,.95,p); g=grain(seed+2); big=vn(seed+4,5,5)
    ck=np.zeros((S,S)); r=rg(seed+3)
    for a in r.random(5)*2*math.pi: ck=np.maximum(ck,(1-ss(.0,.055,np.abs((an-a+3*math.pi)%(2*math.pi)-math.pi)*np.clip(rad/14,.3,2)))*ss(3,9,rad)*ss(27,20,rad))
    t=np.clip(.22+.50*rr+.16*(g-.5)+.24*(big-.5)+.10,0,1); c=mul(ramp(t,cols),1-.5*ck); h=.70+.12*rr-.35*ck; edge=np.maximum(np.abs(X-31.5),np.abs(Y-31.5))+(fbm(seed+6,8,o=2)-.5)*2.2
    if not strip: bk,bh,_=bark(seed+9,bcols); m=ss(26.3,27.3,edge); c=mixc(c,bk*.95,m); h=h*(1-m)+(.25+.75*bh)*m; c=mul(c,1-.35*np.exp(-((edge-26.6)/.9)**2))
    else: c=mul(c,.78+.22*ss(32,29,edge))
    return c,np.clip(h,0,1),.25
def leaves(seed,cols,n=210,size=(7,11),asp=.46,spec=None):
    r=rg(seed); h=np.zeros((S,S)); c=np.zeros((S,S,3)); a=np.zeros((S,S)); T=np.zeros((S,S)); z=np.sort(r.random(n)); C=hx(cols)
    for k in range(n):
        x,y=r.random(2)*S; an=r.random()*2*math.pi; l=r.uniform(*size)/2; dx=(X-x+S*1.5)%S-S/2; dy=(Y-y+S*1.5)%S-S/2; u=(dx*math.cos(an)+dy*math.sin(an))/l; v=(-dx*math.sin(an)+dy*math.cos(an))/(l*asp); m=(np.abs(v)<np.clip(1-u*u,0,1)**.75)&(np.abs(u)<1)
        f=np.clip(.10+.62*z[k]+.16*(r.random()-.5)+.12*u+.10*(1-np.abs(v))-.20*(np.abs(v)<.16),0,1); col=C if not spec or r.random()>spec[1] else hx(spec[0]); cc=ramp(f,col); c[m]=cc[m]; a[m]=1; h[m]=(.18+.72*z[k]+.10*(1-np.abs(v)))[m]
    c[a<.5]=C[0]; return c,np.clip(h,0,1),a
def blades(seed,n,lo,hi,base=0): # upright grass
    r=rg(seed); c=np.zeros((S,S,3)); a=np.zeros((S,S)); c[:]=110
    for k in range(n):
        x=r.uniform(5,59); H=r.uniform(lo,hi); le=r.uniform(-.34,.34); w=r.uniform(1.7,2.6); b=.72+.42*k/n+r.uniform(-.08,.08); s=63.5-Y; f=np.clip(s/H,0,1); cx=x+le*H*f**1.9; hw=w*(1-.55*f**2); m=(np.abs(X-cx)<hw)&(s<H)&(X>0)&(X<63); g=b*(.58+.52*f)*(1.05-.22*(X-cx>0)); c[m]=np.clip(g*150,0,255)[m][:,None]; a[m]=1
    return c,a
# ------------------------------------------------------------------ build
def build():
    s=lambda n,g,**k:save(n,g[0],g[1],g[2] if k.pop('usesm',1) and np.ndim(g[2])<3 else .2,**k)
    for n,sd,co,st in(('stone',1,STONE,2),('deepslate',11,DEEP,3)): c,h,t=rock(sd,co,strat=int(st)); save(n,c,h,.16+.14*t,.38,6)
    c,h,t=rock(12,DEEP,.8); save('deepslate_top',c,h,.18,.38,6); c,h,t=rock(13,'474b46 575b55 676b64 787c74 8a8e85',.4,1); save('tuff',c,h,.15,.4,6); c,h,t=rock(14,'cfcfc9 dadbd6 e4e5e1 eeefec',.35,2); save('calcite',c,h,.3,.35,5); c,h,t=rock(15,'66503f 7a614d 8b705b 9c816b',.5,2); save('dripstone_block',c,h,.2,.45,7)
    c,h,t=rock(16,'1c181f 29252c 36323a 4a464f',.7); save('blackstone',c,h,.28,.45,7); c,h,t=rock(17,'2c2c2c 484848 6a6a6a 8f8f8f',.5,f=9); save('bedrock',c,h,.2,.7,9)
    for n,sd,b,sp in(('andesite',20,'6f7070 7d7e7e 8b8c8b 9a9b99',[((168,168,166),.30),((96,97,98),.25)]),('diorite',21,'a9a9ab bcbcbe cfcfd0 dededf',[((112,112,116),.22),((238,238,240),.30)]),('granite',22,'7d5445 915f4e a56e5a b98672',[((206,164,146),.24),((104,66,56),.24)])):
        g=speck(sd,b,sp); save(n,g[0],g[1],.22,.35,5); p=polished(sd,b,g); save('polished_'+n,p[0],p[1],p[2],.22,5)
    g=rock(16,'1c181f 29252c 36323a 4a464f',.2); p=polished(23,0,g,.55); save('polished_blackstone',p[0],p[1],p[2],.22,5); g=rock(11,DEEP,.2); p=polished(24,0,g,.5); save('polished_deepslate',p[0],p[1],p[2],.22,5); g=rock(25,'8f8f8f 9a9a9a a5a5a5 aeaeae',.05); p=polished(25,0,g,.5); save('smooth_stone',p[0],p[1],p[2],.2,5)
    for n,sd,co,mo in(('cobblestone',30,'62625f 777774 8c8c88 a2a29d b4b4af',0),('mossy_cobblestone',30,'62625f 777774 8c8c88 a2a29d b4b4af',1),('cobbled_deepslate',34,'34343a 434349 525258 646469 757579',0)): c,h,d,m=cobble(sd,co,moss=mo,mort='2c2b28 3f3d38' if n[4]!='l' or 1 else 0); save(n,c,h,.10+.18*d*(1-m),.95,8.5)
    c,h,d,m=cobble(36,'5d5652 7a716b 958a82 b0a69d c4bbb2',9,1.4,'403a35 574f48',rnd=1.4); save('gravel',c,h,.12+.16*d,.85,7)
    for n,sd,co,mo,k in(('stone_bricks',40,STONE,'3b3b39 4e4e4b',{}),('mossy_stone_bricks',40,STONE,'3b3b39 4e4e4b',dict(moss=1)),('cracked_stone_bricks',40,STONE,'3b3b39 4e4e4b',dict(crack=1)),('deepslate_bricks',42,DEEP,'19191c 252529',dict(bh=16)),('deepslate_tiles',43,'232327 303034 3d3d41 4b4b4f','121214 1d1d20',dict(bw=16,bh=16,var=.7)),('polished_blackstone_bricks',44,'25212a 322e38 403b46 514c58','131015 1d1920',dict(bh=16,sm=.45)),('nether_bricks',45,'220f13 2e161b 3b1d23 4a262d','12070a 1c0c10',dict(bw=32,bh=16)),('end_stone_bricks',46,'c5c28c d4d19d e1deae ebe9c0','96935f a9a672',dict(bh=16)),('bricks',47,'75382a 8c4633 a2553f b5684f c67f64','8d8378 a59b8f',dict(bw=32,bh=16,var=.85)),('mud_bricks',48,'6b5442 7d6450 8f745e a0866e','4d3b2e 5e4a3b',dict(bw=32,bh=16)),('quartz_bricks',49,'d9d2c8 e4ded5 ece7e0 f4f1ec','b9b0a4 c7bfb4',dict(bh=16,var=.3,sm=.5))):
        c,h,q=brick(sd,co,mo,**k); save(n,c,h,.08+q,.6,6)
    # ground
    c,h=ground(60,DIRT); save('dirt',c,h,.08,.6,6); dc,dh=c,h; c,h=ground(61,'3f2c1c 523a26 665038 7d6b52',.16); save('coarse_dirt',c,h,.10,.75,7); c,h=ground(62,'8f94a0 989da9 a0a5b0 a8adb8',0,f=4); save('clay',c,.7+.3*h,.45,.2,3)
    h,t=strokes(63,2600,(5,11)); gc=np.repeat((92+118*np.clip(t*1.12,0,1))[...,None],3,2); save('grass_block_top',gc,.15+.85*h,.14+.12*t,.70,4.5,sss=120)
    r=rg(64); L=9+7*fbm(65,8,1,o=3)[0]+r.random(S)*7; sh=np.clip((L[None,:]-Y)/3,0,1); bl=vn(66,64,6)*.6+vn(67,32,4)*.4; ga=(Y<L[None,:]); gt=np.clip(.30+.5*bl+.25*(1-Y/L[None,:]),0,1); side=mul(dc,1-.45*np.exp(-np.clip(Y-L[None,:],0,99)/3.5)*(~ga)); gh=np.where(ga,.72+.28*bl,dh*.78)
    save('grass_block_side',np.where(ga[...,None],ramp(gt,'3d5a24 527a31 6a9640 82ad52'),side),gh,.12,.7,5); save('grass_block_side_overlay',np.repeat((84+122*gt)[...,None],3,2),gh,.14,.7,5,al=ga*1.)
    n=fbm(68,4,o=5,g=.45); sg=grain(69); snow=ramp(.35+.45*n+.2*sg,'d3e0ea e3ecf2 f0f5f8 fbfdfe'); save('snow',snow,.55+.4*n+.05*sg,.35+.2*sg,.4,4,sss=140); sa=(Y<L[None,:]+2); save('grass_block_snow',np.where(sa[...,None],snow*(1-.12*(Y/20))[...,None],side),np.where(sa,.85+.15*n,dh*.78),.3,.7,5)
    c,h=ground(70,'3d2512 54351c 6b4826 83602f',.02); f1,f2,i,dx,dy=voro(71,9); nl=ss(.72,.9,vn(72,40,20)); save('podzol_top',mixc(c,[128,88,42],nl*.5),h,.1,.6,6); save('podzol_side',np.where(ga[...,None],mul(ramp(gt,'432a14 5b3b1d 775229 916a38'),1),side),gh,.1,.7,5)
    c,h=ground(73,'7d6235 8f7341 a0834d b0945c',.07); save('dirt_path_top',c,.4+.5*h,.12,.4,5); save('dirt_path_side',np.where((Y<10+L[None,:]*.2)[...,None],mul(ramp(gt,'7d6235 8f7341 a0834d b0945c'),1),side),np.where(Y<10+L[None,:]*.2,.95,dh*.78),.12,.6,5)
    for n,sd,co in(('sand',80,'c2b07c d2c18e dfd0a1 eadfb6'),('red_sand',81,'994d1c ad5b24 bd682d cd7a3b')):
        w=fbm(sd+1,3,o=3); rip=.5+.5*np.sin((Y*3+X)*2*math.pi/S*3+w*7); g=grain(sd); n2=fbm(sd+2,6,o=4); gc=np.kron(rg(sd+7).random((P,P)),np.ones((S//P,S//P))); c=ramp(.12+.14*rip+.34*n2+.40*gc,co); save(n,c,.70+.10*rip+.08*n2+.12*gc,.20+.25*(gc>.93),.25,2.2)
        b,h,_=rock(sd+3,co,0,4); y=np.minimum(np.abs(Y-14),np.abs(Y-46)); ln=1-ss(.4,2.,y); nm='sandstone' if n=='sand' else 'red_sandstone'; save(nm,mul(b,1-.30*ln),np.clip(h-.4*ln,0,1),.2,.4,5); b,h,_=rock(sd+4,co,.2); p=polished(0,0,(b,h,0),.3); save(nm+'_top',p[0],p[1],p[2],.25,4); save(nm+'_bottom',b,h,.2,.4,5)
    c,h,d,m=cobble(85,'33251d 45332a 584338 6b5548',5,1.6,'1d140f 2c2018'); save('soul_sand',c,h,.1,.7,6); c,h=ground(86,'32241b 433227 544034 675042',.02); save('soul_soil',c,h,.1,.5,5)
    c,h,d,m=cobble(87,'4e1717 672121 803030 9a4241 ae5552',7,1.8,'2c0a0a 3f1111',rnd=1.3); save('netherrack',c,h,.12+.1*d,.85,7); nc,nh=c,h; c,h,d,m=cobble(88,'c0be86 d2d09a e0deae eceac2',6,1.5,'9d9b62 b0ae78',rnd=.6); save('end_stone',c,h,.15,.5,5)
    c,h,t=rock(89,'08060d 110d1a 1d162c 33264d',.5); f1,f2,i,_,_=voro(90,5); fa=rg(91).random(25)[i]; save('obsidian',mul(c,.7+.6*fa),.5+.5*fa*ss(0,2,f2-f1),.80+.1*fa,.3,4,f0=14)
    for n,sd,co in(('packed_ice',92,'7da6ee 8fb4f3 a3c4f8 bdd7fd'),('blue_ice',93,'5f95f0 6fa3f5 82b3fa a0c9ff')): c,h,t=rock(sd,co,1.); save(n,c,.6+.4*h,.86,.2,2.5,sss=150)
    for n in 'side top bottom'.split(): c,h,t=rock(94,'ddd6cd e6e1d9 efebe5 f6f4f0',.1); p=polished(0,0,(c,h,t),.62); save('quartz_block_'+n,p[0],p[1],p[2],.15,4)
    y2=.5+.5*np.cos(X*2*math.pi/8); c,h,t=rock(95,'38383c 47474b 56565a 68686c',.2,0); save('basalt_side',mul(c,.62+.45*y2),np.clip(.2+.6*y2+.2*h,0,1),.2,.7,6); f1,f2,i,_,_=voro(96,5,jit=.5); e=ss(.3,2.6,f2-f1); save('basalt_top',mul(c,.6+.45*e),.15+.75*e,.22,.6,6)
    # woods
    W=dict(oak=('7d5f35 957343 ab8752 bf9b64 cfae78','37291a 4c3a24 614b30 775f3e 8c7350','8c6c3e a78450 bd9962 cfad77'),spruce=('4b331b 5f4325 735331 87643e 98754d','1f150c 2e2013 3f2d1c 523c27 664d34','5b4024 735332 896640 9d7a50'),birch=('a89562 bba872 ccba84 d9c997 e4d7aa','',  'a89562 c0ae78 d2c18c e0d2a1'),jungle=('7b5639 926848 a87a57 bb8d69 ca9e7b','2f2612 453819 5b4b24 726033 89763f','8b6340 a47850 b98c62 cb9f76'),acacia=('82421f 9a522b ae6137 c07346 ce8557','3f3a34 544e47 69625a 7f776e 948c82','8f4a24 aa5a30 c06d3f d08351'),dark_oak=('281a0d 382512 48311a 593e24 6a4c30','1c130a 2a1d10 3a2a19 4b3823 5c4730','35230f 4a3219 5e4224 725331'),mangrove=('521f1e 692a27 7e3631 91443d a0534b','33251a 473526 5b4633 705842 846b52','5c2422 762f2b 8d3e38 a15048'),cherry=('c08a85 d19d98 dfb0aa eac1bb f3d1cb','241318 351e25 472a33 5b3943 6f4a55','c4928c d9aaa3 e8c0b9 f3d3cd'),pale_oak=('c4b9b7 d2c8c5 dfd6d3 e9e2df f2edea','453d3a 5a514d 70665f 877c74 9b9088','c0b5b2 d2c8c4 e0d8d4 ece6e2'),crimson=('4a2036 5d2a45 703654 824463 935473','',''),warped=('1d4a48 276060 317575 3c8a88 4b9d99','',''))
    for k,(n,(p,bk,tp)) in enumerate(W.items()):
        c,h,m=wood(200+k*10,p); save(n+'_planks',c,h,m,.42,6)
        if n=='birch': g=birch(300); save('birch_log',g[0],g[1],g[2],.45,5); bk='55504a 8d877c c9c4b8 e2dfd6'
        elif bk: g=bark(300+k*10,bk,fx=[8,9,0,6,7,9,7,6,8][k]); save(n+'_log',g[0],g[1],g[2],.40,4)
        if tp: g=rings(400+k*10,tp,bk); save(n+'_log_top',g[0],g[1],g[2],.5,6); g=rings(400+k*10,tp,bk,True); save(f'stripped_{n}_log_top',g[0],g[1],g[2],.35,5); g=stripped(500+k*10,tp); save(f'stripped_{n}_log',g[0],g[1],g[2],.3,5)
    G5='3f3f3f 626262 868686 a8a8a8 c8c8c8'
    for k,(n,co,a) in enumerate((('oak',G5,{}),('birch','505050 747474 989898 b8b8b8 d4d4d4',dict(size=(6,9))),('jungle',G5,dict(size=(9,15),n=150)),('acacia',G5,dict(size=(5,9),n=260)),('dark_oak',G5,dict(size=(8,12))),('mangrove',G5,dict(size=(8,13),asp=.36)),('spruce','333333 505050 6e6e6e 8c8c8c a8a8a8',dict(size=(8,13),asp=.17,n=420)),('cherry','a8557c c87a9e e09dbb f1bdd2 fcdce8',dict(size=(5,8),asp=.72,n=290)),('azalea','35461c 4a6024 5f7b2f 77953d 90ad52',dict(size=(7,10),asp=.55)),('pale_oak','4f5750 677067 7f887d 98a095 b1b8ad',{}))): c,h,al=leaves(600+k,co,**a); save(n+'_leaves',c,h,.38,.0,3.5,al=al,sss=160)
    c,h,al=leaves(608,'35461c 4a6024 5f7b2f 77953d 90ad52',size=(7,10),asp=.55,spec=('8a3f8e b45cb5 d583d2 f0b1ea',.16)); save('flowering_azalea_leaves',c,h,.38,.0,3.5,al=al,sss=160)
    for n,sd,k,lo,hi in(('short_grass',620,13,16,48),('tall_grass_bottom',621,17,60,80),('tall_grass_top',622,14,16,56)): c,a=blades(sd,k,lo,hi); save(n,c,np.ones((S,S)),.3,0,0,al=a,sss=160)
    GT=np.array([.60,.77,.36]); q=S//P; msk=OUT['grass_block_side_overlay'][0][...,3]>0; Dc,Dn,Ds=OUT['dirt']; below=np.zeros((P,P),bool)
    for k in(1,2): below|=np.roll(msk,k,0)
    def side(name,top,m,tn=None,sss=0):
        c=Dc[...,:3].astype(float); c=np.where((below&~m)[...,None],c*.72,c); c[m]=top[m]; nn,sp=Dn.copy(),Ds.copy(); nn[m]=(tn if tn is not None else OUT['grass_block_side_overlay'][1])[m]; sp[m]=(60,10,sss,255); OUT[name]=(np.dstack([np.clip(c,0,255).astype(np.uint8),np.full((P,P),255,np.uint8)]),nn,sp)
    side('grass_block_side',OUT['grass_block_side_overlay'][0][...,:3]*GT,msk,sss=120); side('grass_block_snow',OUT['snow'][0][...,:3]*1.,msk|np.roll(msk,1,0),OUT['snow'][1],120); side('podzol_side',OUT['podzol_top'][0][...,:3]*1.,msk); flat=np.mgrid[0:P,0:P][0]<4; side('dirt_path_side',OUT['dirt_path_top'][0][...,:3]*1.,flat)
    # ores
    O=dict(coal=('121212 1e1e1e 303030 4a4a4a',.5,14),iron=('9c7355 bf9271 d8af8f efcfb6',.55,14),copper=('8a4a2c 3f8a6d c06a42 e39468',.55,14),gold=('b8801c e0a92c f8d048 fff09a',.75,231),redstone=('6e0606 a80c0c dc1c1c ff5a4a',.7,20),lapis=('122a78 1c3fa3 2f5cc9 6b92ea',.6,16),emerald=('0b7a34 17a84c 2fd46c 9df7bd',.85,43),diamond=('1f9c96 3bcfc8 74ece6 d2fffb',.9,44))
    for k,(n,(co,sm,f0)) in enumerate(O.items()):
        for host in('','deepslate_'):
            b,h,t=rock(11 if host else 1,DEEP if host else STONE,strat=3 if host else 0); r=rg(700+k); m=np.zeros((S,S)); w=(fbm(710+k,7,o=3)-.5)*7
            for a in range(7): ang=a*2.4+r.random(); q=r.uniform(10,23) if a else 2; x,y=31.5+q*math.cos(ang),31.5+q*math.sin(ang); m=np.maximum(m,ss(1.12,.80,np.hypot(X-x+w,Y-y-w)/r.uniform(4.2,7.4)))
            f1,f2,i,dx,dy=voro(720+k,13); fa=r.random(169)[i]; e=ss(0,1.4,f2-f1); rim=np.clip(blur(m,2)*1.6,0,1)*(1-m); c=mul(b,1-.42*rim); c=mixc(c,mul(ramp(.15+.8*fa,co),.70+.36*e),m); save(f'{host}{n}_ore',c,np.clip(h*.72*(1-m)-.12*rim+m*(.60+.36*fa*e),0,1),.16*(1-m)+sm*m,.55,6.5,f0=np.where(m>.5,f0,10),em=(m*.16*fa if n=='redstone' else None))
    for n,sd,co,sm,f0 in(('nether_gold_ore',730,'c98a1c eab032 ffd54e fff2a0',.75,231),('nether_quartz_ore',731,'b9a99c d6cabf ece4dc ffffff',.7,18)):
        m=ss(.60,.68,fbm(sd,6,o=3)); f1,f2,i,_,_=voro(sd+1,13); fa=rg(sd).random(169)[i]; save(n,mixc(nc,mul(ramp(fa,co),.75+.3*ss(0,1.4,f2-f1)),m),np.clip(nh*.7*(1-m)+m*(.65+.3*fa),0,1),.12*(1-m)+sm*m,.7,6.5,f0=np.where(m>.5,f0,10))
    # metals and gems
    d=np.minimum(np.minimum(X+.5,S-X-.5),np.minimum(Y+.5,S-Y-.5))
    for n,sd,co,f0,sm in(('iron_block',740,'c3c5c8 d2d4d6 dfe1e2 eceded',230,.80),('gold_block',741,'e8b02e f3c544 fbd65c ffe88a',231,.86),('copper_block',742,'b4623f c5724d d4835e e39a77',234,.80),('netherite_block',743,'37332f 443f3b 524c48 625c57',230,.68),('exposed_copper',744,'96705a a37f69 a88f79 8fa08a',14,.45),('weathered_copper',745,'4f8a68 62997a 74a488 8a9f7a',14,.32),('oxidized_copper',746,'3f8f75 4fa184 60b195 7cc4a8',14,.25)):
        br=vn(sd,3,64)*.5+vn(sd+1,8,64)*.5; q=fbm(sd+2,4,o=4); fr=ss(.4,1.8,d)*(1-.85*np.exp(-((d-7.5)/.95)**2)); riv=sum(ss(2.5,1.5,np.hypot(X-a,Y-b)) for a in(4,59) for b in(4,59)); c=mul(ramp(.18+.40*br+.42*q,co),(.62+.40*fr)*(1+.16*riv)); save(n,c,np.clip(.25+.55*fr+.04*br+.25*riv,0,1),np.clip(sm*(.90+.14*br)-.10*q,0,1),.20,4,f0=f0)
    for n,sd,co in(('diamond_block',750,'39c6c0 5fe0da 8ef3ee d8fffc'),('emerald_block',751,'16a34a 2cc765 5be58c b4fccf'),('lapis_block',752,'16348c 2249ad 3563cb 5f8ae4'),('redstone_block',753,'8e0c06 b3140c d6241a f04c3c'),('amethyst_block',754,'5b3f9c 7855c0 9b78da c4a4f2'),('coal_block',755,'0b0b0c 151516 212123 333336')):
        f1,f2,i,dx,dy=voro(sd,6,jit=.75); r=rg(sd+1); g2=(r.random((36,2))-.5)[i]; fa=np.clip(.5+(g2[...,0]*dx+g2[...,1]*dy)/7+.35*(r.random(36)[i]-.5),0,1); e=ss(.1,1.6,f2-f1); fr=ss(.3,2.4,d); c=mul(ramp(fa,co),(.80+.22*e)*(.72+.30*fr)); save(n,c,np.clip(.15+.30*fr+.5*fa*e,0,1),(.88 if sd!=755 else .5)*(.9+.1*e),.32,5,f0=44 if sd in(750,751) else 18)
    f1,f2,i,dx,dy=voro(760,8); fa=rg(761).random(64)[i]; e=ss(.2,2.2,f2-f1); save('glowstone',mul(ramp(.15+.8*fa*(.5+.5*e),'7a4a20 b07c38 e0ae58 ffdf92 fff8d8'),.72+.3*e),.2+.75*fa*e,.4,.6,6,em=np.clip(.25+.75*fa*e,0,1))
    # coloured blocks
    C=dict(white='e9ecec',orange='f07613',magenta='bd44b3',light_blue='3aafd9',yellow='f8c527',lime='70b919',pink='ed8dac',gray='3e4447',light_gray='8e8e86',cyan='158991',purple='792aac',blue='35399d',brown='724728',green='546d1b',red='a12722',black='141519')
    T=dict(white='d1b2a1',orange='a15325',magenta='95586c',light_blue='716c89',yellow='ba8523',lime='677535',pink='a14e4e',gray='392a23',light_gray='876a61',cyan='565b5b',purple='764656',blue='4a3b5b',brown='4d3323',green='4c532a',red='8f3d2e',black='251610')
    fy=np.sin(X*2*math.pi/8+np.pi*(np.floor(Y/4)%2)); yarn=.5+.5*fy*np.cos((Y%4-1.5)*.6); fz=fbm(770,16,o=3,g=.7); wo=np.clip(.50*yarn+.35*fz+.15*grain(771),0,1); cn=fbm(772,5,o=5,g=.6); pt=(voro(773,16)[0]<1.1)*(rg(774).random(256)[voro(773,16)[2]]<.22); te=fbm(775,3,7,o=5,g=.55)
    for n,q in C.items():
        b=hx(q)[0]; save(n+'_wool',mul(np.broadcast_to(b,(S,S,3)),.74+.36*wo),.15+.8*wo,.05,.45,4.5,sss=70); b2=b*np.array([.88,.88,.88]) if n!='white' else np.array([207,213,214.]); save(n+'_concrete',mul(np.broadcast_to(b2,(S,S,3)),(.95+.09*cn)*(1-.12*pt)),.85+.1*cn-.4*pt,.32,.15,3); save(n+'_terracotta',mul(np.broadcast_to(hx(T[n])[0],(S,S,3)),.90+.17*te),.6+.35*te,.2,.25,4)
    save('terracotta',mul(np.broadcast_to(hx('985e44')[0],(S,S,3)),.90+.17*te),.6+.35*te,.2,.25,4)
    st=vn(780,64,5)*.6+vn(781,40,3)*.4; bd=ss(2.6,1.6,np.abs(Y-15.5))+ss(2.6,1.6,np.abs(Y-47.5)); c=mixc(ramp(.05+.9*nz(st),'8a6a12 b08c1c d0ab2c e6c64a f5dd78'),mul(np.broadcast_to([156,52,28],(S,S,3)),.75+.4*vn(782,64,8)),bd); save('hay_block_side',c,np.clip(.35+.5*nz(st)-.18*bd,0,1),.15,.6,6); f1,f2,i,_,_=voro(783,16); e=ss(.2,2,f2-f1); save('hay_block_top',ramp(.2+.6*e*rg(784).random(256)[i]+.2*e,'7a5c10 a8851b caa52a e8ca54'),.2+.7*e,.15,.6,6)
    pl=wood(200,W['oak'][0]); c,h,m=[a.copy() for a in pl]; r=rg(790)
    for y0 in(4,36):
        x=4; c[y0:y0+24,4:60]=[34,22,12]; h[y0:y0+24,4:60]=.05
        while x<58:
            w=min(int(r.integers(4,8)),60-x); H=int(r.integers(17,24)); co=hx('8f2f27 2f5a8a 3b7a3c a8842c 6a3b83 7d5a34 2c6f72 b0a48c')[r.integers(8)]*r.uniform(.8,1.1); u=(np.arange(w)+.5)/w; sh=.62+.5*np.sin(u*math.pi); ys=slice(y0+24-H,y0+24); c[ys,x:x+w]=(co[None,None,:]*sh[None,:,None]); h[ys,x:x+w]=(.35+.4*np.sin(u*math.pi))[None]
            if w>4:
                for q in(3,H-5): c[y0+24-H+q:y0+24-H+q+2,x+1:x+w-1]=np.array([222,184,92])*sh[1:-1][None,:,None]
            x+=w
    save('bookshelf',c,h,m*.9,.8,6)
def write():
    import shutil; shutil.rmtree(R,ignore_errors=True); os.makedirs(A)
    for n,(c,nn,sp) in OUT.items(): im=Image.fromarray(c); (im if (c[...,3]<255).any() else im.convert('RGB')).save(A+n+'.png',optimize=True); Image.fromarray(nn).save(A+n+'_n.png',optimize=True); Image.fromarray(sp).save(A+n+'_s.png',optimize=True)
    Image.fromarray(OUT['grass_block_side'][0]).convert('RGB').resize((128,128),0).save(R+'pack.png')
    json.dump({'pack':{'description':'Eclipse Textures: sharper vanilla-style blocks with depth and shine','pack_format':34,'supported_formats':{'min_inclusive':15,'max_inclusive':999},'min_format':15,'max_format':999}},open(R+'pack.mcmeta','w'),indent=2)
def sheet(p,names,cols=12,z=2.5):
    z=int(z*2)/2
    I=Image.new('RGB',(int(cols*(S*z+6)),int((-(-len(names)//cols))*(S*z+6))),(40,44,52))
    for k,n in enumerate(names):
        c=OUT[n][0].astype(float); t=np.array([.57,.74,.35]) if n in TINT else 1; im=Image.fromarray(np.dstack([np.clip(c[...,:3]*t,0,255).astype(np.uint8),OUT[n][0][...,3]])); im=im.resize((int(S*z),)*2,0); I.paste(im,(int(k%cols*(S*z+6)+3),int(k//cols*(S*z+6)+3)),im)
    I.save(p)
TINT={'grass_block_top','grass_block_side_overlay','short_grass','tall_grass_bottom','tall_grass_top'}|{w+'_leaves' for w in 'oak spruce birch jungle acacia dark_oak mangrove'.split()}
if __name__=='__main__':
    import time; t=time.time(); build(); print(len(OUT),'blocks',round(time.time()-t,1),'s'); write(); n=[k for k in OUT if not(k.endswith(('_wool','_concrete','_terracotta')) and not k.startswith(('white','red')))]
    sheet('out/_hd1.png',n[:60]); sheet('out/_hd2.png',n[60:]); print(len(n))
