// Bloom, vertical
#include "/lib/common.glsl"
#include "/lib/bloom.glsl"
#include "/lib/fullscreen.glsl"
#ifdef VSH
	void main(){ fullscreen(); }
#else
	uniform sampler2D colortex10;
	/* RENDERTARGETS: 10 */
	layout(location = 0) out vec4 o;
	void main(){
		o = vec4(0.0, 0.0, 0.0, texelFetch(colortex10, ivec2(2), 0).a);
	#ifdef BLOOM
		int i; vec2 u; if (!bloomTile(uv, i, u)) return;
		float sc = exp2(-float(i)-1.0); float st = exp2(float(i)+1.0)*texel.y*1.9; vec3 s = vec3(0.0); float w = 0.0;
		for (int y = -4; y <= 4; y++){ float k = exp(-float(y*y)*0.16); vec2 q = vec2(uv.x, clamp(u.y+float(y)*st, 0.002, 0.998)*sc); s += textureLod(colortex10, q, 0.0).rgb*k; w += k; }
		o.rgb = s/w;
	#endif
	}
#endif
