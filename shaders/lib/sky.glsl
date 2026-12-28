// ---- physically based atmosphere, evaluated once into a small map (colortex5) ----
// colortex5 layout (512x512):  row 0 = light data texels | rows 2..255 clear sky | rows 256..511 sky + clouds (reflections)
const float Rg = 6371.0, Rt = 6451.0;
const vec3 cRay = vec3(5.802, 13.558, 33.1)*1e-3;
const vec3 cOzo = vec3(0.650, 1.881, 0.085)*1.35e-3;
const float cMie = 3.6e-3;

#if defined WORLD_NETHER || defined WORLD_END
	#define SPECIAL_SKY
#endif

vec3 sunDirW(){ return normalize(dirToWorld(sunPosition)); }
vec3 lightDirW(){ return normalize(dirToWorld(shadowLightPosition)); }

float phaseHG(float c, float g){ float g2 = g*g; return (1.0-g2)/(4.0*PI*pow(1.0+g2-2.0*g*c, 1.5)); }
float phaseRay(float c){ return 0.0596831*(1.0+c*c); }
float raySphere(vec3 o, vec3 d, float r){ float b = dot(o, d), c = dot(o, o)-r*r, h = b*b-c; return h < 0.0 ? -1.0 : -b+sqrt(h); }
vec3 airDensity(float h){ return vec3(exp(-h/8.0), exp(-h/1.2), max0(1.0-abs(h-25.0)/15.0)); }
vec3 airExt(vec3 d, float haze){ return cRay*d.x + vec3(0.72, 1.05, 1.62)*cMie*haze*1.11*d.y + cOzo*d.z; }

vec3 airTransmittance(vec3 o, vec3 d, float haze, int steps){
	// soft planet shadow instead of a hard terminator
	float b = dot(o, d);
	float hmin = length(o - d*min(b, 0.0)) - Rg;
	float shade = b < 0.0 ? smoothstep(-18.0, 6.0, hmin) : 1.0;
	float L = raySphere(o, d, Rt); vec3 od = vec3(0.0); float prev = 0.0;
	for (int i = 0; i < steps; i++){
		float t = sqr(float(i+1)/float(steps))*L; float m = 0.5*(t+prev);
		od += airDensity(max0(length(o+d*m)-Rg))*(t-prev); prev = t;
	}
	return exp(-airExt(od, haze))*shade;
}
float haze(){ return 0.85 + 5.0*rainStrength; }
// The moon crosses the sun at noon on new-moon days. x: offset in sun radii (signed), y: part of the sun still visible
vec2 eclipse(){
#if defined SOLAR_ECLIPSE && !defined SPECIAL_SKY
	if (moonPhase != 4) return vec2(9.0, 1.0);
	float a = sunAngle-0.25, x = sign(a)*max0(abs(a)-0.015)*40.0, h = min(abs(x)/2.06, 1.0);
	return vec2(x, 1.0-(acos(h)-h*sqrt(max0(1.0-h*h)))*2.0/PI);
#else
	return vec2(9.0, 1.0);
#endif
}
const float SUN_R = 0.0245; // apparent radius of the sun
float totality(){ return smoothstep(0.10, 0.0, eclipse().y); }
const vec3 SUN_E = vec3(1.0, 0.975, 0.945)*22.0;
const vec3 MOON_E = vec3(0.60, 0.76, 1.0)*0.26;
float nightSky(vec3 sd){ return mix(1.0, NIGHT_SKY, smoothstep(-0.02, -0.22, sd.y)); } // how dark the sky gets; the ground keeps its light
float moonPhaseLight(){ return 0.35+0.65*abs(float(moonPhase)-4.0)*0.25; }

vec3 skyRadiance(vec3 dir, vec3 sd){
	float hz = haze();
	vec3 o = vec3(0.0, Rg+0.35, 0.0);
	dir.y = max(dir.y, 0.0); dir = normalize(dir);
	float L = raySphere(o, dir, Rt);
	vec3 T = vec3(1.0), S = vec3(0.0); float prev = 0.0;
	float cs = dot(dir, sd);
	float ecl = eclipse().y, tot = smoothstep(0.10, 0.0, ecl); vec3 sE = SUN_E*(1.0-0.85*rainStrength)*(ecl*0.994+0.006), mE = MOON_E*moonPhaseLight()*(1.0-0.8*rainStrength);
	float pr = phaseRay(cs), pm = mix(phaseHG(cs, 0.76), phaseHG(cs, 0.30), 0.42);
	float pmM = mix(phaseHG(-cs, 0.80), phaseHG(-cs, 0.3), 0.4);
	// multiple scattering approximation: isotropic glow following the sun height
	vec3 ms = sE*mix(vec3(0.012, 0.016, 0.030), vec3(0.060, 0.064, 0.070), smoothstep(-0.05, 0.45, sd.y))*smoothstep(-0.24, 0.12, sd.y);
	vec3 msM = mE*vec3(0.055, 0.062, 0.075)*smoothstep(-0.1, 0.3, -sd.y);
	const int N = 14;
	for (int i = 0; i < N; i++){
		float t = pow(float(i+1)/float(N), 2.2)*L; float dt = t-prev; vec3 p = o+dir*(prev+0.5*dt); prev = t;
		vec3 d = airDensity(max0(length(p)-Rg));
		vec3 e = airExt(d, hz); vec3 a = exp(-e*dt); vec3 I = T*(1.0-a)/max(e, vec3(1e-7));
		vec3 sR = cRay*d.x; float sM = cMie*hz*d.y;
		vec3 s = vec3(0.0);
		if (sd.y > -0.3) s += airTransmittance(p, sd, hz, 5)*sE*(sR*pr + sM*pm);
		if (sd.y < 0.1)  s += airTransmittance(p, -sd, hz, 4)*mE*(sR*pr + sM*pmM);
		s += (sR+sM)*(ms+msM);
		S += s*I; T *= a;
	}
	// during totality daylight leaks in from beyond the shadow: a sunset in every direction
	S += tot*(vec3(0.62, 0.235, 0.075)*exp(-dir.y*8.5) + vec3(0.050, 0.030, 0.055)*exp(-dir.y*2.6) + vec3(0.0080, 0.0150, 0.0380))*(1.0-0.8*rainStrength);
	S = mix(S, vec3(lum(S))*vec3(0.92, 0.97, 1.06), rainStrength*0.75);
	return (S + vec3(0.0014, 0.0019, 0.0032)*(1.0-0.5*dir.y))*nightSky(sd); // air glow so nights never go black
}

vec2 skyUv(vec3 d){
	float e = asin(clamp(d.y, 0.0, 1.0));
	return vec2(clamp(atan(d.x, d.z)/TAU+0.5, 0.001, 0.999), (sqrt(e/(PI*0.5))*252.0+3.0)/512.0);
}
vec3 skyUvInv(vec2 px){ // px in texels of one half
	float a = (px.x/512.0-0.5)*TAU, e = sqr(sat((px.y-3.0)/252.0))*PI*0.5;
	return vec3(sin(a)*cos(e), sin(e), cos(a)*cos(e));
}
