"""Minimal Iris/OptiFine pipeline emulator (offscreen, llvmpipe) - runs the real pack files."""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import os,sys,re,time,math,subprocess,ctypes,json,argparse
os.environ['PYOPENGL_PLATFORM']='egl'; os.environ['EGL_PLATFORM']='surfaceless'
import OpenGL; OpenGL.ERROR_CHECKING=False; OpenGL.ERROR_LOGGING=False
from OpenGL import EGL
from OpenGL.GL import *
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
import tex
from world import VT
def ctx():
    d=EGL.eglGetPlatformDisplay(0x31DD,None,None); a,b=ctypes.c_long(),ctypes.c_long(); EGL.eglInitialize(d,a,b); EGL.eglBindAPI(EGL.EGL_OPENGL_API)
    c=(EGL.EGLConfig*1)(); n=ctypes.c_long(); EGL.eglChooseConfig(d,[EGL.EGL_RENDERABLE_TYPE,EGL.EGL_OPENGL_BIT,EGL.EGL_SURFACE_TYPE,EGL.EGL_PBUFFER_BIT,EGL.EGL_NONE],c,1,n)
    x=EGL.eglCreateContext(d,c[0],None,[0x3098,4,0x30FB,5,0x30FD,2,EGL.EGL_NONE]); s=EGL.eglCreatePbufferSurface(d,c[0],[EGL.EGL_WIDTH,16,EGL.EGL_HEIGHT,16,EGL.EGL_NONE]); EGL.eglMakeCurrent(d,s,s,x)
FB={'gbuffers_line':'gbuffers_basic','gbuffers_textured':'gbuffers_basic','gbuffers_textured_lit':'gbuffers_textured','gbuffers_skybasic':'gbuffers_basic','gbuffers_skytextured':'gbuffers_textured','gbuffers_clouds':'gbuffers_textured','gbuffers_terrain':'gbuffers_textured_lit','gbuffers_terrain_solid':'gbuffers_terrain','gbuffers_terrain_cutout':'gbuffers_terrain','gbuffers_damagedblock':'gbuffers_terrain','gbuffers_block':'gbuffers_terrain','gbuffers_beaconbeam':'gbuffers_textured','gbuffers_entities':'gbuffers_textured_lit','gbuffers_hand':'gbuffers_textured_lit','gbuffers_weather':'gbuffers_textured_lit','gbuffers_water':'gbuffers_terrain','gbuffers_hand_water':'gbuffers_hand','shadow':None}
FMT={'RGBA8':(GL_RGBA8,GL_RGBA,GL_UNSIGNED_BYTE),'RGB8':(GL_RGB8,GL_RGBA,GL_UNSIGNED_BYTE),'RGBA16':(GL_RGBA16,GL_RGBA,GL_UNSIGNED_SHORT),'RGBA16F':(GL_RGBA16F,GL_RGBA,GL_HALF_FLOAT),'R11F_G11F_B10F':(GL_R11F_G11F_B10F,GL_RGB,GL_FLOAT),'RGBA32F':(GL_RGBA32F,GL_RGBA,GL_FLOAT),'RG16F':(GL_RG16F,GL_RG,GL_FLOAT),'RG8':(GL_RG8,GL_RG,GL_UNSIGNED_BYTE),'R8':(GL_R8,GL_RED,GL_UNSIGNED_BYTE),'RGB16F':(GL_RGB16F,GL_RGB,GL_FLOAT),'R16F':(GL_R16F,GL_RED,GL_FLOAT),'RGB10_A2':(GL_RGB10_A2,GL_RGBA,GL_UNSIGNED_BYTE),'RGBA':(GL_RGBA8,GL_RGBA,GL_UNSIGNED_BYTE)}
def rx(d): a=math.radians(d); c,s=math.cos(a),math.sin(a); return np.array([[1,0,0,0],[0,c,-s,0],[0,s,c,0],[0,0,0,1.]])
def ry(d): a=math.radians(d); c,s=math.cos(a),math.sin(a); return np.array([[c,0,s,0],[0,1,0,0],[-s,0,c,0],[0,0,0,1.]])
def rz(d): a=math.radians(d); c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0,0],[s,c,0,0],[0,0,1,0],[0,0,0,1.]])
def tr(v): m=np.eye(4); m[:3,3]=v; return m
def ortho(h,n,f): m=np.eye(4); m[0,0]=m[1,1]=1/h; m[2,2]=-2/(f-n); m[2,3]=-(f+n)/(f-n); return m
def persp(fov,asp,n,f): t=1/math.tan(math.radians(fov)/2); m=np.zeros((4,4)); m[0,0]=t/asp; m[1,1]=t; m[2,2]=-(f+n)/(f-n); m[2,3]=-2*f*n/(f-n); m[3,2]=-1; return m

class Pack:
    def __init__(s,root,dim='',opts={}):
        s.root=os.path.join(root,'shaders'); s.dim=dim; s.opts=opts; s.progs={}; s.srcs={}
        s.stdef='#define MC_VERSION 12100\n#define MC_GL_VERSION 450\n#define MC_GLSL_VERSION 450\n#define IS_IRIS\n#define MC_RENDER_QUALITY 1.0\n#define MC_SHADOW_QUALITY 1.0\n#define MC_HAND_DEPTH 0.125\n'
        s.consts={}; s.props=s.load_props()
    def base(s): return os.path.join(s.root,s.dim) if s.dim and os.path.isdir(os.path.join(s.root,s.dim)) else s.root
    def inc(s,path,depth=0):
        t=open(path).read(); out=[]
        for l in t.split('\n'):
            m=re.match(r'\s*#include\s+"([^"]+)"',l)
            if m:
                p=m.group(1); q=os.path.join(s.root,p[1:]) if p[0]=='/' else os.path.join(os.path.dirname(path),p); out.append(s.inc(q,depth+1))
            else: out.append(s.opt(l))
        return '\n'.join(out)
    def opt(s,l):
        m=re.match(r'^(\s*)(//)?\s*#define\s+(\w+)(\s+[^/\s]+)?(.*)$',l)
        if m and m.group(3) in s.opts:
            v=s.opts[m.group(3)]
            if v is True: return f'#define {m.group(3)}'
            if v is False: return f'//#define {m.group(3)}'
            return f'#define {m.group(3)} {v}'
        m=re.match(r'^(\s*const\s+(?:int|float|bool)\s+)(\w+)(\s*=\s*)([^;]+)(;.*)$',l)
        if m and m.group(2) in s.opts: return f'{m.group(1)}{m.group(2)}{m.group(3)}{s.opts[m.group(2)]}{m.group(5)}'
        return l
    def cpp(s,src):
        src=re.sub(r'^\s*#(version|extension).*$','',src,flags=re.M)
        return subprocess.run(['cpp','-P','-CC','-undef','-w','-nostdinc','-'],input=s.stdef+src,capture_output=True,text=True).stdout
    def load_props(s):
        p=os.path.join(s.root,'shaders.properties'); d={}
        if not os.path.exists(p): return d
        opt=''.join(s.opt(l)+'\n' for l in open(os.path.join(s.root,'lib/settings.glsl')).read().split('\n') if re.match(r'\s*(//)?\s*#define',l))
        t=s.cpp(opt+'\n'+re.sub(r'\\\n\s*',' ',open(p).read()))
        for l in t.split('\n'):
            m=re.match(r'^\s*([\w.\-]+)\s*=\s*(.*)$',l)
            if m: d[m.group(1)]=m.group(2).strip()
        return d
    def has(s,n): return os.path.exists(os.path.join(s.base(),n+'.fsh')) and s.props.get(f'program.{n}.enabled','true')!='false' and s.enabled(n)
    def enabled(s,n):
        e=s.props.get(f'program.{(s.dim+"/") if s.dim else ""}{n}.enabled') or s.props.get(f'program.{n}.enabled')
        if e is None: return True
        def on(k):
            neg=k.startswith('!'); k=k.lstrip('!'); v=s.optval(k); return (not v) if neg else v
        return any(all(on(k) for k in g.replace('&&',' ').split()) for g in e.split('||'))
    def optval(s,k):
        if k in s.opts: return bool(s.opts[k])
        return bool(re.search(rf'^\s*#define\s+{k}\b',open(os.path.join(s.root,'lib/settings.glsl')).read(),re.M))
    def get(s,name):
        if name in s.progs: return s.progs[name]
        n=name
        while n and not s.has(n): n=FB.get(n)
        if not n: s.progs[name]=None; return None
        if n!=name: s.progs[name]=s.get(n); return s.progs[name]
        b=s.base(); src=[]
        for e in ('.vsh','.fsh'):
            t=s.inc(os.path.join(b,n+e)); v=re.search(r'^\s*#version.*$',t,re.M).group(0); t=re.sub(r'^\s*#version.*$','',t,count=1,flags=re.M); src.append(v+'\n'+s.stdef+t)
        pf=s.cpp(src[1]); 
        P={'name':n}
        m=re.findall(r'/\*\s*RENDERTARGETS:\s*([\d,]+)\s*\*/',pf); d=re.findall(r'/\*\s*DRAWBUFFERS:\s*(\d+)\s*\*/',pf)
        P['rt']=[int(x) for x in m[-1].split(',')] if m else ([int(c) for c in d[-1]] if d else [0])
        for m in re.finditer(r'const\s+(int|float|bool|vec4)\s+(\w+)\s*=\s*([^;]+);',pf+'\n'+s.cpp(src[0])): s.consts.setdefault(m.group(2),m.group(3).strip())
        for m in re.finditer(r'const\s+int\s+(colortex\d+)Format\s*=\s*(\w+)',open(os.path.join(s.root,'lib/settings.glsl')).read()): s.consts[m.group(1)+'Format']=m.group(2)
        P['mip']=[int(x) for x in re.findall(r'const\s+bool\s+colortex(\d+)MipmapEnabled\s*=\s*true',pf)]
        p=glCreateProgram()
        for t,sr in ((GL_VERTEX_SHADER,src[0]),(GL_FRAGMENT_SHADER,src[1])):
            sh=glCreateShader(t); glShaderSource(sh,sr); glCompileShader(sh)
            if not glGetShaderiv(sh,GL_COMPILE_STATUS):
                log=glGetShaderInfoLog(sh); log=log.decode() if isinstance(log,bytes) else log; ls=sr.split('\n')
                print('COMPILE FAIL',n,'vsh' if t==GL_VERTEX_SHADER else 'fsh'); print(log[:1500])
                for m in list(re.finditer(r'0:(\d+)',log))[:6]: k=int(m.group(1)); print(k,ls[k-1] if k<=len(ls) else '')
                sys.exit(1)
            glAttachShader(p,sh)
        for i,a in ((10,'mc_Entity'),(11,'mc_midTexCoord'),(12,'at_tangent'),(13,'at_midBlock')): glBindAttribLocation(p,i,a)
        glLinkProgram(p)
        if not glGetProgramiv(p,GL_LINK_STATUS): print('LINK FAIL',n,glGetProgramInfoLog(p)); sys.exit(1)
        U={}
        for i in range(glGetProgramiv(p,GL_ACTIVE_UNIFORMS)):
            nm,sz,ty=glGetActiveUniform(p,i); nm=nm.decode() if isinstance(nm,bytes) else nm
            if not nm.startswith('gl_'): U[nm]=(glGetUniformLocation(p,nm),ty)
        P.update(id=p,U=U); s.progs[name]=P; return P
SAMP={GL_SAMPLER_2D,GL_SAMPLER_3D,GL_SAMPLER_2D_SHADOW,GL_INT_SAMPLER_2D,GL_UNSIGNED_INT_SAMPLER_2D}

class Renderer:
    def __init__(s,W=960,H=540,world='world.npz'):
        ctx(); s.W,s.H=W,H
        d=np.load(os.path.join(HERE,world),mmap_mode=None); s.ranges=d['ranges']; s.HM=d['H']; s.sky=d['sky']; s.blkl=d['blk']; s.blocks=d['W']
        E=np.load(os.path.join(HERE,'ents.npy'))
        s.split_solid(d)
        s.vb=[s.mkvao(s.SV),s.mkvao(d['trans']),s.mkvao(E)]
        s.nent=len(E)//4
        n=max(len(d['solid']),len(d['trans']))//4; q=np.arange(n,dtype=np.uint32)[:,None]*4; idx=(q+np.array([0,1,2,0,2,3],np.uint32)).ravel(); s.ib=glGenBuffers(1); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,s.ib); glBufferData(GL_ELEMENT_ARRAY_BUFFER,idx.nbytes,idx,GL_STATIC_DRAW)
        s.fs=glGenVertexArrays(1); glBindVertexArray(s.fs); v=np.array([0,0,0,0,0, 1,0,0,1,0, 1,1,0,1,1, 0,1,0,0,1],'f4'); b=glGenBuffers(1); glBindBuffer(GL_ARRAY_BUFFER,b); glBufferData(GL_ARRAY_BUFFER,v.nbytes,v,GL_STATIC_DRAW)
        glEnableClientState(GL_VERTEX_ARRAY); glVertexPointer(3,GL_FLOAT,20,ctypes.c_void_p(0)); glClientActiveTexture(GL_TEXTURE0); glEnableClientState(GL_TEXTURE_COORD_ARRAY); glTexCoordPointer(2,GL_FLOAT,20,ctypes.c_void_p(12)); glBindVertexArray(0)
        L=tex.atlas(); s.atlas=glGenTextures(1); glBindTexture(GL_TEXTURE_2D,s.atlas)
        for i,a in enumerate(L): glTexImage2D(GL_TEXTURE_2D,i,GL_RGBA8,a.shape[1],a.shape[0],0,GL_RGBA,GL_UNSIGNED_BYTE,a)
        for k,v in ((GL_TEXTURE_MIN_FILTER,GL_NEAREST_MIPMAP_LINEAR),(GL_TEXTURE_MAG_FILTER,GL_NEAREST),(GL_TEXTURE_MAX_LEVEL,4),(GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE),(GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE)): glTexParameteri(GL_TEXTURE_2D,k,v)
        s.white=s.solid([255,255,255,255]); s.nrm=s.solid([127,127,255,255]); s.black=s.solid([0,0,0,0]); s.asize=512
        def up(L):
            t=glGenTextures(1); glBindTexture(GL_TEXTURE_2D,t)
            for i,a in enumerate(L): glTexImage2D(GL_TEXTURE_2D,i,GL_RGBA8,a.shape[1],a.shape[0],0,GL_RGBA,GL_UNSIGNED_BYTE,a)
            for k,v in ((GL_TEXTURE_MIN_FILTER,GL_NEAREST_MIPMAP_LINEAR),(GL_TEXTURE_MAG_FILTER,GL_NEAREST),(GL_TEXTURE_MAX_LEVEL,4),(GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE),(GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE)): glTexParameteri(GL_TEXTURE_2D,k,v)
            return t
        s.spc=s.black
        if tex.PACK: s.atlas=up(tex.pack_atlas()); s.nrm=up(tex.pack_atlas('_n',(127,127,255,255))); s.spc=up(tex.pack_atlas('_s')); s.asize=1024
        s.rain=glGenTextures(1); glBindTexture(GL_TEXTURE_2D,s.rain); r=np.zeros((64,64,4),np.uint8); g=np.random.default_rng(1)
        for _ in range(26): x,y,h=g.integers(0,64),g.integers(0,64),g.integers(6,16); r[(np.arange(h)+y)%64,x]=[190,205,235,150]
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,64,64,0,GL_RGBA,GL_UNSIGNED_BYTE,r); [glTexParameteri(GL_TEXTURE_2D,k,GL_NEAREST) for k in (GL_TEXTURE_MIN_FILTER,GL_TEXTURE_MAG_FILTER)]
    def split_solid(s,d):
        V=d['solid'].copy(); V['mid']=np.repeat(V['uv'].reshape(-1,4,2).mean(1),4,0); R=s.ranges; e=V['ent'][::4,0]; cut=((e>=10001)&(e<=10009))|((e>=10021)&(e<=10023)); s.nsolid={}
        Q=V.reshape(-1,4)
        for r in R[R[:,0]==0]:
            a,n=int(r[3]),int(r[4]); c=cut[a:a+n]; o=np.argsort(c,kind='stable'); Q[a:a+n]=Q[a:a+n][o]; s.nsolid[a]=int((~c).sum())
        s.SV=Q.reshape(-1)
    def solid(s,c):
        t=glGenTextures(1); glBindTexture(GL_TEXTURE_2D,t); glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,1,1,0,GL_RGBA,GL_UNSIGNED_BYTE,np.array(c,np.uint8)); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST); return t
    def mkvao(s,V,usage=GL_STATIC_DRAW):
        a=glGenVertexArrays(1); glBindVertexArray(a); b=glGenBuffers(1); glBindBuffer(GL_ARRAY_BUFFER,b); glBufferData(GL_ARRAY_BUFFER,V.nbytes,V,usage); st=VT.itemsize; o=lambda k:ctypes.c_void_p(VT.fields[k][1])
        glEnableClientState(GL_VERTEX_ARRAY); glVertexPointer(3,GL_FLOAT,st,o('pos')); glEnableClientState(GL_NORMAL_ARRAY); glNormalPointer(GL_FLOAT,st,o('nrm')); glEnableClientState(GL_COLOR_ARRAY); glColorPointer(4,GL_UNSIGNED_BYTE,st,o('col'))
        glClientActiveTexture(GL_TEXTURE0); glEnableClientState(GL_TEXTURE_COORD_ARRAY); glTexCoordPointer(2,GL_FLOAT,st,o('uv')); glClientActiveTexture(GL_TEXTURE1); glEnableClientState(GL_TEXTURE_COORD_ARRAY); glTexCoordPointer(2,GL_SHORT,st,o('lm')); glClientActiveTexture(GL_TEXTURE0)
        for i,n,t,k in ((10,4,GL_SHORT,'ent'),(11,2,GL_FLOAT,'mid'),(12,4,GL_FLOAT,'tan'),(13,4,GL_BYTE,'midb')): glEnableVertexAttribArray(i); glVertexAttribPointer(i,n,t,GL_FALSE,st,o(k))
        glBindVertexArray(0); return a
    def mktex(s,w,h,f,dep=False,filt=GL_LINEAR,cmp=False):
        t=glGenTextures(1); glBindTexture(GL_TEXTURE_2D,t)
        if dep: glTexImage2D(GL_TEXTURE_2D,0,GL_DEPTH_COMPONENT32F if not cmp else GL_DEPTH_COMPONENT24,w,h,0,GL_DEPTH_COMPONENT,GL_FLOAT,None)
        else: i,a,b=FMT[f]; glTexImage2D(GL_TEXTURE_2D,0,i,w,h,0,a,b,None)
        for k,v in ((GL_TEXTURE_MIN_FILTER,filt),(GL_TEXTURE_MAG_FILTER,filt),(GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE),(GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE)): glTexParameteri(GL_TEXTURE_2D,k,v)
        if cmp: glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_COMPARE_MODE,GL_COMPARE_REF_TO_TEXTURE); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_COMPARE_FUNC,GL_LEQUAL)
        return t
    def fbo(s,cols,dep=None):
        key=(tuple(cols),dep)
        if key in s.fbos: return s.fbos[key]
        f=glGenFramebuffers(1); glBindFramebuffer(GL_FRAMEBUFFER,f)
        for i,t in enumerate(cols): glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0+i,GL_TEXTURE_2D,t,0)
        if dep: glFramebufferTexture2D(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_TEXTURE_2D,dep,0)
        glDrawBuffers(len(cols),[GL_COLOR_ATTACHMENT0+i for i in range(len(cols))]) if cols else glDrawBuffer(GL_NONE)
        st=glCheckFramebufferStatus(GL_FRAMEBUFFER); assert st==GL_FRAMEBUFFER_COMPLETE,(hex(st),cols); s.fbos[key]=f; return f
    # ------------------------------------------------------------------
    def load(s,pack):
        s.pack=pack; s.fbos={}; W,H=s.W,s.H
        s.seq={k:[f'{k}{i or ""}' for i in range(30) if pack.has(f'{k}{i or ""}')] for k in ('prepare','deferred','composite')}
        gb=['shadow','shadow_solid','gbuffers_terrain','gbuffers_terrain_solid','gbuffers_water','gbuffers_entities','gbuffers_weather','gbuffers_hand','gbuffers_block','gbuffers_textured_lit','gbuffers_basic','gbuffers_skybasic','gbuffers_skytextured','gbuffers_clouds','gbuffers_beaconbeam','gbuffers_armor_glint','gbuffers_spidereyes','gbuffers_hand_water','gbuffers_damagedblock','gbuffers_entities_translucent','gbuffers_block_translucent','gbuffers_lightning','gbuffers_particles_translucent','gbuffers_entities_glowing','gbuffers_line']
        for n in gb+sum(s.seq.values(),[])+['final']: pack.get(n)
        c=pack.consts; s.sz={}; s.ct={}
        for i in range(16):
            sz=pack.props.get(f'size.buffer.colortex{i}'); w,h=W,H
            if sz: a,b=sz.split(); w=int(W*float(a)) if '.' in a else int(a); h=int(H*float(b)) if '.' in b else int(b)
            f=c.get(f'colortex{i}Format','RGBA'); s.sz[i]=(w,h)
            if any(i in (p['rt'] if p else []) for p in pack.progs.values()): s.ct[i]=[s.mktex(w,h,f),s.mktex(w,h,f)]; 
        s.flip={i:False for i in range(16)}
        for i,(a,b) in s.ct.items():
            for t in (a,b): glBindFramebuffer(GL_FRAMEBUFFER,s.fbo([t])); glClearColor(0,0,0,0); glClear(GL_COLOR_BUFFER_BIT)
        s.dep=[s.mktex(W,H,None,True,GL_NEAREST) for _ in range(3)]; s.sres=int(float(c.get('shadowMapResolution','1024'))); s.sdist=float(c.get('shadowDistance','160')); s.spr=float(c.get('sunPathRotation','0'))
        s.sint=float(c.get('shadowIntervalSize','2')); R=s.sres; s.std=[s.mktex(R,R,None,True,GL_LINEAR if False else GL_NEAREST),s.mktex(R,R,None,True,GL_LINEAR,cmp=c.get('shadowHardwareFiltering1')=='true')]; s.sc=[s.mktex(R,R,'RGBA8')]
        s.out=s.mktex(W,H,'RGBA8'); s.custom={}
        base=pack.root; p=pack.props
        from PIL import Image
        def meta(path):
            m=path+'.mcmeta'; return json.load(open(m))['texture'] if os.path.exists(m) else {}
        s.noise=s.black
        if 'texture.noise' in p:
            f=os.path.join(base,p['texture.noise']); a=np.array(Image.open(f).convert('RGBA')); s.noise=glGenTextures(1); glBindTexture(GL_TEXTURE_2D,s.noise); glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,a.shape[1],a.shape[0],0,GL_RGBA,GL_UNSIGNED_BYTE,a); fl=GL_LINEAR if meta(f).get('blur') else GL_NEAREST; w=GL_CLAMP_TO_EDGE if meta(f).get('clamp') else GL_REPEAT
            for k,v in ((GL_TEXTURE_MIN_FILTER,fl),(GL_TEXTURE_MAG_FILTER,fl),(GL_TEXTURE_WRAP_S,w),(GL_TEXTURE_WRAP_T,w)): glTexParameteri(GL_TEXTURE_2D,k,v)
        done={}
        for k,v in p.items():
            m=re.match(r'texture\.(\w+)\.(\w+)$',k)
            if m:
                q=v.split(); assert q[1]=='TEXTURE_3D'; f=os.path.join(base,q[0])
                if f not in done:
                    a=np.fromfile(f,np.uint8); t=glGenTextures(1); glBindTexture(GL_TEXTURE_3D,t); i,fm,_=FMT[q[2]]; glPixelStorei(GL_UNPACK_ALIGNMENT,1); glTexImage3D(GL_TEXTURE_3D,0,i,*map(int,q[3:6]),0,fm,GL_UNSIGNED_BYTE,a); glPixelStorei(GL_UNPACK_ALIGNMENT,4); w=GL_CLAMP_TO_EDGE if meta(f).get('clamp',True) else GL_REPEAT
                    for a_,b_ in ((GL_TEXTURE_MIN_FILTER,GL_LINEAR),(GL_TEXTURE_MAG_FILTER,GL_LINEAR),(GL_TEXTURE_WRAP_S,w),(GL_TEXTURE_WRAP_T,w),(GL_TEXTURE_WRAP_R,w)): glTexParameteri(GL_TEXTURE_3D,a_,b_)
                    done[f]=t
                s.custom[(m.group(1),m.group(2))]=done[f]
    def uniforms(s,cam,frame,opt):
        yaw,pitch=cam['yaw'],cam['pitch']; pos=np.array(cam['pos'],float); u={}
        if 'g' in cam: pos[1]=s.HM[int(pos[0]),int(pos[2])]+1+cam['g']+(pos[1]-cam['pos'][1])
        mv=rx(pitch)@ry(yaw+180); pr=persp(cam.get('fov',70),s.W/s.H,.05,opt.get('far',256)*4)
        t=opt['time']%24000; # vanilla celestial angle
        f=((t/24000-.25)%1); a=.5-math.cos(f*math.pi)/2; sky=(f*2+a)/3; sunang=(sky+.25)%1; day=sunang<.5; shang=sunang if day else sunang-.5
        cel=ry(-90)@rz(s.spr)@rx(sky*360); sun=(cel@np.array([0,100,0,0.]))[:3]; moon=-sun; SL=sun if day else moon
        skA=shang+.75 if shang<.25 else shang-.25; smv=rx(90)@rz(skA*-360)@rx(s.spr); off=np.fmod(pos,s.sint)-s.sint/2 if s.sint else np.zeros(3); smv=smv@tr(off); spj=ortho(s.sdist,-100.05,156.0)
        V=lambda w:(mv[:3,:3]@w); r=opt.get('rain',0.)
        x,y,z=[int(math.floor(c)) for c in pos]; x=np.clip(x,0,511); z=np.clip(z,0,511); y=np.clip(y,0,191); eb=(int(s.blkl[x,y,z])*16,int(s.sky[x,y,z])*16)
        water=s.blocks[x,y,z]==__import__('world').B['water']
        prev=getattr(s,'prev',None) or (mv,pr,pos); s.prev=(mv,pr,pos)
        dayf=np.clip(math.cos(sky*2*math.pi)*2+.5,0,1)
        u.update(gbufferModelView=mv,gbufferModelViewInverse=np.linalg.inv(mv),gbufferProjection=pr,gbufferProjectionInverse=np.linalg.inv(pr),gbufferPreviousModelView=prev[0],gbufferPreviousProjection=prev[1],cameraPosition=pos,previousCameraPosition=prev[2],shadowModelView=smv,shadowModelViewInverse=np.linalg.inv(smv),shadowProjection=spj,shadowProjectionInverse=np.linalg.inv(spj),
          sunPosition=V(sun),moonPosition=V(moon),shadowLightPosition=V(SL),upPosition=V(np.array([0,100,0.])),sunAngle=sunang,shadowAngle=shang,worldTime=int(t),worldDay=1,moonPhase=opt.get('phase',0),frameCounter=frame,frameTime=1/60.,frameTimeCounter=opt.get('t0',20.)+frame/60.*opt.get('speed',1),viewWidth=float(s.W),viewHeight=float(s.H),aspectRatio=s.W/s.H,near=.05,far=float(opt.get('far',256)),
          isEyeInWater=opt.get('eye',1 if water else 0),eyeBrightness=eb,eyeBrightnessSmooth=eb,rainStrength=float(r),wetness=float(opt.get('wet',r)),screenBrightness=.5,blindness=0.,nightVision=float(opt.get('nv',0)),darknessFactor=0.,darknessLightFactor=0.,skyColor=np.array([.47,.65,1.])*dayf,fogColor=np.array(opt.get('fogc',[.75,.85,1.]))*max(dayf,.05),eyeAltitude=pos[1],atlasSize=(s.asize,s.asize),heldItemId=0,heldBlockLightValue=int(opt.get('held',0)),heldItemId2=0,heldBlockLightValue2=0,entityColor=np.zeros(4),entityId=0,blockEntityId=0,currentRenderedItemId=0,hideGUI=0,playerMood=0.,isRightHanded=1,alphaTestRef=.1,renderStage=0)
        s.u=u; s.smv,s.spj=smv,spj; s.mv,s.pr,s.pos=mv,pr,pos
    def use(s,P,stage):
        glUseProgram(P['id']); unit=0
        for n,(loc,ty) in P['U'].items():
            if ty in SAMP:
                t=s.lookup(n,stage,P); glActiveTexture(GL_TEXTURE0+unit); glBindTexture(GL_TEXTURE_3D if ty==GL_SAMPLER_3D else GL_TEXTURE_2D,t); glUniform1i(loc,unit); unit+=1
            elif n in s.u:
                v=s.u[n]
                if ty==GL_FLOAT_MAT4: glUniformMatrix4fv(loc,1,GL_TRUE,np.asarray(v,'f4'))
                elif ty==GL_FLOAT_MAT3: glUniformMatrix3fv(loc,1,GL_TRUE,np.asarray(v,'f4'))
                elif ty==GL_FLOAT: glUniform1f(loc,float(v))
                elif ty==GL_INT: glUniform1i(loc,int(v))
                elif ty==GL_FLOAT_VEC2: glUniform2f(loc,*map(float,v))
                elif ty==GL_FLOAT_VEC3: glUniform3f(loc,*map(float,v))
                elif ty==GL_FLOAT_VEC4: glUniform4f(loc,*map(float,v))
                elif ty==GL_INT_VEC2: glUniform2i(loc,*map(int,v))
                else: raise Exception((n,ty))
            else: 
                if (P['name'],n) not in s.warned: s.warned.add((P['name'],n)); print('unknown uniform',P['name'],n)
        glActiveTexture(GL_TEXTURE0)
    warned=set()
    def lookup(s,n,stage,P):
        k=(stage,n)
        if k in s.custom: return s.custom[k]
        m=re.match(r'colortex(\d+)$',n)
        if m: i=int(m.group(1)); return s.ct[i][1 if s.flip[i] else 0]
        if n in('gtexture','texture','tex'): return s.tex_override or s.atlas
        if n=='lightmap': return s.white
        if n=='normals': return s.nrm
        if n=='specular': return s.spc
        if n=='noisetex': return s.noise
        if n.startswith('depthtex'): return s.dep[int(n[8])]
        if n=='shadowtex0': return s.std[0]
        if n=='shadowtex1': return s.std[1]
        if n=='shadowcolor0': return s.sc[0]
        raise Exception('sampler '+n)
    tex_override=None
    def draw(s,which,mvp=None,dist=None,sel=None):
        glBindVertexArray(s.vb[which]); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,s.ib)
        if which==2: glDrawElements(GL_TRIANGLES,s.nent*6,GL_UNSIGNED_INT,ctypes.c_void_p(0)); return
        R=s.ranges[s.ranges[:,0]==which]; lo=np.stack([R[:,1],R[:,5],R[:,2]],1); hi=np.stack([R[:,1]+32,R[:,6],R[:,2]+32],1); keep=np.ones(len(R),bool)
        if mvp is not None:
            for a,sg in ((0,1),(0,-1),(1,1),(1,-1),(2,1),(2,-1)):
                pl=mvp[3]+sg*mvp[a]; p=np.where(pl[:3]>0,hi,lo); keep&=(p@pl[:3]+pl[3])>-abs(pl[3])*0-1e-3
        if dist: keep&=np.hypot((lo+hi)[:,0]/2-s.pos[0],(lo+hi)[:,2]/2-s.pos[2])<dist+23
        R=R[keep]; o=np.argsort(np.hypot(R[:,1]+16-s.pos[0],R[:,2]+16-s.pos[2])); R=R[o if which==0 else o[::-1]]
        for r in R:
            a,n=int(r[3]),int(r[4])
            if sel is not None: k=s.nsolid[a]; a,n=(a,k) if sel==0 else (a+k,n-k)
            if n: glDrawElements(GL_TRIANGLES,n*6,GL_UNSIGNED_INT,ctypes.c_void_p(a*24))
    def mats(s,proj,mv):
        glMatrixMode(GL_PROJECTION); glLoadMatrixf(np.asarray(proj.T,'f4')); glMatrixMode(GL_MODELVIEW); glLoadMatrixf(np.asarray(mv.T,'f4'))
        glActiveTexture(GL_TEXTURE0); glMatrixMode(GL_TEXTURE); glLoadIdentity(); glActiveTexture(GL_TEXTURE1); m=np.eye(4); m[0,0]=m[1,1]=1/256; m[0,3]=m[1,3]=1/32; m[1,1]*=0 if s.pack.dim else 1; glLoadMatrixf(np.asarray(m.T,'f4')); glActiveTexture(GL_TEXTURE0); glMatrixMode(GL_MODELVIEW)
    def quadpass(s,name,stage):
        P=s.pack.get(name)
        for i in P['mip']:
            t=s.ct[i][1 if s.flip[i] else 0]; glBindTexture(GL_TEXTURE_2D,t); glGenerateMipmap(GL_TEXTURE_2D); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR)
        if name=='final': glBindFramebuffer(GL_FRAMEBUFFER,s.fbo([s.out])); glViewport(0,0,s.W,s.H)
        else: glBindFramebuffer(GL_FRAMEBUFFER,s.fbo([s.ct[i][0 if s.flip[i] else 1] for i in P['rt']])); glViewport(0,0,*s.sz[P['rt'][0]])
        glDisable(GL_DEPTH_TEST); glDisable(GL_BLEND); glDisable(GL_CULL_FACE); m=np.eye(4); m[0,0]=m[1,1]=2; m[0,3]=m[1,3]=-1; s.mats(m,np.eye(4)); s.use(P,{'composite':'composite','final':'composite'}.get(stage,stage)); glBindVertexArray(s.fs); glDrawArrays(GL_QUADS,0,4)
        for i in P['mip']: glBindTexture(GL_TEXTURE_2D,s.ct[i][1 if s.flip[i] else 0]); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR)
        if name!='final':
            for i in P['rt']: s.flip[i]=not s.flip[i]
    def gb(s,name,dep=0):
        P=s.pack.get(name)
        if not P: return None
        glBindFramebuffer(GL_FRAMEBUFFER,s.fbo([s.ct[i][1 if s.flip[i] else 0] for i in P['rt']],s.dep[0])); glViewport(0,0,s.W,s.H); s.use(P,'gbuffers'); return P
    def copydepth(s,to):
        glBindFramebuffer(GL_READ_FRAMEBUFFER,s.fbo([],s.dep[0])); glBindFramebuffer(GL_DRAW_FRAMEBUFFER,s.fbo([],s.dep[to])); glBlitFramebuffer(0,0,s.W,s.H,0,0,s.W,s.H,GL_DEPTH_BUFFER_BIT,GL_NEAREST)
    def frame(s,cam,i,opt,prof=None):
        def T(n):
            if prof is not None: glFinish(); t=time.time(); prof[n]=prof.get(n,0)+t-s._t; s._t=t
        s._t=time.time(); s.uniforms(cam,i,opt); mvt=s.mv@tr(-s.pos); vp=s.pr@mvt; far=opt.get('far',256)
        glDepthFunc(GL_LEQUAL); glDepthMask(True)
        P=s.pack.get('shadow')
        if P:
            smvt=s.smv@tr(-s.pos); s.mats(s.spj,smvt); glEnable(GL_DEPTH_TEST); glDisable(GL_BLEND); glDisable(GL_CULL_FACE); glViewport(0,0,s.sres,s.sres)
            f0=s.fbo(s.sc,s.std[0]); f1=s.fbo([],s.std[1]); glBindFramebuffer(GL_FRAMEBUFFER,f0); glClearColor(1,1,1,1); glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT); s.use(P,'gbuffers')
            PS=s.pack.get('shadow_solid')
            if PS: s.use(PS,'gbuffers'); s.draw(0,s.spj@smvt,s.sdist,0); s.use(P,'gbuffers'); s.draw(0,s.spj@smvt,s.sdist,1)
            else: s.draw(0,s.spj@smvt,s.sdist)
            if opt.get('ents',1): s.draw(2)
            glBindFramebuffer(GL_READ_FRAMEBUFFER,f0); glBindFramebuffer(GL_DRAW_FRAMEBUFFER,s.fbo([],s.std[1])); glReadBuffer(GL_NONE)
            s.blitshadow(); glBindFramebuffer(GL_FRAMEBUFFER,f0); s.use(P,'gbuffers'); s.draw(1,s.spj@smvt,s.sdist)
        T('shadow')
        for k in s.ct:
            if s.pack.consts.get(f'colortex{k}Clear','true')!='false':
                for t in s.ct[k]: 
                    glBindFramebuffer(GL_FRAMEBUFFER,s.fbo([t])); c=s.pack.consts.get(f'colortex{k}ClearColor'); c=[float(x) for x in re.findall(r'[\d.]+',c.replace('vec4',''))] if c else [0,0,0,0]
                    glClearColor(*c); glClear(GL_COLOR_BUFFER_BIT)
        for n in s.seq['prepare']: s.quadpass(n,'prepare'); T(n)
        for d in s.dep: glBindFramebuffer(GL_FRAMEBUFFER,s.fbo([],d)); glClear(GL_DEPTH_BUFFER_BIT)
        s.mats(s.pr,mvt); glEnable(GL_DEPTH_TEST); glEnable(GL_CULL_FACE); glCullFace(GL_BACK); glDisable(GL_BLEND)
        if s.pack.has('gbuffers_terrain_solid'): s.gb('gbuffers_terrain_solid'); s.draw(0,vp,far,0); s.gb('gbuffers_terrain'); s.draw(0,vp,far,1)
        elif s.gb('gbuffers_terrain'): s.draw(0,vp,far,0); s.draw(0,vp,far,1) # the game draws all full blocks before leaves and plants
        if opt.get('ents',1) and s.gb('gbuffers_entities'): glDisable(GL_CULL_FACE); s.draw(2)
        s.copydepth(2)
        if opt.get('hand'): s.hand(opt)
        s.copydepth(1); T('gbuffers')
        for n in s.seq['deferred']: s.quadpass(n,'deferred'); T(n)
        s.mats(s.pr,mvt); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glEnable(GL_BLEND); glBlendFuncSeparate(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA,GL_ONE,GL_ONE_MINUS_SRC_ALPHA); glDisable(GL_CULL_FACE)
        if s.gb('gbuffers_water'): s.draw(1,vp,far)
        if opt.get('rain',0)>0 and s.pack.get('gbuffers_weather'): s.weather(opt)
        glDisable(GL_BLEND); T('translucent')
        for n in s.seq['composite']: s.quadpass(n,'composite'); T(n)
        s.quadpass('final','final'); T('final')
        # end of frame: copy flipped, uncleared buffers back like Iris' swap passes
        for k in s.ct:
            if s.flip[k]:
                if s.pack.consts.get(f'colortex{k}Clear','true')=='false':
                    s.ct[k]=[s.ct[k][1],s.ct[k][0]]
                s.flip[k]=False
    def blitshadow(s):
        if s.pack.consts.get('shadowHardwareFiltering1')=='true':
            # differing depth formats -> render copy through CopyTex
            glBindFramebuffer(GL_READ_FRAMEBUFFER,s.fbo(s.sc,s.std[0])); glBindTexture(GL_TEXTURE_2D,s.std[1]); glCopyTexImage2D(GL_TEXTURE_2D,0,GL_DEPTH_COMPONENT32F,0,0,s.sres,s.sres,0)
        else: glBlitFramebuffer(0,0,s.sres,s.sres,0,0,s.sres,s.sres,GL_DEPTH_BUFFER_BIT,GL_NEAREST)
    def hand(s,opt):
        # first person arm + held block, depth-compressed like the game does
        from world import box_quads,I; V=[]; R=rx(-28)[:3,:3]@ry(-34)[:3,:3]; x,y,z=[int(math.floor(c)) for c in s.pos]; L=[int(s.blkl[x,y,z])*16,int(s.sky[x,y,z])*16]
        for tn,b,o in (('skin',(-3,-3,-6,3,3,14),(.52,-.46,-.62)),('gold_block',(-4,-4,-4,4,4,4),(.42,-.30,-.80))):
            for P,uv,n,U in box_quads([b],None):
                a=np.zeros(4,VT); a['pos']=(P*.62)@R.T+o; q=(uv-uv.min(0))/(np.ptp(uv,0)+1e-6); tt=I[tn]; a['uv']=(np.array([tt%32,tt//32])+q.clip(.01,.99))/32; a['nrm']=n@R.T; a['col']=255; a['lm']=L; V.append(a)
        V=np.concatenate(V); sc=np.eye(4); sc[2,2]=.125; s.mats(sc@s.pr,np.eye(4)); glDisable(GL_CULL_FACE); s.gb('gbuffers_hand'); va=s.mkvao(V,GL_STREAM_DRAW); glBindVertexArray(va); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,s.ib); glDrawElements(GL_TRIANGLES,len(V)//4*6,GL_UNSIGNED_INT,ctypes.c_void_p(0)); glDeleteVertexArrays(1,[va])
    def weather(s,opt):
        s.tex_override=s.rain; s.gb('gbuffers_weather'); s.tex_override=None; V=[]; px,py,pz=s.pos; t=s.u['frameTimeCounter']; r=np.random.default_rng(4)
        for x in range(-9,10):
            for z in range(-9,10):
                if x*x+z*z<1 or x*x+z*z>90: continue
                X,Z=math.floor(px)+x+.5,math.floor(pz)+z+.5
                if not(0<=X<512 and 0<=Z<512): continue
                g=s.HM[int(X),int(Z)]+1; y0=max(g,py-9); y1=max(g,py+11)
                if y1<=y0: continue
                d=np.array([-(Z-pz),X-px]); d=d/np.linalg.norm(d)*.5; o=r.random(); a=np.zeros(4,VT); a['pos']=[[X-d[0],y0,Z-d[1]],[X+d[0],y0,Z+d[1]],[X+d[0],y1,Z+d[1]],[X-d[0],y1,Z-d[1]]]; v0=-(y0)/4+o-t*2.4; v1=-(y1)/4+o-t*2.4; a['uv']=[[0,v0],[1,v0],[1,v1],[0,v1]]; a['col']=[255,255,255,int(255*opt['rain']*(1-math.hypot(x,z)/14))]; a['lm']=[0,240]; a['nrm']=[0,1,0]; V.append(a)
        glBindTexture(GL_TEXTURE_2D,s.rain); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_REPEAT)
        if V: V=np.concatenate(V); glDepthMask(False); va=s.mkvao(V,GL_STREAM_DRAW); s.gbuse=None; glBindVertexArray(va); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,s.ib); glDrawElements(GL_TRIANGLES,len(V)//4*6,GL_UNSIGNED_INT,ctypes.c_void_p(0)); glDepthMask(True); glDeleteVertexArrays(1,[va])
    def read(s):
        glFinish(); glBindFramebuffer(GL_FRAMEBUFFER,s.fbo([s.out])); glReadBuffer(GL_COLOR_ATTACHMENT0); a=np.frombuffer(glReadPixels(0,0,s.W,s.H,GL_RGB,GL_UNSIGNED_BYTE),np.uint8).reshape(s.H,s.W,3)[::-1]; return a
    def shot(s,cam,opt,n=16,path=None,prof=None,moving=None):
        s.prev=None
        for k in s.ct:
            for t in s.ct[k]: glBindFramebuffer(GL_FRAMEBUFFER,s.fbo([t])); glClearColor(0,0,0,0); glClear(GL_COLOR_BUFFER_BIT)
        for i in range(n):
            c=dict(cam)
            if moving: c['pos']=[p+m*(i-n+1) for p,m in zip(cam['pos'],moving)]
            s.frame(c,i+1,opt,prof if i==n-1 else None)
        e=glGetError()
        if e: print('GL error',hex(e))
        a=s.read()
        if path:
            from PIL import Image
            Image.fromarray(a).save(path)
        return a
VIEWS={ # name: camera, options
 'eclipse':({'pos':[262,70,300],'yaw':0,'pitch':-52,'fov':70},{'time':6000,'phase':4}),
 'eclipse2':({'pos':[224,67.5,184],'yaw':2,'pitch':-29,'fov':92},{'time':6000,'phase':4}),
 'sunset':({'pos':[298.5,67.3,234.5],'yaw':84,'pitch':-3,'fov':70},{'time':12400}),
 'clouds':({'pos':[300,72,300],'yaw':150,'pitch':-28,'fov':70},{'time':3500}),
 'dock':({'pos':[287.5,66.2,228.5],'yaw':-83,'pitch':0,'fov':70},{'time':11200}),
 'lake':({'pos':[300,72,300],'yaw':150,'pitch':4,'fov':70},{'time':2500}),
 'noon':({'pos':[309,0,246],'g':1.7,'yaw':-118,'pitch':-3,'fov':70},{'time':4600}),
 'vista':({'pos':[262,100,330],'yaw':172,'pitch':12,'fov':70},{'time':2200}),
 'forest':({'pos':[372,0,300],'g':1.7,'yaw':60,'pitch':-4,'fov':70},{'time':1300}),
 'meadow':({'pos':[356,0,268],'g':2.6,'yaw':128,'pitch':3,'fov':70},{'time':9800}),
 'night':({'pos':[300,67,262],'yaw':-150,'pitch':-10,'fov':70},{'time':17200}),
 'cottage':({'pos':[318,67.4,246],'yaw':-128,'pitch':3,'fov':70},{'time':13300}),
 'moon':({'pos':[222,66,248],'yaw':-88,'pitch':-20,'fov':70},{'time':14900,'phase':0}),
 'aur1':({'pos':[222,66,248],'yaw':-88,'pitch':-14,'fov':80},{'time':17000}),
 'aur2':({'pos':[262,70,300],'yaw':170,'pitch':-32,'fov':90},{'time':18000}),
 'aur3':({'pos':[300,67,262],'yaw':-150,'pitch':-12,'fov':80},{'time':19000}),
 'aurup':({'pos':[262,70,300],'yaw':40,'pitch':-68,'fov':95},{'time':18000}),
 'aurn':({'pos':[318,67.4,246],'yaw':-50,'pitch':-18,'fov':80},{'time':18000}),
 'stars':({'pos':[262,70,300],'yaw':170,'pitch':-24,'fov':80},{'time':19500}),
 'rain':({'pos':[318,67.2,246],'yaw':-125,'pitch':8,'fov':70},{'time':5000,'rain':1.0}),
 'under':({'pos':[270,57,250],'yaw':100,'pitch':-14,'fov':75},{'time':4500}),
 'cave':({'pos':[251.0,72.0,113.5],'yaw':176,'pitch':4,'fov':75},{'time':5000}),
 'rays':({'pos':[372,0,300],'g':1.7,'yaw':-78,'pitch':-3,'fov':70},{'time':700}),
 'puddle':({'pos':[352,0,300],'g':1.7,'yaw':-60,'pitch':14,'fov':70},{'time':4000,'rain':.6,'wet':1}),
 'house':({'pos':[324.5,0,226],'g':1.7,'yaw':-52,'pitch':2,'fov':70},{'time':2600}),
 'cherry':({'pos':[326,0,214],'g':2.0,'yaw':160,'pitch':-5,'fov':70},{'time':1800}),
 'dawn':({'pos':[222,66,248],'yaw':-88,'pitch':-3,'fov':70},{'time':200}),
}
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('views'); ap.add_argument('--pack',default=ROOT); ap.add_argument('--res',default='960x540'); ap.add_argument('-n',type=int,default=14); ap.add_argument('--out',default=os.path.join(HERE,'out')); ap.add_argument('--opt',action='append',default=[]); ap.add_argument('--set',action='append',default=[]); ap.add_argument('--dim',default=''); ap.add_argument('--prof',action='store_true'); ap.add_argument('--tag',default=''); ap.add_argument('--move',default=''); ap.add_argument('--profile',default=''); a=ap.parse_args()
    if a.views=='compile':
        ctx(); cv=lambda v:True if v=='true' else False if v=='false' else v; o={k:cv(v) for k,v in (o.split('=') for o in a.opt)}
        for dim in ('','world-1','world1'):
            p=Pack(a.pack,dim,o); ns=sorted({f[:-4] for f in os.listdir(p.base()) if f.endswith('.fsh')}); [p.get(n) for n in ns]; print(dim or 'overworld',len(ns),'programs ok', 'max samplers',max(sum(1 for _,ty in q['U'].values() if ty in SAMP) for q in p.progs.values() if q))
        sys.exit()
    fogd={'fogc':[.33,.06,.05]} if a.dim=='world-1' else {'fogc':[.09,.07,.12]} if a.dim=='world1' else {}
    # PROFILE
    if a.profile:
        for tk in re.search(rf'^profile\.{a.profile}=(.*)$',open(os.path.join(a.pack,'shaders/shaders.properties')).read(),re.M).group(1).split(): a.opt.append(tk if '=' in tk else (tk[1:]+'=false' if tk[0]=='!' else tk+'=true'))
    fogd=fogd if 'fogd' in dir() else {}
    os.makedirs(a.out,exist_ok=True); W,H=map(int,a.res.split('x')); cv=lambda v:True if v=='true' else False if v=='false' else v
    pk=Pack(a.pack,a.dim,{k:cv(v) for k,v in (o.split('=') for o in a.opt)}); t=time.time(); R=Renderer(W,H); print('world loaded %.1f'%(time.time()-t)); t=time.time(); R.load(pk); print('pack compiled %.1f'%(time.time()-t))
    if a.views=='compile': sys.exit()
    for v in (VIEWS if a.views=='all' else a.views.split(',')):
        t=time.time(); cam,opt=VIEWS[v]; opt=dict(opt,**fogd); 
        for o in a.set: k,x=o.split('='); opt[k]=float(x)
        prof={} if a.prof else None; R.shot(cam,opt,a.n,os.path.join(a.out,f'{v}{a.tag}.png'),prof,[float(x) for x in a.move.split(',')] if a.move else None); print(v,'%.1fs'%(time.time()-t)); 
        if prof: print(' '.join(f'{k}:{x*1000:.0f}ms' for k,x in prof.items()),flush=True)
