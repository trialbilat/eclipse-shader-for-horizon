"""Times two versions against each other, taking turns in one process so drift hits both: python3 ab.py PACK_A PACK_B PROFILE view [rounds] [OPT=value ...]"""
import sys, os; from render import *
a, b, prof, view = sys.argv[1:5]; rounds = int(sys.argv[5]) if len(sys.argv) > 5 else 4; W, H = 1920, 1080; med = lambda x: sorted(x)[len(x)//2]
def pk(r):
    t = re.search(rf'^profile\.{prof}=(.*)$', open(r+'/shaders/shaders.properties').read(), re.M).group(1).split()+sys.argv[6:]
    return Pack(r, '', {k.lstrip('!'): (v if v else k[0] != '!') for k, _, v in (x.partition('=') for x in t)})
R = Renderer(W, H); acc = ({}, {}); cam, o = VIEWS[view]
for r in range(rounds):
    for j in ((0, 1) if r % 2 == 0 else (1, 0)):
        R.load(pk((a, b)[j])); R.prev = None
        for i in range(17):
            d = {}; R.frame(cam, i+1, dict(o), d if i >= 13 else None)
            for k, x in d.items(): acc[j].setdefault(k, []).append(x*1000)
A, B = ({k: med(v) for k, v in x.items()} for x in acc); ta, tb = sum(A.values()), sum(B.values())
print(f'{prof} {view}: {ta:.0f} -> {tb:.0f} ({100*(tb/ta-1):+.0f}%)  '+'  '.join(f'{k} {A[k]:.0f}>{B[k]:.0f}' for k in A), flush=True)
