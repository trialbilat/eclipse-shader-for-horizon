// vanilla sky pieces are replaced by the atmosphere model
#ifdef VSH
	void main(){ gl_Position = vec4(-2.0, -2.0, 2.0, 1.0); }
#else
	/* RENDERTARGETS: 0 */
	layout(location = 0) out vec4 o;
	void main(){ discard; o = vec4(0.0); }
#endif
