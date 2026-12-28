uniform sampler2D colortex5;
vec3 skyClear(vec3 d){ return texture(colortex5, skyUv(d)).rgb; }
vec3 skyFull(vec3 d){ return texture(colortex5, skyUv(d)+vec2(0.0, 0.5)).rgb; }
struct Light { vec3 sun; vec3 sh0; vec3 shx; vec3 shy; vec3 shz; };
Light getLight(){
	return Light(texelFetch(colortex5, ivec2(0,0), 0).rgb, texelFetch(colortex5, ivec2(1,0), 0).rgb, texelFetch(colortex5, ivec2(2,0), 0).rgb,
	             texelFetch(colortex5, ivec2(3,0), 0).rgb, texelFetch(colortex5, ivec2(4,0), 0).rgb);
}
vec3 ambient(Light L, vec3 n){ return max0(L.sh0 + L.shx*n.x + L.shy*n.y + L.shz*n.z); }
