import numpy as np, sys, time
from numba import njit
import tex
I=tex.IDX
NX,NY,NZ=512,192,512; SEA=62
# block table: name, (top,side,bottom), kind, entity id, tint(0 none 1 grass 2 foliage 3 birch 4 spruce 5 water), light
K_AIR,K_SOLID,K_LEAF,K_CROSS,K_WATER,K_GLASS,K_MODEL=range(7)
B={}; tab=[]
def blk(n,t,kind=K_SOLID,eid=10000,tint=0,light=0):
    t=(t,)*3 if isinstance(t,str) else t; B[n]=len(tab); tab.append([I[t[0]],I[t[1]],I[t[2]],kind,eid,tint,light])
blk('air','stone',K_AIR); blk('grass',('grass_top','grass_side','dirt'),tint=1); blk('dirt','dirt'); blk('stone','stone'); blk('cobble','cobble'); blk('mossy','mossy'); blk('gravel','gravel'); blk('sand','sand',eid=10032)
blk('snow','snow',eid=10033); blk('snowgrass',('snow','snow_side','dirt'),eid=10033); blk('stone_bricks','stone_bricks',eid=10034); blk('bricks','bricks')
blk('oak_log',('oak_log_top','oak_log','oak_log_top')); blk('birch_log',('birch_log_top','birch_log','birch_log_top')); blk('spruce_log',('oak_log_top','spruce_log','oak_log_top')); blk('cherry_log',('oak_log_top','cherry_log','oak_log_top'))
blk('oak_planks','oak_planks'); blk('spruce_planks','spruce_planks'); blk('dark_planks','dark_planks')
blk('oak_leaves','oak_leaves',K_LEAF,10004,2); blk('birch_leaves','birch_leaves',K_LEAF,10004,3); blk('spruce_leaves','spruce_leaves',K_LEAF,10004,4); blk('cherry_leaves','cherry_leaves',K_LEAF,10004)
blk('short_grass','short_grass',K_CROSS,10001,1); blk('tall_bottom','tall_bottom',K_CROSS,10002,1); blk('tall_top','tall_top',K_CROSS,10003,1)
for f in ('poppy','dandelion','cornflower','allium','daisy','tulip'): blk(f,f,K_CROSS,10001)
blk('cane','cane',K_CROSS,10009); blk('water','water',K_WATER,10010,5); blk('glass','glass',K_GLASS,10012); 
for c in ('red','blue','yellow','green'): blk('glass_'+c,'glass_'+c,K_GLASS,10012)
blk('glowstone','glowstone',eid=10022,light=15); blk('lava','lava',eid=10020,light=15); blk('torch','torch',K_MODEL,10021,light=14); blk('lantern','lantern',K_MODEL,10023,light=15)
blk('iron_block','iron_block',eid=10030); blk('gold_block','gold_block',eid=10030); blk('diamond_block','diamond_block',eid=10031)
for w in ('wool_white','wool_red','wool_blue','terracotta','hay','pumpkin','deepslate'): blk(w,w)
blk('amethyst','amethyst',eid=10031,light=3); blk('jack',('pumpkin','jack','pumpkin'),eid=10023,light=15); blk('obsidian','obsidian',eid=10034); blk('door','door',K_MODEL)
blk('fence','spruce_planks',K_MODEL); blk('slab','spruce_planks',K_MODEL); blk('stair_e','spruce_planks',K_MODEL); blk('stair_w','spruce_planks',K_MODEL); blk('stair_n','spruce_planks',K_MODEL); blk('stair_s','spruce_planks',K_MODEL); blk('lily','lily',K_MODEL,10007); blk('pane','glass',K_MODEL,10012)
blk('netherrack','netherrack'); blk('endstone','endstone')
TAB=np.array(tab,np.int32); KIND=TAB[:,3]
MODELS={'torch':[(7,0,7,9,10,9)],'lantern':[(5,0,5,11,7,11),(6,7,6,10,9,10)],'fence':[(6,0,6,10,16,10)],'slab':[(0,0,0,16,8,16)],
 'stair_e':[(0,0,0,16,8,16),(8,8,0,16,16,16)],'stair_w':[(0,0,0,16,8,16),(0,8,0,8,16,16)],'stair_n':[(0,0,0,16,8,16),(0,8,0,16,16,8)],'stair_s':[(0,0,0,16,8,16),(0,8,8,16,16,16)],
 'door':[(0,0,0,16,16,3)],'lily':[(0,0.2,0,16,0.3,16)],'pane':[(0,0,7,16,16,9)]}

def fbm(seed,X,Z,scale,oct=5,ridge=False,gain=.5):
    r=np.random.default_rng(seed); out=np.zeros(X.shape); a=1; tot=0
    for o in range(oct):
        n=256; ang=r.random((n,n))*2*np.pi; gx,gz=np.cos(ang),np.sin(ang); ox,oz=r.random(2)*100
        x=X/scale*2**o+ox; z=Z/scale*2**o+oz; xi=np.floor(x).astype(int); zi=np.floor(z).astype(int); fx=x-xi; fz=z-zi
        u=fx**3*(fx*(fx*6-15)+10); v=fz**3*(fz*(fz*6-15)+10)
        def gr(i,j): 
            a_,b_=(xi+i)%n,(zi+j)%n; return gx[a_,b_]*(fx-i)+gz[a_,b_]*(fz-j)
        q=(gr(0,0)*(1-u)+gr(1,0)*u)*(1-v)+(gr(0,1)*(1-u)+gr(1,1)*u)*v
        q=q*1.5
        out+=a*((1-abs(q)*2) if ridge else q); tot+=a; a*=gain
    return out/tot
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

def build():
    X,Z=np.meshgrid(np.arange(NX,dtype=float),np.arange(NZ,dtype=float),indexing='ij')
    wx=X+fbm(1,X,Z,70,3)*34; wz=Z+fbm(2,X,Z,70,3)*34
    cx,cz=230,256
    hills=fbm(3,wx,wz,90,5)*13+5.5
    ridg=np.clip(fbm(4,wx,wz,130,6,True),0,1)
    # mountains north (z small) and south-west flank, plus east
    mN=ss(165,40,wz+fbm(5,X,Z,60,3)*30); mS=ss(390,480,wz)*.55; mE=ss(400,505,wx)*.75
    mt=np.maximum(np.maximum(mN,mS),mE)*ss(20,140,wx+60*mE)
    H=SEA+hills+mt*(18+ridg**2.0*112)
    # lake + water opening west
    dl=np.hypot((wx-cx)/92,(wz-cz)/60); bay=ss(210,90,wx)*ss(84,30,abs(wz-262))
    lake=np.maximum(ss(1.18,.72,dl),bay)
    bed=SEA-9-3*fbm(6,X,Z,30,3)
    H=H*(1-lake)+bed*lake
    # flatten building area (east shore)
    pad=ss(26,14,np.hypot(X-334,Z-236)); H=H*(1-pad)+(SEA+2.2)*pad
    H=np.clip(np.round(H),30,NY-30).astype(int)
    W=np.zeros((NX,NY,NZ),np.uint8); ys=np.arange(NY)[None,:,None]
    h3=H[:,None,:]
    W[:]=np.where(ys<h3-3,B['stone'],np.where(ys<h3,B['dirt'],0))
    gx=np.abs(np.gradient(H.astype(float))[0])+np.abs(np.gradient(H.astype(float))[1])
    n=fbm(7,X,Z,24,3); r=np.random.default_rng(5)
    top=np.full((NX,NZ),B['grass'],np.uint8)
    top[(gx>1.6)]=B['stone']; top[(gx>1.6)&(n>.18)]=B['gravel']
    beach=(H<=SEA+1+(n>.1)); top[beach]=B['sand']; top[(H<SEA-3)]=B['gravel']; top[(H<SEA-1)&(n>.05)]=B['sand']; 
    snowl=118+n*22; top[(H>snowl)&(gx<=2.6)]=B['snow']; top[(H>snowl-9)&(H<=snowl)&(gx<=1.6)]=B['snowgrass']; top[(H>100+n*14)&(H<=snowl-9)&(gx>1.0)]=B['stone']
    ii,kk=np.meshgrid(np.arange(NX),np.arange(NZ),indexing='ij')
    W[ii,H,kk]=top
    for d in (1,2): 
        m=(top==B['sand'])|(top==B['gravel'])|(top==B['stone'])|(top==B['snow'])
        W[ii[m],H[m]-d,kk[m]]=np.where(top[m]==B['snow'],B['snow'],top[m])
    wat=(ys<=SEA-0)&(ys>h3); W[wat]=B['water']
    # caves pocket for emissive test: small amethyst grotto in the north cliff
    def put(x,y,z,b,force=False):
        if 0<=x<NX and 0<=y<NY and 0<=z<NZ and (force or W[x,y,z]==0 or KIND[W[x,y,z]] in (K_CROSS,)): W[x,y,z]=b if isinstance(b,(int,np.integer)) else B[b]
    def blob(x,y,z,rx,ry,leaf,rr,keep=.86):
        for a in range(-int(rx)-1,int(rx)+2):
            for b in range(-int(ry)-1,int(ry)+2):
                for c in range(-int(rx)-1,int(rx)+2):
                    d=(a/rx)**2+(b/ry)**2+(c/rx)**2
                    if d<1 and (d<.62 or rr.random()<keep): put(x+a,y+b,z+c,leaf)
    def oak(x,z,rr,big=False):
        y=H[x,z]+1; t=rr.integers(4,7) if not big else rr.integers(8,12)
        for i in range(t): put(x,y+i,z,'oak_log',True)
        if not big: blob(x,y+t-1,z,2.7+rr.random()*.5,2.5,'oak_leaves',rr)
        else:
            blob(x,y+t,z,4.2,3.2,'oak_leaves',rr)
            for _ in range(5):
                an=rr.random()*6.28; q=rr.uniform(2.5,4.2); px,pz=int(round(x+np.cos(an)*q)),int(round(z+np.sin(an)*q)); py=y+t-rr.integers(0,4)
                for s in np.linspace(0,1,6): put(int(round(x+(px-x)*s)),int(round(y+t-4+(py-y-t+4)*s)),int(round(z+(pz-z)*s)),'oak_log',True)
                blob(px,py+1,pz,2.9,2.1,'oak_leaves',rr)
    def birch(x,z,rr):
        y=H[x,z]+1; t=rr.integers(6,9)
        for i in range(t): put(x,y+i,z,'birch_log',True)
        blob(x,y+t-1,z,2.5,3.1,'birch_leaves',rr)
    def spruce(x,z,rr):
        y=H[x,z]+1; t=rr.integers(8,17)
        for i in range(t): put(x,y+i,z,'spruce_log',True)
        R=1.0; j=t+1
        while j>2:
            f=(t+1-j); rad=min(1+f*.32,4.4)*(1 if f%2 else .62)
            for a in range(-5,6):
                for c in range(-5,6):
                    if np.hypot(a,c)<rad+.25*rr.random(): put(x+a,y+j-1,z+c,'spruce_leaves')
            j-=1
        put(x,y+t+1,z,'spruce_leaves')
    def cherry(x,z,rr):
        y=H[x,z]+1; t=rr.integers(4,6)
        for i in range(t): put(x,y+i,z,'cherry_log',True)
        for s in range(3):
            an=rr.random()*6.28+s*2.1; q=rr.uniform(3,4.6); px,pz=int(round(x+np.cos(an)*q)),int(round(z+np.sin(an)*q))
            for u in np.linspace(0,1,7): put(int(round(x+(px-x)*u)),int(round(y+t-1+u*2.6)),int(round(z+(pz-z)*u)),'cherry_log',True)
            blob(px,y+t+3,pz,3.6,2.1,'cherry_leaves',rr,.8)
        blob(x,y+t+4,z,4,2.3,'cherry_leaves',rr,.8)
    rr=np.random.default_rng(11); forest=fbm(8,X,Z,75,3); occ=np.zeros((NX,NZ),bool)
    grass=(top==B['grass'])|(top==B['snowgrass'])
    cand=np.argwhere(grass); rr.shuffle(cand); cnt=0
    padd=np.hypot(X-334,Z-238)
    for x,z in cand:
        if not(8<x<NX-8 and 8<z<NZ-8) or padd[x,z]<17: continue
        cherryzone=np.hypot(x-318,z-196)<24
        p=ss(-.02,.28,forest[x,z])*.030+.0016
        hi=H[x,z]>84 or z<120
        if hi: p=ss(-.12,.2,forest[x,z])*.05*ss(125,100,H[x,z])
        if cherryzone: p=.016
        if rr.random()>p: continue
        s=3 if not cherryzone else 5
        if occ[x-s:x+s+1,z-s:z+s+1].any(): continue
        occ[x,z]=True; cnt+=1
        if cherryzone: cherry(x,z,rr)
        elif hi: spruce(x,z,rr)
        else:
            q=rr.random(); 
            if n[x,z]>.12: birch(x,z,rr)
            elif q<.16: oak(x,z,rr,True)
            else: oak(x,z,rr)
    # plants
    dens=fbm(9,X,Z,18,3); fl=fbm(10,X,Z,34,2); fk=['poppy','dandelion','cornflower','allium','daisy','tulip']
    ft=(ss(-.5,.5,fbm(12,X,Z,60,2))*5.99).astype(int); q=rr.random((NX,NZ)); q2=rr.random((NX,NZ))
    for x,z in np.argwhere(top==B['grass']):
        y=H[x,z]+1
        if W[x,y,z]!=0 or W[x,H[x,z],z]!=B['grass']: continue
        if q2[x,z]<ss(.12,.5,fl[x,z])*.45+.012: W[x,y,z]=B[fk[(ft[x,z]+(rr.random()<.25))%6]]
        elif q[x,z]<.34+.5*dens[x,z]:
            if q2[x,z]>.86: W[x,y,z]=B['tall_bottom']; put(x,y+1,z,'tall_top')
            else: W[x,y,z]=B['short_grass']
    for x,z in np.argwhere((H==SEA)|(H==SEA-1)):
        if 1<x<NX-2 and 1<z<NZ-2 and rr.random()<.05 and dens[x,z]>.12 and H[x,z]==SEA:
            for i in range(rr.integers(2,5)): put(x,SEA+1+i,z,'cane')
    for x,z in np.argwhere((H<SEA-1)&(H>SEA-6)):
        if rr.random()<.035 and dens[x,z]>.05: put(x,SEA+1,z,'lily')
    cottage(W,put,H); 
    return W,H
def cottage(W,put,H):
    b0=SEA+3; x0,x1,z0,z1=328,340,230,238
    G=SEA+2
    for x in range(316,352):
        for z in range(218,254):
            if np.hypot(x-334,z-236)<17:
                for y in range(G+1,G+16):
                    if KIND[W[x,y,z]]!=K_AIR and W[x,y,z]<B['short_grass']: W[x,y,z]=0
                if W[x,G,z] in (B['water'],0): W[x,G,z]=B['grass']
    for x in range(x0,x1+1):
        for z in range(z0,z1+1):
            for y in range(b0,b0+4): W[x,y,z]=0
            W[x,G,z]=B['cobble']; edge=x in(x0,x1) or z in(z0,z1); corner=x in(x0,x1) and z in(z0,z1)
            if edge:
                for y in range(b0,b0+4): W[x,y,z]=B['oak_log'] if corner or (x==334 and z in (z0,z1)) else (B['cobble'] if y==b0 else B['oak_planks'])
    for (x,z) in ((330,z0),(332,z0),(336,z0),(338,z0),(330,z1),(332,z1),(338,z1),(336,z1)):
        W[x,b0+1,z]=B['glass']; W[x,b0+2,z]=B['glass'] 
    for z in (232,233,235,236):
        W[x1,b0+1,z]=B['glass']; W[x1,b0+2,z]=B['glass']
    for z in (232,236): W[x0,b0+1,z]=B['glass']; W[x0,b0+2,z]=B['glass']
    for y in (b0,b0+1): W[x0,y,234]=0
    W[334,b0+3,234]=B['lantern']; W[331,b0,232]=B['glowstone']; W[337,b0,236]=B['jack']
    # gable roof along x
    for k in range(6):
        y=b0+4+k; zl,zr=z0-1+k,z1+1-k
        for x in range(x0-1,x1+2):
            if zl<zr: W[x,y,zl]=B['stair_s']; W[x,y,zr]=B['stair_n']
            else: W[x,y,zl]=B['slab']
            if x in (x0,x1):
                for z in range(zl+1,zr): W[x,y,z]=B['oak_planks']
    W[x0,b0+6,234]=B['glass']; W[x1,b0+6,234]=B['glass']
    for y in range(b0,b0+11): W[338,y,z0-1]=B['bricks'];
    # porch + dock west into the lake
    for x in range(286,328):
        for z in (233,234,235):
            if x>318:
                W[x,G,z]=B['gravel'] if (x*7+z*3)%5 else B['cobble']
                for y in range(G+1,G+4): 
                    W[x,y,z]=0
            else:
                for y in range(SEA+1,SEA+5): W[x,y,z]=0
                W[x,SEA+2,z]=B['slab']
                if x%5==0 and z!=234:
                    y=SEA+1
                    while y>30 and KIND[W[x,y,z]] in (K_WATER,K_AIR): W[x,y,z]=B['spruce_log']; y-=1
    for x in (290,300,310,318):
        for z in (232,236):
            y=SEA+1
            while y>30 and KIND[W[x,y,z]] in (K_WATER,K_AIR,K_CROSS): W[x,y,z]=B['spruce_log']; y-=1
            W[x,SEA+2,z]=B['spruce_log']; W[x,SEA+3,z]=B['fence']; W[x,SEA+4,z]=B['lantern']
    for (x,z) in ((324,231),(324,237)): W[x,b0,z]=B['fence']; W[x,b0+1,z]=B['fence']; W[x,b0+2,z]=B['lantern']
    for x,z in ((327,231),(327,237)): W[x,b0,z]=B['hay']
    W[322,b0,240]=B['jack']; W[342,b0,228]=B['hay']; W[343,b0,228]=B['hay']; W[342,b0+1,228]=B['hay']
    # material plinths for reflection tests
    for i,m in enumerate(('iron_block','gold_block','diamond_block','amethyst','obsidian','stone_bricks')): W[344,b0,231+2*i]=B[m]
    for i,m in enumerate(('glass_red','glass_yellow','glass_green','glass_blue')): W[334+2*i,b0,246]=B[m]; W[334+2*i,b0+1,246]=B[m]

@njit(cache=True)
def light(W,KIND,LV):
    nx,ny,nz=W.shape; sky=np.zeros(W.shape,np.uint8); blk=np.zeros(W.shape,np.uint8)
    cap=nx*nz*200; qx=np.empty(cap,np.int32); 
    op=np.zeros(256,np.uint8)
    for i in range(len(KIND)): op[i]=15 if KIND[i]==1 else (1 if KIND[i] in (2,4) else 0)
    def_dirs=((1,0,0),(-1,0,0),(0,0,1),(0,0,-1),(0,1,0),(0,-1,0))
    h=0;t=0
    for x in range(nx):
        for z in range(nz):
            l=15
            for y in range(ny-1,-1,-1):
                o=op[W[x,y,z]]
                if o==15: break
                l=max(0,l-o); 
                if l==0: break
                sky[x,y,z]=l
    for x in range(nx):
        for z in range(nz):
            for y in range(ny):
                l=sky[x,y,z]
                if l>1:
                    for d in def_dirs[:4]:
                        a,c=x+d[0],z+d[2]
                        if 0<=a<nx and 0<=c<nz and sky[a,y,c]+1<l and op[W[a,y,c]]<15:
                            qx[t]=(x*ny+y)*nz+z; t+=1; break
    for ph in range(2):
        arr=sky if ph==0 else blk
        if ph==1:
            h=0;t=0
            for x in range(nx):
                for y in range(ny):
                    for z in range(nz):
                        if LV[W[x,y,z]]>0: blk[x,y,z]=LV[W[x,y,z]]; qx[t]=(x*ny+y)*nz+z; t+=1
        while h<t:
            k=qx[h]; h+=1; z=k%nz; y=(k//nz)%ny; x=k//(nz*ny); l=arr[x,y,z]
            for d in def_dirs:
                a,b,c=x+d[0],y+d[1],z+d[2]
                if 0<=a<nx and 0<=b<ny and 0<=c<nz:
                    o=op[W[a,b,c]]
                    if o==15: continue
                    n=int(l)-max(1,int(o))
                    if n>arr[a,b,c]:
                        arr[a,b,c]=n
                        if t<cap: qx[t]=(a*ny+b)*nz+c; t+=1
    return sky,blk

FACES=np.array([ # normal, origin corner, u axis, v axis ; corner order CCW from outside: (0,0)(1,0)(1,1)(0,1)
 [0,1,0, 0,1,1, 1,0,0, 0,0,-1],[0,-1,0, 0,0,0, 1,0,0, 0,0,1],
 [1,0,0, 1,0,1, 0,0,-1, 0,1,0],[-1,0,0, 0,0,0, 0,0,1, 0,1,0],
 [0,0,1, 0,0,1, 1,0,0, 0,1,0],[0,0,-1, 1,0,0, -1,0,0, 0,1,0]],np.int32)
VT=np.dtype([('pos','f4',3),('uv','f4',2),('mid','f4',2),('tan','f4',4),('nrm','f4',3),('col','u1',4),('lm','i2',2),('ent','i2',4),('midb','i1',4)])

@njit(cache=True)
def mesh(W,TAB,KIND,sky,blk,FACES,tint,x0,x1,z0,z1,pos,uv,mid,tan,nrm,col,lm,ent,midb,pas,emit):
    """pas 0 = solid+cutout, 1 = translucent"""
    nx,ny,nz=W.shape; n=0; T=1/32.
    AO=(1.,.8,.6,.4)
    for x in range(x0,x1):
        for z in range(z0,z1):
            for y in range(1,ny-1):
                b=W[x,y,z]
                if b==0: continue
                k=KIND[b]
                if k==6: continue
                if (k==4 or k==5)!=(pas==1): continue
                ti=TAB[b,5]; cr=cg=cb=1.
                if ti>0: cr,cg,cb=tint[x,z,ti-1,0],tint[x,z,ti-1,1],tint[x,z,ti-1,2]
                if k==3:
                    if emit:
                        t=TAB[b,1]; u0=(t%32)*T; v0=(t//32)*T; h=((x*73856093)^(z*19349663))&0xffff; ox=((h&15)/15.-.5)*.5; oz=(((h>>4)&15)/15.-.5)*.5
                        for q in range(4):
                            a=.146; c=.854
                            if q==0: p=((a,0.,a),(c,0.,c),(c,1.,c),(a,1.,a)); N=(.707,0.,-.707)
                            elif q==1: p=((c,0.,c),(a,0.,a),(a,1.,a),(c,1.,c)); N=(-.707,0.,.707)
                            elif q==2: p=((a,0.,c),(c,0.,a),(c,1.,a),(a,1.,c)); N=(-.707,0.,-.707)
                            else: p=((c,0.,a),(a,0.,c),(a,1.,c),(c,1.,a)); N=(.707,0.,.707)
                            for i in range(4):
                                j=n*4+i; pos[j,0]=x+p[i][0]+ox; pos[j,1]=y+p[i][1]; pos[j,2]=z+p[i][2]+oz
                                uv[j,0]=u0+(1 if i in(1,2) else 0)*T; uv[j,1]=v0+(0 if i>=2 else 1)*T; mid[j,0]=u0+T/2; mid[j,1]=v0+T/2
                                nrm[j,0],nrm[j,1],nrm[j,2]=0.,1.,0.
                                tan[j,0]=p[1][0]-p[0][0]; tan[j,1]=0; tan[j,2]=p[1][2]-p[0][2]; tan[j,3]=1
                                col[j,0]=int(cr*255);col[j,1]=int(cg*255);col[j,2]=int(cb*255);col[j,3]=255
                                lm[j,0]=blk[x,y,z]*16; lm[j,1]=sky[x,y,z]*16; ent[j,0]=TAB[b,4]
                                midb[j,0]=int(((.5-p[i][0])-ox)*64); midb[j,1]=int((.5-p[i][1])*64); midb[j,2]=int(((.5-p[i][2])-oz)*64)
                            n+=1
                    else: n+=4
                    continue
                for f in range(6):
                    F=FACES[f]; a,bb,c=x+F[0],y+F[1],z+F[2]
                    if not(0<=a<nx and 0<=c<nz): continue
                    o=W[a,bb,c]; ok=KIND[o]
                    if ok==1: continue
                    if k==2 and ok==2:
                        # leaf-leaf: keep if either is exposed to air
                        ex=False
                        for d in range(6):
                            G=FACES[d]
                            if 0<=a+G[0]<nx and 0<=c+G[2]<nz and KIND[W[a+G[0],bb+G[1],c+G[2]]] in (0,3,6): ex=True
                        if not ex or ((x+y+z+f)&1): continue
                    if k==4 and (ok==4 or (ok==1)): continue
                    if k==5 and ok==5: continue
                    if emit:
                        t=TAB[b,0 if f==0 else (2 if f==1 else 1)]; u0=(t%32)*T; v0=(t//32)*T
                        aos=[0.,0.,0.,0.]
                        r,g_,b_=cr,cg,cb
                        if ti==1 and f!=0: r=g_=b_=1.
                        if ti==1 and f>1:
                            r=.62+.4*cr; g_=.55+.45*cg; b_=.75+.25*cb
                        for i in range(4):
                            cu=1 if i in(1,2) else 0; cv=1 if i>=2 else 0
                            du=1 if cu else -1; dv=1 if cv else -1
                            s=0;bl=0;cn=0;oc=0
                            occ=[False]*4
                            for w in range(4):
                                pu=du if (w&1) else 0; pv=dv if (w&2) else 0
                                A=a+F[6]*pu+F[9]*pv; BB=bb+F[7]*pu+F[10]*pv; C=c+F[8]*pu+F[11]*pv
                                if w==3 and occ[1] and occ[2]: oc+=1; continue
                                if not(0<=A<nx and 0<=BB<ny and 0<=C<nz): s+=15; cn+=1; continue
                                kk=KIND[W[A,BB,C]]
                                if kk==1 or (kk==2 and k!=2): oc+=1; occ[w]=True
                                if kk!=1: s+=sky[A,BB,C]; bl+=blk[A,BB,C]; cn+=1
                            cn=max(cn,1); ao=AO[min(oc,3)]
                            if k==4 or k==5: ao=1.
                            if TAB[b,6]>10: ao=1.
                            aos[i]=ao; j=n*4+i
                            py=0.
                            if k==4 and KIND[W[x,y+1,z]]!=4: py=-.111 if (F[4]+F[7]*cu+F[10]*cv)==1 else 0.
                            pos[j,0]=x+F[3]+F[6]*cu+F[9]*cv; pos[j,1]=y+F[4]+F[7]*cu+F[10]*cv+py; pos[j,2]=z+F[5]+F[8]*cu+F[11]*cv
                            uv[j,0]=u0+cu*T; uv[j,1]=v0+(1-cv)*T; mid[j,0]=u0+T/2; mid[j,1]=v0+T/2
                            nrm[j,0]=F[0];nrm[j,1]=F[1];nrm[j,2]=F[2]; tan[j,0]=F[6];tan[j,1]=F[7];tan[j,2]=F[8];tan[j,3]=1
                            col[j,0]=min(255,int(r*255));col[j,1]=min(255,int(g_*255));col[j,2]=min(255,int(b_*255));col[j,3]=int(ao*255)
                            lm[j,0]=int(bl*16/cn); lm[j,1]=int(s*16/cn); ent[j,0]=TAB[b,4]
                            midb[j,0]=int((.5-(F[3]+F[6]*cu+F[9]*cv))*64); midb[j,1]=int((.5-(F[4]+F[7]*cu+F[10]*cv))*64); midb[j,2]=int((.5-(F[5]+F[8]*cu+F[11]*cv))*64)
                        if aos[0]+aos[2]<aos[1]+aos[3]: # flip diagonal
                            for arr in (pos,uv,mid,tan,nrm):
                                tmp=arr[n*4].copy()
                                for i in range(3): arr[n*4+i]=arr[n*4+i+1]
                                arr[n*4+3]=tmp
                            t4=col[n*4].copy()
                            for i in range(3): col[n*4+i]=col[n*4+i+1]
                            col[n*4+3]=t4
                            t4b=lm[n*4].copy()
                            for i in range(3): lm[n*4+i]=lm[n*4+i+1]
                            lm[n*4+3]=t4b
                            t4c=midb[n*4].copy()
                            for i in range(3): midb[n*4+i]=midb[n*4+i+1]
                            midb[n*4+3]=t4c
                    n+=1
    return n

def box_quads(boxes,tile,uvfull=False):
    out=[]
    for (a,b,c,d,e,f) in boxes:
        lo=np.array([a,b,c])/16; hi=np.array([d,e,f])/16
        for F in FACES:
            n=F[:3]; o=F[3:6]; U=F[6:9]; V=F[9:12]; P=[]
            for cu,cv in ((0,0),(1,0),(1,1),(0,1)):
                q=o+U*cu+V*cv; P.append(lo+(hi-lo)*q)
            P=np.array(P); u=P@np.abs(U); v=P@np.abs(V)
            if (U<0).any(): u=1-u
            if abs(V[1])>0: v=1-v
            out.append((P,np.stack([u,v],1),n,U))
    return out
def models(W,sky,blk):
    V=[[],[]]
    for name,bx in MODELS.items():
        b=B[name]; qs=box_quads(bx,None); t=TAB[b,0]; p=1 if name=='pane' else 0
        locs=np.argwhere(W==b)
        for L in locs:
            x,y,z=L; s=max(sky[x,y,z],sky[x,min(y+1,NY-1),z]); l=blk[x,y,z]
            arr=np.zeros(4*len(qs),VT)
            for i,(P,uv,n,U) in enumerate(qs):
                a=arr[i*4:i*4+4]; a['pos']=P+L; a['uv']=((np.array([t%32,t//32])+np.clip(uv,.001,.999))/32); a['mid']=(np.array([t%32,t//32])+.5)/32
                a['nrm']=n; a['tan'][:,:3]=U; a['tan'][:,3]=1; a['col']=255; a['lm']=[l*16,s*16]; a['ent'][:,0]=TAB[b,4]; a['midb'][:,:3]=(.5-P)*63
                if n[1]<0: a['col'][:,3]=150
            V[p].append(arr)
    return [np.concatenate(v) if v else np.zeros(0,VT) for v in V]
def entity(kind,x,y,z,yaw,L=(0,15)):
    parts={'cow':[('fur2',(-6,12,-9,6,22,9)),('head',(-4,14,-15,4,22,-9)),('leg',(-6,0,-8,-2,12,-4)),('leg',(2,0,-8,6,12,-4)),('leg',(-6,0,5,-2,12,9)),('leg',(2,0,5,6,12,9))],
           'sheep':[('fur',(-6,11,-9,6,23,8)),('head',(-3,16,-15,3,22,-8)),('leg',(-5,0,-7,-2,11,-4)),('leg',(2,0,-7,5,11,-4)),('leg',(-5,0,4,-2,11,7)),('leg',(2,0,4,5,11,7))]}[kind]
    out=[]; c,s=np.cos(yaw),np.sin(yaw); R=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    for n,b in parts:
        t=I[{'fur':'fur','fur2':'spruce_planks','head':'skin','leg':'skin'}[n]]; tint=(255,255,255)
        if kind=='cow': t=I['fur']; tint=(118,84,62) if n!='head' else (128,96,74)
        for P,uv,nn,U in box_quads([b],None):
            a=np.zeros(4,VT); a['pos']=(P@R.T)+[x,y,z]; tt=I['face'] if n=='head' and nn[2]==-1 else t
            a['uv']=((np.array([tt%32,tt//32])+((uv-uv.min(0))/(np.ptp(uv,0)+1e-6)).clip(.01,.99))/32); a['mid']=(np.array([tt%32,tt//32])+.5)/32; a['nrm']=nn@R.T; a['tan'][:,:3]=U@R.T; a['tan'][:,3]=1; a['col']=[*tint,255]; a['lm']=[L[0]*16,L[1]*16]; out.append(a)
    return np.concatenate(out)

def make(path='world.npz'):
    t0=time.time(); W,H=build(); print('built',time.time()-t0)
    # a stone room for the interior/cave shots: tunnel into the north mountain
    r=np.random.default_rng(3)
    for i in range(46):
        x=int(250+6*np.sin(i*.19)); z=128-i; y=70+int(i*.12); R=3.2+1.3*np.sin(i*.5)+(3 if i>30 else 0)
        for a in range(-8,9):
            for b in range(-8,9):
                for c in range(-1,2):
                    if a*a+b*b*1.5<R*R and y+b>40 and W[x+a,y+b,z+c]!=B['water']: W[x+a,y+b,z+c]=0
        if i>4 and i%6==0: 
            yy=y
            while W[x+2,yy-1,z]==0: yy-=1
            W[x+2,yy,z]=B['torch'] if i<30 else B['amethyst']
    sky,blk=light(W,KIND.astype(np.int32),TAB[:,6].astype(np.int32)); print('lit',time.time()-t0)
    X,Z=np.meshgrid(np.arange(NX,dtype=float),np.arange(NZ,dtype=float),indexing='ij'); m=(fbm(20,X,Z,110,3)+1)/2
    g0,g1=np.array([.50,.74,.30]),np.array([.70,.76,.33]); f0,f1=np.array([.36,.62,.18]),np.array([.52,.66,.20])
    tint=np.zeros((NX,NZ,5,3)); M=m[...,None]; tint[:,:,0]=g0+(g1-g0)*M; tint[:,:,1]=f0+(f1-f0)*M; tint[:,:,2]=[.52,.67,.33]; tint[:,:,3]=[.38,.60,.38]; tint[:,:,4]=[.25,.46,.90]
    mod=models(W,sky,blk); C=32; out=[[],[]]; rng_=[]
    dum=[np.zeros((4,k),t) for k,t in ((3,'f4'),(2,'f4'),(2,'f4'),(4,'f4'),(3,'f4'),(4,'u1'),(2,'i2'),(4,'i2'),(4,'i1'))]
    for p in (0,1):
        mp=mod[p]; base=0
        for cx in range(0,NX,C):
            for cz in range(0,NZ,C):
                a=(W,TAB,KIND.astype(np.int32),sky,blk,FACES,tint,cx,cx+C,cz,cz+C)
                n=mesh(*a,*dum,p,False); V=np.zeros(n*4,VT)
                if n: 
                    F=[np.ascontiguousarray(V[k]) for k in ('pos','uv','mid','tan','nrm','col','lm','ent','midb')]
                    mesh(*a,*F,p,True)
                    for k,f in zip(('pos','uv','mid','tan','nrm','col','lm','ent','midb'),F): V[k]=f
                s=mp[(mp['midb'][:,0]*0+np.floor(mp['pos'][:,0]*.9999/C)==cx//C)&(np.floor(mp['pos'][:,2]*.9999/C)==cz//C)] if len(mp) else mp
                # keep quads intact
                if len(mp):
                    q=mp.reshape(-1,4); cxq=np.floor(q['pos'][:,:,0].mean(1)/C).astype(int); czq=np.floor(q['pos'][:,:,2].mean(1)/C).astype(int); s=q[(cxq==cx//C)&(czq==cz//C)].ravel()
                V=np.concatenate([V,s]); 
                if len(V): rng_.append((p,cx,cz,base//4,len(V)//4,V['pos'][:,1].min(),V['pos'][:,1].max())); base+=len(V); out[p].append(V)
    ents=np.concatenate([entity('sheep',321.5,SEA+3,243.5,.7),entity('sheep',318.2,SEA+3,241,2.4),entity('cow',325,SEA+3,247,-.6),entity('cow',329.5,SEA+3,250,1.8)])
    np.savez(path,solid=np.concatenate(out[0]),trans=np.concatenate(out[1]),ents=ents,ranges=np.array(rng_,float),H=H,sky=sky,blk=blk,W=W)
    print('meshed',time.time()-t0,'quads',sum(map(len,out[0]))//4,sum(map(len,out[1]))//4)
def ents():
    d=np.load('world.npz'); s,b,H=d['sky'],d['blk'],d['H']; o=[]
    for k,x,z,w in (('sheep',321.5,243.5,.7),('sheep',318.2,240.6,2.4),('cow',325,248,-.6),('cow',331.5,250,1.8),('sheep',352,264,1.),('cow',346,258,2.5)):
        i,j=int(x),int(z); y=int(H[i,j])+1; o.append(entity(k,x,y,z,w,(int(b[i,y+1,j]),int(s[i,y+1,j]))))
    np.save('ents.npy',np.concatenate(o))
if __name__=='__main__':
    if 'ents' in sys.argv: ents()
    else: make(); ents()
