// Half-resolution volumetric light: sun shafts, ground mist, underwater god rays
#define LOWRES
#include "/lib/common.glsl"
#include "/lib/noise.glsl"
#include "/lib/sky.glsl"
#include "/lib/skysample.glsl"
#include "/lib/fullscreen.glsl"
#ifdef VSH
	flat out vec3 ld; flat out vec3 sunC; flat out vec3 amb; flat out float mist;
	void main(){
		fullscreen(); ld = lightDirW(); Light L = getLight(); sunC = L.sun; amb = L.sh0+L.shy*0.3;
		float sy = sunDirW().y; float lowSun = exp(-sqr((sy-0.12)*3.4)); float morning = sunAngle < 0.25 || sunAngle > 0.9 ? 1.0 : 0.45;
		mist = FOG_DENSITY*(0.22 + 1.15*lowSun*morning + 0.55*smoothstep(0.0, -0.2, sy) + 3.0*rainStrength);
	}
#else
	flat in vec3 ld; flat in vec3 sunC; flat in vec3 amb; flat in float mist;
	uniform sampler2D depthtex0, depthtex1, colortex7;
	#include "/lib/shadow.glsl"
	#ifndef SPECIAL_SKY
		#include "/lib/clouds.glsl"
	#endif
	/* RENDERTARGETS: 9 */
	layout(location = 0) out vec4 o;
	void main(){
		ivec2 px = ivec2(gl_FragCoord.xy)*2;
		float d = texelFetch(depthtex1, px, 0).r; vec4 wl = texelFetch(colortex7, px, 0);
		vec2 u0 = (vec2(px)+0.5)/(viewSize*RS);
		vec3 pl = viewToPlayer(uvToView(u0, d)); float dist = length(pl); vec3 dir = pl/dist;
		if (wl.a > 0.5) dist = min(dist, wl.b);
		o = vec4(0.0, 0.0, 0.0, 1.0);
		float eyeSky = float(eyeBrightnessSmooth.y)/240.0;
		float dt0 = bn(); float cs = dot(dir, ld);
		if (isEyeInWater == 1){
			dist = min(dist, 60.0); vec3 S = vec3(0.0); vec3 ext = WATER_ABS+WATER_SCT*1.6;
			float ph = 0.55*phaseHG(cs, 0.72)+0.45*0.0796; float prev = 0.0;
			for (int i = 0; i < VL_STEPS+2; i++){
				float t = pow((float(i)+dt0)/float(VL_STEPS+2), 1.5)*dist, dt = 1.5*sqrt((float(i)+dt0)/float(VL_STEPS+2))*dist/float(VL_STEPS+2);
				vec3 p = dir*t; vec3 s = shadowWarp(playerToShadow(p))*0.5+0.5; float dep = max0((s.z-textureLod(shadowtex0, s.xy, 0.0).r)*1024.2);
				float v = textureLod(shadowtex1, vec3(s.xy, s.z), 0.0);
				float c = caustics(p+cameraPosition, ld, dep+0.6);
				S += exp(-ext*t)*dt*(sunC*PI*v*exp(-ext*min(dep, 40.0))*ph*mix(1.0, c, 0.85) + amb*0.55*eyeSky*exp(-ext*min(dep, 14.0)*0.6));
			}
			o = vec4(S*vec3(0.0042, 0.0165, 0.0205)*1.7, 0.0); o.a = 1.0; return; // extinction is applied per pixel later
		}
		if (isEyeInWater >= 2){ o = vec4(isEyeInWater == 2 ? vec3(2.6, 0.55, 0.06) : vec3(0.55, 0.65, 0.75)*lum(amb), exp(-dist*1.6)); o.rgb *= 1.0-o.a; return; }
	#ifdef SPECIAL_SKY
		#ifdef WORLD_END
			o.a = d >= 1.0 ? 1.0 : exp(-pow(dist*0.0042*FOG_DENSITY, 1.5)); o.rgb = amb*0.9*(1.0-o.a);
		#else
			o.a = exp(-pow(min(dist, far)*0.0105*FOG_DENSITY, 1.3)); o.rgb = amb*1.45*(1.0-o.a);
		#endif
	#else
	#ifdef VOLUMETRICS
		dist = min(dist, far*1.05);
		float ph = 0.55*phaseHG(cs, 0.70) + 0.45*phaseHG(cs, 0.12);
		vec3 S = vec3(0.0); float T = 1.0;
		for (int i = 0; i < VL_STEPS; i++){
			float x = (float(i)+dt0)/float(VL_STEPS); float t = x*x*dist, dt = 2.0*x*dist/float(VL_STEPS);
			vec3 p = dir*t, wp = p+cameraPosition;
			float h = max0(wp.y-62.0);
			float n = texture(noisetex, (wp.xz+cloudWind()*0.35+wp.y*0.8)*(1.0/170.0)).r;
			float den = mist*(0.0030*exp(-h/13.0)*smoothstep(0.18, 0.75, n)*1.9 + 0.00085*exp(-h/75.0));
			float v = shadowFast(p); if (v > 0.0 && (i&1) == 0) v *= cloudShadow(wp, ld);
			float a = den*dt; float e = exp(-a);
			S += T*(1.0-e)*(sunC*PI*ph*v*1.35 + amb*0.92*mix(eyeSky, max(eyeSky, 0.6), sat(t/64.0))); T *= e;
		}
		o = vec4(S, T);
	#endif
	#endif
	}
#endif
