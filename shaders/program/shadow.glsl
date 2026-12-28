#include "/lib/common.glsl"
#include "/lib/shadowdistort.glsl"
#if defined SHADOW_SOLID // full blocks: depth only, no texture read, no discard
#ifdef VSH
	void main(){ gl_Position = gl_ProjectionMatrix*(gl_ModelViewMatrix*gl_Vertex); gl_Position.xyz = shadowWarp(gl_Position.xyz); }
#else
	/* RENDERTARGETS: 0 */
	layout(location = 0) out vec4 o;
	void main(){ o = vec4(1.0); }
#endif
#elif defined VSH
	out vec2 uv; out vec4 tint; flat out float kind;
	in vec4 mc_Entity; in vec4 mc_midTexCoord;
	uniform mat4 shadowModelViewInverse;
	#include "/lib/wave.glsl"
	void main(){
		uv = (gl_TextureMatrix[0]*gl_MultiTexCoord0).xy; tint = gl_Color;
		vec4 v = gl_ModelViewMatrix*gl_Vertex;
		float id = mc_Entity.x;
		kind = id == 10010.0 ? 1.0 : id == 10012.0 || id == 10011.0 ? 2.0 : 0.0;
		if (id >= 10001.0 && id <= 10009.0){
			vec3 pl = (shadowModelViewInverse*v).xyz;
			float sl = sat((gl_TextureMatrix[1]*gl_MultiTexCoord1).y*1.0667-0.0333);
			pl += windOffset(pl+cameraPosition, id, gl_MultiTexCoord0.y < mc_midTexCoord.y, sl);
			v = shadowModelView*vec4(pl, 1.0);
		}
		gl_Position = gl_ProjectionMatrix*v;
		gl_Position.xyz = shadowWarp(gl_Position.xyz);
	}
#else
	in vec2 uv; in vec4 tint; flat in float kind;
	uniform sampler2D gtexture;
	/* RENDERTARGETS: 0 */
	layout(location = 0) out vec4 o;
	void main(){
		if (kind > 0.5 && kind < 1.5){ o = vec4(1.0, 1.0, 1.0, 0.25); return; }
		vec4 c = texture(gtexture, uv)*vec4(tint.rgb, 1.0);
		if (c.a < 0.1) discard;
		o = vec4(kind > 1.5 ? mix(vec3(1.0), c.rgb, sat(c.a*1.6)) : c.rgb, 1.0);
	}
#endif
