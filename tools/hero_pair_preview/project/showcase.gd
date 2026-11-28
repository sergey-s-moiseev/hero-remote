extends Node3D

const CHARACTERS := ["male", "female"]
const BUILDS := ["", "-fuller", "-slim"]
const LABELS := ["Среднее", "Крепкое", "Стройное"]
var pivots: Array[Node3D] = []
var actors: Array[Node3D] = []
var players: Array[AnimationPlayer] = []
var animation := "Walk"
var camera: Camera3D
var close_up := false

func _ready() -> void:
	get_viewport().msaa_3d = Viewport.MSAA_4X
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#30241e")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#efe1cf")
	env.ambient_light_energy = 0.48
	world.environment = env
	add_child(world)
	light(Color("#ffe0bd"), .76, Vector3(-35, -32, 0), true)
	light(Color("#adcfec"), 0.30, Vector3(-24, 53, 0), false)
	light(Color("#ffc083"), 0.44, Vector3(-25, 155, 0), false)
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	add_child(camera)
	camera.current = true
	for i in CHARACTERS.size():
		var pivot := Node3D.new()
		pivot.position.x = -0.61 if i == 0 else 0.61
		add_child(pivot)
		platform(pivot.position.x)
		pivots.append(pivot)
		actors.append(null)
		players.append(null)
		select_body(i, 0)
	get_viewport().size_changed.connect(frame_camera)
	frame_camera()
	add_controls()

func light(tint: Color, energy: float, degrees: Vector3, shadows: bool) -> void:
	var lamp := DirectionalLight3D.new()
	lamp.light_color = tint
	lamp.light_energy = energy
	lamp.rotation_degrees = degrees
	lamp.shadow_enabled = shadows
	add_child(lamp)

func platform(x: float) -> void:
	var plinth := MeshInstance3D.new()
	var shape := CylinderMesh.new()
	shape.top_radius = 0.50
	shape.bottom_radius = 0.54
	shape.height = 0.055
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("#594235")
	material.roughness = 0.91
	shape.material = material
	plinth.mesh = shape
	plinth.position = Vector3(x, -0.028, 0)
	add_child(plinth)

func select_body(character: int, build_id: int) -> void:
	var progress := players[character].current_animation_position if players[character] else 0.0
	if actors[character]:
		pivots[character].remove_child(actors[character])
		actors[character].queue_free()
	var model := load("res://models/%s%s.glb" % [CHARACTERS[character], BUILDS[build_id]]) as PackedScene
	var actor := model.instantiate() as Node3D
	pivots[character].add_child(actor)
	actors[character] = actor
	var player := actor.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	players[character] = player
	for clip in player.get_animation_list():
		player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	player.play(animation)
	player.seek(progress, true)

func select_animation(clip: String) -> void:
	animation = clip
	for player in players:
		player.stop()
		player.play(clip)

func set_angle(degrees: float) -> void:
	for pivot in pivots:
		pivot.rotation_degrees.y = degrees

func frame_camera() -> void:
	var viewport_size := get_viewport().get_visible_rect().size
	var aspect := viewport_size.x / maxf(1.0, viewport_size.y)
	var spacing := 0.39 if close_up else 0.61
	pivots[0].position.x = -spacing
	pivots[1].position.x = spacing
	camera.size = maxf(1.83 if not close_up else 0.89, (2.21 if not close_up else 1.31) / aspect)
	var target := Vector3(0, 0.51 if not close_up else 0.91, 0)
	camera.position = target + Vector3(0, 0.26 if not close_up else 0.07, 4)
	camera.look_at(target)

func add_controls() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var root := Control.new()
	layer.add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var ui_theme := Theme.new()
	ui_theme.default_font_size = 17
	var text_color := Color("#f4e4d0")
	for type in ["Button", "OptionButton", "Label", "PopupMenu"]:
		ui_theme.set_color("font_color", type, text_color)
	for type in ["Button", "OptionButton"]:
		for style in ["normal", "hover", "pressed", "focus"]:
			var box := StyleBoxFlat.new()
			box.bg_color = Color("#69492f") if style in ["hover", "pressed"] else Color("#3e2d24")
			box.set_border_width_all(1)
			box.border_color = Color("#bd935f") if style == "focus" else Color("#795a47")
			box.set_corner_radius_all(7)
			box.content_margin_left = 12
			box.content_margin_right = 12
			box.content_margin_top = 6
			box.content_margin_bottom = 6
			ui_theme.set_stylebox(style, type, box)
	root.theme = ui_theme
	var title := Label.new()
	title.text = "Hero Remote · Примерка"
	title.add_theme_font_size_override("font_size", 23)
	title.position = Vector2(19, 15)
	root.add_child(title)
	var builds := HBoxContainer.new()
	root.add_child(builds)
	builds.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	builds.offset_top = 56
	builds.offset_left = -205
	builds.offset_right = 205
	builds.alignment = BoxContainer.ALIGNMENT_CENTER
	builds.add_theme_constant_override("separation", 24)
	for i in CHARACTERS.size():
		var group := VBoxContainer.new()
		builds.add_child(group)
		var label := Label.new()
		label.text = "Герой" if i == 0 else "Героиня"
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		group.add_child(label)
		var choice := OptionButton.new()
		choice.custom_minimum_size.x = 144
		for value in LABELS:
			choice.add_item(value)
		choice.select(0)
		group.add_child(choice)
		choice.item_selected.connect(func(index): select_body(i, index))
	var controls := VBoxContainer.new()
	root.add_child(controls)
	controls.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	controls.offset_left = -170
	controls.offset_right = 170
	controls.offset_top = -104
	controls.offset_bottom = -16
	controls.add_theme_constant_override("separation", 10)
	var motion := HBoxContainer.new()
	motion.alignment = BoxContainer.ALIGNMENT_CENTER
	motion.add_theme_constant_override("separation", 8)
	controls.add_child(motion)
	var group := ButtonGroup.new()
	for pair in [["Покой", "Idle"], ["Ходьба", "Walk"], ["Жест", "Wave"]]:
		var button := Button.new()
		button.text = pair[0]
		button.toggle_mode = true
		button.button_group = group
		button.button_pressed = pair[1] == animation
		button.pressed.connect(func(): select_animation(pair[1]))
		motion.add_child(button)
	var zoom := Button.new()
	zoom.text = "Крупно"
	zoom.toggle_mode = true
	zoom.toggled.connect(func(enabled): close_up = enabled; frame_camera())
	motion.add_child(zoom)
	var orbit := HSlider.new()
	orbit.min_value = -180
	orbit.max_value = 180
	orbit.step = 1
	orbit.tooltip_text = "Поворот моделей"
	orbit.value_changed.connect(set_angle)
	controls.add_child(orbit)
