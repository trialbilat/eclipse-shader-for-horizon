// Main lighting: sun, soft shadows, sky ambient, GI, emissives - and the visible sky
#define LOWRES
#include "/lib/common.glsl"
#include "/lib/noise.glsl"
#include "/lib/sky.glsl"
#include "/lib/skysample.glsl"
#include "/lib/fullscreen.glsl"
#ifdef VSH
	flat out vec3 ld; flat out vec3 sd; flat out vec3 sunC; flat out vec3 a0; flat out vec3 ax; flat out vec3 ay; flat out vec3 az;
	void main(){ fullscreen(); ld = lightDirW(); sd = sunDirW(); Light L = getLight(); sunC = L.sun; a0 = L.sh0; ax = L.shx; ay = L.shy; az = L.shz; }
#else
	flat in vec3 ld; flat in vec3 sd; flat in vec3 sunC; flat in vec3 a0; flat in vec3 ax; flat in vec3 ay; flat in vec3 az;
	uniform sampler2D depthtex1, colortex1, colortex2, colortex6, colortex8;
	#include "/lib/shadow.glsl"
	#include "/lib/material.glsl"
	#ifndef SPECIAL_SKY
		#include "/lib/clouds.glsl"
	#endif
	/* RENDERTARGETS: 0 */
	layout(location = 0) out vec3 o;

	#ifndef SPECIAL_SKY
	vec3 celestial(vec3 d){
		vec3 c = vec3(0.0);
		float ex = 1.0-rainStrength;
		vec3 T = airTransmittance(vec3(0.0, Rg+0.3, 0.0), d, haze(), 6);
		// sun with limb darkening
		float a = acos(clamp(dot(d, sd), -1.0, 1.0)), r = a/SUN_R;
		if (r < 1.1) c += T/max(max(T.r, T.g), 0.02)*vec3(1.0, 0.96, 0.90)*38.0*smoothstep(0.0, 0.05, T.r)*smoothstep(1.08, 0.92, r)*mix(0.45, 1.0, sqrt(max0(1.0-r*r)))*ex;
		float tot = 0.0;
	#ifdef SOLAR_ECLIPSE
		vec2 ec = eclipse();
		if (ec.y < 1.0 && a < 0.5){
			float pr0 = radians(sunPathRotation); vec3 px0 = vec3(0.0, sin(pr0), cos(pr0)), py0 = cross(px0, sd);
			vec2 q0 = vec2(dot(d, py0), dot(d, px0))/SUN_R; tot = smoothstep(0.10, 0.0, ec.y);
			c *= smoothstep(1.02, 1.09, length(q0-vec2(ec.x, 0.0))); // the moon's disc
			float an = atan(q0.y, q0.x), R0 = max(length(q0), 1.0);
			float st = texture(noisetex, vec2(an/TAU*2.0, 0.13+R0*0.004)).r*0.6 + texture(noisetex, vec2(an/TAU*5.0, 0.71+R0*0.007)).r*0.4; // streamers follow the angle
			float eq = 1.0+0.55*cos(2.0*an+0.5); // longer along the equator
			float cor = pow(R0, -3.4/eq)*mix(0.35, 1.9, smoothstep(0.30, 0.70, st)) + 1.6*exp(-(R0-1.0)*7.0);
			c += tot*ex*smoothstep(0.99, 1.06, length(q0))*(vec3(0.86, 0.93, 1.0)*cor*0.70 + vec3(1.0, 0.16, 0.10)*exp(-(R0-1.0)*26.0)*smoothstep(0.50, 0.66, st)*2.5);
		}
		tot = smoothstep(0.10, 0.0, ec.y);
	#endif
		float night = max(smoothstep(0.06, -0.16, sd.y), tot*0.45*smoothstep(0.03, 0.10, a))*ex;
		if (night > 0.0){
			// everything rotates with the sky
			float pr = radians(sunPathRotation); vec3 ex1 = vec3(0.0, sin(pr), cos(pr)), b = cross(ex1, sd); vec3 q = vec3(dot(d, sd), dot(d, ex1), dot(d, b));
			// moon
			vec3 md = -sd; float ma = acos(clamp(dot(d, md), -1.0, 1.0)), mr = ma/0.034;
			float occ = 1.0;
			if (mr < 1.05){
				vec2 m = vec2(dot(d, b), dot(d, ex1))/0.034; float z = sqrt(max0(1.0-dot(m, m)));
				float an = float(moonPhase)/8.0*TAU; vec3 sl = vec3(sin(an), 0.0, cos(an));
				float cr = texture(noisetex, m*0.11+0.3).r, cr2 = texture(noisetex, m*0.32+0.7).r;
				float alb = mix(0.42, 1.0, smoothstep(0.36, 0.60, cr))*mix(0.78, 1.1, cr2);
				float li = sat(dot(vec3(m, z), sl)*1.6);
				float e = smoothstep(1.03, 0.95, mr); occ = 1.0-e;
				c += T*vec3(0.92, 0.96, 1.0)*alb*(li*1.25+0.012)*e*night;
			}
			// stars
			vec3 p = q*150.0, cl = floor(p); float h = hash13(cl+7.0);
			if (h > 0.9945){
				vec3 sp = normalize(cl+0.3+0.4*vec3(hash13(cl+1.0), hash13(cl+2.0), hash13(cl+3.0)))*150.0;
				float m = (h-0.9945)/0.0055, tw = 0.75+0.25*sin(frameTimeCounter*(2.0+4.0*m)+h*900.0);
				float s = smoothstep(0.30+0.18*m, 0.0, length(p-sp));
				c += mix(vec3(1.0, 0.72, 0.5), vec3(0.62, 0.78, 1.0), fract(h*3571.0))*s*s*(0.07+1.2*pow(m, 6.0))*tw*T*night*occ*3.0;
			}
			// milky way
			float band = dot(q, normalize(vec3(0.42, 0.55, 0.72)));
			vec2 mu = vec2(atan(q.x, q.z)*0.35, band*0.9);
			float n1 = texture(noisetex, mu*0.9).r, n2 = texture(noisetex, mu*2.3+0.4).r;
			float mw = exp(-sqr(band*3.6))*smoothstep(0.25, 0.8, n1*0.65+n2*0.35); float dust = smoothstep(0.42, 0.62, n2*0.6+n1*0.4)*exp(-sqr(band*11.0));
			#ifdef AURORA
				const float MW = 0.034; const vec3 MWC = vec3(0.66, 0.70, 0.92); // stays behind the aurora
			#else
				const float MW = 0.085; const vec3 MWC = vec3(1.0, 0.74, 0.62);
			#endif
			c += mix(vec3(0.42, 0.50, 0.85), MWC, exp(-sqr(band*6.0)))*mw*(1.0-0.75*dust)*MW*T*night*occ;
		}
		return c;
	}
	#endif

	void main(){
		ivec2 px = ivec2(gl_FragCoord.xy);
		float d = texelFetch(depthtex1, px, 0).r;
		vec3 view = uvToView(uv, d), pl = viewToPlayer(view); vec3 dir = normalize(pl);
		if (d >= 1.0){
		#ifdef SPECIAL_SKY
			o = skyClear(vec3(dir.x, abs(dir.y), dir.z));
			#ifdef WORLD_END
				vec3 p = dir*170.0, cl = floor(p); float h = hash13(cl);
				if (h > 0.993) o += vec3(0.8, 0.7, 1.0)*smoothstep(0.45, 0.0, length(fract(p)-0.5))*pow((h-0.993)/0.007, 4.0);
			#endif
		#else
			o = skyClear(dir);
			if (dir.y > -0.02) o += celestial(dir);
			#if defined CLOUDS || defined AURORA
				vec4 c = textureLod(colortex8, min(uv*RS, RS-texel), 0.0);
				o = o*c.a + c.rgb;
			#endif
		#endif
			return;
		}
		vec4 ga = texelFetch(colortex1, px, 0), gb = texelFetch(colortex2, px, 0);
		Surface s = readSurface(ga, gb);
		vec3 world = pl+cameraPosition, V = -dir;
		float dist = length(pl);
		bool foliage = s.mat == M_PLANT || s.mat == M_LEAF;
		float hand = s.mat == M_HAND ? 1.0 : 0.0;
		// rain-soaked surfaces
		float pud; float film = wetFilm(world, s.ng, s.lm.y, pud)*(1.0-hand); pud *= 1.0-hand;
		s.albedo *= 1.0-film*0.38*(1.0-float(s.metal)); s.n = normalize(mix(s.n, s.ng, max(pud, film*0.7))); s.smoothness = max(s.smoothness, film*0.52);

		Light L = Light(sunC, a0, ax, ay, az);
		float skyl = s.lm.y; float skyA = skyl*skyl*(0.35+0.65*skyl);
		float ndl = dot(s.n, ld), gdl = dot(s.ng, ld);
		// ---- half-res AO/GI, edge aware upsample
		vec4 gi = vec4(0.0); float gw = 0.0; float ld0 = linDepth(d);
		vec2 hp = gl_FragCoord.xy*0.5-0.5; ivec2 h0 = ivec2(floor(hp + (vec2(bn(), ign(gl_FragCoord.xy+float(frameCounter&31)*5.3))-0.5)*1.4));
		ivec2 hm = ivec2(viewSize*RS*0.5)-1;
		for (int i = 0; i < 4; i++){
			ivec2 q = clamp(h0 + ivec2(i&1, i>>1), ivec2(0), hm);
			float w = 1e-4 + exp(-abs(linDepth(texelFetch(depthtex1, q*2, 0).r)-ld0)/ld0*60.0);
			gi += texelFetch(colortex6, q, 0)*w; gw += w;
		}
		gi /= gw;
		float ao = mix(1.0, gi.a, AO_STRENGTH)*mix(1.0, s.ao, 0.45*AO_STRENGTH); if (hand > 0.0) ao = 1.0;
		vec3 aoC = pow(vec3(ao), 1.0/(1.0+s.albedo*0.9)); // coloured multi-bounce occlusion

		vec3 dif = vec3(0.0), spec = vec3(0.0);
	#ifndef SPECIAL_SKY
		bool lit = s.lm.y > 0.02 && sunC.g > 1e-4; // caves never pay for shadows
		float sss = 0.0; vec3 sh = vec3(0.0);
		if (lit && (gdl > 0.0 || foliage)) sh = shadowFull(pl, s.mat == M_PLANT ? vec3(0.0, 1.0, 0.0) : s.ng, sat(gdl), foliage, skyl, sss);
		#ifdef CONTACT_SHADOWS
		if (!foliage && hand < 0.5 && sh.g > 0.01 && dist < 64.0){ // tiny screen-space trace restores detail the map misses
			vec3 lv = dirToView(ld); float len = min(0.035*dist+0.10, 0.6); float occ = 0.0; float j = bn();
			for (int i = 0; i < 4; i++){
				vec3 q = view + lv*len*(float(i)+j+0.3)/4.0; vec3 u = viewToUv(q);
				float z = linDepth(texelFetch(depthtex1, ivec2(u.xy*RS*viewSize), 0).r), dz = -q.z-z;
				if (dz > 0.0008*dist+0.012 && dz < 0.25+0.01*dist) occ = 1.0;
			}
			sh *= 1.0-occ*0.85;
		}
		#endif
		vec3 sun = sunC*(sh.r+sh.g+sh.b+sss > 0.0 ? cloudShadow(world, ld) : 1.0);
		if (foliage){
			float cs = dot(dir, ld);
			float wrap = s.mat == M_PLANT ? 0.55+0.45*sat(ld.y*1.5) : sat(ndl*0.75+0.25);
			float thru = 0.30 + 1.15*pow(sat(cs*0.5+0.5), 5.0);
			vec3 tint = min(s.albedo/max(sqrt(lum(s.albedo)), 0.05)*0.55, vec3(0.62)); // transmitted light is more saturated
			dif += sun*(sh*wrap*0.72*s.albedo + sss*thru*tint*s.albedo*1.55)*(1.0-0.58*max(s.albedo.r, max(s.albedo.g, s.albedo.b)));
			spec += sun*sh*ggx(s.n, V, ld, 0.62)*0.03*sat(ndl);
		} else {
			float nl = sat(ndl)*smoothstep(0.0, 0.08, gdl);
			if (s.mat == M_SNOW) nl = sat(nl*0.85+0.10);
			if (!s.metal) dif += sun*sh*nl*s.albedo;
			float rough = 1.0-s.smoothness; vec3 H = normalize(ld+V); vec3 F = s.f0+(1.0-s.f0)*pow5(1.0-sat(dot(H, V)));
			spec += sun*sh*nl*min(ggx(s.n, V, ld, max(rough, 0.12)), 60.0)*F*PI*0.32;
			if (s.mat == M_SAND || s.mat == M_SNOW){ // glitter
				vec3 c = floor(world*16.0+0.01)+floor(V*22.0); float g = hash13(c); spec += sun*sh*nl*step(0.9965, g)*0.9*exp(-dist*0.06);
			}
		}
		vec3 amb = ambient(L, s.n)*skyA;
	#else
		vec3 amb = ambient(L, s.n)*2.2;
		#ifdef WORLD_END
			amb += vec3(0.46, 0.34, 0.66)*0.22*sat(dot(s.n, normalize(vec3(0.35, 0.85, 0.4))));
		#endif
	#endif
		#ifndef SPECIAL_SKY
		if (skyA > 0.02 && s.mat != M_PLANT && !s.metal && hand < 0.5){ // broad sky reflection gives materials their sheen
			vec3 R = reflect(dir, s.n); float nv = sat(dot(s.n, V)); float g = s.smoothness*s.smoothness;
			vec3 F = s.f0*0.6+(max(vec3(s.smoothness), s.f0)-s.f0)*pow5(1.0-nv)*0.42;
			spec += min(skyClear(normalize(vec3(R.x, max(R.y, 0.04), R.z))), vec3(6.0))*F*skyA*ao*smoothstep(-0.25, 0.25, R.y)*(0.15+2.2*g)*smoothstep(0.75, 0.55, s.smoothness)*(s.mat == M_LEAF ? 0.12 : 1.0);
		}
		#endif
		vec3 bl = blockLight(max(s.lm.x, sat(float(max(heldBlockLightValue, heldBlockLightValue2))/15.0 - dist*0.055)*1.0));
		// block light wraps with a bit of shape from the normal map
		float shape = 0.78+0.22*sat(dot(s.n, normalize(s.ng+V*0.6)));
		float cave = 1.0-skyA;
		vec3 mn = vec3(0.0105, 0.0125, 0.0170)*CAVE_BRIGHTNESS*(0.4+0.6*cave) + nightVision*vec3(0.30, 0.34, 0.40);
		vec3 kd = s.metal ? vec3(0.0) : s.albedo;
		dif += kd*((amb + mn*(0.75+0.25*s.n.y))*aoC + bl*shape*mix(vec3(1.0), aoC, 0.65) + gi.rgb*GI_STRENGTH*0.95);
		if (s.metal) dif += s.albedo*(amb*0.12+bl*0.22+mn)*aoC;
		o = dif + spec + s.emission;
		o = max(o, vec3(0.0));
	}
#endif
