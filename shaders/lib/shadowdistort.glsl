const float SHADOW_BEND = 0.88;
float shadowBend(vec2 p){ p *= p; return mix(1.0, sqrt(sqrt(dot(p, p))), SHADOW_BEND); }
vec3 shadowWarp(vec3 p){ return vec3(p.xy/shadowBend(p.xy), p.z*0.25); }
