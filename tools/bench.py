"""averaged per-pass timing: python3 bench.py PACK PROFILE view[,view]"""
import sys,re,os,time,render
from render import *
pack,prof,views=sys.argv[1:4]; W,H=1920,1080; opts={}
for tk in re.search(rf'^profile\.{prof}=(.*)$',open(pack+'/shaders/shaders.properties').read(),re.M).group(1).split():
    k,_,v=tk.partition('='); opts[k.lstrip('!')]=(v if v else tk[0]!='!')
R=Renderer(W,H); R.load(Pack(pack,'',opts)); tot={}
for v in views.split(','):
    cam,o=VIEWS[v]; R.prev=None; acc=[]
    for i in range(22):
        d={}; R.frame(cam,i+1,dict(o),d if i>=14 else None) # the first frames build up history
        if i>=14: acc.append(d)
    m={k:sorted(a[k] for a in acc)[len(acc)//2]*1000 for k in acc[0]}; g=m['shadow']+m['gbuffers']+m['translucent']; t=sum(m.values())
    print(f'{prof:7s}{v:8s} total {t:5.0f}  geometry {g:4.0f}  screen {t-g:4.0f} | '+' '.join(f'{k}:{x:.0f}' for k,x in m.items()),flush=True)
