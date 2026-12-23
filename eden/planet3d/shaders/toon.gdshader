shader_type spatial;
// EDEN cel shading, written for this project (no maintained Godot 4 cel shader was found; see THIRD_PARTY.md).
// Flat albedo, a light ramp of three bands with hard steps, a sharp shadow edge, and a thin rim of light.
// Ink outlines come from the screen-space pass (third_party/post_process_outline.gdshader).

uniform vec3 albedo : source_color = vec3(0.8);
uniform float emission : hint_range(0.0, 4.0) = 0.0;
uniform float shade : hint_range(0.0, 1.0) = 0.55;   // brightness of the darkest band relative to the lit band
uniform float rim : hint_range(0.0, 1.0) = 0.12;
uniform bool use_noise = false;                       // ground only: two flat fields from value noise
uniform bool use_vertex_color = false;                // terrain: one colour per face from the mesh
uniform vec3 albedo_b : source_color = vec3(0.8);

varying vec3 lp;

float hash3(vec3 p) {
	p = fract(p * 0.3183099 + vec3(0.11, 0.17, 0.13));
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float vnoise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(mix(hash3(i), hash3(i + vec3(1.0, 0.0, 0.0)), f.x), mix(hash3(i + vec3(0.0, 1.0, 0.0)), hash3(i + vec3(1.0, 1.0, 0.0)), f.x), f.y),
		mix(mix(hash3(i + vec3(0.0, 0.0, 1.0)), hash3(i + vec3(1.0, 0.0, 1.0)), f.x), mix(hash3(i + vec3(0.0, 1.0, 1.0)), hash3(i + vec3(1.0, 1.0, 1.0)), f.x), f.y),
		f.z);
}

void vertex() {
	lp = VERTEX;
}

void fragment() {
	vec3 c = albedo;
	if (use_noise) {
		float n = vnoise(lp * 0.3) * 0.6 + vnoise(lp * 1.1) * 0.4;
		c = mix(albedo, albedo_b, step(0.58, n));
	}
	if (use_vertex_color) {
		c = COLOR.rgb;
	}
	// flat shading: one normal per face, from the screen-space derivatives of the position
	NORMAL = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	ALBEDO = c;
	EMISSION = c * emission;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float band = mix(shade, 1.0, smoothstep(-0.15, 0.55, ndl));
	if (LIGHT_IS_DIRECTIONAL) {
		float lit = band * mix(shade, 1.0, step(0.5, ATTENUATION));
		float r = rim * step(0.72, 1.0 - dot(NORMAL, VIEW)) * step(0.0, ndl);
		DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR * (lit + r) / PI;
	} else {
		// lamps: two flat steps of their own falloff, so a lamp's pool of light has a drawn edge
		float pool = step(0.05, ATTENUATION) * 0.5 + step(0.4, ATTENUATION) * 0.5;
		DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR * pool * max(band, 0.0) * 0.6 / PI;
	}
}
