// tile i sits at x = 1-2^-i, y = 0 and spans 2^-(i+1) of the atlas
const int BLOOM_TILES = 6;
bool bloomTile(vec2 a, out int i, out vec2 u){
	i = int(floor(-log2(max(1.0-a.x, 1e-4)))); float sc = exp2(-float(i)-1.0);
	u = (a-vec2(1.0-2.0*sc, 0.0))/sc; vec2 pad = 3.0*texel/sc;
	return i < BLOOM_TILES && u.y < 1.0+pad.y;
}
vec2 bloomUv(int i, vec2 u){ float sc = exp2(-float(i)-1.0); vec2 h = 1.6*texel*2.0/sc; return clamp(u, h*0.5, 1.0-h)*sc+vec2(1.0-2.0*sc, 0.0); }
