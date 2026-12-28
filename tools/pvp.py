"""builds the Eclipse PvP resource pack: original low-fire texture + small first-person swords"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import os,json,math,zipfile,numpy as np
from PIL import Image
R=ROOT+'/pvp-resource-pack/'; A=R+'assets/minecraft/'
def rot(x,y,z):
    x,y,z=map(math.radians,(x,y,z)); c,s=math.cos,math.sin
    return np.array([[1,0,0],[0,c(x),-s(x)],[0,s(x),c(x)]])@np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]])@np.array([[c(z),-s(z),0],[s(z),c(z),0],[0,0,1]])
SM=0.62; S0=.68; S1=round(S0*SM,4); GRIP=np.array([3,3,8])/16-.5      # handle stays in the hand, the blade gets shorter
def small(left):
    r=rot(0,-90,25); t=np.array([-1.13 if left else 1.13,3.2,1.13]); t=t+r@GRIP*(S0-S1)*16
    return {'rotation':[0,90,-25] if left else [0,-90,25],'translation':[round(float(-t[0] if left else t[0]),3),round(float(t[1]),3),round(float(t[2]),3)],'scale':[S1]*3}
def flame(H,seed=5,N=32,Z=32,lick=.16):
    """H: flame height as a part of the tile. Every column is one unbroken tongue, so nothing floats into view"""
    g=np.random.default_rng(seed); n1=g.random((8,8)); n2=g.random((16,16)); n3=g.random((N*2,16)); f=lambda a:a*a*(3-2*a)
    def smp(n,y,x):
        h,w=n.shape; y0=np.floor(y).astype(int); x0=np.floor(x).astype(int); fy,fx=f(y-y0),f(x-x0); q=lambda a,b:n[a%h,b%w]
        return (q(y0,x0)*(1-fx)+q(y0,x0+1)*fx)*(1-fy)+(q(y0+1,x0)*(1-fx)+q(y0+1,x0+1)*fx)*fy
    x=np.arange(Z)/Z; Y,X=np.mgrid[0:Z,0:Z]/Z; out=[]; C=[(0,(196,66,8)),(.10,(226,98,14)),(.24,(243,142,28)),(.44,(252,190,60)),(.70,(255,226,122)),(.90,(255,246,196))]
    for t in range(N):
        top=H+lick*((smp(n1,np.full(Z,t*.25*4/4.),x*8)-.5)*1.1+(smp(n2,np.full(Z,t*.5*2/2.),x*16)-.5)*.9)
        d=1-(Y+1/Z)/top[None,:]; h=d+(smp(n3,Y*16-t*2.,X*16)-.5)*.34*(d>0)
        im=np.zeros((Z,Z,4),np.uint8)
        for th,c in C: im[(d>0)&(h>th if th else d>0)]=(*c,255)
        out.append(im[::-1])
    return np.concatenate(out)
if __name__=='__main__':
    W=lambda p,o:(os.makedirs(os.path.dirname(p),exist_ok=True),open(p,'w').write(json.dumps(o,indent=2)+'\n'))
    W(R+'pack.mcmeta',{'pack':{'description':'Eclipse PvP: low fire + small swords','pack_format':34,'supported_formats':{'min_inclusive':15,'max_inclusive':999},'min_format':15,'max_format':999}})
    for m in 'wooden stone copper golden iron diamond netherite'.split():
        W(A+f'models/item/{m}_sword.json',{'parent':'minecraft:item/handheld','textures':{'layer0':f'minecraft:item/{m}_sword'},'display':{'firstperson_righthand':small(0),'firstperson_lefthand':small(1)}})
    # the screen overlay uses fire_1; ground fire is pointed at the untouched fire_0 so hazards stay fully visible
    for k in 'floor side side_alt up up_alt'.split(): W(A+f'models/block/fire_{k}1.json',{'parent':f'minecraft:block/template_fire_{k}','textures':{'fire':'minecraft:block/fire_0'}})
    os.makedirs(A+'textures/block',exist_ok=True); Image.fromarray(flame(.52,lick=.12)).save(A+'textures/block/fire_1.png'); W(A+'textures/block/fire_1.png.mcmeta',{'animation':{}})
    e=Image.open(ROOT+'/screenshots/1_solar_eclipse.jpg'); e.crop((800,100,1100,400)).resize((128,128),Image.LANCZOS).save(R+'pack.png')
    print(json.dumps(small(0)),json.dumps(small(1)))
