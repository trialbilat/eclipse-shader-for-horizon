"""Builds a stand-in for Minecraft's default look, for before/after pictures: python3 vanilla.py ASSETS
ASSETS is an unpacked copy of the game's assets folder (it holds minecraft/textures). Nothing from it is saved in the
project: the result goes to out/vanilla (a shader pack for render.py) and out/vanilla_tex (block textures), which git ignores.
Light curve, fog, sky, sunset, sun, moon, stars and cloud numbers are those of Minecraft 26.4.1."""
import os, sys, numpy as np
from PIL import Image
import tex
HERE = os.path.dirname(os.path.abspath(__file__)); P = HERE + '/out/vanilla/shaders/'; X = HERE + '/out/vanilla_tex/assets/minecraft/textures/block/'
A = sys.argv[1] + '/minecraft/textures/'
for d in (P + 'lib', X): os.makedirs(d, exist_ok=True)
img = lambda n: np.asarray(Image.open(A + n + '.png').convert('RGBA')).astype(float)
# ---- block textures, 16 px doubled to the renderer's 32 px tiles
more = dict(poppy='poppy', dandelion='dandelion', cornflower='cornflower', allium='allium', daisy='oxeye_daisy', tulip='red_tulip', cane='sugar_cane', lily='lily_pad', torch='torch', glass='glass', glass_red='red_stained_glass', glass_blue='blue_stained_glass', glass_yellow='yellow_stained_glass', glass_green='green_stained_glass', water='water_still', lava='lava_still', pumpkin='pumpkin_side', jack='jack_o_lantern')
for n in tex.names:
    f = tex.MAP.get(n) or more.get(n)
    if not f: continue
    a = img('block/' + f)[:16, :16].copy()
    if n == 'grass_side': o = img('block/grass_block_side_overlay'); m = o[..., 3:] > 0; a = np.where(m, np.dstack([o[..., :3] * [.57, .74, .35], o[..., 3]]), a)
    if n == 'lily': a[..., :3] *= [.13, .50, .19]
    if n == 'cane': a[..., :3] *= [.57, .74, .35]
    Image.fromarray(np.kron(a, np.ones((2, 2, 1))).astype(np.uint8)).save(X + (tex.MAP.get(n) or n) + '.png')
# ---- clouds, sun and moon in one lookup picture
N = np.zeros((256, 512, 4), np.uint8); N[:, :256] = img('environment/clouds'); N[:32, 256:288] = img('environment/celestial/sun'); N[:32, 288:320] = img('environment/celestial/moon/full_moon')
Image.fromarray(N).save(P + 'sky.png')
COMMON = '''
uniform sampler2D noisetex; uniform int worldTime; uniform float far; uniform vec3 sunPosition, moonPosition, cameraPosition; uniform mat4 gbufferModelViewInverse, gbufferProjectionInverse;
#define sat(x) clamp(x, 0.0, 1.0)
float day(float a, float b, float c, float d){ float t = float(worldTime); if (t < 6000.0) t += 24000.0; return t < c ? 1.0-sat((t-a)/(b-a)) : sat((t-c)/(d-c)); }
float dayColor(){ return day(11867.0, 13670.0, 22330.0, 24133.0); }
float dayLight(){ return day(11270.0, 13140.0, 22860.0, 24730.0); }
vec4 key(vec4 a, vec4 b, float ta, float tb, float t){ return mix(a, b, sat((t-ta)/(tb-ta))); }
vec4 sunset(){ // colour, strength
	float m = float(worldTime), t = m < 6000.0 ? 12000.0-m : m > 18000.0 ? 36000.0-m : m; // mornings mirror evenings
	vec4 c = vec4(1.0, 0.90, 0.20, 0.0);
	c = key(c, vec4(0.961, 0.729, 0.2, 0.161), 11270.0, 11690.0, t); c = key(c, vec4(0.937, 0.639, 0.2, 0.373), 11690.0, 11929.0, t);
	c = key(c, vec4(0.906, 0.529, 0.2, 0.694), 11929.0, 12243.0, t); c = key(c, vec4(0.878, 0.447, 0.2, 0.914), 12243.0, 12512.0, t);
	c = key(c, vec4(0.843, 0.361, 0.2, 0.996), 12512.0, 12841.0, t); c = key(c, vec4(0.800, 0.278, 0.2, 0.757), 12841.0, 13252.0, t);
	return key(c, vec4(0.702, 0.2, 0.2, 0.0), 13252.0, 14192.0, t);
}
vec3 skyBase(){ return vec3(0.471, 0.655, 1.0)*dayColor(); }
vec3 sunSide(){ vec3 s = mat3(gbufferModelViewInverse)*sunPosition; return vec3(sign(s.x), 0.0, 0.0); }
vec3 fogBase(){
	vec3 f = vec3(0.753, 0.847, 1.0)*mix(vec3(0.059, 0.059, 0.086), vec3(1.0), dayColor());
	vec4 s = sunset(); f = mix(f, s.rgb, s.a*max(dot(normalize(mat3(gbufferModelViewInverse)*vec3(0.0, 0.0, -1.0)), sunSide()), 0.0));
	return mix(f, skyBase(), 1.0-pow(0.25+0.75*far/512.0, 0.25));
}
float fogAmount(vec3 p){ float a = length(p)/1024.0, b = max(length(p.xz), abs(p.y)), s = far-clamp(far*0.1, 4.0, 64.0); return max(sat(a), sat((b-s)/(far-s))); }
float curve(float l){ return l/(4.0-3.0*l); }
vec3 light(vec2 lm){ // block light, sky light: 0..1
	float b = curve(lm.x)*1.4, s = curve(lm.y)*mix(0.24, 1.0, dayLight());
	vec3 c = vec3(0.039) + mix(vec3(0.478, 0.478, 1.0), vec3(1.0), dayLight())*s + mix(vec3(1.0, 0.847, 0.549), vec3(1.0), 0.9*(2.0*lm.x-1.0)*(2.0*lm.x-1.0))*b;
	c = clamp(c, 0.0, 1.0); float m = max(max(c.r, c.g), max(c.b, 1e-4)), i = 1.0-m; return mix(c, c*(1.0-i*i*i*i)/m, 0.5);
}
'''
VSH = '''#version 330 compatibility
#include "/lib/common.glsl"
in vec4 mc_Entity; out vec2 uv; out vec4 col; out vec3 pl;
void main(){
	gl_Position = ftransform(); uv = gl_MultiTexCoord0.xy; pl = (gbufferModelViewInverse*(gl_ModelViewMatrix*gl_Vertex)).xyz;
	vec3 n = gl_Normal; float sh = n.y > 0.5 ? 1.0 : n.y < -0.5 ? 0.5 : abs(n.z) > 0.5 ? 0.8 : 0.6; int id = int(mc_Entity.x+0.5);
	if ((id >= 10001 && id <= 10003) || id == 10009 || id == 10007 || id == 10010) sh = 1.0; // plants and water are drawn flat
	col = vec4(gl_Color.rgb*(id == 10010 ? 1.0 : gl_Color.a)*sh*light(clamp(vec2(gl_MultiTexCoord1.xy)/240.0, 0.0, 1.0)), 1.0);
}
'''
FSH = '''#version 330 compatibility
#include "/lib/common.glsl"
uniform sampler2D gtexture; in vec2 uv; in vec4 col; in vec3 pl;
/* RENDERTARGETS: 0 */
layout(location = 0) out vec4 o;
void main(){ vec4 t = texture(gtexture, uv); %s o = vec4(mix(t.rgb*col.rgb, fogBase(), fogAmount(pl)), %s); }
'''
FULL = '''#version 330 compatibility
out vec2 uv; void main(){ gl_Position = ftransform(); uv = gl_MultiTexCoord0.xy; }
'''
SKY = '''#version 330 compatibility
#include "/lib/common.glsl"
uniform sampler2D colortex0, depthtex0; in vec2 uv;
/* RENDERTARGETS: 0 */
layout(location = 0) out vec4 o;
float h1(vec3 p){ p = fract(p*vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yzx+33.33); return fract((p.x+p.y)*p.z); }
vec3 quad(vec3 d, vec3 c, float size, int x){ // a flat picture 100 blocks away
	float k = dot(d, c); if (k <= 0.0) return vec3(0.0); vec3 q = d/k*100.0, a = vec3(0.0, 0.0, 1.0), b = cross(a, c); vec2 u = vec2(dot(q, a), dot(q, b))/size*0.5+0.5;
	if (any(lessThan(u, vec2(0.0))) || any(greaterThanEqual(u, vec2(1.0)))) return vec3(0.0); vec4 t = texelFetch(noisetex, ivec2(x, 0)+ivec2(u*32.0), 0); return t.rgb*t.a;
}
float stars(vec3 d, vec3 s){
	vec3 a = vec3(0.0, 0.0, 1.0), b = cross(a, s); vec3 q = vec3(dot(d, s), dot(d, a), dot(d, b)), m = abs(q); float r = 0.0;
	vec3 f = m.x > m.y && m.x > m.z ? vec3(q.yz/m.x, sign(q.x)) : m.y > m.z ? vec3(q.xz/m.y, 2.0*sign(q.y)) : vec3(q.xy/m.z, 3.0*sign(q.z));
	vec2 g = f.xy*9.5, c = floor(g); if (h1(vec3(c, f.z)+40.0) > 0.62) return 0.0;
	vec2 p = c+0.15+0.7*vec2(h1(vec3(c, f.z)+51.0), h1(vec3(c, f.z)+62.0)); float an = h1(vec3(c, f.z)+73.0)*6.2832, z = (0.15+0.10*h1(vec3(c, f.z)+84.0))*0.095;
	vec2 e = mat2(cos(an), sin(an), -sin(an), cos(an))*(g-p); return max(abs(e.x), abs(e.y)) < z ? 1.0 : 0.0;
}
vec4 clouds(vec3 d){
	if (d.y <= 0.01) return vec4(0.0);
	float t0 = (192.33-cameraPosition.y)/d.y, t1 = t0+4.0/d.y; vec2 p = (cameraPosition.xz+d.xz*t0+vec2(35.0, 0.0))/12.0, v = d.xz/12.0; ivec2 c = ivec2(floor(p)); float t = 0.0, sh = 0.7;
	vec2 inv = 1.0/max(abs(v), vec2(1e-6)), nx = (mix(fract(p), 1.0-fract(p), step(0.0, v)))*inv; ivec2 st = ivec2(sign(v));
	for (int i = 0; i < 48; i++){
		if (texelFetch(noisetex, c & 255, 0).a > 0.04) return vec4(vec3(sh)*mix(vec3(0.098, 0.098, 0.149), vec3(1.0), dayColor()), 0.8*(1.0-sat((t0+t)/2048.0)));
		if (nx.x < nx.y){ t = nx.x; nx.x += inv.x; c.x += st.x; sh = 0.9; } else { t = nx.y; nx.y += inv.y; c.y += st.y; sh = 0.8; }
		if (t > t1-t0) break;
	}
	return vec4(0.0);
}
void main(){
	o = texelFetch(colortex0, ivec2(gl_FragCoord.xy), 0); if (texelFetch(depthtex0, ivec2(gl_FragCoord.xy), 0).r < 1.0) return;
	vec4 v = gbufferProjectionInverse*vec4(uv*2.0-1.0, 1.0, 1.0); vec3 d = normalize(mat3(gbufferModelViewInverse)*(v.xyz/v.w));
	vec3 s = normalize(mat3(gbufferModelViewInverse)*sunPosition), c = d.y > 0.001 ? mix(skyBase(), fogBase(), sat(16.0/d.y/min(far, 512.0))) : fogBase();
	vec4 ss = sunset(); vec3 w = sunSide(); float F = dot(d, w);
	if (ss.a > 0.0){ float df = max(F, 1e-3), E = d.y/df, T = d.z/df, k = sqrt(E*E/(1600.0*ss.a*ss.a)+T*T/14400.0), q = 100.0/(1.0+100.0*k-3.0*E/ss.a)*k; if (F > 0.0 && q >= 0.0) c = mix(c, ss.rgb, ss.a*sat(1.0-q)); }
	c += quad(d, s, 30.0, 256) + quad(d, -s, 20.0, 288); c += stars(d, s)*0.5*sat(1.0-dayColor()*2.0);
	vec4 k = clouds(d); o = vec4(mix(c, k.rgb, k.a), 1.0);
}
'''
W = {'lib/common.glsl': COMMON, 'lib/settings.glsl': '// none\n', 'shaders.properties': 'texture.noise=sky.png\n',
     'gbuffers_terrain.vsh': VSH, 'gbuffers_terrain.fsh': FSH % ('if (t.a < 0.1) discard;', '1.0'),
     'gbuffers_water.vsh': VSH, 'gbuffers_water.fsh': FSH % ('if (t.a < 0.02) discard;', 't.a'),
     'deferred.vsh': FULL, 'deferred.fsh': SKY, 'final.vsh': FULL,
     'final.fsh': '#version 330 compatibility\nuniform sampler2D colortex0; in vec2 uv; layout(location = 0) out vec4 o;\nvoid main(){ o = texture(colortex0, uv); }\n'}
for f, t in W.items(): open(P + f, 'w').write(t)
print('vanilla look written to', os.path.dirname(P[:-1]))
