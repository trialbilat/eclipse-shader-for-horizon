// Opaque geometry -> compact G-buffer (12 bytes per pixel)
#include "/lib/common.glsl"
#include "/lib/ids.glsl"
#ifdef VSH
	out vec2 uv; out vec2 lm; out vec4 tint; flat out vec3 nrm; flat out float matId;
	#ifdef GB_TERRAIN
		flat out vec4 tan4; flat out vec2 tileMid; flat out vec2 tileHalf; out vec3 wpos;
		in vec4 mc_Entity; in vec4 mc_midTexCoord; in vec4 at_tangent;
		#include "/lib/wave.glsl"
	#endif
	#ifdef GB_BLOCK
		uniform int blockEntityId;
	#endif
	void main(){
		uv = (gl_TextureMatrix[0]*gl_MultiTexCoord0).xy;
		lm = sat(((gl_TextureMatrix[1]*gl_MultiTexCoord1).xy-0.03125)*1.06667);
		tint = gl_Color;
		nrm = normalize(dirToWorld(gl_NormalMatrix*gl_Normal));
		vec3 view = (gl_ModelViewMatrix*gl_Vertex).xyz;
		matId = M_DEFAULT;
	#ifdef GB_TERRAIN
		float id = mc_Entity.x;
		if (id >= 10001.0 && id <= 10009.0){
			vec3 w = viewToPlayer(view)+cameraPosition;
			vec3 o = windOffset(w, id, gl_MultiTexCoord0.y < mc_midTexCoord.y, lm.y);
			view += dirToView(o);
			matId = id == 10004.0 ? M_LEAF : M_PLANT;
			if (matId == M_PLANT) nrm = vec3(0.0, 1.0, 0.0);
			if (id == 10001.0 || id == 10002.0 || id == 10006.0){ // blades darken towards the ground
				bool top = gl_MultiTexCoord0.y < mc_midTexCoord.y; tint.rgb *= top ? 1.03 : 0.74; tint.a *= top ? 1.0 : 0.45;
			}
		}
		else if (id == 10020.0) matId = M_LAVA;
		else if (id == 10021.0 || id == 10023.0) matId = M_TORCH;
		else if (id == 10022.0) matId = M_GLOW;
		else if (id == 10030.0) matId = M_METAL;
		else if (id == 10031.0) matId = M_GEM;
		else if (id == 10032.0) matId = M_SAND;
		else if (id == 10033.0) matId = M_SNOW;
		else if (id == 10034.0) matId = M_POLISH;
		tan4 = vec4(normalize(dirToWorld(gl_NormalMatrix*at_tangent.xyz)), at_tangent.w);
		tileMid = mc_midTexCoord.xy; tileHalf = abs(gl_MultiTexCoord0.xy-mc_midTexCoord.xy);
		wpos = viewToPlayer(view);
	#endif
	#if defined GB_ENTITY
		matId = M_ENTITY;
	#endif
	#ifdef GB_HAND
		matId = M_HAND;
	#endif
		gl_Position = gl_ProjectionMatrix*vec4(view, 1.0);
	#ifndef GB_HAND
		gl_Position.xy += taaJitter()*gl_Position.w;
	#endif
	#if RENDER_SCALE < 100
		gl_Position.xy = gl_Position.xy*RS + gl_Position.w*(RS-1.0);
	#endif
	}
#else
	in vec2 uv; in vec2 lm; in vec4 tint; flat in vec3 nrm; flat in float matId;
	uniform sampler2D gtexture;
	#ifndef GB_TERRAIN
		uniform vec4 entityColor;
	#endif
	#ifdef GB_TERRAIN
		flat in vec4 tan4; flat in vec2 tileMid; flat in vec2 tileHalf; in vec3 wpos;
		uniform ivec2 atlasSize;
		#ifdef RESOURCE_PACK_PBR
			uniform sampler2D normals, specular;
		#endif
	#endif
	/* RENDERTARGETS: 1,2 */
	layout(location = 0) out vec4 g0;
	layout(location = 1) out vec4 g1;
	#ifdef GB_TERRAIN
	float hgt(vec2 o){ // luminance as height, kept inside the block's own tile
		vec2 p = clamp(uv+o-tileMid, -tileHalf*0.999, tileHalf*0.999)+tileMid;
		return sqrt(lum(textureLod(gtexture, p, 0.0).rgb));
	}
	#endif
	#ifdef GB_TERRAIN
		#define LMO lmo
	#else
		#define LMO lm
	#endif
	void main(){
	#if RENDER_SCALE < 100
		#ifdef GB_SOLID // no discard anywhere in this program, so the GPU rejects hidden pixels before shading them
			if (any(greaterThan(gl_FragCoord.xy, viewSize*RS))){ g0 = g1 = vec4(0.0); return; }
		#else
			if (any(greaterThan(gl_FragCoord.xy, viewSize*RS))) discard;
		#endif
	#endif
	#if defined GB_TERRAIN && defined PARALLAX && defined RESOURCE_PACK_PBR
		vec2 tuv = uv, gx = dFdx(uv)*0.76*RS.x, gy = dFdy(uv)*0.76*RS.x; // same sharpening as the bias below
		{ // march through the height map so pixels stand out of the block
			float pd = length(wpos); vec3 N0 = nrm;
			if (pd < 24.0 && matId != M_PLANT && matId != M_LEAF && matId != M_LAVA && min(tileHalf.x, tileHalf.y)*float(atlasSize.x) > 1.0 && textureLod(normals, uv, 0.0).a < 0.995){
				vec3 T0 = tan4.xyz, B0 = cross(T0, N0)*tan4.w, V0 = normalize(wpos-gbufferModelViewInverse[3].xyz);
				vec2 st = vec2(dot(V0, T0), dot(V0, B0))/max(-dot(V0, N0), 0.22)*tileHalf*2.0*0.20*smoothstep(24.0, 14.0, pd)*(0.60/16.0);
				float z = 0.0;
				for (int i = 0; i < 16; i++){
					if (z >= 1.0-textureLod(normals, tuv, 0.0).a) break;
					z += 0.60/16.0; tuv = tileMid + (fract((uv+st*float(i+1)-tileMid)/(tileHalf*2.0)+0.5)-0.5)*tileHalf*1.998;
				}
			}
		}
		vec4 c = textureGrad(gtexture, tuv, gx, gy);
	#elif RENDER_SCALE < 100
		vec4 c = texture(gtexture, uv, log2(RS.x)-0.4);
	#else
		vec4 c = texture(gtexture, uv
		#ifdef TAA
			, -0.4
		#endif
		);
	#endif
	#ifndef GB_SOLID
		if (c.a*(matId == M_ENTITY ? tint.a : 1.0) < 0.1) discard;
	#endif
		c.rgb *= tint.rgb;
		float ao = 1.0;
		vec3 n = nrm, ng = n; // one flat normal per face
		float sm = 0.0; float id = matId;
	#ifdef GB_TERRAIN
		ao = tint.a; float vdist = length(wpos); vec2 lmo = lm;
		float l = sqrt(lum(c.rgb));
		if (id == M_METAL) sm = 0.80;
		else if (id == M_GEM) sm = 0.84;
		else if (id == M_POLISH) sm = 0.42+0.25*l;
		else if (id == M_SNOW) sm = 0.35;
		else if (id == M_SAND) sm = 0.30;
		else if (id == M_LEAF) sm = 0.42;
		else if (id == M_DEFAULT) sm = 0.18+0.22*l;
		#ifdef RESOURCE_PACK_PBR
			#ifdef PARALLAX
				vec4 nt = textureGrad(normals, tuv, gx, gy), sp = textureGrad(specular, tuv, gx, gy);
			#else
				vec4 nt = texture(normals, uv), sp = texture(specular, uv);
			#endif
			// blocks a resource pack leaves without maps arrive as a flat default: those get generated bumps instead
			bool maps = any(greaterThan(abs(nt.xy-0.498), vec2(0.012))) || nt.z < 0.995 || nt.a < 0.995 || sp.r+sp.g+sp.a > 0.0;
			if (maps){
			nt.xy = nt.xy*2.0-1.0; ao *= nt.z*nt.z*0.7+0.3;
			vec3 T = tan4.xyz, B = cross(T, ng)*tan4.w;
			n = normalize(T*nt.x + B*nt.y + ng*sqrt(max0(1.0-dot(nt.xy, nt.xy))));
			if (sp.r > 0.0){ sm = sp.r*0.99; if (sp.g > 0.9) id = M_METAL; }
			if (sp.a < 0.999 && id == M_DEFAULT && sp.a > 0.3) id = M_TORCH;
			} else
		#endif
		{
		#ifdef GENERATED_NORMALS
			if (id != M_PLANT && id != M_LAVA && vdist < 40.0){
				vec2 e = 0.38/vec2(max(atlasSize, ivec2(1)));
				vec2 g = vec2(hgt(vec2(e.x, 0.0))-hgt(vec2(-e.x, 0.0)), hgt(vec2(0.0, e.y))-hgt(vec2(0.0, -e.y)));
				float k = NORMAL_STRENGTH*(id == M_LEAF ? 0.5 : id == M_METAL ? 0.35 : 1.9)*smoothstep(40.0, 18.0, vdist);
				vec3 T = tan4.xyz, B = cross(T, ng)*tan4.w;
				g = clamp(g*k, -0.85, 0.85);
				n = normalize(ng - T*g.x - B*g.y);
			}
		#endif
		}
		// keep mapped normals from facing away at grazing angles
		n = normalize(mix(ng, n, 0.9));
		{ // torch light gets a direction, recovered from how the lightmap changes across the face
			vec3 px = dFdx(wpos), py = dFdy(wpos); float lx = dFdx(lm.x), ly = dFdy(lm.x);
			vec3 a = cross(py, ng), b = cross(ng, px); float det = dot(px, a);
			vec3 G = (a*lx + b*ly)*(abs(det) > 1e-9 ? 1.0/det : 0.0); float gl = length(G);
			vec3 L = normalize(ng*0.55 + G*(min(gl*16.0, 1.0)/max(gl, 1e-5)));
			float k = (dot(n, L)-dot(ng, L))*1.5 - (1.0-dot(ng, L))*0.16;
			lmo.x = sat(lm.x*(1.0+clamp(k, -0.30, 0.25)*smoothstep(0.02, 0.2, lm.x)));
		}
	#else
		c.rgb = mix(c.rgb, entityColor.rgb, entityColor.a);
	#ifdef IRIS_INLINE_GLINT // enchanted items: current Iris hands the shimmer to the pack
		if (mc_hasGlint()){ vec3 gl = mc_sampleGlint(); c.rgb = min(c.rgb + gl*gl*1.15, vec3(1.0)); }
	#endif
		sm = 0.25;
	#endif
		g0 = vec4(pack2(c.rg), pack2(vec2(c.b, id/255.0)), pack2(octEnc(ng)), pack2(LMO));
		g1 = vec4(octEnc(n), sm, ao);
	}
#endif
