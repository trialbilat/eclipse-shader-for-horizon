"""Before/after pictures: the same place, time and default textures, without and with Eclipse Shaders.
First run vanilla.py. Then: python3 compare.py [scene,scene]   ->  ../screenshots/compare/"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); os.environ['TEXPACK'] = HERE + '/out/vanilla_tex'
from PIL import Image, ImageDraw, ImageFont
from render import Renderer, Pack, VIEWS
W, H, GAP = 1600, 900, 8; ROOT = os.path.dirname(HERE); OUT = ROOT + '/screenshots/compare/'; os.makedirs(OUT, exist_ok=True)
SCENES = {'1_lake_day': ('Lake, day', *VIEWS['lake']), '2_cherry_grove_day': ('Cherry grove, day', {'pos': [334, 0, 220], 'g': 4, 'yaw': 165, 'pitch': -1, 'fov': 75}, {'time': 1800}),
          '3_dock_sunset': ('Dock, sunset', *VIEWS['sunset']), '4_cottage_night': ('Cottage, night', *VIEWS['aur3']), '5_mountains_night': ('Mountains, night', *VIEWS['aur2'])}
def profile(n):
    t = re.search(rf'^profile\.{n}=(.*)$', open(ROOT + '/shaders/shaders.properties').read(), re.M).group(1).split()
    return {k.lstrip('!'): (v if v else k[0] != '!') for k, _, v in (x.partition('=') for x in t)}
def label(im, x, big, small):
    f = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'; F, G = ImageFont.truetype(f % '-Bold', 34), ImageFont.truetype(f % '', 21); d = ImageDraw.Draw(im, 'RGBA')
    w = max(d.textlength(big, F), d.textlength(small, G)); d.rounded_rectangle((x + 24, 24, x + 24 + w + 40, 24 + 92), 12, (8, 10, 16, 175)); d.text((x + 44, 32), big, (255, 255, 255), F); d.text((x + 44, 78), small, (205, 212, 224), G)
R = Renderer(W, H); names = sys.argv[1].split(',') if len(sys.argv) > 1 else list(SCENES); half = {}
for key, pack, n in (('a', Pack(HERE + '/out/vanilla', '', {}), 1), ('b', Pack(ROOT, '', profile('HIGH')), 14)):
    R.load(pack)
    for s in names: half[s, key] = Image.fromarray(R.shot(SCENES[s][1], dict(SCENES[s][2], ents=0), n))
for s in names:
    im = Image.new('RGB', (W * 2 + GAP, H), (255, 255, 255)); im.paste(half[s, 'a'], (0, 0)); im.paste(half[s, 'b'], (W + GAP, 0))
    label(im, 0, 'Default Minecraft look', SCENES[s][0] + ' (recreated)'); label(im, W + GAP, 'With Eclipse Shaders', SCENES[s][0]); im.save(OUT + s + '.jpg', quality=92); print(s, im.size)
