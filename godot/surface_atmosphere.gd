extends RefCounted

const SKY_SHADER := preload("res://surface_sky.gdshader")
const RAIN_SHADER := preload("res://surface_rain.gdshader")
const CLOUD_COVER := [0.15, 0.13, 0.68, 1.0, 0.93, 0.45, 0.22, 0.50]
const WEATHER_INTERVAL := 480.0

var sky_material := ShaderMaterial.new()
var rain_material := ShaderMaterial.new()
var rain := ColorRect.new()
var last_sample := -1.0


func attach(scene: Node, environment: Environment) -> void:
	var sky := Sky.new()
	sky.process_mode = Sky.PROCESS_MODE_REALTIME
	sky.radiance_size = Sky.RADIANCE_SIZE_64
	sky_material.shader = SKY_SHADER
	sky.sky_material = sky_material
	environment.sky = sky
	var overlay := CanvasLayer.new()
	scene.add_child(overlay)
	rain_material.shader = RAIN_SHADER
	rain.material = rain_material
	rain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(rain)
	rain.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	rain.hide()


func update_surface(environment: Environment, sun: DirectionalLight3D, tick: float,
		cycle_tick: float, daylight: float, night: float) -> void:
	environment.background_mode = Environment.BG_SKY
	var sample := floorf(tick / 4.0)
	if sample == last_sample:
		return
	last_sample = sample
	var phase := clampf(cycle_tick / daylight, 0.0, 1.0)
	var heading := lerpf(-1.24, 1.24, phase)
	var height := 0.055 + sin(phase * PI) * 0.89
	var width := sqrt(1.0 - height * height)
	var sun_direction := Vector3(cos(heading) * width, height, sin(heading) * width)
	var twilight := (1.0 - smoothstep(0.02, 0.33, height)) * (1.0 - night)
	var slot := int(floorf(tick / WEATHER_INTERVAL)) % CLOUD_COVER.size()
	var blend := smoothstep(0.55, 1.0, fposmod(tick, WEATHER_INTERVAL) / WEATHER_INTERVAL)
	var clouds := lerpf(CLOUD_COVER[slot], CLOUD_COVER[(slot + 1) % CLOUD_COVER.size()], blend)
	var rain_strength := smoothstep(0.68, 0.98, clouds)
	sky_material.set_shader_parameter("sun_direction", sun_direction)
	sky_material.set_shader_parameter("night", night)
	sky_material.set_shader_parameter("dusk", twilight)
	sky_material.set_shader_parameter("weather", clouds)
	sky_material.set_shader_parameter("cloud_shift", tick * 0.001)
	rain_material.set_shader_parameter("intensity", rain_strength)
	rain.visible = rain_strength > 0.01
	var light_direction := sun_direction.lerp(Vector3(-0.72, 0.54, 0.44).normalized(), night)
	sun.look_at_from_position(Vector3.ZERO, -light_direction)
	sun.light_color = Color("#fff0de").lerp(Color("#ffc996"), twilight).lerp(Color("#91b4ff"), night)
	sun.light_energy = lerpf(0.75, 0.24, night) * lerpf(1.0, 0.52, clouds)
	environment.ambient_light_color = Color("#fff3ee").lerp(Color("#93a9ef"), night)
	environment.ambient_light_energy = lerpf(0.35, 0.27, night)


func hide_surface(environment: Environment) -> void:
	environment.background_mode = Environment.BG_COLOR
	rain.hide()
	last_sample = -1.0
