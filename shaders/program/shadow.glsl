#include "/lib/common.glsl"
#include "/lib/shadowdistort.glsl"
#if defined SHADOW_SOLID // full blocks: depth only, no texture read, no discard
#ifdef VSH
	uniform mat4 shadowModelViewInverse;
	void main(){
		vec4 v = gl_ModelViewMatrix*gl_Vertex;
		gl_Position = gl_ProjectionMatrix*v; gl_Position.xyz = shadowWarp(gl_Position.xyz);
		// Faces turned away from the light, and caves no daylight reaches, are hidden behind the ground above them, as long as
		// the light enters that ground (up to 64 blocks higher) inside the shadow distance. With a low sun it often does not.
		// Corners can differ, so only the depth moves out of range, never the outline.
		vec3 L = shadowModelViewInverse[2].xyz; vec2 enter = (shadowModelViewInverse*v).xz + L.xz/max(L.y, 0.05)*64.0;
		bool hidden = (gl_NormalMatrix*gl_Normal).z < -0.001 || (gl_TextureMatrix[1]*gl_MultiTexCoord1).y < 0.04;
		if (hidden && length(enter) < min(shadowDistance, far)-16.0) gl_Position.z = 2.0;
	}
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
		vec4 v = gl_ModelViewMatrix*gl_Vertex; bool skip = false;
		float id = mc_Entity.x;
		if (id == 10004.0 && (gl_NormalMatrix*gl_Normal).z < -0.001){ gl_Position = vec4(2.0, 2.0, 2.0, 1.0); kind = 0.0; return; } // undersides of leaf blocks
		kind = id == 10010.0 ? 1.0 : id == 10012.0 || id == 10011.0 ? 2.0 : 0.0;
		if (id >= 10001.0 && id <= 10009.0){
			vec3 pl = (shadowModelViewInverse*v).xyz;
			skip = id != 10004.0 && dot(pl.xz, pl.xz) > 56.0*56.0; // distant grass is thinner than a shadow texel
			float sl = sat((gl_TextureMatrix[1]*gl_MultiTexCoord1).y*1.0667-0.0333);
			if (!skip) pl += windOffset(pl+cameraPosition, id, gl_MultiTexCoord0.y < mc_midTexCoord.y, sl);
			v = shadowModelView*vec4(pl, 1.0);
		}
		gl_Position = gl_ProjectionMatrix*v;
		gl_Position.xyz = shadowWarp(gl_Position.xyz);
		if (skip) gl_Position.z = 2.0;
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
