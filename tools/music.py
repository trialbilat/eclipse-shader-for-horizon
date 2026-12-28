"""Builds music-pack/: every background music list in the game, cut down to C418's tracks.
No audio is included. The pack only names files that ship with Minecraft."""
import json, os
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = ROOT + '/music-pack/'
ALPHA = ['clark', 'danny', 'dry_hands', 'haggstrom', 'key', 'living_mice', 'mice_on_venus', 'minecraft', 'oxygene', 'subwoofer_lullaby', 'sweden', 'wet_hands']
GAME = ['music/game/' + t for t in ALPHA]
CREATIVE = ['music/game/creative/' + t for t in ('aria_math', 'biome_fest', 'blind_spots', 'dreiton', 'haunt_muskie', 'taswell')]
MENU = ['music/menu/' + t for t in ('beginning_2', 'floating_trees', 'moog_city_2', 'mutation')]
NETHER = ['music/game/nether/' + t for t in ('ballad_of_the_cats', 'concrete_halls', 'dead_voxel', 'warmth')]
WATER = [('music/game/water/' + t, 0.4) for t in ('axolotl', 'dragon_fish', 'shuniji')]  # vanilla plays these quieter
OVERWORLD = 'badlands bamboo_jungle cherry_grove deep_dark desert dripstone_caves flower_forest forest frozen_peaks grove jagged_peaks jungle lush_caves meadow old_growth_taiga snowy_slopes sparse_jungle stony_peaks sulfur_caves swamp'.split()
EVENTS = {'music.game': GAME, 'music.creative': GAME + CREATIVE, 'music.menu': MENU, 'music.under_water': WATER,
          'music.end': ['music/game/end/the_end'], 'music.dragon': ['music/game/end/boss'], 'music.credits': ['music/game/end/alpha'],
          **{'music.overworld.' + b: GAME for b in OVERWORLD},
          **{'music.nether.' + b: NETHER for b in ('basalt_deltas', 'crimson_forest', 'nether_wastes', 'soul_sand_valley')}}
def entry(t):
    name, vol = t if isinstance(t, tuple) else (t, None)
    return {'name': 'minecraft:' + name, 'stream': True, **({'volume': vol} if vol else {})}
def icon():  # a pixel-art music note over an aurora
    im = Image.new('RGB', (16, 16)); px = im.load()
    for y in range(16):
        for x in range(16):
            g = max(0, 1 - abs(y - 5 - (x * 5 % 7) * 0.35) / 4); px[x, y] = (int(8 + 60 * g * (y < 5)), int(12 + 170 * g), int(34 + 90 * g))
    for x, y in [(6, 3), (7, 3), (8, 3), (9, 3), (10, 3), (11, 3), (6, 4), (11, 4)] + [(6, y) for y in range(5, 12)] + [(11, y) for y in range(5, 11)] + [(4, 11), (5, 11), (4, 12), (5, 12), (6, 12), (9, 10), (10, 10), (9, 11), (10, 11), (11, 11)]: px[x, y] = (244, 247, 255)
    return im.resize((128, 128), Image.NEAREST)
if __name__ == '__main__':
    os.makedirs(R + 'assets/minecraft', exist_ok=True)
    json.dump({'pack': {'description': 'Eclipse Music: only the original C418 soundtrack', 'pack_format': 34, 'supported_formats': {'min_inclusive': 15, 'max_inclusive': 999}, 'min_format': 15, 'max_format': 999}}, open(R + 'pack.mcmeta', 'w'), indent=2)
    json.dump({k: {'replace': True, 'sounds': [entry(t) for t in v]} for k, v in EVENTS.items()}, open(R + 'assets/minecraft/sounds.json', 'w'), indent=2)
    icon().save(R + 'pack.png'); print(len(EVENTS), 'music lists written')
