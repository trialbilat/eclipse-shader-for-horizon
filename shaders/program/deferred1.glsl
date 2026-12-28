// Half-resolution volumetric clouds and aurora, temporally accumulated
#define LOWRES
#include "/lib/common.glsl"
#include "/lib/noise.glsl"
#include "/lib/sky.glsl"
#include "/lib/skysample.glsl"
#include "/lib/aurora.glsl"
#include "/lib/fullscreen.glsl"
#ifdef VSH
	flat out vec3 ld; flat out vec3 sunC; flat out vec3 aU; flat out vec3 aD; flat out float auN;
	void main(){ fullscreen(); ld = lightDirW(); Light L = getLight(); sunC = L.sun*1.25; aU = L.sh0+L.shy*0.8; aD = L.sh0-L.shy*0.35;
	#ifdef AURORA
		auN = auroraNight(sunDirW())*AURORA_STRENGTH;
	#else
		auN = 0.0;
	#endif
	}
#else
	flat in vec3 ld; flat in vec3 sunC; flat in vec3 aU; flat in vec3 aD; flat in float auN;
	#include "/lib/clouds.glsl"
	uniform sampler2D depthtex1, colortex8, colortex4;
	/* RENDERTARGETS: 8 */
	layout(location = 0) out vec4 o;
	void main(){
		o = vec4(0.0, 0.0, 0.0, 1.0);
		// skip pixels that are fully covered by terrain (one pixel of margin for the upsample)
		ivec2 c = ivec2(gl_FragCoord.xy)*2; float m = 0.0;
		for (int i = 0; i < 5; i++) m = max(m, texelFetch(depthtex1, clamp(c+(i < 4 ? ivec2(i&1, i>>1)*4-ivec2(2) : ivec2(0)), ivec2(0), ivec2(viewSize*RS)-1), 0).r);
		if (m < 1.0) return;
		vec3 dir = normalize(viewToPlayer(uvToView(uv, 1.0)));
		// reproject through the cloud base; half of the pixels march each frame, the rest reuse history
		vec2 pu = reproject(dir*clamp((CB-cameraPosition.y)/max(dir.y, 0.03), 400.0, 9000.0));
		bool ok = all(lessThan(abs(pu-0.5), vec2(0.4995))) && frameCounter > 2 && texelFetch(colortex4, ivec2(pu*viewSize), 0).a > 9000.0;
		vec4 h = ok ? textureLod(colortex8, clamp(pu*RS, texel, RS-texel), 0.0) : vec4(0.0);
		if (any(isnan(h))) ok = false;
	#ifdef TAA
		ivec2 ck = ivec2(gl_FragCoord.xy)>>3; // 8x8 tiles: whole thread groups skip the march
		if (ok && ((ck.x+ck.y+frameCounter)&1) == 1){ o = h; return; }
	#endif
	#ifdef CLOUDS
		float dist;
		o = marchClouds(dir, cameraPosition, ld, sunC, aU, aD, bn(), CLOUD_STEPS, dist);
	#endif
	#ifdef AURORA
		if (auN > 0.0 && o.a > 0.01) o.rgb += aurora(dir, bn(), CLOUD_STEPS+6)*auN*AURORA_E*o.a; // clouds pass in front
	#endif
		if (ok) o = mix(o, h, 0.80);
	}
#endif
