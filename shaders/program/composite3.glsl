// Bloom, horizontal: six octaves packed in one half-size atlas. Alpha carries the smoothed auto exposure.
#include "/lib/common.glsl"
#include "/lib/bloom.glsl"
#include "/lib/sky.glsl"
#include "/lib/fullscreen.glsl"
#ifdef VSH
	uniform sampler2D colortex0, colortex10;
	flat out float expo;
	void main(){
		fullscreen(); float s = 0.0, w = 0.0;
		for (int y = 0; y < 7; y++) for (int x = 0; x < 9; x++){
			vec2 p = (vec2(x, y)+0.5)/vec2(9.0, 7.0); vec2 e = p-vec2(0.5, 0.45); float k = exp(-dot(e, e)*3.2);
			float l = lum(textureLod(colortex0, p, 6.0).rgb); k *= 1.0+1.6*sat(l*0.12); s += log2(min(l, 60.0)+0.0006)*k; w += k;
		}
		float L = exp2(s/w);
		float t = 0.38*EXPOSURE/pow(L+0.0012, 0.62); t = clamp(t, 0.10, 2.5)*(1.0-0.12*rainStrength)*(1.0-0.22*totality());
		float p = texelFetch(colortex10, ivec2(2), 0).a;
		expo = p > 0.0 && frameCounter > 6 ? mix(p, t, 1.0-exp(-frameTime*(t < p ? 2.4 : 1.1))) : t;
	}
#else
	const bool colortex0MipmapEnabled = true;
	flat in float expo;
	uniform sampler2D colortex0;
	/* RENDERTARGETS: 10 */
	layout(location = 0) out vec4 o;
	void main(){
		o = vec4(0.0, 0.0, 0.0, expo);
	#ifdef BLOOM
		int i; vec2 u; if (!bloomTile(uv, i, u)) return;
		float st = exp2(float(i)+1.0)*texel.x*1.9; vec3 s = vec3(0.0); float w = 0.0;
		for (int x = -4; x <= 4; x++){ float k = exp(-float(x*x)*0.16); vec3 c = textureLod(colortex0, u+vec2(float(x)*st, 0.0), float(i)+1.0).rgb; s += min(c, vec3(180.0))*k; w += k; }
		o.rgb = s/w;
	#endif
	}
#endif
