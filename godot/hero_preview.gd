extends SubViewport

const HeroAvatar = preload("res://assets/hero_avatar.gd")

var camera := Camera3D.new()
var last_target := ""
var drawing := false
var make_actor: Callable


func _init(actor_factory: Callable) -> void:
	make_actor = actor_factory


func _ready() -> void:
	size = Vector2i(300, 320)
	own_world_3d = true
	transparent_bg = true
	render_target_update_mode = SubViewport.UPDATE_DISABLED

	var lighting := WorldEnvironment.new()
	var environment := Environment.new()
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#fff4db")
	environment.ambient_light_energy = 0.66
	lighting.environment = environment
	add_child(lighting)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-38, 25, 0)
	light.light_color = Color("#fff2dd")
	light.light_energy = 0.9
	add_child(light)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 2.48
	add_child(camera)
	camera.make_current()


func _process(_delta: float) -> void:
	if drawing:
		return
	var target: Variant = JavaScriptBridge.eval("window.parent.heroRemoteTargetPreview || ''")
	if target is String and not target.is_empty() and target != last_target:
		last_target = target
		_draw_target(target)


func _freeze_skinned_parts(subject: HeroAvatar) -> Array[Array]:
	var poses: Array[Array] = []
	if not is_instance_valid(subject.meshy):
		return poses
	# The Web renderer can omit live skinned meshes from this separate viewport.
	for node in subject.meshy.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		if not part.visible or part.skin == null:
			continue
		var original := part.mesh
		var overrides: Array[Material] = []
		for index in original.get_surface_count():
			overrides.append(part.get_surface_override_material(index))
		var weights := PackedFloat32Array()
		var has_morph := false
		for index in part.get_blend_shape_count():
			var weight := part.get_blend_shape_value(index)
			weights.append(weight)
			has_morph = has_morph or not is_zero_approx(weight)
		if has_morph:
			var shaped := part.bake_mesh_from_current_blend_shape_mix()
			if shaped != null:
				part.mesh = shaped
		var baked := part.bake_mesh_from_current_skeleton_pose()
		if part.mesh != original:
			part.mesh = original
			for index in weights.size():
				part.set_blend_shape_value(index, weights[index])
			for index in overrides.size():
				part.set_surface_override_material(index, overrides[index])
		if baked == null:
			continue
		var display := MeshInstance3D.new()
		display.mesh = baked
		for index in baked.get_surface_count():
			display.set_surface_override_material(index, part.get_active_material(index))
		subject.meshy.add_child(display)
		display.global_transform = part.global_transform
		part.hide()
		poses.append([part, display])
	return poses


func _draw_target(kind: String) -> void:
	var model: Node3D = make_actor.call(kind)
	if model == null:
		return
	add_child(model)
	model.rotation.y = 0.28
	drawing = true
	if model is HeroAvatar:
		model.pose_for_preview()
		await get_tree().process_frame
		_freeze_skinned_parts(model)
	var bounds := AABB()
	for child in model.find_children("*", "MeshInstance3D", true, false):
		var part := child as MeshInstance3D
		if not part.is_visible_in_tree():
			continue
		var box := part.global_transform * part.get_aabb()
		bounds = box if not bounds.has_volume() else bounds.merge(box)
	var center := bounds.get_center()
	camera.size = maxf(0.8, maxf(bounds.size.x, maxf(bounds.size.y, bounds.size.z)) * 1.22)
	camera.position = center + Vector3(-0.40, 1.40, 4.1)
	camera.look_at(center)
	render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	drawing = false
	model.hide()
	model.queue_free()
	var image := get_texture().get_image()
	if image == null or image.is_empty():
		return
	var portrait := image.get_region(Rect2i(0, 10, 300, 300))
	portrait.resize(104, 104, Image.INTERPOLATE_LANCZOS)
	var message := JSON.stringify({
		"type": "hero-remote-target-preview",
		"target": kind,
		"image": "data:image/png;base64," + Marshalls.raw_to_base64(portrait.save_png_to_buffer()),
	})
	JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % message)
