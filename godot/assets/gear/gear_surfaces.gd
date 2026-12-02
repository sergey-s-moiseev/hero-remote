extends RefCounted

const MARKS := "res://assets/gear/marks.png"
const MATERIALS := "res://assets/gear/materials/"
const TILE := 32
const SCAR_START := 9
const RUNE_AT := 31
static var textures := {}


static func apply(model: Node3D, visual: Dictionary) -> void:
	if model.has_meta("recipe_grip"):
		_materials(model, visual)
	var stamp := model.find_child("StampAnchor", true, false) as Node3D
	if stamp != null and visual.has("stamp"):
		_mark(stamp, int(visual.stamp), Color("#d3a365"), 0.072)
	var scar := model.find_child("ScarAnchor", true, false) as Node3D
	if scar != null:
		var positions: Array = visual.get("scar_indices", [])
		for index in range(positions.size()):
			var mark := _mark(scar, SCAR_START + int(positions[index]), Color("#9b6549"), 0.058)
			if mark != null:
				mark.position.x = index * 0.042
	var fastener := model.find_child("FastenerAnchor", true, false) as Node3D
	if fastener != null and visual.get("rune", false):
		_mark(fastener, RUNE_AT, Color("#d6aef2"), 0.074)


static func _materials(model: Node3D, visual: Dictionary) -> void:
	var base_texture := _texture(MATERIALS + String(visual.get("material", "wood")) + ".png")
	var trim_texture := _texture(MATERIALS + String(visual.get("fastener", "iron")) + ".png")
	var base_color := Color(visual.color)
	var trim_color := Color(visual.accent)
	for node in model.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		var material := part.material_override as StandardMaterial3D
		if material == null or material.albedo_texture != null:
			continue
		var is_trim := material.albedo_color.is_equal_approx(trim_color) and not trim_color.is_equal_approx(base_color)
		material.albedo_texture = trim_texture if is_trim else base_texture
		material.roughness = float(visual.get("fastener_roughness" if is_trim else "material_roughness", .72))
		material.metallic = float(visual.get("fastener_metallic" if is_trim else "material_metallic", 0.0))


static func _texture(path: String) -> Texture2D:
	if not textures.has(path):
		textures[path] = load(path) if ResourceLoader.exists(path) else null
	return textures[path]


static func _mark(anchor: Node3D, index: int, shade: Color, width: float) -> Sprite3D:
	var atlas := _texture(MARKS)
	if atlas == null:
		return null
	var mark := Sprite3D.new()
	mark.texture = atlas
	mark.modulate = shade
	mark.region_enabled = true
	mark.region_rect = Rect2(Vector2(posmod(index, 8), floorf(index / 8.0)) * TILE, Vector2.ONE * TILE)
	mark.pixel_size = width / float(TILE)
	mark.position.z = 0.008
	anchor.add_child(mark)
	return mark
