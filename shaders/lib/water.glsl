// ---- analytic water waves: domain-warped directional sines, exact gradient, zero texture reads
vec2 waveSlope(vec2 p, float dist){
	float t = frameTimeCounter*1.15; vec2 g = vec2(0.0); float a = 1.0, f = 0.72, sp = 1.25, sum = 0.0; vec2 d = vec2(0.825335615, 0.564642473); // unit vector at 0.6 rad
	int oct = dist < 24.0 ? 10 : dist < 70.0 ? 7 : 5;
	for (int i = 0; i < oct; i++){
		float x = dot(p, d)*f + t*sp; float e = exp(sin(x)-1.0), dx = e*cos(x);
		g += d*dx*f*a; p -= d*dx*a*0.33; sum += a; a *= 0.79; f *= 1.24; sp *= 1.09; d = vec2(d.x*-0.736718-d.y*0.676200, d.x*0.676200-d.y*0.736718); // next one turned by the golden angle
	}
	return g/sum;
}
vec3 waterNormal(vec3 world, float dist, float calm){
	float patchy = mix(0.55, 1.25, smoothstep(0.35, 0.65, texture(noisetex, world.xz*(1.0/210.0)+frameTimeCounter*0.0012).r));
	vec2 g = waveSlope(world.xz, dist)*0.175*WAVE_HEIGHT*patchy*(1.0+0.7*rainStrength)*calm;
	g *= mix(1.0, 0.55, sat(dist/160.0)); // far ripples merge into a smoother sheet
	return normalize(vec3(-g.x, 1.0, -g.y));
}
