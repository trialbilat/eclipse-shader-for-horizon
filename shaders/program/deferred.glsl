// Half-resolution ambient occlusion + one-bounce coloured global illumination, temporally accumulated
#define LOWRES
#include "/lib/common.glsl"
#include "/lib/noise.glsl"
#include "/lib/fullscreen.glsl"
#ifdef VSH
	void main(){ fullscreen(); }
#else
	uniform sampler2D depthtex1, colortex1, colortex2, colortex4, colortex6;
	/* RENDERTARGETS: 6 */
	layout(location = 0) out vec4 o;
	vec3 posAt(vec2 u){ return uvToView(u, texelFetch(depthtex1, ivec2(u*RS*viewSize), 0).r); }
	void main(){
		ivec2 px = ivec2(gl_FragCoord.xy)*2;
		float d = texelFetch(depthtex1, px, 0).r;
		if (d >= 1.0 || d < 0.56){ o = vec4(0.0, 0.0, 0.0, 1.0); return; } // sky and first-person hand
		vec2 u0 = (vec2(px)+0.5)/(viewSize*RS);
		vec3 P = uvToView(u0, d); float dist = length(P); vec3 V = -P/dist;
		vec4 a = texelFetch(colortex1, px, 0);
		vec3 Nw = octDec(unpack2(a.z)); vec3 N = dirToView(Nw);
		bool plant = floor(unpack2(a.y).y*255.0+0.5) == 1.0;
		P += N*(0.004+dist*0.0012);
		vec2 xi = bn2(); vec2 prevOff = reproject(viewToPlayer(uvToView(u0, d)))-u0;
		float R = 2.6; // world radius in blocks
		float ru = R*gbufferProjection[1].y*0.5/max(-P.z, 0.2); ru = min(ru, 0.24);
		float pxl = 1.5/viewHeight;
		float vis = 0.0; vec3 gi = vec3(0.0); int steps = dist > 72.0 ? max(GI_STEPS-1, 2) : GI_STEPS;
		const int SL = 2;
		for (int s = 0; s < SL; s++){
			float phi = (float(s)+xi.x)*PI/float(SL); vec2 om = vec2(cos(phi), sin(phi));
			vec3 dv = vec3(om, 0.0); vec3 od = dv - V*dot(dv, V); vec3 ax = normalize(cross(od, V));
			vec3 pn = N - ax*dot(N, ax); float pl = max(length(pn), 1e-4);
			float g = sign(dot(od, pn))*acos(clamp(dot(pn, V)/pl, -1.0, 1.0));
			vec2 hz = cos(g + vec2(-1.0, 1.0)*PI*0.5);
			for (int k = 0; k < 2; k++){
				float sd = k == 0 ? -1.0 : 1.0; float ch = hz[k];
				for (int i = 0; i < steps; i++){
					float t = (float(i)+fract(xi.y+float(k)*0.37+float(s)*0.61))/float(steps); t = t*t;
					vec2 u = u0 + sd*om*vec2(1.0/aspectRatio, 1.0)*(t*ru+pxl);
					if (any(greaterThan(abs(u-0.5), vec2(0.499)))) break;
					vec3 q = posAt(u)-P; float l2 = dot(q, q), l = sqrt(l2); q /= l;
					float w = sat(1.6-l*(1.6/R)); // thin/far samples lose weight
					float c = mix(hz[k], dot(q, V), w);
					if (c > ch){
					#ifdef GI
						// newly uncovered horizon segment contributes last frame's radiance
						vec3 rad = textureLod(colortex4, u+prevOff, 0.0).rgb;
						float cn = max0(dot(q, N));
						gi += min(rad, vec3(14.0))*cn*(c-ch)*w;
					#endif
						ch = c;
					}
				}
				hz[k] = ch;
			}
			vec2 h = vec2(-acos(clamp(hz.x, -1.0, 1.0)), acos(clamp(hz.y, -1.0, 1.0)));
			h = g + clamp(h-g, -PI*0.5, PI*0.5);
			vis += pl*0.25*dot(vec2(1.0), -cos(2.0*h-g)+cos(g)+2.0*h*sin(g));
		}
		vis = sat(vis/float(SL)); gi *= 0.85/float(SL);
		if (plant) vis = mix(vis, 1.0, 0.45);
		o = vec4(gi, vis);
		// temporal accumulation with depth rejection
		vec3 pl = viewToPlayer(uvToView(u0, d)); vec2 pu = reproject(pl);
		if (all(lessThan(abs(pu-0.5), vec2(0.5)))){
			float pd = texelFetch(colortex4, ivec2(pu*viewSize), 0).a, ed = length(pl+cameraPosition-previousCameraPosition);
			float ok = smoothstep(0.10, 0.03, abs(pd-ed)/ed)*step(0.01, pd);
			vec4 h = textureLod(colortex6, pu*RS, 0.0);
			if (h.a > 0.0 || h.r > 0.0) o = mix(o, h, 0.90*ok);
		}
		o = any(isnan(o)) || any(isinf(o)) ? vec4(0.0, 0.0, 0.0, 1.0) : max(o, vec4(0.0));
	}
#endif
