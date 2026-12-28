#include "/lib/shadowdistort.glsl"
uniform sampler2D shadowtex0;        // everything, raw depth
uniform sampler2DShadow shadowtex1;  // opaque only, hardware PCF
uniform sampler2D shadowcolor0;      // rgb tint, a: 1 opaque/glass, 0.25 water

const vec3 WATER_ABS = vec3(0.30, 0.070, 0.045)/WATER_CLARITY; // absorption per block
const vec3 WATER_SCT = vec3(0.0035, 0.0125, 0.0155);

vec3 playerToShadow(vec3 p){
	vec3 s = (shadowModelView*vec4(p, 1.0)).xyz;
	return vec3(shadowProjection[0].x*s.x, shadowProjection[1].y*s.y, shadowProjection[2].z*s.z) + shadowProjection[3].xyz;
}
float caustics(vec3 world, vec3 ld, float depth){
	vec2 p = (world.xz + ld.xz/max(ld.y, 0.25)*depth)*(1.0/15.0);
	float t = frameTimeCounter*0.020;
	float a = texture(noisetex, p + vec2(t, t*0.6)).g, b = texture(noisetex, p*1.27 + vec2(-t*0.8, t*0.9) + 0.4).g;
	float c = min(a, b)*13.0 + (a+b)*0.65;
	return mix(1.0, 0.30 + c, sat(depth*0.7)*exp(-depth*0.055));
}
// cheap single tap (fog, translucents)
float shadowFast(vec3 player){
	vec3 s = shadowWarp(playerToShadow(player))*0.5+0.5;
	if (any(greaterThan(abs(s-0.5), vec3(0.5)))) return 1.0;
	return textureLod(shadowtex1, vec3(s.xy, s.z-0.0004), 0.0);
}
// full quality: soft contact-hardening shadow, coloured glass, water caustics
vec3 shadowFull(vec3 player, vec3 n, float ndl, bool foliage, float skyl, out float sss){
	sss = 0.0;
	vec3 s0 = playerToShadow(player);
	float bend = shadowBend(s0.xy);
	float texW = bend*(1.0+2.0*length(s0.xy))*2.0*shadowDistance/float(shadowMapResolution);
	vec3 off = n*(0.025 + texW*(foliage ? 0.6 : 1.6)*(1.0-0.5*ndl));
	vec3 s = playerToShadow(player + off);
	bend = shadowBend(s.xy);
	float edge = max(abs(s.x), abs(s.y));
	float fade = smoothstep(0.82, 0.98, edge);
	float distant = sat(skyl*6.0-4.6); // beyond the map, trust the lightmap
	if (fade >= 1.0 || abs(s.z) > 1.0){ sss = distant*0.35; return vec3(distant); }
	const float zRange = 256.05;
	float zc = s.z*0.25*0.5+0.5 - 0.00006;
	float rot = bn();
	float unit = 1.0/(2.0*shadowDistance); // blocks -> uv before warp
	float pen = 0.022; bool open = false;
#ifdef SOFT_SHADOWS
	{
		float sum = 0.0, cnt = 0.0; float R = 1.5*unit;
		for (int i = 0; i < 5; i++){
			vec2 q = s.xy + vogel(i, 5, rot)*R*2.0;
			float z = textureLod(shadowtex0, q/shadowBend(q)*0.5+0.5, 0.0).r;
			float d = (zc-z)*zRange*4.0;
			if (d > 0.02){ sum += min(d, 40.0); cnt += 1.0; }
		}
		if (cnt > 0.0) pen = clamp(sum/cnt*0.026, 0.018, 0.9);
		else open = true; // nothing nearby blocks the sun: one filtered tap settles it
	}
#endif
	float vis = 0.0;
	float r = max(pen*unit*2.0, 1.1*bend*(1.0+2.0*length(s.xy))*2.0/float(shadowMapResolution));
	if (open) vis = textureLod(shadowtex1, vec3(s.xy/bend*0.5+0.5, zc), 0.0);
	else {
		for (int i = 0; i < SHADOW_SAMPLES; i++){
			vec2 q = s.xy + vogel(i, SHADOW_SAMPLES, rot)*r;
			vis += textureLod(shadowtex1, vec3(q/shadowBend(q)*0.5+0.5, zc), 0.0);
		}
		vis /= float(SHADOW_SAMPLES);
	}
	if (foliage && vis > 0.87) sss = vis; // already brighter than anything that could bleed through
	else if (foliage){ // light bleeding through leaves and grass blades
		float a = 0.0;
		for (int i = 0; i < 3; i++){
			vec2 q = s.xy + vogel(i, 3, rot)*0.32*unit*2.0;
			a += textureLod(shadowtex1, vec3(q/shadowBend(q)*0.5+0.5, zc - (0.25+0.9*float(i))/(zRange*4.0)), 0.0);
		}
		sss = max(vis, a*0.29);
	}
	vec3 col = vec3(vis);
	if (!open && (vis > 0.0 || sss > 0.0)){ // glass and water would have shown up as blockers
		vec2 q = s.xy + vogel(1, 4, rot)*0.05*unit*2.0;
		vec2 uv = q/shadowBend(q)*0.5+0.5;
		float z0 = textureLod(shadowtex0, uv, 0.0).r;
		float d = (zc-z0)*zRange*4.0;
		if (d > 0.08){
			vec4 c = textureLod(shadowcolor0, uv, 0.0);
			if (c.a < 0.5){
				vec3 w = exp(-(WATER_ABS+WATER_SCT)*min(d, 40.0));
#ifdef CAUSTICS
				w *= caustics(player+cameraPosition, lightDirW(), d);
#endif
				col *= w; sss *= w.g;
			} else { vec3 t = c.rgb*c.rgb; col *= t; sss *= lum(t); }
		}
	}
	sss = mix(sss, distant*0.35, fade);
	return mix(col, vec3(distant), fade);
}
