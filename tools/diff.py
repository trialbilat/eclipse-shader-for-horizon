"""Compares two versions of the shader picture by picture: python3 diff.py OLDPACK PROFILE view[,view] [frames] [OPT=value ...]"""
import sys, os, math; from render import *
old, prof, views = sys.argv[1:4]; N = int(sys.argv[4]) if len(sys.argv) > 4 else 16; new = os.path.dirname(HERE); from PIL import Image
def opts(r): t = re.search(rf'^profile\.{prof}=(.*)$', open(r + '/shaders/shaders.properties').read(), re.M).group(1).split(); return {k.lstrip('!'): (v if v else k[0] != '!') for k, _, v in (x.partition('=') for x in t+[a for a in sys.argv[5:]])}
R = Renderer(960, 540); im = {}
for tag, r in (('old', old), ('new', new)):
    R.load(Pack(r, '', opts(r)))
    for v in views.split(','): im[v, tag] = R.shot(*VIEWS[v], N).copy(); Image.fromarray(im[v, tag]).save(f'{HERE}/out/d_{v}_{tag}.png')
for v in views.split(','): d = im[v, 'old'].astype(float) - im[v, 'new']; print(f'{v:9s} PSNR {10*math.log10(255**2/max((d**2).mean(), 1e-9)):.1f} dB  mean change {abs(d).mean():.2f}/255  brightness {im[v,"new"].mean()-im[v,"old"].mean():+.2f}')
