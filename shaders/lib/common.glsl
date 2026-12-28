#include "/lib/settings.glsl"
uniform mat4 gbufferModelView, gbufferModelViewInverse, gbufferProjection, gbufferProjectionInverse;
uniform mat4 gbufferPreviousModelView, gbufferPreviousProjection;
uniform mat4 shadowModelView, shadowProjection;
uniform vec3 cameraPosition, previousCameraPosition, sunPosition, shadowLightPosition;
uniform float viewWidth, viewHeight, aspectRatio, near, far;
uniform float frameTimeCounter, frameTime, rainStrength, wetness, sunAngle, nightVision, blindness, darknessFactor;
uniform int frameCounter, isEyeInWater, worldTime, moonPhase, heldBlockLightValue, heldBlockLightValue2;
uniform ivec2 eyeBrightnessSmooth;
uniform vec3 fogColor;

const float PI = 3.14159265, TAU = 6.2831853;
#define sat(x) clamp(x, 0.0, 1.0)
#define max0(x) max(x, 0.0)
float sqr(float x){ return x*x; }
vec3 sqr(vec3 x){ return x*x; }
float pow4(float x){ x*=x; return x*x; }
float pow5(float x){ return pow4(x)*x; }
float lum(vec3 c){ return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float rescale(float x, float a, float b){ return sat((x-a)/(b-a)); }
vec3 toLinear(vec3 c){ return c*(c*(c*0.305306011+0.682171111)+0.012522878); }

vec2 viewSize = vec2(viewWidth, viewHeight);
vec2 texel = 1.0/viewSize;
#if RENDER_SCALE < 100
	vec2 RS = floor(viewSize*float(RENDER_SCALE)*0.005)*2.0*texel; // internal resolution, snapped to whole half-res pixels
#else
	const vec2 RS = vec2(1.0);
#endif

// ---- spatio-temporal sampling ------------------------------------------------
vec2 taaJitter(){
#ifdef TAA
	int n = frameCounter & 15;
	vec2 h = fract(0.5 + float(n+1)*vec2(0.7548776662, 0.5698402910)) - 0.5;
	return h*2.0/(viewSize*RS);
#else
	return vec2(0.0);
#endif
}

// ---- packing -----------------------------------------------------------------
float pack2(vec2 v){ v = floor(sat(v)*255.0+0.5); return (v.x + v.y*256.0)/65535.0; }
vec2 unpack2(float p){ float i = floor(p*65535.0+0.5); float h = floor(i/256.0); return vec2(i-h*256.0, h)/255.0; }
vec2 octEnc(vec3 n){
	n /= abs(n.x)+abs(n.y)+abs(n.z);
	vec2 o = n.y >= 0.0 ? n.xz : (1.0-abs(n.zx))*vec2(n.x>=0.0?1.0:-1.0, n.z>=0.0?1.0:-1.0);
	return floor((o*0.5+0.5)*254.0+0.5)/255.0;
}
vec3 octDec(vec2 e){
	e = e*(255.0/254.0)*2.0-1.0;
	vec3 n = vec3(e.x, 1.0-abs(e.x)-abs(e.y), e.y);
	float t = max0(-n.y);
	n.x += n.x>=0.0 ? -t : t; n.z += n.z>=0.0 ? -t : t;
	return normalize(n);
}

// ---- spaces ------------------------------------------------------------------
// "uv" always runs 0..1 over the picture. Low-res internal buffers are read at uv*RS.
vec3 uvToView(vec2 uv, float depth){
	vec3 n = vec3(uv, depth)*2.0-1.0;
	n.xy -= taaJitter();
	vec4 v = vec4(gbufferProjectionInverse[0].x*n.x + gbufferProjectionInverse[3].x, gbufferProjectionInverse[1].y*n.y + gbufferProjectionInverse[3].y,
	              gbufferProjectionInverse[3].z, gbufferProjectionInverse[2].w*n.z + gbufferProjectionInverse[3].w);
	return v.xyz/v.w;
}
vec3 viewToUv(vec3 v){
	vec3 c = vec3(gbufferProjection[0].x*v.x + gbufferProjection[2].x*v.z, gbufferProjection[1].y*v.y + gbufferProjection[2].y*v.z, gbufferProjection[2].z*v.z + gbufferProjection[3].z)/-v.z;
	c.xy += taaJitter();
	return c*0.5+0.5;
}
float linDepth(float d){ // positive view distance along -z
	return gbufferProjectionInverse[3].z/-(gbufferProjectionInverse[2].w*(d*2.0-1.0) + gbufferProjectionInverse[3].w);
}
vec3 viewToPlayer(vec3 v){ return mat3(gbufferModelViewInverse)*v + gbufferModelViewInverse[3].xyz; }
vec3 dirToWorld(vec3 v){ return mat3(gbufferModelViewInverse)*v; }
vec3 dirToView(vec3 v){ return mat3(gbufferModelView)*v; }
vec2 reproject(vec3 player){ // previous-frame uv of a (static) player-space position
	vec3 p = player + (cameraPosition - previousCameraPosition);
	vec4 v = gbufferPreviousModelView*vec4(p, 1.0);
	vec4 c = gbufferPreviousProjection*v;
	return c.w <= 0.0 ? vec2(-1.0) : c.xy/c.w*0.5+0.5;
}
