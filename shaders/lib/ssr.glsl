// ---- screen-space reflections: growing view-space steps + bisection
vec4 traceSSR(vec3 P, vec3 R, float dither, int steps){
	float len = max(0.25, -P.z*0.05); vec3 q = P; float t = len*(0.3+dither*0.9); float prev = 0.0;
	for (int i = 0; i < steps; i++){
		q = P+R*t; if (q.z > -0.06) break;
		vec3 u = viewToUv(q);
		if (any(greaterThan(abs(u.xy-0.5), vec2(0.5)))) break;
		float z = linDepth(texelFetch(depthtex1, ivec2(u.xy*RS*viewSize), 0).r), dz = -q.z-z;
		if (dz > 0.0 && dz < 0.6+1.6*(t-prev)+0.03*z){ // ignore things the ray passes far behind
			float a = prev, b = t;
			for (int j = 0; j < 4; j++){
				float m = 0.5*(a+b); vec3 k = P+R*m; vec3 v = viewToUv(k);
				float e = -k.z-linDepth(texelFetch(depthtex1, ivec2(v.xy*RS*viewSize), 0).r);
				if (e > 0.0) b = m; else a = m;
			}
			vec3 k = P+R*b; u = viewToUv(k); float zz = texelFetch(depthtex1, ivec2(u.xy*RS*viewSize), 0).r; float e = -k.z-linDepth(zz);
			if (e < 0.35+0.06*(t-prev)+0.02*z && zz < 1.0){
				vec2 ed = smoothstep(vec2(0.0), vec2(0.07), min(u.xy, 1.0-u.xy));
				return vec4(texelFetch(colortex0, ivec2(u.xy*RS*viewSize), 0).rgb, ed.x*ed.y);
			}
		}
		prev = t; len *= 1.32; t += len;
	}
	return vec4(0.0);
}
