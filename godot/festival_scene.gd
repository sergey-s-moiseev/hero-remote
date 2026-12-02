extends Node3D

const Cloth := preload("res://cloth_wind.gd")
const SurfaceProps := preload("res://surface_props.gd")
const GuildCards := preload("res://guild_card_table.gd")
const BOAT := preload("res://assets/environment/salt-skiff.glb")
const CRATE := preload("res://assets/interiors/crate.glb")
const BENCH := preload("res://assets/village/bench.glb")
const LANTERN := preload("res://assets/environment/lantern.glb")
const CANOPY := preload("res://assets/surface_props/timber-canopy.glb")
const POST := preload("res://assets/surface_props/garland-post.glb")
const ROPE := preload("res://assets/surface_props/rope-link.glb")
const PENNANT := preload("res://assets/surface_props/pennant.glb")
const TABLE := preload("res://assets/surface_props/feast-table.glb")
const PIE := preload("res://assets/surface_props/feast-pie.glb")
const PUMPKIN := preload("res://assets/surface_props/pumpkin.glb")
const HONOR_BOARD := preload("res://assets/surface_props/honor-board.glb")
const IRON := Color("#44373b")
const BRASS := Color("#c99a51")
const PARCHMENT := Color("#f2d6a2")
const TEAL := Color("#258d8a")
const MADDER := Color("#b04941")
const GOLD := Color("#e0ab55")
const INDIGO := Color("#4b638f")
const PENNANTS := [MADDER, TEAL, GOLD, INDIGO]

var _art: Node3D
var _active := ""


func update(festival: Variant, points: Dictionary) -> void:
	var name := str(festival.get("id", "")) if festival is Dictionary else ""
	if name == _active:
		return
	_active = name
	if is_instance_valid(_art):
		_art.queue_free()
	_art = Node3D.new()
	add_child(_art)
	match name:
		"harvest":
			_harvest(Vector3(-1.2, 0, 7.30))
		"fair":
			_fair(Vector3(0.3, 0, 5.2))
		"ship":
			_ship(points.get("sea_pier", Vector3(-29.8, 0, -3)))
		"cards":
			_cards(Vector3(59.35, 0, 20.96))


func _harvest(at: Vector3) -> void:
	_garland(at + Vector3(-2.05, 0, 0), at + Vector3(2.05, 0, 0), 2.9, 10, [MADDER, GOLD])
	_table(at + Vector3(0.5, 0, -0.65), TEAL)
	for place: Vector3 in [Vector3(-.10, .84, -.82), Vector3(.17, .84, -.88),
			Vector3(.77, .84, -.87), Vector3(1.08, .84, -.62)]:
		_prop(PUMPKIN, at + place, Vector3.ONE)
	_prop(PIE, at + Vector3(.35, .83, -.48), Vector3.ONE)
	_prop(CRATE, at + Vector3(1.45, 0, -.47), Vector3.ONE * .67)
	_prop(BENCH, at + Vector3(-1.8, 0, -.23), Vector3.ONE * .63)


func _fair(at: Vector3) -> void:
	_awning(at + Vector3(-2.62, 0, -2.15), MADDER)
	_awning(at + Vector3(1.43, 0, -2.03), TEAL)
	_garland(at + Vector3(-2.55, 0, .85), at + Vector3(2.62, 0, .85), 3.15, 12, PENNANTS)
	var cargo := [Vector3(-2.95, 0, -2.34), Vector3(-2.16, 0, -2.34), Vector3(1.80, 0, -2.30)]
	for index in range(cargo.size()):
		var pos: Vector3 = at + cargo[index]
		_prop(CRATE, pos, Vector3.ONE * (0.53 + .05 * index), .15 * index)
		_prop(LANTERN, pos + Vector3(0, .48, .1), Vector3.ONE * .52)


func _ship(at: Vector3) -> void:
	_prop(BOAT, at + Vector3(-3.31, -.08, -.9), Vector3(1.12, 1.02, .87), PI * .51)
	_prop(BOAT, at + Vector3(-5.03, -.105, 2.0), Vector3(.82, .77, .80), PI * .39)
	_garland(at + Vector3(.1, 0, -1.4), at + Vector3(.1, 0, 1.35), 2.65, 7, [PARCHMENT, TEAL, INDIGO])
	for index in range(4):
		var pos := at + Vector3(1.55 + index % 2 * .55, 0, 1.55 + floori(index / 2.0) * .6)
		_prop(CRATE, pos, Vector3.ONE * .65, index * .17)
	_prop(LANTERN, at + Vector3(1.78, .43, 1.62), Vector3.ONE * .62)


func _cards(at: Vector3) -> void:
	_garland(at + Vector3(-1.85, 0, .35), at + Vector3(1.85, 0, .35), 2.36, 9,
		[INDIGO, GOLD, MADDER])
	_table(at + Vector3(0, 0, .4), INDIGO)
	var cards := GuildCards.new()
	_art.add_child(cards)
	cards.position = at + Vector3(.12, .850, .42)
	cards.scale *= .8
	cards.setup([[14, 1], [11, 3]])
	cards.show_time(3.0)
	_prop(LANTERN, at + Vector3(.55, .86, .45), Vector3.ONE * .65)


func _awning(at: Vector3, tint: Color) -> void:
	var tent := _prop(CANOPY, at, Vector3.ONE)
	SurfaceProps.tint(tent.find_child("Canvas", true, false) as MeshInstance3D, tint.lightened(.22))
	Cloth.canopy(tent)


func _garland(a: Vector3, b: Vector3, height: float, amount: int, tones: Array) -> void:
	var span := b - a
	var yaw := atan2(-span.z, span.x)
	for pole: Vector3 in [a, b]:
		_prop(POST, pole, Vector3(1, height, 1))
	var last := a + Vector3.UP * height
	for index in range(amount + 1):
		var t := float(index + 1) / (amount + 1)
		var center := a.lerp(b, t) + Vector3.UP * (height - sin(PI * t) * .31)
		var direction := center - last
		var right := direction.normalized()
		var up := Vector3.UP.slide(right).normalized()
		var rope := _prop(ROPE, (last + center) * .5, Vector3.ONE)
		rope.basis = Basis(right, up, right.cross(up)).scaled_local(Vector3(direction.length(), 1, 1))
		if index < amount:
			SurfaceProps.pennant(_art, PENNANT, center + Vector3.DOWN * .14, Vector3.ONE, yaw, tones[index % tones.size()])
		last = center


func _table(at: Vector3, cloth: Color) -> void:
	var table := _prop(TABLE, at, Vector3.ONE)
	SurfaceProps.tint(table.find_child("WovenRunner", true, false) as MeshInstance3D, cloth)


func _prop(scene: PackedScene, at: Vector3, size: Vector3, direction := 0.0) -> Node3D:
	return SurfaceProps.place(_art, scene, at, size, direction)


static func build_honor(parent: Node3D, at: Vector3) -> Label3D:
	var board := SurfaceProps.place(parent, HONOR_BOARD, at)
	var label := Label3D.new()
	label.font_size = 28
	label.pixel_size = .0040
	label.modulate = IRON
	label.outline_size = 0
	label.position = Vector3(0, -.025, .134)
	board.add_child(label)
	return label


static func honor_text(honor: Dictionary) -> String:
	if honor.is_empty():
		return "ДОСКА ПОЧЁТА"
	var lines := PackedStringArray(["ДОСКА ПОЧЁТА", "Сезон %d" % int(honor.get("number", 1)), ""])
	for row: Dictionary in honor.get("rows", []).slice(0, 7):
		lines.append("%s   ·   %d" % [str(row.get("name", "")).substr(0, 20), int(row.get("points", 0))])
	return "\n".join(lines)
