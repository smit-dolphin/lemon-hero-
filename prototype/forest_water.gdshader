shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;

uniform vec3 deep_color : source_color = vec3(0.018, 0.06, 0.06);
uniform vec3 shallow_color : source_color = vec3(0.07, 0.16, 0.155);
uniform vec3 foam_color : source_color = vec3(0.50, 0.63, 0.58);
uniform float flow_speed = 0.42;

varying vec3 world_pos;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float waves(vec2 p, float t) {
	float n = vnoise(vec2(p.x * 0.55, p.y * 0.85 - t)) * 0.55;
	n += vnoise(vec2(p.x * 1.1 + 3.0, p.y * 1.7 - t * 1.5)) * 0.30;
	n += vnoise(vec2(p.x * 2.3, p.y * 3.4 - t * 2.2)) * 0.15;
	return n;
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// Flow runs roughly east to west along the valley stream.
	vec2 p = world_pos.xz;
	float t = TIME * flow_speed;
	float n = waves(p, t);
	// Slow ripples and streaks pull down-stream.
	float e = 0.18;
	float nx = waves(p + vec2(e, 0.4), t);
	float nz = waves(p + vec2(0.0, e + 0.4), t);
	float h = waves(p, t);
	vec3 wn = normalize(vec3(-(nx - n) * 3.4, 1.0, -(nz - h) * 3.4));
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);

	vec3 col = mix(deep_color, shallow_color, clamp(n * 0.9 + 0.08, 0.0, 1.0));
	float streaks = smoothstep(0.58, 0.84, waves(p * vec2(0.8, 1.6) + vec2(0.0, 0.6), t * 1.35));
	col = mix(col, foam_color, streaks * 0.20);
	ALBEDO = col;
	EMISSION = col * 0.06;
	ROUGHNESS = 0.12 + n * 0.12;
	SPECULAR = 0.55;
	METALLIC = 0.0;
}
