shader_type canvas_item;

uniform float strength : hint_range(0.0, 1.0) = 0.5;
uniform float inner : hint_range(0.0, 1.0) = 0.30;
uniform float outer : hint_range(0.0, 1.0) = 0.92;
uniform vec4 tint : source_color = vec4(0.02, 0.045, 0.035, 1.0);

void fragment() {
	vec2 p = UV - 0.5;
	float d = length(p * vec2(1.12, 1.0));
	float v = smoothstep(inner, outer, d) * strength;
	COLOR = vec4(tint.rgb, v);
}
