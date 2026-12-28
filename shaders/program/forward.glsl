// Everything drawn on top of the lit scene: water surface data, glass, particles, rain, beams, glints
#include "/lib/common.glsl"
#include "/lib/sky.glsl"
#include "/lib/skysample.glsl"
#ifdef VSH
	out vec2 uv; out vec2 lm; out vec4 tint; out vec3 pl; out vec3 nrm; flat out float kind; flat out vec3 amb; flat out vec3 sunC; flat out vec3 ld;
	#ifdef FW_WATER
		in vec4 mc_Entity;
	#endif
	void main(){
		uv = (gl_TextureMatrix[0]*gl_MultiTexCoord0).xy; lm = sat(((gl_TextureMatrix[1]*gl_MultiTexCoord1).xy-0.03125)*1.06667); tint = gl_Color;
		nrm = normalize(dirToWorld(gl_NormalMatrix*gl_Normal));
		vec3 view = (gl_ModelViewMatrix*gl_Vertex).xyz; pl = viewToPlayer(view); kind = 0.0;
	#ifdef FW_WATER
		if (mc_Entity.x == 10010.0) kind = 1.0; else if (mc_Entity.x == 10011.0) kind = 2.0;
	#endif
		Light L = getLight(); sunC = L.sun; amb = ambient(L, vec3(0.0, 0.6, 0.0)); ld = normalize(dirToWorld(shadowLightPosition));
		gl_Position = gl_ProjectionMatrix*vec4(view, 1.0);
	#if defined FW_GLINT // older Iris draws the shimmer as its own pass: it has to line up with the item, and the hand is never jittered
		if (abs(gl_ProjectionMatrix[2][2]) > 0.5) gl_Position.xy += taaJitter()*gl_Position.w;
	#elif !defined GB_HAND
		gl_Position.xy += taaJitter()*gl_Position.w;
	#endif
	#if RENDER_SCALE < 100
		gl_Position.xy = gl_Position.xy*RS + gl_Position.w*(RS-1.0);
	#endif
	}
#else
	in vec2 uv; in vec2 lm; in vec4 tint; in vec3 pl; in vec3 nrm; flat in float kind; flat in vec3 amb; flat in vec3 sunC; flat in vec3 ld;
	uniform sampler2D gtexture;
	#include "/lib/noise.glsl"
	#include "/lib/shadow.glsl"
	#include "/lib/material.glsl"
	/* RENDERTARGETS: 3,7 */
	layout(location = 0) out vec4 o;   // premultiplied by the default blend mode
	layout(location = 1) out vec4 w;   // water: skylight, normal.y, distance, mask
	void main(){
	#if RENDER_SCALE < 100
		if (any(greaterThan(gl_FragCoord.xy, viewSize*RS))) discard;
	#endif
		o = vec4(0.0); w = vec4(0.0);
	#ifdef FW_WATER
		if (kind == 1.0){ w = vec4(lm.y, abs(nrm.y), length(pl), 1.0); return; }
	#endif
	#ifdef FW_NOTEX
		vec4 c = tint;
	#else
		vec4 c = texture(gtexture, uv)*tint;
	#endif
		if (c.a < 0.01) discard;
	#if defined FW_ENTITY || defined GB_HAND
	#ifdef IRIS_INLINE_GLINT // enchanted items: current Iris hands the shimmer to the pack
		if (mc_hasGlint()){ vec3 gl = mc_sampleGlint(); c.rgb = min(c.rgb + gl*gl*1.15, vec3(1.0)); }
	#endif
	#endif
		vec3 al = toLinear(c.rgb);
	#ifdef FW_EMISSIVE
		o = vec4(al*FW_EMISSIVE, c.a);
	#elif defined FW_CRACK
		o = vec4(vec3(0.01), c.a*0.55);
	#else
		float sky = lm.y*lm.y; vec3 bl = blockLight(lm.x);
		float sh = 1.0;
		#ifndef SPECIAL_SKY
			sh = shadowFast(pl+nrm*0.05);
		#endif
		#ifdef FW_RAIN
			vec3 dir = normalize(pl);
			vec3 li = amb*sky*1.1 + bl + sunC*sh*(0.25+3.0*phaseHG(dot(dir, ld), 0.7));
			o = vec4(li*vec3(0.80, 0.90, 1.0), c.a*0.30);
		#else
			float nl = 0.45;
			#ifdef FW_WATER
				nl = sat(abs(dot(nrm, ld)))*0.6+0.15;
			#endif
			vec3 li = amb*sky*1.6 + bl + sunC*sh*nl*sky + vec3(0.012);
			o.rgb = al*li; o.a = c.a;
			#ifdef FW_PARTICLE
				o.rgb += al*smoothstep(0.93, 1.0, lm.x)*smoothstep(0.25, 0.8, lum(al))*5.0; // sparks and flames glow
			#endif
			#ifdef FW_WATER
				// glass: a crisp sky reflection that strengthens at grazing angles
				vec3 V = -normalize(pl); vec3 n = dot(nrm, V) < 0.0 ? -nrm : nrm; float f = 0.04+0.96*pow5(1.0-sat(dot(n, V)));
				vec3 R = reflect(-V, n); vec3 rf = skyFull(vec3(R.x, abs(R.y), R.z))*sky; if (R.y < 0.0) rf *= 0.35;
				rf += sunC*sh*sky*min(ggx(n, V, ld, 0.10), 220.0)*0.35;
				float a = mix(o.a, 1.0, f*0.9); o.rgb = (o.rgb*o.a*(1.0-f)+rf*f)/max(a, 1e-3); o.a = a;
			#endif
		#endif
	#endif
	}
#endif
