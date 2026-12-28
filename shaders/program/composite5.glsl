// Bloom, merge: all octaves are summed once at quarter resolution, so the full-size pass needs a single lookup
#include "/lib/common.glsl"
#include "/lib/bloom.glsl"
#include "/lib/fullscreen.glsl"
#ifdef VSH
	void main(){ fullscreen(); }
#else
	uniform sampler2D colortex10;
	#include "/lib/bicubic.glsl"
	/* RENDERTARGETS: 10 */
	layout(location = 0) out vec4 o;
	void main(){
		o = vec4(0.0, 0.0, 0.0, texelFetch(colortex10, ivec2(2), 0).a);
	#ifdef BLOOM
		if (uv.x > 0.5 || uv.y < 0.5) return;
		vec2 u = (uv-vec2(0.0, 0.5))*2.0;
		o.rgb = textureLod(colortex10, bloomUv(0, u), 0.0).rgb*0.27 + textureLod(colortex10, bloomUv(1, u), 0.0).rgb*0.22 + bicubic(bloomUv(2, u))*0.18
		      + bicubic(bloomUv(3, u))*0.14 + bicubic(bloomUv(4, u))*0.11 + bicubic(bloomUv(5, u))*0.08;
	#endif
	}
#endif
