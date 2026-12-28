// Scene assembly: refraction, water colour, reflections, wet ground, aerial perspective, fog, translucents
#define LOWRES
#include "/lib/common.glsl"
#include "/lib/noise.glsl"
#include "/lib/sky.glsl"
#include "/lib/skysample.glsl"
#include "/lib/fullscreen.glsl"
#ifdef VSH
	flat out vec3 ld; flat out vec3 sunC; flat out vec3 amb;
	void main(){ fullscreen(); ld = lightDirW(); Light L = getLight(); sunC = L.sun; amb = L.sh0+L.shy*0.5; }
#else
	flat in vec3 ld; flat in vec3 sunC; flat in vec3 amb;
	uniform sampler2D depthtex0, depthtex1, colortex0, colortex1, colortex2, colortex3, colortex7, colortex9;
	#include "/lib/shadow.glsl"
	#include "/lib/material.glsl"
	#include "/lib/water.glsl"
	#include "/lib/ssr.glsl"
	#ifndef SPECIAL_SKY
		#include "/lib/clouds.glsl"
	#endif
	/* RENDERTARGETS: 0 */
	layout(location = 0) out vec3 o;

	vec3 skyRefl(vec3 R, float skyl){ vec3 c = skyFull(normalize(vec3(R.x, max(R.y, 0.004), R.z))); return c/(1.0+0.09*lum(c))*smoothstep(0.15, 0.95, skyl); }
	vec3 reflection(vec3 view, vec3 R, float skyl, float dith, int steps, vec3 miss){
		vec3 s = miss;
	#ifdef SSR
		vec4 h = traceSSR(view, dirToView(R), dith, steps);
		s = mix(s, h.rgb, h.a);
	#endif
		return s;
	}
	void main(){
		ivec2 px = ivec2(gl_FragCoord.xy);
		float d0 = texelFetch(depthtex0, px, 0).r, d1 = texelFetch(depthtex1, px, 0).r;
		vec4 tl = texelFetch(colortex3, px, 0), wl = texelFetch(colortex7, px, 0);
		vec3 c = texelFetch(colortex0, px, 0).rgb;
		vec3 view1 = uvToView(uv, d1), p1 = viewToPlayer(view1); float dist1 = length(p1); vec3 dir = p1/dist1;
		bool water = wl.a > 0.5 && wl.b < dist1+0.5; float fdist = d1 >= 1.0 ? 1e4 : dist1; bool skyPix = d1 >= 1.0;
		float dith = bn(); vec3 V = -dir;
		if (water){
			float wd = tl.a > 0.003 ? wl.b : length(uvToView(uv, d0));
			vec3 pw = dir*wd, world = pw+cameraPosition; float skyl = wl.r; vec3 vw = dirToView(pw-gbufferModelViewInverse[3].xyz);
			bool under = isEyeInWater == 1;
			vec3 n = vec3(0.0, 1.0, 0.0), ng = n;
			if (wl.g > 0.75) n = waterNormal(world, wd, 1.0);
			else { vec3 fx = normalize(vec3(V.x, 0.0, V.z)); vec2 g = waveSlope(vec2(dot(world.xz, vec2(fx.z, -fx.x)), world.y+frameTimeCounter*2.5)*1.4, wd)*0.12; ng = n = normalize(fx+vec3(fx.z*g.x, g.y, -fx.x*g.x)); }
			if (wetness > 0.02 && wd < 40.0 && wl.g > 0.75) n = normalize(n+(ripples(world)-vec3(0.0, 1.0, 0.0))*rainStrength*skyl*smoothstep(40.0, 12.0, wd)*0.8);
			if (under) { n = -n; ng = -ng; }
			// bend normals that would face away
			float nv = dot(n, V); if (nv < 0.03){ n = normalize(n+V*(0.03-nv)); nv = 0.03; }
			// ---- refraction
			vec3 nv3 = dirToView(n-ng); float th0 = max0(dist1-wd);
			vec2 off = nv3.xy*vec2(1.0/aspectRatio, 1.0)*(under ? 0.55 : 0.38)*sat(th0*0.6)/(1.0+wd*0.06);
			vec2 ru = clamp(uv+off, vec2(0.001), vec2(0.999)); ivec2 rp = ivec2(ru*RS*viewSize);
			float rd = texelFetch(depthtex1, rp, 0).r; vec3 rv = uvToView(ru, rd); float rl = length(rv);
			if (rl > wd+0.05 && texelFetch(colortex7, rp, 0).a > 0.5){ c = texelFetch(colortex0, rp, 0).rgb; dist1 = rl; skyPix = rd >= 1.0; }
			vec3 R = reflect(dir, n); float F;
			if (!under){
				float th = skyPix ? 60.0 : max0(dist1-wd);
				vec3 ext = WATER_ABS+WATER_SCT; vec3 T = exp(-ext*th);
				float shw = shadowFast(pw+vec3(0.0, 0.05, 0.0));
				#ifndef SPECIAL_SKY
					shw *= cloudShadow(world, ld);
				#endif
				vec3 deep = (sunC*(0.35+0.65*max0(ld.y))*mix(0.35, 1.0, shw)*0.70 + amb*1.05*skyl*skyl)*vec3(0.010, 0.074, 0.088);
				// light bleeding through thin wave crests against the sun
				deep += sunC*shw*vec3(0.010, 0.100, 0.085)*pow(sat(dot(dir, ld)*0.5+0.5), 6.0)*sat(length(n.xz)*3.0)*0.9;
				c = c*T + deep*(1.0-T);
				if (R.y < 0.0) R.y = -R.y*0.6;
				F = 0.02+0.98*pow5(1.0-sat(nv)); F *= mix(0.92, 1.0, sat(1.0-wd/200.0));
				vec3 rf = skyRefl(R, skyl); if (F > 0.026) rf = reflection(vw, R, skyl, dith, SSR_STEPS, rf); // looking straight down needs no trace
				c = mix(c, rf, F);
				float al = mix(0.060, 0.13, sat(wd/140.0)); vec3 sn = n;
				c += sunC*shw*min(ggx(sn, V, ld, al), 900.0)*(0.02+0.98*pow5(1.0-sat(dot(normalize(ld+V), V))))*sat(ld.y*12.0)*0.9;
				// soft foam where water meets land
				float fm = smoothstep(0.55, 0.0, th)*smoothstep(0.42, 0.75, texture(noisetex, world.xz*0.11+n.xz*0.12+frameTimeCounter*0.01).r+0.18*smoothstep(0.3, 0.0, th));
				if (wl.g > 0.75) c = mix(c, (sunC*shw*0.55+amb*skyl)*0.85, fm*0.55);
				fdist = wd;
			} else {
				// looking up through the surface: Snell's window with total internal reflection
				vec3 rr = refract(dir, n, 1.33); float f0 = 0.02;
				F = dot(rr, rr) < 0.01 ? 1.0 : f0+(1.0-f0)*pow5(1.0-sat(dot(rr, -n)));
				vec3 tr = c; if (dot(rr, rr) > 0.01 && skyPix) tr = skyFull(normalize(vec3(rr.x, max(rr.y, 0.01), rr.z)))*skyl;
				vec3 rf = reflection(vw, R, skyl, dith, SSR_STEPS, amb*vec3(0.02, 0.10, 0.13)*skyl);
				c = mix(tr, rf, F); fdist = wd;
			}
		} else if (!skyPix){
			// ---- reflective solids and rain-soaked ground
			vec4 gb = texelFetch(colortex2, px, 0);
			bool cand = gb.z > 0.55 || wetness > 0.01; vec4 ga = cand ? texelFetch(colortex1, px, 0) : vec4(0.0); float mat = floor(unpack2(ga.y).y*255.0+0.5);
			if (cand && isEyeInWater == 0 && mat != M_PLANT && mat != M_LEAF && mat != M_HAND){
				Surface s = readSurface(ga, gb); vec3 world = p1+cameraPosition; float pud; float film = wetFilm(world, s.ng, s.lm.y, pud);
				vec3 n = normalize(mix(s.n, s.ng, film*0.8)); float sm = max(s.smoothness, film*0.58);
				if (pud > 0.0){ n = normalize(mix(n, mix(s.ng, ripples(world), rainStrength*smoothstep(30.0, 8.0, dist1)*step(0.9, s.ng.y)), pud)); sm = mix(sm, 0.97, pud); }
				if (sm > 0.5){
					float rough = sqr(1.0-sm); vec2 xi = bn2(); vec3 jit = vec3(cos(xi.y*TAU), sin(xi.y*TAU), 0.0)*xi.x*rough*0.75;
					vec3 nj = normalize(n+vec3(jit.x, 0.0, jit.y)*0.9); vec3 R = reflect(dir, nj); if (dot(R, s.ng) < 0.0) R = reflect(R, s.ng);
					float nv = sat(dot(n, V)); vec3 F = s.f0+(max(vec3(sm), s.f0)-s.f0)*pow5(1.0-nv);
					vec3 rf = reflection(view1+dirToView(s.ng)*0.02, R, s.lm.y, dith, max(SSR_STEPS-4, 8), skyRefl(R, s.lm.y)*(R.y < 0.0 ? 0.4 : 1.0));
					c = s.metal ? c + rf*F : mix(c, rf, F*smoothstep(0.5, 0.8, sm));
				}
			}
		}
		// ---- medium between the camera and the surface
		if (isEyeInWater == 1){
			c *= exp(-(WATER_ABS+WATER_SCT*1.6)*min(fdist, 90.0));
		}
	#ifndef SPECIAL_SKY
		else if (isEyeInWater == 0 && fdist < 9000.0){
			// air scatters blue over distance and hands terrain over to the sky at the render edge
			float edge = smoothstep(0.80, 1.0, length((dir*fdist).xz)/far); float eyeSky = max(float(eyeBrightnessSmooth.y)/240.0, 0.7*sat(fdist/128.0-0.4));
			vec3 T = exp(-fdist*vec3(0.00030, 0.00055, 0.00115)*(1.0+4.5*rainStrength)*FOG_DENSITY);
			vec3 hz = skyClear(normalize(vec3(dir.x, max(dir.y*0.6, 0.015), dir.z)))*eyeSky;
			c = c*T + hz*0.80*(1.0-T);
			if (edge > 0.0) c = mix(c, skyFull(normalize(vec3(dir.x, max(dir.y, 0.004), dir.z))), edge*edge);
		}
	#endif
		// ---- volumetrics (depth-aware upsample)
		vec4 f = vec4(0.0); float fw = 0.0; vec2 hp = gl_FragCoord.xy*0.5-0.5; ivec2 h0 = ivec2(floor(hp)); vec2 fr = hp-vec2(h0); ivec2 hm = ivec2(viewSize*RS*0.5)-1; float z0 = linDepth(d1);
		for (int i = 0; i < 4; i++){
			ivec2 k = ivec2(i&1, i>>1); ivec2 q = clamp(h0+k, ivec2(0), hm); vec2 b = mix(1.0-fr, fr, vec2(k));
			float w = (b.x*b.y+0.01)*(1e-3+exp(-abs(linDepth(texelFetch(depthtex1, q*2, 0).r)-z0)/z0*20.0));
			f += texelFetch(colortex9, q, 0)*w; fw += w;
		}
		f /= fw; c = c*f.a+f.rgb;
		// ---- glass, particles, rain
		c = c*(1.0-tl.a)+tl.rgb;
		c *= mix(1.0, exp(-fdist*0.35), max(blindness, darknessFactor));
		o = clamp(c, vec3(0.0), vec3(6e4));
		if (any(isnan(o)) || any(isinf(o))) o = vec3(0.0);
	}
#endif
