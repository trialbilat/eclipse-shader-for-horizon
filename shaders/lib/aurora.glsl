// ---- aurora: thin curtains of light standing 100-300 km up, marched as vertical sheets --------
#ifdef AURORA
float auroraNight(vec3 sd){ return smoothstep(0.03, -0.13, sd.y)*sat(1.0-rainStrength*1.3); }
const float AURORA_E = 0.85; // brightness
const vec3 AURORA_GLOW = vec3(0.13, 1.0, 0.50); // average colour, used to light the world
vec3 aurora(vec3 d, float dither, int steps){ // horizontal unit = 100 km, so altitude runs 1.0 .. 2.9
	if (d.y < 0.015) return vec3(0.0);
	float tm = frameTimeCounter;
	vec2 per = mat2(0.94, 0.34, -0.34, 0.94)*d.xz/(d.y+0.075); // the planet curves away, so rays never run flat
	float len = min(length(vec3(per, 1.0)), 5.0), last = 0.0;
	vec3 S = vec3(0.0);
	for (int i = 0; i < steps; i++){
		float u = (float(i)+dither)/float(steps), h = u*u, dh = 2.0*u/float(steps); // finer near the bright lower edge
		vec2 q = per*(1.0+1.9*h);
		q.x += 0.42*sin(q.y*1.55+tm*0.031);
		float s = (q.y + 0.62*sin(q.x*0.85+tm*0.023) + 0.25*sin(q.x*2.3-tm*0.041+0.9*sin(q.y*0.7)) + 0.055*sin(q.x*6.1+tm*0.090))/1.75 + 0.22;
		float id = floor(s), x = (s-id-0.5)*1.75;
		float w = 0.050 + (i > 0 ? min(abs(s-last), 0.5)*0.75 : 0.03); last = s; // widen with the step so thin sheets are never skipped
		float n = texture(noisetex, vec2(q.x*0.037+id*0.377+tm*0.0007, id*0.213+0.11)).r;
		float r = texture(noisetex, vec2(q.x*0.310+tm*0.0021, id*0.171+tm*0.0011)).r*0.6 + texture(noisetex, vec2(q.x*0.95-tm*0.0032, id*0.311+0.5)).r*0.4;
		float patches = 0.30+1.05*smoothstep(0.34, 0.58, n), ray = smoothstep(0.34, 0.66, r);
		float edge = smoothstep(0.0, 0.035, h-0.05*(1.0-ray));
		float sheet = exp(-sqr(x/w))*(0.050/w)*(0.55+1.15*ray)*exp(-h*mix(7.5, 2.6, ray)) + 0.055*exp(-abs(x)*4.5)*exp(-h*3.5);
		vec3 c = mix(vec3(0.10, 1.0, 0.42), vec3(0.10, 0.62, 0.95), smoothstep(0.10, 0.42, h));
		c = mix(c, vec3(0.62, 0.16, 1.0), smoothstep(0.26, 0.75, h));
		c += vec3(1.0, 0.10, 0.42)*0.55*smoothstep(0.075, 0.0, h);
		S += c*sheet*edge*patches*dh;
	}
	return S*len*smoothstep(0.015, 0.13, d.y);
}
#endif
