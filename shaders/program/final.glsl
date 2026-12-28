// Lens and film: sharpening, bloom, exposure, filmic tone curve, grade
#include "/lib/common.glsl"
#include "/lib/bloom.glsl"
#include "/lib/noise.glsl"
#include "/lib/fullscreen.glsl"
/*
const int colortex0Format  = R11F_G11F_B10F;
const int colortex1Format  = RGBA16;
const int colortex2Format  = RGBA8;
const int colortex3Format  = RGBA16F;
const int colortex4Format  = RGBA16F;
const int colortex5Format  = RGBA16F;
const int colortex6Format  = RGBA16F;
const int colortex7Format  = RGBA16F;
const int colortex8Format  = RGBA16F;
const int colortex9Format  = RGBA16F;
const int colortex10Format = RGBA16F;
*/
const bool colortex0Clear = false;
const bool colortex1Clear = false;
const bool colortex2Clear = false;
const bool colortex4Clear = false;
const bool colortex5Clear = false;
const bool colortex6Clear = false;
const bool colortex8Clear = false;
const bool colortex9Clear = false;
const bool colortex10Clear = false;
#ifdef VSH
	void main(){ fullscreen(); }
#else
	uniform sampler2D colortex0, colortex10;
	#include "/lib/bicubic.glsl"
	layout(location = 0) out vec4 o;
	vec3 film(vec3 c){ // AgX-style: highlights bleach naturally, colours stay rich
		const mat3 M = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
		const mat3 I = mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
		c = M*c; c = clamp((log2(max(c, vec3(1e-10)))+12.47393)/(4.026069+12.47393), 0.0, 1.0);
		vec3 x2 = c*c, x4 = x2*x2;
		c = 15.5*x4*x2 - 40.14*x4*c + 31.96*x4 - 6.868*x2*c + 0.4298*x2 + 0.1191*c - 0.00232;
		// look: deeper contrast, richer colour
		c = pow(max(c, vec3(0.0)), vec3(1.56*CONTRAST))*1.095; float l = lum(c); c = l+(c-l)*1.30*SATURATION;
		return I*c;
	}
	void main(){
		ivec2 p = ivec2(gl_FragCoord.xy), m = ivec2(viewSize)-1;
		vec3 c = texelFetch(colortex0, p, 0).rgb;
		if (SHARPENING > 0.0){ // contrast-adaptive sharpening
			vec3 a = texelFetch(colortex0, clamp(p+ivec2(0, 1), ivec2(0), m), 0).rgb, b = texelFetch(colortex0, clamp(p-ivec2(0, 1), ivec2(0), m), 0).rgb, d = texelFetch(colortex0, clamp(p+ivec2(1, 0), ivec2(0), m), 0).rgb, e = texelFetch(colortex0, clamp(p-ivec2(1, 0), ivec2(0), m), 0).rgb;
			float l0 = lum(c), la = lum(a), lb = lum(b), lc = lum(d), le = lum(e); float mn = min(l0, min(min(la, lb), min(lc, le))), mx = max(l0, max(max(la, lb), max(lc, le)));
			float k = sqrt(sat(mn/max(mx, 1e-5)))*0.17*SHARPENING;
			c = max0((c-(a+b+d+e)*k)/(1.0-4.0*k));
		}
	#ifdef BLOOM
		vec3 b = bicubic(clamp(uv, 3.0*texel, 1.0-3.0*texel)*0.5+vec2(0.0, 0.5));
		c = mix(c, b, 0.075*BLOOM_STRENGTH*(1.0+1.2*rainStrength));
	#endif
		c *= texelFetch(colortex10, ivec2(2), 0).a*1.80;
	#ifdef VIGNETTE
		vec2 q = uv-0.5; c *= 1.0-dot(q, q)*0.55;
	#endif
		// grade: cool shadows, warm highlights
		float l = lum(c); c *= mix(vec3(0.97, 0.995, 1.05), vec3(1.012, 1.0, 0.985), smoothstep(0.02, 0.9, l));
		c = film(c);
		c += (vec3(blueNoise())-0.5)/255.0;
		o = vec4(sat(c), 1.0);
	}
#endif
