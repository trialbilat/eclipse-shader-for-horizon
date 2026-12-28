// Temporal Super Resolution: jittered accumulation, variance clipping, bicubic history
#include "/lib/common.glsl"
#include "/lib/fullscreen.glsl"
#ifdef VSH
	void main(){ fullscreen(); }
#else
	uniform sampler2D colortex0, colortex4, depthtex0, depthtex1;
	/* RENDERTARGETS: 0,4 */
	layout(location = 0) out vec3 o;
	layout(location = 1) out vec4 h;
	vec3 enc(vec3 c){ c = c/(1.0+max(c.r, max(c.g, c.b))*0.35); return vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0.0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))); }
	vec3 dec(vec3 c){ vec3 r = vec3(c.x+c.y-c.z, c.x+c.z, c.x-c.y-c.z); return max0(r/max(1.0-max(r.r, max(r.g, r.b))*0.35, 4e-3)); }
	vec3 catmull(vec2 u){
		vec2 p = u*viewSize, c = floor(p-0.5)+0.5, f = p-c, f2 = f*f, f3 = f2*f;
		vec2 w0 = -0.5*f3+f2-0.5*f, w1 = 1.5*f3-2.5*f2+1.0, w3 = 0.5*f3-0.5*f2, w2 = 1.0-w0-w1-w3, w12 = w1+w2;
		vec2 a = (c-1.0)*texel, b = (c+w2/w12)*texel, d = (c+2.0)*texel;
		vec4 s = vec4(textureLod(colortex4, vec2(b.x, a.y), 0.0).rgb, 1.0)*w12.x*w0.y + vec4(textureLod(colortex4, vec2(a.x, b.y), 0.0).rgb, 1.0)*w0.x*w12.y
		       + vec4(textureLod(colortex4, b, 0.0).rgb, 1.0)*w12.x*w12.y + vec4(textureLod(colortex4, vec2(d.x, b.y), 0.0).rgb, 1.0)*w3.x*w12.y + vec4(textureLod(colortex4, vec2(b.x, d.y), 0.0).rgb, 1.0)*w12.x*w3.y;
		return max0(s.rgb/s.a);
	}
	void main(){
		ivec2 mx = ivec2(viewSize*RS)-1; vec2 lp = uv*viewSize*RS; ivec2 c0 = ivec2(lp);
		float dd = texelFetch(depthtex1, min(c0, mx), 0).r; float dist = dd >= 1.0 ? 1e4 : length(uvToView(uv, dd));
	#ifndef TAA
		o = texelFetch(colortex0, min(c0, mx), 0).rgb; h = vec4(o, dist); return;
	#else
		vec2 jt = taaJitter()*0.5*viewSize*RS; // jitter in low-res pixels
		vec3 m1 = vec3(0.0), m2 = vec3(0.0), cur = vec3(0.0); float ws = 0.0, wm = 0.0, zmin = 1.0; ivec2 zp = c0;
		vec2 e0 = vec2(c0)+0.5-jt-lp; vec3 wx = exp(sqr(vec3(e0.x)+vec3(-1.0, 0.0, 1.0))*-2.1), wy = exp(sqr(vec3(e0.y)+vec3(-1.0, 0.0, 1.0))*-2.1);
		for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++){
			ivec2 q = clamp(c0+ivec2(x, y), ivec2(0), mx); vec3 s = enc(texelFetch(colortex0, q, 0).rgb);
			float w = wx[x+1]*wy[y+1];
			cur += s*w; ws += w; wm = max(wm, w); m1 += s; m2 += s*s;
			if ((x == 0 || y == 0)){ float z = texelFetch(depthtex0, q, 0).r; if (z < zmin){ zmin = z; zp = q; } }
		}
		cur /= ws; m1 /= 9.0; m2 = sqrt(max0(m2/9.0-m1*m1));
		vec3 pl = viewToPlayer(uvToView(uv, zmin)); if (zmin >= 1.0) pl = normalize(pl)*1e4 - (cameraPosition-previousCameraPosition);
		if (zmin < 0.56) pl -= cameraPosition-previousCameraPosition; // hand moves with the camera
		vec2 pu = reproject(pl);
		vec3 res = cur;
		if (all(lessThan(abs(pu-0.5), vec2(0.5))) && frameCounter > 1){
			vec3 hs = enc(catmull(pu)); float mv = length((pu-uv)*viewSize);
			vec3 g = m2*mix(1.35, 0.95, sat(mv*0.25))+1e-4; vec3 dl = hs-m1; float k = max(max(abs(dl.x/g.x), abs(dl.y/g.y)), abs(dl.z/g.z));
			hs = k > 1.0 ? m1+dl/k : hs;
			float a = mix(0.07, 0.13, sat(mv*0.12))*mix(0.35, 1.0, sat(wm*1.15));
			res = mix(hs, cur, a);
		}
		o = dec(res); if (any(isnan(o))) o = vec3(0.0);
		h = vec4(o, dist);
	#endif
	}
#endif
