import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys,json,math,numpy as np,render
from render import *; from PIL import Image; from pvp import rot,flame,A
sw=json.load(open(A+'models/item/diamond_sword.json'))['display']['firstperson_righthand']; VAN={'rotation':[0,-90,25],'translation':[1.13,3.2,1.13],'scale':[.68]*3}
def sprite():
    im={}; D,M,L,O=(20,96,96),(44,190,180),(160,245,232),(8,52,54); H=(104,74,34); HD=(66,44,18)
    for i in range(5,15): im[(i,i)]=M; im[(i-1,i)]=L if i<15 else M; im[(i,i-1)]=D
    im[(15,15)]=O; im[(14,15)]=O; im[(15,14)]=O
    for a,b in((2,6),(3,5),(4,4),(5,3),(6,2),(3,6),(6,3)): im[(a,b)]=D
    for a,b in((1,1),(2,2),(3,3)): im[(a,b)]=H; im[(a+1,b)]=HD
    im[(0,0)]=D; im[(1,0)]=O; im[(0,1)]=D; return im
def hand(s,opt):
    d=opt['disp']; R=rot(*d['rotation']); T=np.array(d['translation'])/16+[.56,-.52,-.72]; S=d['scale'][0]; x,y,z=[int(math.floor(c)) for c in s.pos]; L=[int(s.blkl[x,y,z])*16,int(s.sky[x,y,z])*16]; im=sprite(); V=[]
    F=[((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)]),((0,0,-1),[(1,0,0),(0,0,0),(0,1,0),(1,1,0)]),((1,0,0),[(1,0,1),(1,0,0),(1,1,0),(1,1,1)]),((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),((0,1,0),[(0,1,1),(1,1,1),(1,1,0),(0,1,0)]),((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)])]
    for (a,b),c in im.items():
        for n,q in F:
            if n[2]==0 and (a+n[0],b+n[1]) in im: continue
            v=np.zeros(4,VT); P=np.array([[(a+u)/16,(b+w)/16,(7.5+k)/16] for u,w,k in q])-.5; v['pos']=(P*S)@R.T+T; v['nrm']=np.array(n)@R.T; v['uv']=.5; v['col']=(*c,255); v['lm']=L; V.append(v)
    V=np.concatenate(V); sc=np.eye(4); sc[2,2]=.125; s.mats(sc@persp(70,s.W/s.H,.05,1024),np.eye(4)); glDisable(GL_CULL_FACE); s.tex_override=s.white; s.gb('gbuffers_hand'); s.tex_override=None; va=s.mkvao(V,GL_STREAM_DRAW); glBindVertexArray(va); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,s.ib); glDrawElements(GL_TRIANGLES,len(V)//4*6,GL_UNSIGNED_INT,ctypes.c_void_p(0)); glDeleteVertexArrays(1,[va])
Renderer.hand=hand
c0=Pack.inc
def inc(s,path,depth=0): # stand-in for the functions Iris injects around an enchanted item
    r=c0(s,path,depth)
    if depth==0 and path.endswith('gbuffers_hand.fsh'): r=r.replace('#define FSH','#define FSH\n#define IRIS_INLINE_GLINT\nbool mc_hasGlint(){ return true; }\nvec3 mc_sampleGlint(){ float s = sin((gl_FragCoord.x*0.8+gl_FragCoord.y*1.7)*0.035); return vec3(0.62, 0.32, 0.95)*smoothstep(0.1, 1.0, s); }',1)
    return r
Pack.inc=inc
def fire(img,tex): # same quads as the game's first-person fire overlay
    H,W,_=img.shape; o=img.astype(float); f=math.tan(math.radians(35)); y,x=np.mgrid[0:H,0:W]; D=np.stack([((x+.5)/W*2-1)*f*W/H,(1-(y+.5)/H*2)*f,-np.ones((H,W))],-1)
    for i in(0,1):
        sg=i*2-1; R=rot(0,sg*10,0); t=np.array([-sg*.24,-.3,0]); d=D@R; o0=(-t)@R; k=(-.5-o0[2])/d[...,2]; px=o0[0]+k*d[...,0]; py=o0[1]+k*d[...,1]; m=(abs(px)<.5)&(abs(py)<.5)&(k>0)
        u=np.clip(((.5-px)*32).astype(int),0,31); v=np.clip(((.5-py)*32).astype(int),0,31); c=tex[v,u]; a=(c[...,3:]/255*.9)*m[...,None]; o=o*(1-a)+c[...,:3]*a
    return o.astype(np.uint8)
W,H=1280,720; Rn=Renderer(W,H); Rn.load(Pack(ROOT,'',{})); cam,o=VIEWS[sys.argv[1] if len(sys.argv)>1 else 'house']
low=np.asarray(Image.open(A+'textures/block/fire_1.png'))[32*7:32*8]; tall=flame(.95,9,lick=.3)[32*7:32*8]
r=[Rn.shot(cam,dict(o,hand=1,disp=d),10) for d in(VAN,sw)]
S=Image.new('RGB',(W*2,H*2)); [S.paste(Image.fromarray(x),(i%2*W,i//2*H)) for i,x in enumerate((r[0],r[1],fire(r[0],tall),fire(r[1],low)))]; S.save('out/_pvp.png')
