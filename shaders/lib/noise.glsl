uniform sampler2D noisetex; // r: fbm, g: photon-traced caustics, b: blue noise, a: white
#ifndef VSH
float blueNoise(){ return texelFetch(noisetex, ivec2(gl_FragCoord.xy) & 255, 0).b; }
float bn(){ // animated blue noise
#ifdef TAA
	return fract(blueNoise() + float(frameCounter & 63)*0.61803398875);
#else
	return blueNoise();
#endif
}
vec2 bn2(){
	vec2 n = vec2(blueNoise(), texelFetch(noisetex, (ivec2(gl_FragCoord.xy)+ivec2(37, 91)) & 255, 0).b);
#ifdef TAA
	n = fract(n + float(frameCounter & 63)*vec2(0.7548776662, 0.5698402910));
#endif
	return n;
}
float ign(vec2 p){ return fract(52.9829189*fract(dot(p, vec2(0.06711056, 0.00583715)))); }
#endif
float hash13(vec3 p){ p = fract(p*0.1031); p += dot(p, p.zyx+31.32); return fract((p.x+p.y)*p.z); }
vec2 vogel(int i, int n, float r){ float t = float(i)*2.3999632 + r*TAU; return sqrt((float(i)+r)/float(n))*vec2(cos(t), sin(t)); }
