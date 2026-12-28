// Sky map: clear sky + sky with clouds for reflections. Refreshed a slice at a time, so it is almost free.
#include "/lib/common.glsl"
#include "/lib/noise.glsl"
#include "/lib/sky.glsl"
#include "/lib/skysample.glsl"
#include "/lib/aurora.glsl"
#ifdef VSH
	flat out vec3 sd; flat out vec3 ld; flat out vec3 sunC;
	#include "/lib/fullscreen.glsl"
	void main(){
		fullscreen();
		sd = sunDirW(); ld = lightDirW();
	#ifndef SPECIAL_SKY
		vec3 o = vec3(0.0, Rg+0.12, 0.0);
		vec3 s = airTransmittance(o, sd, haze()*0.8, 12)*SUN_E*smoothstep(-0.045, 0.02, sd.y), m = airTransmittance(o, -sd, haze()*0.8, 8)*MOON_E*moonPhaseLight()*smoothstep(0.0, 0.12, -sd.y);
		sunC = (ld.y > 0.0 && dot(ld, sd) > 0.0 ? s : m)/PI*mix(1.0, 0.10, rainStrength)*1.18*SUN_BRIGHTNESS*(ld.y > 0.0 && dot(ld, sd) > 0.0 ? eclipse().y*0.997+0.003 : 1.0);
		sunC *= smoothstep(0.0, 0.035, abs(sd.y)+0.004); // hide the sun/moon shadow swap
	#else
		sunC = vec3(0.0);
	#endif
	}
#else
	#include "/lib/fullscreen.glsl"
	flat in vec3 sd; flat in vec3 ld; flat in vec3 sunC;
	#ifndef SPECIAL_SKY
		#include "/lib/clouds.glsl"
	#endif
	/* RENDERTARGETS: 5 */
	layout(location = 0) out vec4 o;
	vec3 specialSky(vec3 d){
	#ifdef WORLD_END
		float n = texture(noisetex, d.xz/(1.2+abs(d.y))*0.35+frameTimeCounter*0.0008).r, m = texture(noisetex, d.zx/(1.2+abs(d.y))*0.9-frameTimeCounter*0.0011).r;
		float neb = pow(sat(n*m*3.2-0.35), 1.6);
		return vec3(0.0075, 0.0042, 0.0140)*(1.3-0.8*d.y) + mix(vec3(0.50, 0.10, 0.72), vec3(0.08, 0.36, 0.70), smoothstep(0.35, 0.65, m))*neb*0.30;
	#else
		vec3 f = toLinear(fogColor); return mix(vec3(lum(f)), f, 0.8)*0.62 + vec3(0.034, 0.014, 0.008);
	#endif
	}
	void main(){
		ivec2 p = ivec2(gl_FragCoord.xy);
		if (p.y < 2){ // light data
			if (p.x == 0){ o = vec4(sunC, 1.0); return; }
			if (p.x > 4){ o = vec4(0.0); return; }
			vec3 a = vec3(0.0), x = a, y = a, z = a;
			const int N = 40;
			for (int i = 0; i < N; i++){
				float h = (float(i)+0.5)/float(N); float r = sqrt(1.0-h*h), f = float(i)*2.3999632; vec3 d = vec3(cos(f)*r, h, sin(f)*r);
				vec3 c = textureLod(colortex5, skyUv(d), 0.0).rgb; c = min(c, vec3(9.0));
				a += c; x += c*d.x; y += c*d.y; z += c*d.z;
			}
			// upper hemisphere from the sky, lower hemisphere from sunlit ground bounce
			#ifndef SPECIAL_SKY
			float ns = 1.0/nightSky(sd); a *= ns; x *= ns; y *= ns; z *= ns; // undo the darker night sky
			#endif
			a *= 0.5/float(N); x *= 1.0/float(N); y *= 1.0/float(N); z *= 1.0/float(N);
			#if defined AURORA && !defined SPECIAL_SKY
				vec3 ag = AURORA_GLOW*auroraNight(sd)*AURORA_STRENGTH*AURORA_E*0.013; a += ag; y += ag*0.7; // the world picks up its colour
			#endif
			#ifndef SPECIAL_SKY
				vec3 sl = vec3(0.0105, 0.0130, 0.0175)*rainStrength*smoothstep(0.0, -0.2, sd.y); a += sl; y += sl*0.6; // storms at night stay dark, not black
			#endif
			vec3 g = (sunC*max0(ld.y) + a*1.1)*vec3(0.17, 0.165, 0.12);
			a += g*0.5; y -= g*0.5;
			a *= AMBIENT_BRIGHTNESS; x *= AMBIENT_BRIGHTNESS; y *= AMBIENT_BRIGHTNESS; z *= AMBIENT_BRIGHTNESS;
			o = vec4(p.x == 1 ? a : p.x == 2 ? x : p.x == 3 ? y : z, 1.0); return;
		}
		bool upper = p.y >= 256;
		int slot = (p.y&255)>>3; // each frame redraws one band, 1/32 of the map; whole bands keep GPU threads coherent
		bool fresh = frameCounter < 8;
		if (!fresh && slot != (frameCounter*13&31)){ o = texelFetch(colortex5, p, 0); return; }
		vec3 d = skyUvInv(vec2(p.x, p.y&255)+0.5);
	#ifdef SPECIAL_SKY
		o = vec4(specialSky(d), 1.0);
	#else
		if (!upper){ o = vec4(skyRadiance(d, sd), 1.0); return; }
		vec3 c = texelFetch(colortex5, p-ivec2(0, 256), 0).rgb, h = texelFetch(colortex5, p, 0).rgb;
		float dt = bn(), nw = any(isnan(h)) ? 1.0 : fresh ? 1.0/float(max(frameCounter, 1)) : 0.40; // jittered steps, averaged over refreshes
		#ifdef AURORA
			float an = auroraNight(sd); if (an > 0.0) c += aurora(d, dt, 16)*an*AURORA_STRENGTH*AURORA_E;
		#endif
		#ifdef CLOUDS
			Light L = getLight(); float dist;
			vec4 k = marchClouds(d, cameraPosition, ld, L.sun*1.25, L.sh0+L.shy*0.8, L.sh0-L.shy*0.35, dt, 8, dist);
			c = c*k.a+k.rgb;
		#endif
		o = vec4(mix(h, c, nw), 1.0);
	#endif
	}
#endif
