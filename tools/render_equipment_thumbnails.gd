extends SceneTree
## Renders the production gear assembler on a transparent, isolated canvas.

const EquipmentVisual := preload("res://equipment_visuals.gd")
const CatalogHero := preload("res://assets/catalog_hero.gd")
const SIZE := 160

var viewport := SubViewport.new()
var stage := Node3D.new()
var camera := Camera3D.new()


func _initialize() -> void:
	_render.call_deferred()


func _render() -> void:
	var args := OS.get_cmdline_user_args()
	var jobs: Array = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	_setup_scene()
	for job: Dictionary in jobs:
		var model := _item(job.slot, job.visual)
		var points := _outline_points(model)
		if points.is_empty():
			push_error("No model for equipment thumbnail: %s" % job.file)
			model.free()
			quit(1)
			return
		_frame(points, job.slot)
		await process_frame
		await RenderingServer.frame_post_draw
		var image := viewport.get_texture().get_image()
		if image.get_used_rect().size.x <= 1 or image.save_webp(args[1].path_join(job.file + ".webp"), true, .91) != OK:
			push_error("Could not render equipment thumbnail: %s" % job.file)
			model.free()
			quit(1)
			return
		model.free()
	print("Rendered %d equipment thumbnails" % jobs.size())
	quit()


func _setup_scene() -> void:
	root.size = Vector2i(SIZE, SIZE)
	viewport.size = Vector2i(SIZE, SIZE)
	viewport.transparent_bg = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d = Viewport.MSAA_4X
	root.add_child(viewport)
	viewport.add_child(stage)
	stage.add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.near = .04
	camera.far = 30
	camera.make_current()
	var lighting := WorldEnvironment.new()
	var environment := Environment.new()
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#e0e6ff")
	environment.ambient_light_energy = .68
	lighting.environment = environment
	stage.add_child(lighting)
	_light(Vector3(-34, -25, 0), Color("#ffdfb1"), 1.45)
	_light(Vector3(58, 155, 20), Color("#c2dbff"), .90)


func _light(angles: Vector3, color: Color, energy: float) -> void:
	var light := DirectionalLight3D.new()
	light.rotation_degrees = angles
	light.light_color = color
	light.light_energy = energy
	light.shadow_enabled = false
	stage.add_child(light)


func _item(slot: String, visual: Dictionary) -> Node3D:
	var garment := CatalogHero.make_garment("male", 0, str(visual.get("style", ""))) if slot == "outfit" else null
	if garment:
		garment.skin = null
		garment.skeleton = NodePath("")
		stage.add_child(garment)
		for i in garment.mesh.get_surface_count():
			var source := garment.mesh.surface_get_material(i) as StandardMaterial3D
			if source and CatalogHero.GARMENT_COLORS.has(source.resource_name):
				var tint := Color(visual.accent if source.resource_name == "garment_trim" else visual.color)
				garment.set_surface_override_material(i, EquipmentVisual.rarity_material(source, visual.rarity, tint, true))
		return garment
	var art := EquipmentVisual.build(stage, slot, visual, false)
	if slot == "main_hand":
		art.rotation.z = -.31
	# Show only the equipment in the rendered portrait. Runtime effects retain their normal presentation.
	for part in art.find_children("*", "Sprite3D", true, false):
		part.hide()
	for part in art.find_children("*", "MeshInstance3D", true, false):
		var mesh := part as MeshInstance3D
		if mesh.material_override is ShaderMaterial and mesh.material_override.shader == EquipmentVisual.RARITY_FX_SHADER:
			mesh.hide()
	return art


func _outline_points(model: Node3D) -> PackedVector3Array:
	var points := PackedVector3Array()
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	if model is MeshInstance3D:
		meshes.push_front(model)
	for part: MeshInstance3D in meshes:
		if not part.is_visible_in_tree() or not part.mesh:
			continue
		var bounds := part.get_aabb()
		for corner in range(8):
			points.append(part.to_global(bounds.get_endpoint(corner)))
	return points


func _frame(points: PackedVector3Array, slot: String) -> void:
	var view := Vector3(1.5, 1.0, -4.0 if slot == "back" else 4.0)
	camera.position = view
	camera.look_at(Vector3.ZERO)
	var basis := camera.basis
	var low := basis.inverse() * points[0]
	var high := low
	for point in points:
		var projected := basis.inverse() * point
		low = low.min(projected)
		high = high.max(projected)
	camera.position = basis * ((low + high) * .5) + view
	camera.size = maxf(high.x - low.x, high.y - low.y) * 1.16
