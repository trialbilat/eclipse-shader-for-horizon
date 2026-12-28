// B-spline filter for the half-size bloom atlas, four bilinear taps
vec3 bicubic(vec2 u){ // smooth upsample for the widest octaves
	vec2 s = viewSize*0.5, p = u*s-0.5, f = fract(p); p -= f; vec2 a = f*f, b = a*f;
	vec2 w0 = (1.0-3.0*f+3.0*a-b)/6.0, w1 = (4.0-6.0*a+3.0*b)/6.0, w3 = b/6.0, w2 = 1.0-w0-w1-w3; vec2 g0 = w0+w1, g1 = w2+w3;
	vec2 h0 = (p-0.5+w1/g0)/s+0.0, h1 = (p+1.5+w3/g1)/s;
	return (textureLod(colortex10, h0, 0.0).rgb*g0.x+textureLod(colortex10, vec2(h1.x, h0.y), 0.0).rgb*g1.x)*g0.y+(textureLod(colortex10, vec2(h0.x, h1.y), 0.0).rgb*g0.x+textureLod(colortex10, h1, 0.0).rgb*g1.x)*g1.y;
}
