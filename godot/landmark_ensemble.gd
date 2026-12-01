extends Node3D

const CLOTH := Color("#557a75")
const CAMP := preload("res://assets/environment/camp-tent.glb")
const BARREL := preload("res://assets/village/barrel.glb")
const BENCH := preload("res://assets/village/bench.glb")
const CRATE := preload("res://assets/interiors/crate.glb")
const BRANCH := preload("res://assets/environment/branch.glb")
const MUSHROOM := preload("res://assets/environment/mushrooms.glb")
const ROCK := preload("res://assets/environment/rock.glb")
const ClothWind := preload("res://cloth_wind.gd")
const Props := preload("res://surface_props.gd")
const MILEPOST := preload("res://assets/surface_props/milepost.glb")
const SIGN := preload("res://assets/surface_props/road-sign.glb")
const LAMP := preload("res://assets/surface_props/road-lamp.glb")
const SPLIT_RAIL := preload("res://assets/surface_props/split-rail.glb")
const MARKET_SCALE := preload("res://assets/surface_props/market-scale.glb")
const BEACON := preload("res://assets/surface_props/mountain-beacon.glb")
const BEACON_FLAME := preload("res://assets/surface_props/beacon-flame.glb")
const BEACON_BOARD := preload("res://assets/surface_props/beacon-board.glb")
const GUILD_APPROACH := preload("res://assets/surface_props/guild-approach.glb")
const GUILD_BELL := preload("res://assets/surface_props/guild-bell.glb")
const CANOPY := preload("res://assets/surface_props/timber-canopy.glb")
const PALLET := preload("res://assets/surface_props/harbor-pallet.glb")
const PAVING := preload("res://assets/surface_props/outpost-paving.glb")
const GARLAND_POST := preload("res://assets/surface_props/garland-post.glb")
const ROPE_LINK := preload("res://assets/surface_props/rope-link.glb")
const PENNANT := preload("res://assets/surface_props/pennant.glb")
const AUCTION := preload("res://assets/market/auction.glb")
const HARBOR_CRANE := preload("res://assets/market/harbor-crane.glb")
const HARBOR_NET := preload("res://assets/market/harbor-net.glb")
const HARBOR_GULL := preload("res://assets/surface_props/harbor-gull.glb")

const MARKET_STALLS := [
	[preload("res://assets/market/arrows.glb"), Vector3(-5.68, 0, 3.0)],
	[preload("res://assets/market/herbs.glb"), Vector3(-3.68, 0, 1.75)],
	[preload("res://assets/market/fish.glb"), Vector3(2.83, 0, 1.03)],
	[preload("res://assets/market/pots.glb"), Vector3(5.59, 0, 2.19)],
	[preload("res://assets/market/produce.glb"), Vector3(5.93, 0, 5.50)],
]

var market_board: Label3D
var market_platform: Vector3
var night_lamps: Array[OmniLight3D] = []
var birds: Array[Node3D] = []
var prior_lot := ""
var prior_sale := ""
var stage_sound: Callable
var fx: Node3D
var beacon_fire: Node3D
var beacon_light: OmniLight3D
var beacon_board: Node3D


func build(points: Dictionary, terrain: Dictionary) -> void:
	_market()
	_guild(points)
	_harbor(points)
	_outposts(points, terrain)
	_build_beacon(points)
	_roads(points)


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
	_model(BEACON, at)
	beacon_fire = _model(BEACON_FLAME, at + Vector3.UP * 1.79, Vector3.ONE * .64)
	var flame := beacon_fire.find_child("Carpentry", true, false) as MeshInstance3D
	var glow := (flame.get_active_material(0) as StandardMaterial3D).duplicate() as StandardMaterial3D
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flame.material_override = glow
	flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	beacon_light = OmniLight3D.new()
	beacon_light.light_color = Color("#ff9852")
	beacon_light.light_energy = 1.8
	beacon_light.omni_range = 6.0
	add_child(beacon_light)
	beacon_light.position = at + Vector3.UP * 1.81
	beacon_board = _model(BEACON_BOARD, points.east_post + Vector3(-1.50, 0, 1.25))
	var title := Label3D.new()
	title.text = "МАЯК ГОРИТ\nПЕРЕВАЛ ОТКРЫТ"
	title.font_size = 32
	title.pixel_size = .0029
	title.outline_size = 4
	title.modulate = Color("#ffead3")
	beacon_board.add_child(title)
	title.position = Vector3(0, 1.45, .111)
	update_beacon(false)


func update_beacon(lit: bool) -> void:
	if beacon_fire != null:
		beacon_fire.visible = lit
		beacon_light.visible = lit
		beacon_board.visible = lit


func advance(clock: float) -> void:
	if beacon_fire != null and beacon_fire.visible:
		var flicker := sin(clock * 8.0) * .08 + sin(clock * 13.2) * .04
		beacon_fire.scale.y = .64 * (1.0 + flicker)
		beacon_light.light_energy = 1.8 + flicker
	for index in range(birds.size()):
		var phase := clock * (.52 + index * .09) + index * 1.34
		var bird := birds[index]
		bird.position = Vector3(-26.6 + 5.30 * cos(phase), 3.31 + .32 * sin(phase * 2), -2.1 + sin(phase) * 5.6)
		bird.rotation = Vector3(.15 * sin(phase * 5), -phase, .10 * sin(phase * 3))


func _market() -> void:
	market_platform = Vector3(-4.68, 0, 5.63)
	ClothWind.canopy(_model(AUCTION, market_platform, Vector3.ONE))
	market_board = Label3D.new()
	market_board.font_size = 42
	market_board.pixel_size = .0058
	market_board.modulate = Color("#ffe3b3")
	market_board.outline_size = 4
	add_child(market_board)
	market_board.position = market_platform + Vector3(-.68, 1.67, -.71)
	for stall: Array in MARKET_STALLS:
		var at: Vector3 = stall[1] + Vector3.FORWARD * 0.69
		ClothWind.canopy(_model(stall[0], at, Vector3.ONE))
	for index in range(6):
		var sign := -1 if index % 2 == 0 else 1
		var position := Vector3(sign * 5.99, 0, .23 + (index / 2) * 3.10)
		_model(BENCH, position, Vector3(.79, .90, .72), PI * .50)
	for point: Vector3 in [Vector3(-6.4,0,-.4), Vector3(6.2,0,-.62), Vector3(-6.4,0,6.8), Vector3(6.2,0,7.1)]:
		_lantern(point, 4.5)
	_model(MARKET_SCALE, Vector3(-1.75, 0, 5.87))
	_model(SIGN, Vector3(2.75, 0, 4.58))


func _guild(points: Dictionary) -> void:
	var gate: Vector3 = points.get("guild_gate", Vector3(50.7, 0, 16))
	_model(GUILD_APPROACH, gate)
	for side: float in [-1, 1]:
		_pennant(gate + Vector3(.09, 2.06, side * 1.72), CLOTH, PI * .5, Vector3.ONE * 1.6)
	var yard: Vector3 = points.get("guild_training", Vector3(62.3, 0, 10.2)) + Vector3(1.8, 0, -2.2)
	ClothWind.canopy(_model(CANOPY, yard + Vector3(0, 0, .43), Vector3(1.46, .94, 1.23)))
	_model(BENCH, yard + Vector3(0, 0, .24), Vector3(1.31, .57, .89))
	_model(SIGN, yard + Vector3(1.44, 0, -.35), Vector3.ONE * .9)
	var kennel: Vector3 = points.get("guild_kennel", Vector3(65.8, 0, 20.4))
	_fence(kennel + Vector3(1.1, 0, -.75), 3.1, .8)
	_model(CAMP, kennel + Vector3(1.5, 0, 1.14), Vector3(.54, .49, .53), .16)
	var bell_at := gate + Vector3(3.93, 0, 3.79)
	_model(GUILD_BELL, bell_at)
	_lantern(bell_at + Vector3(.47, 0, -.20), 5.5)
	_model(PAVING, gate + Vector3(1.51, .021, .72), Vector3(2.30, 1.0, .12))
	_model(BARREL, gate + Vector3(2.8, 0, 1.88), Vector3(.7, .7, .7))


func _harbor(points: Dictionary) -> void:
	var pier: Vector3 = points.get("sea_pier", Vector3(-29.8, 0, -3))
	var crane := pier + Vector3(1.9, 0, -.89)
	_model(HARBOR_CRANE, crane, Vector3.ONE)
	_model(HARBOR_NET, pier + Vector3(-.91, 0, .96), Vector3.ONE, -.12)
	for index in range(3):
		_model(CRATE, pier + Vector3(.20 + index * .58, 0, .67), Vector3(.76, .79, .76), index * .10)
	_model(BARREL, pier + Vector3(2.38, 0, .63), Vector3(.54, .64, .54))
	_model(SIGN, pier + Vector3(3.04, 0, -.76), Vector3.ONE, .4)
	var office: Vector3 = points.get("trade_port", Vector3(-20.9, 0, 5.9))
	_model(MARKET_SCALE, office + Vector3(-1.88, 0, -.52))
	_model(PALLET, office + Vector3(1.29, 0, 2.46))
	_fence(office + Vector3(-1.43, 0, 1.14), 2.22, 1.12)
	_lantern(office + Vector3(.9, 0, 1.8), 6.6)
	for index in range(3):
		var bird := _model(HARBOR_GULL, pier + Vector3(-index * .75, 3.2, -.85))
		for part: MeshInstance3D in bird.find_children("*", "MeshInstance3D", true, false):
			part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		birds.append(bird)


func _outposts(points: Dictionary, terrain: Dictionary) -> void:
	var posts := {"west_post": [-1.06, 4.2], "east_post": [1.66, 1.9], "signal_tower": [2.0, .6],
		"ferry": [-2.04, -.64], "quarry_office": [1.9, -1.05], "charcoal_camp": [-1.65, -1.86],
		"cold_kiln": [-.8, 1.55], "forest_camp": [1.25, .92], "dungeon_entry": [2.42, .40], "fortress_gate": [-3.8, -.22]}
	for id in posts:
		if not points.has(id):
			continue
		var offset: Array = posts[id]
		var base: Vector3 = points[id] + Vector3(offset[0], 0.0, offset[1])
		_model(PAVING, base + Vector3.UP * .007, Vector3(2.62, 1.0, 2.24))
		_lantern(base + Vector3(.82, 0, -.53), 4.3)
		_model(SIGN, base + Vector3(.61, 0, .77), Vector3.ONE, .38)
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
	_model(SIGN, road + Vector3(.55, 0, -1.57), Vector3.ONE, .13)
	_model(MILEPOST, road + Vector3(-.86, 0, -1.66))
	_fence(Vector3(8.26, 0, -1.85), 2.39, .66)
	_fence(Vector3(-8.91, 0, 2.47), 2.27, .66)
	for x in [-9.1, 8.4]:
		_lantern(Vector3(x, 0, 1.7), 4.5)
	for x in [-7.39, -4.99]:
		_model(GARLAND_POST, Vector3(x, 0, -12.1), Vector3(1, 2.24, 1))
	_model(ROPE_LINK, Vector3(-6.19, 2.13, -12.1), Vector3(2.46, 1, 1))
	_pennant(Vector3(-6.5, 1.94, -12.1), Color("#c9c0a5"))
	_pennant(Vector3(-5.75, 1.94, -12.1), Color("#8b7b61"))


func _fence(at: Vector3, length: float, height: float) -> void:
	_model(SPLIT_RAIL, at, Vector3(length, height, 1))


func _lantern(at: Vector3, reach: float) -> void:
	_model(LAMP, at)
	var light := OmniLight3D.new()
	light.omni_range = reach
	light.light_color = Color("#ffbb75")
	light.set_meta("strength", 1.15)
	add_child(light)
	light.position = at + Vector3.UP * 1.42
	light.hide()
	night_lamps.append(light)


func _pennant(at: Vector3, tint: Color, yaw := 0.0, size := Vector3.ONE) -> void:
	Props.pennant(self, PENNANT, at, size, yaw, tint)


func _model(scene: PackedScene, at: Vector3, size := Vector3.ONE, yaw := 0.0) -> Node3D:
	var model := Props.place(self, scene, at, size, yaw)
	if scene == CAMP:
		ClothWind.canopy(model)
	return model
