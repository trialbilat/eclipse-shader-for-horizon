"""Original procedural 16x16 block textures for the preview world (no Mojang assets)."""
import numpy as np
T=16; COLS=32
names=[]; tiles=[]
def reg(n,a):
    names.append(n); a=np.clip(a,0,255); 
    if a.shape[2]==3: a=np.dstack([a,np.full((T,T),255.)])
    tiles.append(a.astype(np.uint8))
def rng(s): return np.random.default_rng(s)
def vnoise(s,f):
    r=rng(s).random((f,f)); 
    y,x=np.mgrid[0:T,0:T]*f/T; xi=x.astype(int); yi=y.astype(int); fx=x-xi; fy=y-yi
    g=lambda a,b:r[a%f,b%f]
    return (g(yi,xi)*(1-fx)+g(yi,xi+1)*fx)*(1-fy)+(g(yi+1,xi)*(1-fx)+g(yi+1,xi+1)*fx)*fy
def cl(s,mix=(.45,.35,.2)):
    n=rng(s).random((T,T))*mix[0]+vnoise(s+1,8)*mix[1]+vnoise(s+2,4)*mix[2]
    r=np.argsort(np.argsort(n.ravel())).reshape(T,T)/(T*T); return r
def pal(r,cols,cuts=None):
    cols=np.array(cols,float); k=len(cols)
    idx=np.minimum((r*k).astype(int),k-1) if cuts is None else np.searchsorted(cuts,r)
    return cols[idx]
def hx(*s): return [[int(c[i:i+2],16) for i in (0,2,4)] for c in s]
# ---- ground
g=pal(cl(1),[[118]*3,[132]*3,[146]*3,[158]*3,[172]*3]); reg('grass_top',g)
dirt=pal(cl(5),hx('5b3f29','6b4a30','79553a','866043','966c4a','8d6f55')); 
rr=rng(9)
for _ in range(7): y,x=rr.integers(0,16,2); dirt[y,x]=[122,118,112]
reg('dirt',dirt)
gs=dirt.copy(); gc=pal(cl(1),hx('4e7a30','5a8a37','66993f','72a648'))
h=rng(4).integers(2,5,16)
for x in range(16):
    gs[:h[x],x]=gc[:h[x],x]; gs[h[x],x]*=.72
reg('grass_side',gs)
sn=pal(cl(12,(.2,.4,.4)),hx('e4eef2','ecf4f6','f3f8f9','fafdfd')); reg('snow',sn)
ss=dirt.copy()
for x in range(16): ss[:h[x]+1,x]=sn[:h[x]+1,x]
reg('snow_side',ss)
_s=np.repeat(rng(20).random((16,8)),2,1)*.6+np.roll(np.repeat(rng(22).random((16,4)),4,1),1,1)*.25+rng(23).random((16,16))*.15; st=pal(np.argsort(np.argsort(_s.ravel())).reshape(16,16)/256,[[112]*3,[120]*3,[125]*3,[128]*3,[134]*3]); 
st=st*(0.96+0.08*np.repeat(rng(21).random((16,1)),16,1))[...,None]; reg('stone',st)
def cobble(s,base,moss=False):
    r=rng(s); p=r.random((9,2))*16; y,x=np.mgrid[0:T,0:T]
    d=np.stack([np.hypot((x-a+8)%16-8,(y-b+8)%16-8) for a,b in p]); o=np.argsort(d,0); ds=np.sort(d,0)
    edge=(ds[1]-ds[0]); sh=np.array([.86,1,1.12,.93,1.06,1.15,.9,1.02,.97])[o[0]]
    v=np.array(base,float)*sh[...,None]; v*= (0.93+0.14*r.random((16,16)))[...,None]
    a=p[o[0]]; hl=((x-a[...,0]+8)%16-8+(y-a[...,1]+8)%16-8); v*=(1-np.clip(hl,-4,4)*.025)[...,None]
    v[edge<1.05]=np.array(base)*.52
    if moss:
        m=vnoise(s+3,5)>.52; v[m]=v[m]*.45+np.array([78,110,48])*.62
    return v
reg('cobble',cobble(30,[128,127,126])); reg('mossy',cobble(30,[124,125,120],True))
reg('gravel',cobble(33,[134,127,122])*(.85+.3*rng(3).random((16,16,1))))
reg('sand',pal(cl(40,(.5,.3,.2)),hx('d3c590','dbcf9f','e0d5a8','e6dcb2')))
def bricks(s,base,mort,bw=8,bh=4):
    r=rng(s); v=np.zeros((16,16,3)); tint=r.random((16,16))
    for y in range(16):
        for x in range(16):
            row=y//bh; xx=(x+(bw//2 if row%2 else 0))%16; b=xx//bw
            c=np.array(base)*(.88+.24*tint[row,b])*(.95+.1*r.random())
            if y%bh==0: c=c*1.1
            if y%bh==bh-1 or xx%bw==bw-1: c=np.array(mort,float)
            v[y,x]=c
    return v
reg('stone_bricks',bricks(50,[126,126,127],[84,84,86],8,8)); reg('bricks',bricks(51,[156,86,68],[150,138,128]))
def bark(s,cols,knots=0):
    r=rng(s); col=r.random(16); n=col[None,:]*.6+vnoise(s,8)*.15+r.random((16,16))*.25
    n2=np.repeat(vnoise(s+1,4).mean(0)[None],16,0); v=pal(np.argsort(np.argsort((n+n2*.2).ravel())).reshape(16,16)/256,cols); return v
reg('oak_log',bark(60,hx('4a3a22','5b472a','6b5433','7b623d','8a7046')))
def rings(outer,cols,s):
    y,x=np.mgrid[0:16,0:16]; d=np.maximum(abs(x-7.5),abs(y-7.5)); v=pal(((d*.5)%1*.6+rng(s).random((16,16))*.4),cols); v[d>6.6]=outer; return v
reg('oak_log_top',rings([92,72,43],hx('97794a','a98a58','b89a65'),61))
b=pal(cl(62,(.2,.3,.5)),hx('cfccc4','dbd9d2','e6e4de','eeece8')); r=rng(63)
for _ in range(13):
    y=r.integers(0,16); x=r.integers(0,16); w=r.integers(2,6)
    for i in range(w): b[y,(x+i)%16]=[52,50,46]
reg('birch_log',b); reg('birch_log_top',rings([210,206,198],hx('b89f70','c8b07f','d3bc8b'),64))
reg('spruce_log',bark(65,hx('291a0c','352211','412b17','4d351e','5a4027')))
reg('cherry_log',bark(66,hx('2c1822','371f2b','432734','4f303e')))
def planks(s,cols):
    r=rng(s); v=np.zeros((16,16,3)); n=np.repeat(r.random((16,8)),2,1)*.6+r.random((16,16))*.4
    for row in range(4):
        off=r.integers(0,16)
        for y in range(4):
            Y=row*4+y; v[Y]=pal(np.clip(n[Y]*.75+row%2*.12+.06,0,.999),cols)
            if y==3: v[Y]*=.68
            if y==0: v[Y]*=1.06
            else: pass
        v[row*4:row*4+3,off]*=.74
    return v
reg('oak_planks',planks(70,hx('99793f','a5854c','b09058','bb9b62')))
reg('spruce_planks',planks(71,hx('5c4022','6a4a29','765532','825f3a')))
reg('dark_planks',planks(72,hx('33210f','3d2813','482f17','53381d')))
def leaves(s,cols,hole=.24,mix=(.6,.4,0)):
    r=cl(s,mix); v=pal(np.clip((r-hole)/(1-hole),0,.999),cols); a=np.where(r<hole,0,255.); return np.dstack([v,a])
reg('oak_leaves',leaves(80,[[86]*3,[108]*3,[130]*3,[150]*3,[176]*3])); reg('birch_leaves',leaves(81,[[98]*3,[118]*3,[138]*3,[160]*3,[182]*3]))
reg('spruce_leaves',leaves(82,[[78]*3,[96]*3,[112]*3,[132]*3],.2)); reg('cherry_leaves',leaves(83,hx('c9749b','dc8fb2','eba9c6','f4c0d6','fbd8e6'),.2))
# ---- plants (cross)
def blank(): return np.zeros((16,16,4))
def blades(s,n,lo,hi,cols):
    r=rng(s); v=blank()
    for i in range(n):
        x=float(r.integers(1,15)); H=r.integers(lo,hi); lean=r.uniform(-.28,.28); c=np.array(cols[r.integers(len(cols))],float)
        for k in range(H):
            X=int(round(x+lean*k*(k/ H))); 
            if 0<=X<16: v[15-k,X]=[*np.clip(c*(.62+.5*k/H),0,255),255]
    return v
reg('short_grass',blades(90,15,6,14,[[128]*3,[146]*3,[166]*3])); reg('tall_bottom',blades(91,17,14,17,[[118]*3,[138]*3,[154]*3])); reg('tall_top',blades(92,13,6,15,[[132]*3,[152]*3,[172]*3]))
def flower(s,head,center,H=8,big=1):
    v=blades(s,4,3,6,hx('3f7a2c','4d8f35'))
    for k in range(H): v[15-k,8]=[62,118+k*3,42,255]
    v[15-H//2,9]=[80,146,52,255]; v[15-H//2-1,10]=[92,160,60,255]
    cy=15-H-1; r=rng(s)
    for y in range(-2,3):
        for x in range(-2,3):
            if abs(x)+abs(y)<=2+big*(abs(x)==1 and abs(y)==1):
                v[np.clip(cy+y,0,15),8+x]=[*np.clip(np.array(head)*(1-.09*y+.12*(r.random()-.5)),0,255),255]
    v[cy,8]=[*center,255]; return v
reg('poppy',flower(100,[206,36,30],[60,30,24])); reg('dandelion',flower(101,[250,214,48],[255,170,30],6,0)); reg('cornflower',flower(102,[88,122,232],[150,180,255])); reg('allium',flower(103,[190,120,236],[224,170,255],10)); reg('daisy',flower(104,[240,242,244],[246,206,60],7)); reg('tulip',flower(105,[246,150,60],[255,190,90],8,0))
reg('cane',blades(106,8,15,17,hx('86b85a','9acb6c','78a94e')))
lp=blank(); y,x=np.mgrid[0:16,0:16]; d=np.hypot(x-7.5,y-7.5); m=(d<7.3)&~((x>7)&(abs(y-7.5)<(x-7)*.35)); lp[m]=[46,108,40,255]; lp[m&((x+y)%5==0)]=[64,132,52,255]; reg('lily',lp)
# ---- lights / misc
def full(c): return np.tile(np.array(c,float),(16,16,1))
t=blank(); t[6:16,7:9]=[112,84,50,255]; t[6:16,7]=[136,104,62,255]; t[4:7,7:9]=[255,214,110,255]; t[4,7:9]=[255,246,190,255]; t[5,7]=[255,232,150,255]; reg('torch',t)
l=np.dstack([pal(cl(110),hx('3a404e','464d5e','525a6d')),np.full((16,16),255.)]); l[4:13,4:12]=[255,186,84,255]; l[6:11,6:10]=[255,234,164,255]; reg('lantern',l)
gl=pal(cl(111,(.3,.5,.2)),hx('8a5a2c','b98a44','e6b862','ffe08a','fff3bd')); reg('glowstone',gl)
g=blank(); g[...]=[214,236,240,26]; g[0]=g[-1]=[214,232,236,235]; g[:,0]=g[:,-1]=[214,232,236,235]
for i in range(3): g[4-i,2+i]=[255,255,255,120]; g[12-i,10+i]=[255,255,255,110]
reg('glass',g)
for n,c in (('red',[196,40,34]),('blue',[46,72,190]),('yellow',[238,196,44]),('green',[70,150,54])):
    s_=np.dstack([full(c)*(.94+.1*vnoise(7,8)[...,None]),np.full((16,16),118.)]); s_[0]=s_[-1]=[*(np.array(c)*.8),200]; s_[:,0]=s_[:,-1]=[*(np.array(c)*.8),200]; reg('glass_'+n,s_)
w=vnoise(120,4)*.6+vnoise(121,8)*.4; reg('water',np.dstack([np.repeat((150+60*w)[...,None],3,2),np.full((16,16),180.)]))
reg('lava',pal(cl(122,(.1,.4,.5)),hx('b8400a','d95c0f','f07d18','fba32c','ffd35a')))
def metal(c,s):
    v=full(c)*(.93+.1*np.repeat(rng(s).random((16,1)),16,1)[...,None]); v[0]*=1.07; v[:,0]*=1.07; v[-1]*=.78; v[:,-1]*=.78; v[4::5]*=.93; return v
reg('iron_block',metal([222,222,222],130)); reg('gold_block',metal([252,214,72],131)); reg('diamond_block',metal([106,232,222],132))
for n,c in (('wool_white',[234,236,237]),('wool_red',[164,40,36]),('wool_blue',[58,72,162]),('terracotta',[158,92,66])): reg(n,full(c)*(.9+.14*cl(140)[...,None]))
d=planks(150,hx('6d4d29','7a5730','86613a')); d[:, :2]*=.7; d[:,-2:]*=.7; d[2:7,4:7]=[150,190,205]; d[2:7,9:12]=[150,190,205]; d[8,12]=[210,200,150]; reg('door',d)
pk=pal(cl(151,(.2,.3,.5)),hx('c2681a','d47a22','e08a2c')); pk[:,::4]*=.8; jk=pk.copy(); f=[255,226,120]; jk[5:8,3:6]=f; jk[5:8,10:13]=f; jk[10:12,3:13]=f; jk[12,5:11]=f; reg('pumpkin',pk); reg('jack',jk)
hay=pal(cl(152,(.8,.1,.1)),hx('b3921f','c7a428','d6b434','e2c446')); hay[3:5]=[150,60,30]; hay[11:13]=[150,60,30]; reg('hay',hay)
reg('deepslate',pal(cl(153,(.3,.5,.2)),hx('38383c','434347','4d4d52','58585d'))); 
amy=pal(cl(154,(.3,.5,.2)),hx('5d3f9e','7853bd','9a74d8','bb9aee')); reg('amethyst',amy)
reg('obsidian',pal(cl(155,(.4,.4,.2)),hx('0b0812','140e20','1e1630','2c2145')))
fur=full([236,232,224])*(.9+.13*cl(160)[...,None]); reg('fur',fur); reg('skin',full([196,164,140])*(.95+.08*cl(161)[...,None]))
face=full([196,164,140]); face[6:8,3:5]=[30,26,26]; face[6:8,11:13]=[30,26,26]; face[11:13,6:10]=[168,120,110]; reg('face',face)
reg('netherrack',pal(cl(170,(.6,.3,.1)),hx('4e1c1c','632626','783131','8c3e3c'))); reg('endstone',pal(cl(171,(.5,.3,.2)),hx('cfcf96','dada9f','e4e4ab','eeeeb8')))
reg('white',full([255,255,255]))
IDX={n:i for i,n in enumerate(names)}
def atlas():
    """returns mip levels 0..4; colour bled under alpha per tile so mips stay clean"""
    lv=[]; t=[a.astype(float) for a in tiles]
    for L in range(5):
        s=T>>L; A=np.zeros((COLS*s,COLS*s,4),np.uint8)
        for i,a in enumerate(t):
            r_,c_=divmod(i,COLS); A[r_*s:r_*s+s,c_*s:c_*s+s]=np.clip(a+.5,0,255).astype(np.uint8)
        lv.append(A); nt=[]
        for a in t:
            if a.shape[0]==1: nt.append(a); continue
            b=a.reshape(a.shape[0]//2,2,a.shape[1]//2,2,4); al=b[...,3:4]; w=al.sum((1,3)); 
            rgb=np.where(w>0,((b[...,:3]**2.2)*al).sum((1,3))/np.maximum(w,1e-6),(b[...,:3]**2.2).mean((1,3)))**(1/2.2)
            al2=al.mean((1,3)); 
            if (a[...,3]<20).any() and (a[...,3]>250).any(): al2=np.where(al2>85,255,al2)
            nt.append(np.dstack([rgb,al2]))
        t=nt
    return lv
import os
PACK=os.environ.get('TEXPACK','')
MAP=dict(grass_top='grass_block_top',dirt='dirt',grass_side='grass_block_side',snow='snow',snow_side='grass_block_snow',stone='stone',cobble='cobblestone',mossy='mossy_cobblestone',gravel='gravel',sand='sand',stone_bricks='stone_bricks',bricks='bricks',oak_log='oak_log',oak_log_top='oak_log_top',birch_log='birch_log',birch_log_top='birch_log_top',spruce_log='spruce_log',cherry_log='cherry_log',oak_planks='oak_planks',spruce_planks='spruce_planks',dark_planks='dark_oak_planks',oak_leaves='oak_leaves',birch_leaves='birch_leaves',spruce_leaves='spruce_leaves',cherry_leaves='cherry_leaves',short_grass='short_grass',tall_bottom='tall_grass_bottom',tall_top='tall_grass_top',glowstone='glowstone',iron_block='iron_block',gold_block='gold_block',diamond_block='diamond_block',wool_white='white_wool',wool_red='red_wool',wool_blue='blue_wool',terracotta='terracotta',hay='hay_block_side',deepslate='deepslate',amethyst='amethyst_block',obsidian='obsidian',netherrack='netherrack',endstone='end_stone')
def pack_atlas(suffix='',default=(0,0,0,0),levels=5):
    """32px tiles: pack files where they exist, everything else is the 16px original doubled"""
    from PIL import Image
    Z=32; t=[]
    for n,a in zip(names,tiles):
        p=f'{PACK}/assets/minecraft/textures/block/{MAP.get(n,"-")}{suffix}.png'
        t.append(np.asarray(Image.open(p).convert('RGBA')).astype(float) if os.path.exists(p) else (np.kron(a.astype(float),np.ones((2,2,1))) if not suffix else np.tile(np.array(default,float),(Z,Z,1))))
    lv=[]
    for L in range(levels):
        s=Z>>L; A=np.zeros((COLS*s,COLS*s,4),np.uint8)
        for i,a in enumerate(t): r_,c_=divmod(i,COLS); A[r_*s:r_*s+s,c_*s:c_*s+s]=np.clip(a+.5,0,255).astype(np.uint8)
        lv.append(A); nt=[]
        for a in t:
            b=a.reshape(a.shape[0]//2,2,a.shape[1]//2,2,4)
            if suffix: nt.append(b.mean((1,3))); continue
            al=b[...,3:4]; w=al.sum((1,3)); rgb=np.where(w>0,((b[...,:3]**2.2)*al).sum((1,3))/np.maximum(w,1e-6),(b[...,:3]**2.2).mean((1,3)))**(1/2.2); al2=al.mean((1,3))
            if (a[...,3]<20).any() and (a[...,3]>250).any(): al2=np.where(al2>85,255,al2)
            nt.append(np.dstack([rgb,al2]))
        t=nt
    return lv
if __name__=='__main__':
    from PIL import Image
    im=Image.fromarray(atlas()[0][:16*((len(tiles)-1)//COLS+1)]); bg=Image.new('RGBA',im.size,(90,120,150,255)); bg.alpha_composite(im); bg.resize((im.width*4,im.height*4),0).save('atlas.png'); print(len(tiles))
