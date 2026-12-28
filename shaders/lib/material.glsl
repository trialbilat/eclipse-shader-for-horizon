#include "/lib/ids.glsl"

struct Surface { vec3 albedo; vec3 n; vec3 ng; float mat; vec2 lm; float ao; float smoothness; vec3 emission; vec3 f0; bool metal; };

Surface readSurface(vec4 a, vec4 b){
	Surface s;
	vec2 x = unpack2(a.x), y = unpack2(a.y);
	s.albedo = toLinear(vec3(x, y.x));
	s.mat = floor(y.y*255.0+0.5);
	s.ng = octDec(unpack2(a.z));
	s.lm = unpack2(a.w);
	s.n = octDec(b.xy);
	s.smoothness = b.z; s.ao = b.w;
	s.f0 = vec3(0.04); s.metal = false; s.emission = vec3(0.0);
	float l = lum(s.albedo);
	if (s.mat == M_METAL || b.z > 0.995){ s.metal = true; s.f0 = mix(s.albedo, vec3(lum(s.albedo)), 0.1)*0.95; }
	else if (s.mat == M_GEM){ s.f0 = vec3(0.13); }
	if (s.mat == M_LAVA)       s.emission = pow(s.albedo, vec3(1.25))*7.0;
	else if (s.mat == M_GLOW)  s.emission = pow(s.albedo, vec3(1.2))*(0.3+l)*4.6;
	else if (s.mat == M_TORCH) s.emission = pow(s.albedo, vec3(1.15))*smoothstep(0.36, 0.62, l)*7.5;
	return s;
}
// rain: returns 0..1 water film, puddles pool on flat ground
float wetFilm(vec3 world, vec3 ng, float skyl, out float puddle){
	puddle = 0.0;
	if (wetness < 0.01) return 0.0;
	float e = smoothstep(0.86, 0.95, skyl)*wetness;
#ifdef PUDDLES
	float n = texture(noisetex, world.xz*(1.0/62.0)).r*0.7 + texture(noisetex, world.zx*(1.0/17.0)).r*0.3;
	puddle = smoothstep(0.50, 0.60, n)*smoothstep(0.75, 0.98, ng.y)*e;
#endif
	return e*mix(0.45, 1.0, sat(ng.y));
}
vec3 ripples(vec3 world){ // expanding rain rings
	vec2 g = vec2(0.0);
	for (int i = 0; i < 2; i++){
		vec2 p = world.xz*(1.6+0.5*float(i)) + float(i)*7.3; vec2 c = floor(p), f = p-c-0.5;
		float h = hash13(vec3(c, float(i))); float t = fract(frameTimeCounter*1.1+h);
		vec2 o = f - (vec2(fract(h*17.0), fract(h*31.0))-0.5)*0.4; float r = length(o);
		g += o/max(r, 0.01)*sin((r-t*0.5)*46.0)*smoothstep(0.09, 0.0, abs(r-t*0.5))*(1.0-t);
	}
	return normalize(vec3(g.x*0.16, 1.0, g.y*0.16));
}
vec3 blockLight(float x){ // warm, inverse-square flavoured falloff
	x = sat(x*1.066-0.033);
	float d = (1.0-x)*14.0+1.0;
	float i = (1.0/(d*d*0.30+0.70)*1.25 + 0.050*x*x + 0.010*x)*smoothstep(0.0, 0.14, x);
	return mix(vec3(1.0, 0.50, 0.19), vec3(1.0, 0.68, 0.38), sat(i*1.1))*i*4.6*TORCH_BRIGHTNESS; // hotter close to the flame
}
float ggx(vec3 n, vec3 v, vec3 l, float a){ // D*V, isotropic
	vec3 h = normalize(l+v); float nh = sat(dot(n, h)), lh = sat(dot(l, h)); a = max(a*a, 0.0012); float a2 = a*a;
	float d = nh*nh*(a2-1.0)+1.0;
	return a2/(4.0*d*d*max(0.1, lh*lh)*(a*2.0+0.33));
}
