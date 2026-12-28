// shared fullscreen vertex work. LOWRES: draw only into the internal-resolution corner
#ifdef VSH
	out vec2 uv;
	void fullscreen(){
		uv = gl_MultiTexCoord0.xy;
		vec2 p = gl_MultiTexCoord0.xy;
	#ifdef LOWRES
		p *= RS;
	#endif
		gl_Position = vec4(p*2.0-1.0, 0.0, 1.0);
	}
#else
	in vec2 uv;
#endif
