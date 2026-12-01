extends Node3D

const WOOD := Color("#80694d")
const DARK := Color("#4d4134")
const BRASS := Color("#ba9657")
const STONE := Color("#aaa190")
const CLOTH := Color("#557a75")
const CAMP := preload("res://assets/environment/camp-tent.glb")
const BARREL := preload("res://assets/village/barrel.glb")
const BENCH := preload("res://assets/village/bench.glb")
const CRATE := preload("res://assets/interiors/crate.glb")
const BRANCH := preload("res://assets/environment/branch.glb")
const MUSHROOM := preload("res://assets/environment/mushrooms.glb")
const ROCK := preload("res://assets/environment/rock.glb")
const ClothWind := preload("res://cloth_wind.gd")

const STALL_POINTS := [Vector3(-5.68, 0, 3.0), Vector3(-3.68, 0, 1.75),
	Vector3(2.83, 0, 1.03), Vector3(5.59, 0, 2.19), Vector3(5.93, 0, 5.50)]
const BOOTH_GOODS := [Color("#8f704c"), Color("#8b9d60"), Color("#869797"), Color("#ae745c"), Color("#70894f")]

var market_board: Label3D
var market_platform: Vector3
var night_lamps: Array[OmniLight3D] = []
var birds: Array[MeshInstance3D] = []
var prior_lot := ""
var prior_sale := ""
var stage_sound: Callable
var fx: Node3D
var boxes := {}
var beacon_fire: MeshInstance3D
var beacon_light: OmniLight3D
var beacon_board: Node3D


func build(points: Dictionary, terrain: Dictionary) -> void:
	_market()
	_guild(points)
	_harbor(points)
	_outposts(points, terrain)
	_build_beacon(points)
	_roads(points)
	_flush_boxes()


func set_night(level: float) -> void:
	for lamp in night_lamps:
		lamp.light_energy = level * float(lamp.get_meta("strength"))
		lamp.visible = level > .04


func update_market(auction: Dictionary) -> void:
	var lot: Variant = auction.get("lot")
	var next_lot := str(lot.get("id", "")) if lot is Dictionary else ""
	if lot is Dictionary:
		market_board.text = "%s · %d" % [lot.get("name", "Лот"), int(lot.get("price", 0))]
	elif auction.get("open", false):
		market_board.text = ""
	else:
		market_board.text = "Торги закрыты"
	if next_lot != prior_lot and not next_lot.is_empty() and stage_sound.is_valid():
		stage_sound.call("auction_gavel")
	prior_lot = next_lot
	var result: Variant = auction.get("last_result")
	if result is Dictionary and result.get("state") == "sold" and str(result.get("id", "")) != prior_sale:
		prior_sale = str(result.id)
		if fx != null:
			fx.burst(market_platform + Vector3.UP * 1.39, 1, Color("#ffdc94"), .62, .6)


func _build_beacon(points: Dictionary) -> void:
	if not points.has("mountain_pass") or not points.has("east_post"):
		return
	var at: Vector3 = points.mountain_pass + Vector3(1.22, 0, -1.70)
	_cylinder(at + Vector3.UP * .10, .57, .62, .20, STONE.darkened(.20))
	_cylinder(at + Vector3.UP * .77, .30, .43, 1.20, STONE)
	_cylinder(at + Vector3.UP * 1.44, .44, .24, .20, DARK)
	for side in [-1, 1]:
		_box(at + Vector3(float(side) * .28, 1.77, 0), Vector3(.07, .63, .08), DARK)
	_cylinder(at + Vector3.UP * 2.06, .19, .42, .18, DARK)
	beacon_fire = _cylinder(at + Vector3.UP * 1.74, .08, .20, .36, Color("#ff9d3d"))
	var glow := beacon_fire.material_override as StandardMaterial3D
	glow.emission_enabled = true
	glow.emission = Color("#f66927")
	glow.emission_energy_multiplier = 1.6
	beacon_light = OmniLight3D.new()
	beacon_light.light_color = Color("#ff9852")
	beacon_light.light_energy = 1.8
	beacon_light.omni_range = 6.0
	add_child(beacon_light)
	beacon_light.position = at + Vector3.UP * 1.81
	beacon_board = Node3D.new()
	add_child(beacon_board)
	beacon_board.position = points.east_post + Vector3(-1.50, 0, 1.25)
	var post := BoxMesh.new()
	post.size = Vector3(.12, 1.60, .12)
	_piece(post, Vector3.UP * .80, DARK).reparent(beacon_board, false)
	var sign := BoxMesh.new()
	sign.size = Vector3(1.10, .52, .09)
	_piece(sign, Vector3.UP * 1.45, WOOD).reparent(beacon_board, false)
	var title := Label3D.new()
	title.text = "МАЯК ГОРИТ\nПЕРЕВАЛ ОТКРЫТ"
	title.font_size = 32
	title.pixel_size = .0029
	title.outline_size = 4
	title.modulate = Color("#ffead3")
	beacon_board.add_child(title)
	title.position = Vector3(0, 1.45, .052)
	update_beacon(false)


func update_beacon(lit: bool) -> void:
	if beacon_fire != null:
		beacon_fire.visible = lit
		beacon_light.visible = lit
		beacon_board.visible = lit


func advance(clock: float) -> void:
	if beacon_fire != null and beacon_fire.visible:
		var flicker := sin(clock * 8.0) * .08 + sin(clock * 13.2) * .04
		beacon_fire.scale.y = 1.0 + flicker
		beacon_light.light_energy = 1.8 + flicker
	for index in range(birds.size()):
		var phase := clock * (.52 + index * .09) + index * 1.34
		var bird := birds[index]
		bird.position = Vector3(-26.6 + 5.30 * cos(phase), 3.31 + .32 * sin(phase * 2), -2.1 + sin(phase) * 5.6)
		bird.rotation = Vector3(.15 * sin(phase * 5), -phase, .10 * sin(phase * 3))


func _market() -> void:
	market_platform = Vector3(-4.68, 0, 5.63)
	_box(market_platform + Vector3.UP * .22, Vector3(3.18, .44, 1.87), WOOD)
	_box(market_platform + Vector3(0, .12, .96), Vector3(1.38, .24, .44), DARK)
	_box(market_platform + Vector3(0, .84, -.20), Vector3(1.64, .10, .62), DARK)
	_cylinder(market_platform + Vector3(.64, 1.04, -.23), .16, .08, .25, BRASS)
	_box(market_platform + Vector3(-.68, 1.67, -.80), Vector3(1.56, .77, .08), DARK)
	market_board = Label3D.new()
	market_board.font_size = 42
	market_board.pixel_size = .0058
	market_board.modulate = Color("#ffe3b3")
	market_board.outline_size = 4
	add_child(market_board)
	market_board.position = market_platform + Vector3(-.68, 1.67, -.747)
	for index in range(STALL_POINTS.size()):
		var at: Vector3 = STALL_POINTS[index] + Vector3.FORWARD * 0.69
		_box(at + Vector3.UP * .49, Vector3(1.34, .93, .53), WOOD)
		_awning(at + Vector3(0, 1.74, -.16), Vector2(1.53, 1.02), BOOTH_GOODS[index].darkened(.12))
		for side in [-1, 1]:
			_box(at + Vector3(side * .64, .83, -.16), Vector3(.075, 1.72, .075), DARK)
		for item in range(3):
			var x := (item - 1) * .30
			_cylinder(at + Vector3(x, 1.04, -.08), .09, .13, .16, BOOTH_GOODS[index])
	for index in range(6):
		var sign := -1 if index % 2 == 0 else 1
		var position := Vector3(sign * 5.99, 0, .23 + (index / 2) * 3.10)
		_model(BENCH, position, Vector3(.79, .90, .72), PI * .50)
	for point: Vector3 in [Vector3(-6.4,0,-.4), Vector3(6.2,0,-.62), Vector3(-6.4,0,6.8), Vector3(6.2,0,7.1)]:
		_lantern(point, 4.5)
	_scales(Vector3(-1.75, 0, 5.87))
	_sign(Vector3(2.75, 0, 4.58), BRASS, 0.0)


func _guild(points: Dictionary) -> void:
	var gate: Vector3 = points.get("guild_gate", Vector3(50.7, 0, 16))
	for side in [-1, 1]:
		_box(gate + Vector3(0, .96, side * 2.0), Vector3(.41, 1.93, 1.78), STONE)
		_box(gate + Vector3(0, 1.35, side * 1.07), Vector3(.48, 2.70, .45), WOOD)
		_pennant(gate + Vector3(.02, 2.01, side * 1.72), CLOTH)
	_box(gate + Vector3(0, 2.41, 0), Vector3(.79, .26, 2.54), WOOD)
	_medallion(gate + Vector3(-.41, 2.37, 0), BRASS, true)
	var yard: Vector3 = points.get("guild_training", Vector3(62.3, 0, 10.2)) + Vector3(1.8, 0, -2.2)
	_awning(yard + Vector3(0, 2.05, .43), Vector2(3.25, 1.68), CLOTH.darkened(.16))
	for side in [-1, 1]:
		_box(yard + Vector3(side * 1.35, 1, 0.43), Vector3(.12, 2.05, .12), WOOD)
	_box(yard + Vector3(0, .22, .24), Vector3(2.07, .44, .90), DARK)
	_box(yard + Vector3(1.44, .73, -.35), Vector3(.14, 1.40, .14), WOOD)
	_box(yard + Vector3(1.44, 1.08, -.35), Vector3(.53, .11, .10), WOOD)
	var kennel: Vector3 = points.get("guild_kennel", Vector3(65.8, 0, 20.4))
	_fence(kennel + Vector3(1.1, 0, -.75), 3.1, .8)
	_model(CAMP, kennel + Vector3(1.5, 0, 1.14), Vector3(.54, .49, .53), .16)
	var bell_at := gate + Vector3(3.93, 0, 3.79)
	_box(bell_at + Vector3.UP * 1.55, Vector3(.71, 3.1, .71), STONE)
	_box(bell_at + Vector3.UP * 3.27, Vector3(1.25, .20, 1.24), CLOTH)
	_cylinder(bell_at + Vector3.UP * 2.88, .18, .30, .40, BRASS)
	_lantern(bell_at, 5.5)
	for index in range(4):
		_box(gate + Vector3(.54 + index * .65, .013, .72), Vector3(.38, .025, .072), BRASS)
	_model(BARREL, gate + Vector3(2.8, 0, 1.88), Vector3(.7, .7, .7))


func _harbor(points: Dictionary) -> void:
	var pier: Vector3 = points.get("sea_pier", Vector3(-29.8, 0, -3))
	var crane := pier + Vector3(1.9, 0, -.89)
	_box(crane + Vector3.UP * 1.58, Vector3(.23, 3.16, .25), DARK)
	_box(crane + Vector3(-.68, 2.96, 0), Vector3(1.79, .14, .15), WOOD)
	_box(crane + Vector3(-1.38, 2.22, 0), Vector3(.03, 1.42, .03), BRASS)
	_medallion(crane + Vector3(-1.39, 1.49, 0), BRASS, false)
	for index in range(3):
		_model(CRATE, pier + Vector3(.20 + index * .58, 0, .67), Vector3(.76, .79, .76), index * .10)
	_model(BARREL, pier + Vector3(2.38, 0, .63), Vector3(.54, .64, .54))
	_sign(pier + Vector3(3.04, 0, -.76), CLOTH, .4)
	var office: Vector3 = points.get("trade_port", Vector3(-20.9, 0, 5.9))
	_scales(office + Vector3(-1.88, 0, -.52))
	_box(office + Vector3(1.29, .08, 2.46), Vector3(1.48, .16, 2.08), WOOD)
	_fence(office + Vector3(-1.43, 0, 1.14), 2.22, 1.12)
	_lantern(office + Vector3(.9, 0, 1.8), 6.6)
	var gull := SurfaceTool.new()
	gull.begin(Mesh.PRIMITIVE_TRIANGLES)
	for point: Vector3 in [Vector3(-.55,.11,0), Vector3(0,0,-.13), Vector3(0,0,.14),
			Vector3(0,0,-.13), Vector3(.55,.11,0), Vector3(0,0,.14)]:
		gull.add_vertex(point)
	gull.generate_normals()
	var mesh := gull.commit()
	for index in range(3):
		var bird := _piece(mesh, Vector3.ZERO, Color("#e9e5d8"))
		bird.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
		bird.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		birds.append(bird)


func _outposts(points: Dictionary, terrain: Dictionary) -> void:
	var posts := {"west_post": [-1.06, 1.3], "east_post": [1.66, 1.9], "signal_tower": [2.0, .6],
		"ferry": [-2.04, -.64], "quarry_office": [1.9, -1.05], "charcoal_camp": [-1.65, -1.86],
		"cold_kiln": [-.8, 1.55], "forest_camp": [1.25, .92], "dungeon_entry": [2.42, .40], "fortress_gate": [-3.8, -.22]}
	for id in posts:
		if not points.has(id):
			continue
		var offset: Array = posts[id]
		var base: Vector3 = points[id] + Vector3(offset[0], 0.0, offset[1])
		_box(base + Vector3.DOWN * .042, Vector3(2.62, .044, 2.24), STONE.darkened(.15))
		_lantern(base + Vector3(.82, 0, -.53), 4.3)
		_sign(base + Vector3(.61, 0, .77), CLOTH, .38)
		if id in ["west_post", "east_post", "ferry", "quarry_office"]:
			_fence(base + Vector3(-.98, 0, .26), 1.78, .64)
			_model(BENCH, base + Vector3(-.14, 0, -.73), Vector3(.59, .68, .71))
		elif id == "forest_camp":
			_model(CAMP, base + Vector3(-1.12, 0, 1.22), Vector3(.62, .62, .62), -.39)
			_model(BRANCH, base + Vector3(.21, 0, -.42), Vector3(.75, .75, .75))
		else:
			_model(CRATE, base, Vector3(.61, .74, .63))
			_model(BARREL, base + Vector3(-.62, 0, .22), Vector3(.55, .55, .55))
	for spec: Array in terrain.get("landmarks", []):
		if spec[0] == "signal-tower":
			var fire_at := Vector3(spec[1], 3.1, spec[2])
			_lantern(fire_at - Vector3.UP * 1.34, 8.7)
	for entry: Array in [[Vector3(-20.7,0,-10.4), BRANCH], [Vector3(45.1,0,-12.9), MUSHROOM],
			[Vector3(27.3,0,19.3), ROCK]]:
		for index in range(3):
			var spot: Vector3 = entry[0] + Vector3(index * .54, 0, .5 * (index % 2))
			_model(entry[1], spot, Vector3.ONE * (.66 + index * .18), index * 1.41)


func _roads(points: Dictionary) -> void:
	var road: Vector3 = points.get("crossroads", Vector3(16.129, 0, 3.495))
	_sign(road + Vector3(.55, 0, -1.57), BRASS, .13)
	_box(road + Vector3(-.86, .28, -1.66), Vector3(.72, .56, .62), STONE)
	_medallion(road + Vector3(-.86, .65, -1.52), BRASS, false)
	_fence(Vector3(8.26, 0, -1.85), 2.39, .66)
	_fence(Vector3(-8.91, 0, 2.47), 2.27, .66)
	for x in [-9.1, 8.4]:
		_lantern(Vector3(x, 0, 1.7), 4.5)
	for index in range(2):
		_box(Vector3(-7.39 + index * 2.4, 1.12, -12.1), Vector3(.09, 2.24, .09), WOOD)
	_box(Vector3(-6.19, 2.13, -12.1), Vector3(2.46, .023, .021), DARK)
	_pennant(Vector3(-6.5, 1.81, -12.1), Color("#c9c0a5"))
	_pennant(Vector3(-5.75, 1.81, -12.1), Color("#8b7b61"))


func _sign(at: Vector3, color: Color, yaw: float) -> void:
	_box(at + Vector3.UP * .68, Vector3(.075, 1.36, .073), WOOD, yaw)
	_box(at + Vector3.UP * 1.24, Vector3(.58, .29, .075), DARK, yaw)
	_medallion(at + Vector3(0, 1.24, .054), color, false)


func _scales(at: Vector3) -> void:
	_box(at + Vector3.UP * .24, Vector3(.74, .48, .62), WOOD)
	_box(at + Vector3.UP * .72, Vector3(.056, .54, .056), DARK)
	_box(at + Vector3.UP * .95, Vector3(.83, .065, .08), BRASS)
	for side in [-1, 1]:
		_box(at + Vector3(side * .31, .77, 0), Vector3(.023, .30, .023), DARK)
		_cylinder(at + Vector3(side * .32, .61, 0), .17, .13, .044, BRASS)


func _fence(at: Vector3, length: float, height: float) -> void:
	for side in [-1, 1]:
		_box(at + Vector3(length * .5 * side, height * .5, 0), Vector3(.105, height, .105), DARK)
	_box(at + Vector3.UP * height * .72, Vector3(length, .09, .065), WOOD)
	_box(at + Vector3.UP * height * .40, Vector3(length, .07, .055), DARK)


func _lantern(at: Vector3, reach: float) -> void:
	_box(at + Vector3.UP * .65, Vector3(.093, 1.30, .093), DARK)
	_box(at + Vector3.UP * 1.33, Vector3(.19, .21, .18), BRASS)
	var light := OmniLight3D.new()
	light.omni_range = reach
	light.light_color = Color("#ffbb75")
	light.set_meta("strength", 1.15)
	add_child(light)
	light.position = at + Vector3.UP * 1.42
	light.hide()
	night_lamps.append(light)


func _medallion(at: Vector3, tint: Color, gate: bool) -> void:
	var seal := _cylinder(at, .12 if not gate else .22, .12 if not gate else .22, .047, tint)
	seal.rotation.z = PI * .5 if gate else 0.0
	if not gate:
		seal.rotation.x = PI * .5


func _pennant(at: Vector3, tint: Color) -> void:
	var flag := QuadMesh.new()
	flag.size = Vector2(.54, .61)
	flag.subdivide_width = 9
	flag.subdivide_depth = 11
	var mesh := _piece(flag, at, tint)
	ClothWind.hanging(mesh, .26)


func _awning(at: Vector3, size: Vector2, tint: Color) -> void:
	_box(at, Vector3(size.x, .055, .065), DARK)
	var cloth := PlaneMesh.new()
	cloth.size = size
	cloth.subdivide_width = 13
	cloth.subdivide_depth = 11
	var mesh := _piece(cloth, at + Vector3.UP * .039, tint)
	mesh.material_override = ClothWind.painted(tint, .21, ClothWind.Attachment.CENTER)
	mesh.extra_cull_margin = .21


func _model(scene: PackedScene, at: Vector3, size: Vector3, yaw := 0.0) -> void:
	var model: Node3D = scene.instantiate()
	add_child(model)
	model.position = at
	model.scale = size
	model.rotation.y = yaw
	if scene == CAMP:
		ClothWind.canopy(model)


func _box(at: Vector3, size: Vector3, tint: Color, yaw := 0.0) -> void:
	if not boxes.has(tint):
		boxes[tint] = []
	boxes[tint].append(Transform3D(Basis(Vector3.UP, yaw).scaled_local(size), at))


func _flush_boxes() -> void:
	var cube := BoxMesh.new()
	cube.size = Vector3.ONE
	for tint: Color in boxes:
		var placements: Array = boxes[tint]
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.mesh = cube
		batch.instance_count = placements.size()
		for index in range(placements.size()):
			batch.set_instance_transform(index, placements[index])
		var pieces := MultiMeshInstance3D.new()
		var material := StandardMaterial3D.new()
		material.albedo_color = tint
		material.roughness = .86
		pieces.material_override = material
		pieces.multimesh = batch
		add_child(pieces)
	boxes.clear()


func _cylinder(at: Vector3, top: float, bottom: float, height: float, tint: Color) -> MeshInstance3D:
	var form := CylinderMesh.new()
	form.top_radius = top
	form.bottom_radius = bottom
	form.height = height
	form.radial_segments = 12
	return _piece(form, at, tint)


func _piece(shape: Mesh, at: Vector3, tint: Color) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = shape
	var material := StandardMaterial3D.new()
	material.roughness = .86
	material.albedo_color = tint
	node.material_override = material
	add_child(node)
	node.position = at
	return node
