// wind animation shared by the camera and shadow passes (world space)
vec3 windOffset(vec3 w, float id, bool top, float skyl){
	vec3 o = vec3(0.0);
#ifdef WAVING_PLANTS
	float t = frameTimeCounter; float s = (0.55+0.9*rainStrength)*skyl;
	float gust = 0.55+0.45*sin(t*0.55+w.x*0.045+w.z*0.03)*sin(t*0.31+w.z*0.06);
	vec2 d = vec2(sin(t*1.9+w.x*0.55+w.z*0.35)+0.45*sin(t*3.7+w.x*1.7+w.y), cos(t*1.6+w.z*0.6+w.x*0.25)+0.45*cos(t*4.1+w.z*1.9+w.y))*gust;
	if (id == 10001.0 || id == 10006.0){ if (top) o.xz = d*0.085*s + vec2(0.05, 0.02)*gust*s; }
	else if (id == 10002.0){ if (top) o.xz = d*0.055*s; }
	else if (id == 10003.0) o.xz = top ? d*0.14*s : d*0.055*s;
	else if (id == 10004.0) o = vec3(d.x, 0.6*sin(t*2.3+w.x*0.9+w.z*0.7), d.y)*0.022*s;
	else if (id == 10005.0) o.xz = d*0.03*s;
	else if (id == 10009.0) o.xz = d*0.018*s;
#endif
	return o;
}
