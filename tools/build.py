"""Zips the packs into dist/, ready for the shaderpacks and resourcepacks folders."""
import os, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = ROOT + '/dist'; os.makedirs(D, exist_ok=True)
for name, base, src in (('Eclipse-Shaders', ROOT, 'shaders'), ('Eclipse-Textures', ROOT + '/texture-pack', '.'), ('Eclipse-PvP', ROOT + '/pvp-resource-pack', '.'), ('Eclipse-Music', ROOT + '/music-pack', '.')):
    n = 0
    with zipfile.ZipFile(f'{D}/{name}.zip', 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for d, ds, fs in sorted(os.walk(os.path.join(base, src))):
            for f in sorted(fs): p = os.path.join(d, f); z.write(p, os.path.relpath(p, base)); n += 1
    print(name, n, 'files', os.path.getsize(f'{D}/{name}.zip') // 1024, 'KB')
