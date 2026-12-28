// ---- volumetric cumulus + thin cirrus --------------------------------------------------
uniform sampler3D colortex15; // baked cloud volume: r billows, g fine erosion
const float CB = 380.0, CT = 700.0; // cloud layer bottom / top (blocks)
vec2 cloudWind(){ return vec2(1.0, 0.35)*frameTimeCounter*4.5; }

float auroraClear(){ // skies open up on aurora nights
#ifdef AURORA
	return smoothstep(0.50, 0.60, sunAngle)*smoothstep(1.0, 0.94, sunAngle)*(1.0-rainStrength);
#else
	return 0.0;
#endif
}
float cloudCover(vec2 p){
	float a = texture(noisetex, p*(1.0/7200.0)).r, b = texture(noisetex, p.yx*(1.0/2300.0)+0.37).r;
	float c = a*0.62 + b*0.38;
	return sat((c - mix(0.53, 0.30, rainStrength) - (1.0-CLOUD_COVER)*0.35 - 0.085*auroraClear())*mix(3.1, 3.4, rainStrength));
}
float cloudShape(vec3 p, float h, float cov, bool fine){ // p already moved by the wind
	float top = mix(0.34, 1.0, cov);
	float prof = smoothstep(0.0, 0.06, h)*sat((1.0-h/top)*2.4);
	float b = texture(colortex15, p*vec3(1.0, 1.3, 1.0)*(1.0/980.0)).r;
	float d = (b*0.95 + cov*1.12 - 0.94)*prof;
	if (d <= 0.0) return 0.0;
	float body = 1.0;
	if (fine){
		vec3 q = p*(1.0/290.0); q.y -= frameTimeCounter*0.006;
		float e = texture(colortex15, q).g*0.60 + texture(colortex15, q*3.3).g*0.40;
		d -= (1.0-e)*0.62*sat(1.14-d*1.15)*mix(1.0, 0.72, h); body = 0.35+1.25*e*e; // lumpy interior, so thick clouds keep visible form
	} else d -= 0.17;
	return sat(d*6.2)*mix(0.60, 1.50, h)*body;
}
float cloudDensity(vec3 p){ // coarse version for shadows on the ground
	float h = (p.y-CB)/(CT-CB); if (h <= 0.0 || h >= 1.0) return 0.0;
	p.xz += cloudWind(); float cov = cloudCover(p.xz);
	return cov > 0.01 ? cloudShape(p, h, cov, false) : 0.0;
}
float cloudShadow(vec3 world, vec3 ld){
#ifdef CLOUD_SHADOWS
	vec3 p = world + ld*((CB+70.0-world.y)/max(ld.y, 0.09));
	float d = cloudDensity(p);
	return mix(1.0, exp(-d*5.0)*0.9+0.1, smoothstep(0.04, 0.14, ld.y));
#else
	return 1.0-0.6*rainStrength;
#endif
}
// returns premultiplied in-scatter + transmittance; dist = mean distance
vec4 marchClouds(vec3 dir, vec3 cam, vec3 ld, vec3 sunC, vec3 ambU, vec3 ambD, float dither, int steps, out float dist){
	dist = 6000.0;
	vec4 res = vec4(0.0, 0.0, 0.0, 1.0);
	float cs = dot(dir, ld);
	if (dir.y < 0.012) return res;
	// --- cirrus (one cheap layer far above)
	{
		float t = (2300.0-cam.y)/(dir.y+0.03);
		vec2 q = (cam.xz + dir.xz*t + cloudWind()*3.0)*(1.0/15000.0);
		vec2 w = vec2(texture(noisetex, q*0.7).r, texture(noisetex, q*0.7+0.5).r)-0.5;
		float s = texture(noisetex, q*vec2(0.55, 2.4)+w*0.75).r*0.65 + texture(noisetex, q*vec2(1.7, 7.0)+w*1.6).r*0.35;
		float m = texture(noisetex, q*0.33+0.2).r;
		float a = pow(sat(s*1.75-0.62), 1.6)*smoothstep(0.42, 0.72, m)*0.62*smoothstep(0.03, 0.22, dir.y)*(1.0-rainStrength)*(1.0-0.8*auroraClear());
		vec3 c = sunC*(phaseHG(cs, 0.72)*0.75+phaseHG(cs, -0.1)*1.35+0.05)*1.5 + ambU*0.55;
		res = vec4(c*a, 1.0-a);
	}
	float t0 = (CB-cam.y)/dir.y, t1 = (CT-cam.y)/dir.y;
	if (cam.y > CB && cam.y < CT){ t0 = 0.0; t1 = max(t1, 0.0); } else if (cam.y >= CT) return res;
	t1 = min(t1, t0+1500.0);
	if (t0 > 9500.0) return res;
	float dt = (t1-t0)/float(steps);
	ambD = mix(ambD, lum(ambD)*vec3(0.84, 0.96, 1.14), 0.85); // shaded undersides read cool against the sunlit tops
	vec3 S = vec3(0.0); float T = 1.0, wd = 0.0, wt = 0.0;
	// three-octave phase: silver lining, forward scatter, diffuse body
	vec3 ph = vec3(mix(phaseHG(cs, 0.82), phaseHG(cs, -0.25), 0.35)+0.55*phaseHG(cs, 0.96)*0.12, mix(phaseHG(cs, 0.42), phaseHG(cs, -0.12), 0.4), 0.0796);
	float t = t0 + dt*dither;
	for (int i = 0; i < steps; i++, t += dt){
		vec3 p = cam + dir*t; float h = (p.y-CB)/(CT-CB);
		if (h <= 0.0 || h >= 1.0) continue;
		p.xz += cloudWind(); float cov = cloudCover(p.xz);
		if (cov <= 0.01) continue;
		float d = cloudShape(p, h, cov, true);
		if (d < 0.004) continue;
		float od = 0.0, s = 12.0; vec3 q = p;
		for (int j = 0; j < 3; j++){ // coverage barely changes over the light ray, so reuse it
			q += ld*s; float hq = (q.y-CB)/(CT-CB);
			if (hq < 1.0) od += cloudShape(q, hq, cov, j == 0)*s;
			s *= 2.7;
		}
		const float k = 0.058;
		vec3 oct = vec3(exp(-od*k), exp(-od*k*0.36)*0.62, exp(-od*k*0.10)*0.32);
		float powder = mix(1.0, 1.0-exp(-d*9.0-h*1.5), 0.65*sat(0.75-cs*0.5));
		vec3 L = sunC*dot(oct, ph)*10.4*powder + mix(ambD, ambU, sat(h*1.1+0.08))*(0.30+0.66*h);
		float a = exp(-d*dt*k);
		S += T*(1.0-a)*L; 
		wd += t*T*(1.0-a); wt += T*(1.0-a);
		T *= a;
		if (T < 0.02){ T = 0.0; break; }
	}
	if (wt > 0.0) dist = wd/wt;
	// melt distant clouds into the atmosphere
	float f = exp(-sqr(dist/7800.0)*1.5)*smoothstep(0.012, 0.075, dir.y);
	res.rgb = mix(res.rgb, S + res.rgb*T, f); res.a = mix(res.a, res.a*T, f);
	return res;
}
