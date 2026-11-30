extends Node3D

const SHOW_TICKS := 32
const ACTION_CLIPS := {"look": &"look_around", "inspect": &"inspect", "skip_stone": &"show",
	"wish": &"show", "missed_wish": &"startle", "tavern_song": &"drink", "pet": &"pet",
	"dance": &"stretch", "take_view": &"scan_horizon"}

var markers := Node3D.new()
var rage := Node3D.new()
var glow := StandardMaterial3D.new()
var anger := OmniLight3D.new()
var until_tick := 0.0
var active_rage := false


func _ready() -> void:
	add_child(markers)
	add_child(rage)
	var disc := TorusMesh.new()
	disc.inner_radius = 0.45
	disc.outer_radius = 0.64
	disc.rings = 28
	disc.ring_segments = 6
	glow.albedo_color = Color(1.0, 0.18, 0.12, 0.26)
	glow.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	glow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_display(rage, disc, glow, Vector3.UP * 0.041)
	anger.omni_range = 2.4
	anger.light_color = Color("#ff6555")
	anger.position.y = 0.8
	rage.add_child(anger)
	rage.hide()


func play(facts: Dictionary, tick: float, hero: Node3D, less_motion: bool) -> void:
	for marker in markers.get_children():
		marker.queue_free()
	until_tick = float(facts.get("until_tick", tick + SHOW_TICKS))
	for object: Dictionary in facts.get("highlight", []):
		var point: Array = object.get("position", [])
		if point.size() < 2:
			continue
		var ring := TorusMesh.new()
		ring.inner_radius = 0.33
		ring.outer_radius = 0.39
		ring.rings = 20
		ring.ring_segments = 5
		var tint := StandardMaterial3D.new()
		tint.albedo_color = Color("#f8d286") if facts.get("impulse") == "inspect" else Color("#d8c5fa")
		tint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		var mark := _display(markers, ring, tint, Vector3(point[0], 0.05, point[1]))
		if object.kind == "sign":
			mark.position.y = 1.35
			mark.rotation.x = PI * .5
	var activity: String = facts.get("activity", "")
	if less_motion:
		return
	if ACTION_CLIPS.has(activity):
		hero.play_presentation_clip(ACTION_CLIPS[activity])
	match activity:
		"skip_stone":
			_throw(hero, false, clampi(int(facts.get("hops", 3)), 3, 5))
		"wish", "missed_wish":
			_throw(hero, true, 1)


func update_effects(hero: Node3D, tick: float, time: float, duration: float, less_motion: bool) -> bool:
	markers.visible = tick < until_tick
	var ongoing := tick < duration
	rage.visible = ongoing
	var started := ongoing and not active_rage
	active_rage = ongoing
	if ongoing:
		rage.position = hero.position
		var pulse := 0.65 if less_motion else (0.65 + 0.35 * sin(TAU * time / 1.2))
		glow.albedo_color.a = 0.20 + pulse * 0.18
		anger.light_energy = 0.36 + pulse * 0.58
	return started


func _throw(hero: Node3D, coin: bool, hops: int) -> void:
	var tint := StandardMaterial3D.new()
	tint.albedo_color = Color("#d8aa53") if coin else Color("#848981")
	tint.metallic = 0.66 if coin else 0.0
	var disk := CylinderMesh.new()
	disk.height = 0.024 if coin else 0.075
	disk.top_radius = 0.073
	disk.bottom_radius = 0.065
	disk.radial_segments = 10
	var forward := hero.basis.z
	var origin := hero.position + 0.58 * forward + Vector3.UP * 1.09
	var item := _display(self, disk, tint, origin)
	var flight := item.create_tween()
	for index in range(hops):
		var distance := (index + 1) * (1.16 if coin else 0.75)
		var land := hero.position + forward * distance
		var summit := origin.lerp(land, 0.48) + Vector3.UP * (0.35 / (index + 1))
		flight.tween_property(item, "position", summit, 0.16).set_ease(Tween.EASE_OUT)
		flight.tween_property(item, "position", land + Vector3.UP * 0.05, 0.17).set_ease(Tween.EASE_IN)
		origin = land
	flight.tween_callback(item.queue_free)


func _display(parent: Node3D, mesh: Mesh, material: Material, at: Vector3) -> MeshInstance3D:
	var piece := MeshInstance3D.new()
	piece.mesh = mesh
	piece.material_override = material
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(piece)
	piece.position = at
	return piece
