"""draws icon.png: a pixel-art total eclipse over a blocky horizon, with a soft glow on top"""
import os, numpy as np
from PIL import Image, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); N, S = 32, 512
def ramp(t, stops):
    t = np.clip(t, 0, 1)[..., None]; out = np.zeros(t.shape[:-1]+(3,))+np.array(stops[0][1], float)
    for (a, ca), (b, cb) in zip(stops, stops[1:]): k = np.clip((t-a)/(b-a), 0, 1); out = np.where(t >= a, np.array(ca)*(1-k)+np.array(cb)*k, out)
    return out
def draw():
    y, x = np.mgrid[0:N, 0:N]+0.5; cx, cy, R = 16.0, 13.0, 7.2
    img = ramp(y/N, [(0, (13, 16, 44)), (0.42, (30, 34, 84)), (0.66, (92, 58, 112)), (0.80, (214, 112, 92)), (0.90, (255, 186, 112)), (1, (255, 210, 140))])
    img = np.round(img/8)*8
    dx, dy = x-cx, y-cy; r = np.hypot(dx, dy); a = np.arctan2(dy, dx)
    # corona: a bright ring, then uneven streamers, longest along the sun's equator
    disc = r < R; p = np.pad(disc, 1); ring = np.zeros_like(disc)
    for oy, ox in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): ring |= p[1+oy:N+1+oy, 1+ox:N+1+ox]
    ring &= ~disc; ray = np.clip(0.45+0.55*np.cos(2*(a+0.45))+0.30*np.cos(6*a+0.6), 0, 2)
    c = 0.72*np.exp(-(r-R-0.8)/(0.8+2.1*ray))*(r > R); c = np.where(ring, 1.0, np.round(np.clip(c, 0, 1)*9)/9)
    img = img*(1-c[..., None])+np.array((255, 248, 230))*c[..., None]
    for sx, sy, b in ((3, 3, .95), (28, 2, .8), (29, 18, .6), (1, 9, .55), (8, 1, .5), (21, 1, .45), (30, 8, .5)): img[sy, sx] = img[sy, sx]*(1-b)+np.array((226, 234, 255))*b
    img[disc] = (7, 8, 20)
    h = [6, 6, 5, 5, 6, 7, 7, 6, 5, 4, 4, 3, 3, 3, 4, 3, 3, 3, 4, 4, 3, 4, 5, 5, 6, 8, 8, 9, 9, 8, 7, 7] # hills
    for i, k in enumerate(h): img[N-k:, i] = (20, 18, 40); img[N-k, i] = (74, 46, 76)
    big = Image.fromarray(np.clip(img, 0, 255).astype('uint8')).resize((S, S), 0); g = np.zeros((N, N, 3)); g[...] = np.array((255, 236, 205))*c[..., None]
    bx, by = int(cx+4), int(cy-7); bead = np.zeros((N, N, 3)); bead[by:by+2, bx:bx+2] = 255 # the last bead of sunlight
    B = np.asarray(big).astype(float); up = lambda m, s: np.asarray(Image.fromarray(np.clip(m, 0, 255).astype('uint8')).resize((S, S), 0).filter(ImageFilter.GaussianBlur(s))).astype(float)
    B = np.maximum(B, np.asarray(Image.fromarray(bead.astype('uint8')).resize((S, S), 0)))
    glow = 0.42*up(g, 20)+0.30*up(g, 52)+0.95*up(bead, 14)+2.4*up(bead, 34)
    m = np.asarray(Image.fromarray((disc*255).astype('uint8')).resize((S, S), 0)).astype(float)[..., None]/255
    glow = glow*(1-0.72*m) # the moon stays dark
    return Image.fromarray(np.clip(255-(255-B)*(1-np.clip(glow, 0, 255)/255), 0, 255).astype('uint8'))
if __name__ == '__main__':
    im = draw(); im.save(ROOT+'/icon.png', optimize=True); print(im.size, os.path.getsize(ROOT+'/icon.png')//1024, 'KB')
