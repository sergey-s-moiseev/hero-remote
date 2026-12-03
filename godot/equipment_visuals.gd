extends RefCounted

const HERBALIST := preload("res://assets/villager_herbs.glb")
const GEAR_MODELS := "res://assets/gear/"
const SHIELDS := ["pot_lid", "round_shield", "bone_shield", "kite_shield", "tower_shield"]
const DAGGER_SCALE := 1.18
const SHIELD_SCALE := 1.65
const LARGE_SHIELD_SCALE := {"kite_shield": 1.4, "tower_shield": 1.2}
const SHIELD_CLEARANCE := .090
const PIN := preload("res://assets/rolling_pin.glb")
const LID := preload("res://assets/pot_lid.glb")
const SHIELD_GRIP := preload("res://assets/work/shield-grip.glb")
const RECIPE_WEAPONS := {
	"sword": "sword", "dagger": "dagger", "axe": "axe", "spear": "spear", "great_axe": "double_axe",
	"war_hammer": "hammer", "bow": "bow", "crossbow": "crossbow", "sling": "sling", "staff": "staff", "wand": "wand",
}
const RECIPE_CLOTH := {"padded": "quilt", "light": "leather", "heavy": "plate", "cloth": "robe"}
const GearSurfaces = preload("res://assets/gear/gear_surfaces.gd")
const RARITY_SHADER := preload("res://assets/gear/gear_rarity.gdshader")
const RARITY_FX_SHADER := preload("res://assets/gear/gear_rarity_fx.gdshader")
const WEAR_MASK := "res://assets/gear/wear_mask.png"
const FX_ATLAS := "res://assets/fx/atlas.png"
const RARITY_LOOK := {
	"gray": {"scale": 0.82, "saturation": 0.55, "brightness": 0.80, "wear": 0.70, "mip": 0.0, "glow": 0.0,
		"color": Color("#d2c8b7")},
	"white": {"scale": 0.90, "saturation": 0.75, "brightness": 0.92, "wear": 0.45, "mip": 0.0, "glow": 0.0,
		"color": Color("#fff0d5")},
	"green": {"scale": 1.00, "saturation": 1.00, "brightness": 1.00, "wear": 0.20, "mip": 0.0, "glow": 0.0,
		"color": Color("#9cdaa5")},
	"blue": {"scale": 1.00, "saturation": 1.05, "brightness": 1.03, "wear": 0.0, "mip": -0.5, "glow": 0.05,
		"color": Color("#a9d0ff")},
	"purple": {"scale": 1.03, "saturation": 1.08, "brightness": 1.06, "wear": 0.0, "mip": -0.5, "glow": 0.18,
		"color": Color("#dfbbff")},
	"gold": {"scale": 1.06, "saturation": 1.10, "brightness": 1.10, "wear": 0.0, "mip": -1.0, "glow": 0.35,
		"color": Color("#ffd47d")},
}
static var packed_gear := {}
static var _wear_texture: Texture2D
static var _effect_texture: Texture2D
static var _rarity_fx_materials: Dictionary = {}
static var _less_motion := false
static var request_web_asset: Callable
static var is_web_asset: Callable
static var gear_revision := 0



static func build(parent: Node3D, slot: String, visual: Dictionary, female: bool) -> Node3D:
	var model := Node3D.new()
	parent.add_child(model)
	var base := Color(visual.color).lightened((int(visual.level) - 1) * 0.035)
	var trim := Color(visual.accent)
	var shape: String = visual.shape
	if visual.has("conversion"):
		_recipe(model, slot, visual, Color(visual.color), trim, female)
		GearSurfaces.apply(model, visual)
		_finish_rarity(model, slot, visual)
		return model
	if slot in ["main_hand", "off_hand", "accessory"]:
		var model_name: String = visual.get("asset", shape)
		var item := _mesh_item(model_name)
		if not item and model_name != shape:
			item = _mesh_item(shape)
		model.scale *= float(visual.get("scale", 1))
		if slot == "main_hand" and shape == "dagger":
			model.scale *= DAGGER_SCALE
		elif shape in SHIELDS:
			model.scale *= float(LARGE_SHIELD_SCALE.get(shape, SHIELD_SCALE))
		if item:
			model.add_child(item)
			model.set_meta("textured", true)
			_finish_item(item, base)
			if model_name == "ironbound_rolling_pin" and not packed_gear.get(GEAR_MODELS + model_name + ".glb"):
				for y in [.135, .265, .409]:
					_disk(model, Vector3(0, y, 0), .053, .035, trim, false, 14)
		elif shape == "rolling_pin":
			var pin := PIN.instantiate() as Node3D
			model.add_child(pin)
			pin.position.y = 0.24
		elif shape == "pot_lid":
			model.add_child(LID.instantiate())
		elif slot == "main_hand":
			_weapon(model, shape, base, trim)
		elif slot == "off_hand":
			_offhand(model, shape, base, trim)
		else:
			_accessory(model, shape, base, trim)
		if shape in SHIELDS:
			_fit_shield_handle(model, shape)
		if slot == "accessory":
			var necklace := item != null and shape in ["chain", "amulet", "relic"]
			model.position = Vector3(0.0 if necklace else 0.10, 1.26 if necklace else 1.19,
				0.28 if female else 0.26)
	else:
		_armour(model, shape, base, trim, 0.20 if female else 0.16)
	_finish_rarity(model, slot, visual)
	return model


static func set_less_motion(enabled: bool) -> void:
	if _less_motion == enabled:
		return
	_less_motion = enabled
	gear_revision += 1
	if OS.has_feature("web"):
		Engine.max_fps = 30 if enabled else 60
	for material: ShaderMaterial in _rarity_fx_materials.values():
		material.set_shader_parameter("less_motion", enabled)


static func less_motion_enabled() -> bool:
	return _less_motion


static func rarity_material(source: StandardMaterial3D, rarity: String, color: Color,
		cloth_weave := false) -> Material:
	if not RARITY_LOOK.has(rarity) or source.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
		return source
	var look: Dictionary = RARITY_LOOK[rarity]
	if _wear_texture == null and ResourceLoader.exists(WEAR_MASK):
		_wear_texture = load(WEAR_MASK) as Texture2D
	var finish := ShaderMaterial.new()
	finish.shader = RARITY_SHADER
	finish.set_shader_parameter("material_texture", source.albedo_texture)
	finish.set_shader_parameter("material_color", color)
	finish.set_shader_parameter("quality_color", look.color)
	finish.set_shader_parameter("wear_mask", _wear_texture)
	finish.set_shader_parameter("texture_scale", Vector2(source.uv1_scale.x, source.uv1_scale.y))
	finish.set_shader_parameter("texture_offset", Vector2(source.uv1_offset.x, source.uv1_offset.y))
	finish.set_shader_parameter("cloth_weave", cloth_weave)
	finish.set_shader_parameter("vertex_color", source.vertex_color_use_as_albedo)
	finish.set_shader_parameter("mapped_normal", source.normal_enabled and source.normal_texture != null)
	finish.set_shader_parameter("normal_texture", source.normal_texture)
	finish.set_shader_parameter("normal_depth", source.normal_scale)
	finish.set_shader_parameter("base_roughness", 0.86 if cloth_weave else source.roughness)
	finish.set_shader_parameter("base_metallic", source.metallic)
	finish.set_shader_parameter("base_specular", source.metallic_specular)
	finish.set_shader_parameter("saturation", look.saturation)
	finish.set_shader_parameter("brightness", look.brightness)
	finish.set_shader_parameter("wear_strength", look.wear if _wear_texture else 0.0)
	finish.set_shader_parameter("mip_bias", look.mip)
	finish.set_shader_parameter("glow", look.glow)
	return finish


static func rarity_effect(parent: Node3D, rarity: String, at: Vector3, size: float, kit := {}) -> MeshInstance3D:
	if rarity not in ["purple", "gold"]:
		return null
	if _effect_texture == null and ResourceLoader.exists(FX_ATLAS):
		_effect_texture = load(FX_ATLAS) as Texture2D
	if _effect_texture == null and rarity != "gold":
		return null
	var phase := posmod(parent.get_instance_id(), 8)
	var color := Color(kit.get("color", RARITY_LOOK[rarity].color))
	var enhanced := int(kit.get("count", 0)) >= 2
	var sparks := kit.is_empty() or enhanced
	var key := "%s:%d:%s:%s:%s" % [rarity, phase, color.to_html(false), enhanced, sparks]
	if not _rarity_fx_materials.has(key):
		var finish := ShaderMaterial.new()
		finish.shader = RARITY_FX_SHADER
		finish.set_shader_parameter("effect_atlas", _effect_texture)
		finish.set_shader_parameter("has_atlas", _effect_texture != null)
		finish.set_shader_parameter("quality_color", color)
		finish.set_shader_parameter("legendary", rarity == "gold")
		finish.set_shader_parameter("phase", float(phase))
		finish.set_shader_parameter("less_motion", _less_motion)
		finish.set_shader_parameter("halo_scale", 1.333 if enhanced else 1.0)
		finish.set_shader_parameter("sparks", sparks)
		_rarity_fx_materials[key] = finish
	var mesh := QuadMesh.new()
	mesh.size = Vector2.ONE * size
	var effect := MeshInstance3D.new()
	effect.name = "RarityEffect"
	effect.set_meta("rarity_effect", true)
	effect.mesh = mesh
	effect.material_override = _rarity_fx_materials[key]
	effect.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	effect.position = at
	parent.add_child(effect)
	return effect


static func _finish_rarity(model: Node3D, slot: String, visual: Dictionary) -> void:
	var rarity: String = visual.get("rarity", "")
	if not RARITY_LOOK.has(rarity):
		return
	if slot not in ["outfit", "head", "back"]:
		model.scale *= float(RARITY_LOOK[rarity].scale)
	for node in model.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		if part.material_override:
			var override := part.material_override as StandardMaterial3D
			if override:
				part.material_override = rarity_material(override, rarity, override.albedo_color)
		elif part.mesh:
			var cloth := slot == "back" and String(part.name).replace("_", " ").begins_with("Body cloth")
			var span := Vector2.ZERO
			if cloth:
				var bounds := part.get_aabb()
				# Leave the reinforced shoulder yoke still while the sides and hem lift.
				span = Vector2(bounds.position.y, bounds.end.y - 0.22)
				part.extra_cull_margin = .24
			for index in part.mesh.get_surface_count():
				var source := part.get_active_material(index) as StandardMaterial3D
				if source:
					var finish := rarity_material(source, rarity, source.albedo_color)
					if cloth and finish is ShaderMaterial:
						finish.set_shader_parameter("cloth_height", span)
						finish.set_shader_parameter("cloth_strength", .22)
					part.set_surface_override_material(index, finish)
	var anchor := model.find_child("FastenerAnchor", true, false) as Node3D
	if anchor:
		rarity_effect(anchor, rarity, Vector3.ZERO, clampf(float(visual.get("length", 0.45)) * 0.70, 0.35, 1.12), visual.get("set", {}))
	else:
		rarity_effect(model, rarity, Vector3(0, 0.14, 0.025), 0.49, visual.get("set", {}))


static func _recipe(model: Node3D, slot: String, visual: Dictionary, base: Color, trim: Color, female: bool) -> void:
	var shape: String = visual.shape
	var silhouette: String = visual.get("model", shape)
	var conversion: String = visual.conversion
	var span := maxf(0.12, float(visual.get("length", 0.4)))
	var authored := _mesh_item(visual.asset)
	var wearable := slot in ["head", "back"]
	var shield_shape := "round_shield" if silhouette == "shield" else silhouette
	var conventional_shield := slot == "off_hand" and shield_shape in SHIELDS
	if not authored and wearable:
		authored = _mesh_item("cloth_cloak" if silhouette == "cloak" else silhouette)
	elif not authored and conventional_shield:
		authored = _mesh_item(shield_shape)
	elif not authored and slot == "main_hand" and RECIPE_WEAPONS.has(silhouette):
		authored = _mesh_item(RECIPE_WEAPONS[silhouette])
	elif not authored and slot in ["main_hand", "off_hand", "accessory"]:
		authored = _mesh_item(silhouette)
	if authored != null:
		model.add_child(authored)
		model.set_meta("textured", true)
		if wearable:
			_finish_wearable(authored, base, trim)
		else:
			_finish_item(authored, base)
			if slot == "accessory":
				authored.scale *= minf(1.0, 0.23 / span)
		if conventional_shield:
			_fit_shield_handle(model, shield_shape)
		if not wearable and not model.find_child("StampAnchor", true, false):
			_recipe_anchors(model, Vector3(.03, span * .18, .065))
	else:
		model.set_meta("recipe_grip", true)
		_recipe_placeholder(model, slot, silhouette, conversion, span, base, trim, female)
	if slot == "accessory":
		var wear: String = visual.get("wear", "chest")
		if authored and visual.asset == "trough_trinket":
			model.set_meta("trough_pendant", true)
			model.position = Vector3(0, 1.40 if female else 1.42, .22 if female else .20)
		else:
			model.position = Vector3(0.18 if wear == "belt" else 0.0,
				0.76 if wear == "belt" else 1.28 if wear == "neck" else 1.23, 0.29 if female else 0.26)
	model.set_meta("asset_slot", visual.asset)


static func _finish_wearable(model: Node3D, base: Color, trim: Color) -> void:
	for node in model.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		for index in part.mesh.get_surface_count():
			var source := part.get_active_material(index) as StandardMaterial3D
			if source == null:
				continue
			var finish := source.duplicate() as StandardMaterial3D
			if source.resource_name.begins_with("Trim"):
				finish.albedo_color = trim
			elif source.resource_name.begins_with("Lining"):
				finish.albedo_color = base.darkened(.54)
			else:
				finish.albedo_color = base
			part.set_surface_override_material(index, finish)


static func _recipe_placeholder(model: Node3D, slot: String, shape: String, conversion: String,
		span: float, base: Color, trim: Color, female: bool) -> void:
	if slot == "outfit":
		_armour(model, RECIPE_CLOTH[conversion], base, trim, 0.20 if female else 0.16)
	elif RECIPE_WEAPONS.has(shape):
		_weapon(model, RECIPE_WEAPONS[shape], base, trim)
		var grip := procedural_grip(shape)
		for part: Node3D in model.get_children():
			part.position -= grip
	elif shape == "shield":
		_offhand(model, "round_shield", base, trim)
		_fit_shield_handle(model, "round_shield")
	elif shape in ["tome", "ledger", "lantern"]:
		_offhand(model, "tome" if shape == "ledger" else shape, base, trim)
	else:
		_household_recipe(model, shape, conversion, span, base, trim)
	var anchor_position := Vector3(0.03, span * 0.18, 0.065)
	if slot == "outfit":
		anchor_position = Vector3(0.12, 1.05, 0.25)
	_recipe_anchors(model, anchor_position)


static func _recipe_anchors(model: Node3D, anchor_position: Vector3) -> void:
	for label in ["StampAnchor", "ScarAnchor", "FastenerAnchor"]:
		var anchor := Marker3D.new()
		anchor.name = label
		anchor.position = anchor_position
		model.add_child(anchor)
		anchor_position.x += 0.052


static func _household_recipe(node: Node3D, shape: String, conversion: String,
		span: float, base: Color, trim: Color) -> void:
	match shape:
		"door", "shutter", "signboard", "baking_tray", "grater", "trough", "crate", "bench":
			_recipe_panel(node, shape, span, base, trim)
		"frying_pan", "barrel_lid", "millstone", "wheel", "colander", "horseshoe":
			_recipe_round(node, shape, span, base, trim)
		"ladle", "spoon", "crutch", "broom", "mop", "oar", "scythe", "rake", "shovel", "pitchfork", "pick", "crowbar":
			_recipe_tool(node, shape, span, base, trim)
		"mug", "kettle", "bell", "chamber_pot", "seal":
			_recipe_vessel(node, shape, span, base, trim)
		"fish", "herring", "cabbage", "net", "rope":
			_recipe_organic(node, shape, span, base, trim)
		"wet_towel", "scroll", "key", "candle", "medallion":
			_recipe_small(node, shape, span, base, trim)
		"apron":
			_box(node, Vector3(0, -.07, .04), Vector3(.14, .16, .025), base)
			_box(node, Vector3(0, -.12, .059), Vector3(.071, .052, .017), trim)
			_box(node, Vector3(0, .023, .039), Vector3(.16, .022, .023), trim)
		"boot":
			_box(node, Vector3(0, -.055, .024), Vector3(.071, .12, .067), base)
			_box(node, Vector3(0, -.107, .046), Vector3(.082, .038, .104), trim)
		"anchor":
			_disk(node, Vector3(0, span * 0.16, 0), 0.047, span * 0.75, base, false, 8)
			for side in [-1.0, 1.0]:
				var arm := _box(node, Vector3(span * side * 0.26, span * 0.42, 0), Vector3(span * 0.34, 0.11, 0.072), trim)
				arm.rotation.z = side * -0.62
	if conversion == "guard":
		_box(node, Vector3(0, 0.0, 0.0), Vector3(0.14, 0.042, 0.039), trim)
	elif conversion == "two_handed":
		_disk(node, Vector3(0, -0.135, 0), 0.053, 0.085, trim, false, 8)


static func _recipe_panel(node: Node3D, shape: String, span: float, base: Color, trim: Color) -> void:
	var width := span * (0.62 if shape in ["door", "shutter", "signboard"] else 0.82)
	var center := Vector3(0, 0, 0.12)
	_box(node, center, Vector3(width, span, 0.058), base)
	for side in [-1.0, 1.0]:
		_box(node, center + Vector3(side * width * 0.46, 0, 0.041), Vector3(0.032, span, 0.036), trim)
		_box(node, center + Vector3(0, side * span * 0.44, 0.041), Vector3(width, 0.032, 0.036), trim)
	if shape in ["door", "shutter"]:
		_box(node, center + Vector3(width * 0.26, span * 0.06, 0.064), Vector3(0.12, 0.042, 0.057), trim)
		for hinge_y in [-0.31, 0.31]:
			_box(node, center + Vector3(-width * 0.36, span * hinge_y, 0.055), Vector3(width * 0.23, 0.04, 0.035), trim)
	elif shape == "grater":
		for row in range(4):
			for column in range(3):
				_disk(node, center + Vector3((column - 1) * width * 0.23, (row - 1.5) * span * 0.17, 0.035),
					0.018, 0.013, trim.darkened(0.30), true, 6)
	elif shape in ["crate", "bench", "trough"]:
		_box(node, center + Vector3(0, 0, 0.07), Vector3(width, 0.06, 0.065), trim).rotation.z = 0.35


static func _recipe_round(node: Node3D, shape: String, span: float, base: Color, trim: Color) -> void:
	var radius := span * (0.33 if shape == "frying_pan" else 0.5)
	var center := Vector3(0, radius + 0.04 if shape == "frying_pan" else 0.0, 0.12)
	_disk(node, center, radius, 0.060, trim, true, 16)
	_disk(node, center + Vector3.BACK * 0.03, radius * 0.86, 0.035, base, true, 16)
	if shape == "frying_pan":
		_box(node, Vector3(0, -0.035, 0.08), Vector3(0.057, 0.26, 0.05), trim)
	elif shape in ["wheel", "millstone", "horseshoe"]:
		for spoke in range(3):
			_box(node, center + Vector3.BACK * 0.053, Vector3(0.040, radius * 1.7, 0.022), trim).rotation.z = spoke * PI / 3.0
	else:
		_disk(node, center + Vector3.BACK * 0.063, radius * 0.26, 0.068, trim, true, 9)


static func _recipe_tool(node: Node3D, shape: String, span: float, base: Color, trim: Color) -> void:
	var head := Vector3(0, span * 0.52, 0)
	_disk(node, Vector3(0, span * 0.1, 0), 0.034, span * 0.82, base, false, 9)
	match shape:
		"ladle", "spoon":
			_gem(node, head, Vector3(span * 0.42, span * 0.52, 0.064), trim)
		"broom", "mop":
			_box(node, head, Vector3(0.29, 0.24, 0.093), trim)
			for stripe in range(5):
				_box(node, head + Vector3((stripe - 2) * 0.055, 0, 0.056), Vector3(0.018, 0.21, 0.026), base)
		"rake", "pitchfork":
			_box(node, head, Vector3(0.28, 0.052, 0.07), trim)
			for tine in range(4):
				_box(node, head + Vector3((tine - 1.5) * 0.072, 0.10, 0), Vector3(0.028, 0.23, 0.038), trim)
		"scythe", "pick", "crutch", "crowbar":
			_box(node, head + Vector3(0.15, 0.03, 0), Vector3(0.37, 0.07, 0.052), trim).rotation.z = -0.35
		"oar", "shovel":
			_gem(node, head, Vector3(0.23, 0.33, 0.065), trim)


static func _recipe_vessel(node: Node3D, shape: String, span: float, base: Color, trim: Color) -> void:
	var center := Vector3(0, span * 0.09, 0.12)
	_disk(node, center, span * 0.37, span * 0.50, base, false, 12)
	_disk(node, center + Vector3.UP * span * 0.24, span * 0.39, 0.034, trim, false, 12)
	if shape in ["mug", "kettle", "chamber_pot"]:
		_box(node, center + Vector3.RIGHT * span * 0.45, Vector3(span * 0.29, 0.047, 0.045), trim)
	if shape == "kettle":
		_box(node, center + Vector3.LEFT * span * 0.49, Vector3(span * 0.31, 0.053, 0.044), trim).rotation.z = -0.53
	elif shape == "bell":
		_disk(node, center + Vector3.DOWN * span * 0.21, span * 0.47, 0.056, trim, false, 12)


static func _recipe_organic(node: Node3D, shape: String, span: float, base: Color, trim: Color) -> void:
	var center := Vector3(0, span * 0.20, 0.08)
	_gem(node, center, Vector3(span * 0.52, span * 0.74, span * 0.40), base)
	if shape in ["fish", "herring"]:
		for fin in [-1.0, 1.0]:
			_box(node, center + Vector3(fin * span * 0.12, -span * 0.36, 0),
				Vector3(span * 0.22, span * 0.27, 0.054), trim).rotation.z = fin * -0.48
		_disk(node, center + Vector3(0.072, span * 0.23, span * 0.20), 0.023, 0.017, Color("#e5ddbf"), true, 8)
	else:
		for band in range(3):
			_disk(node, center + Vector3.UP * (band - 1) * span * 0.18, span * 0.27, 0.025, trim, false, 10)


static func _recipe_small(node: Node3D, shape: String, span: float, base: Color, trim: Color) -> void:
	if shape == "key":
		_disk(node, Vector3.ZERO, span * 0.18, 0.036, trim, true, 9)
		_box(node, Vector3(0, span * 0.35, 0), Vector3(0.036, span * 0.72, 0.04), base)
		_box(node, Vector3(0.047, span * 0.62, 0), Vector3(0.094, 0.056, 0.039), trim)
	elif shape == "medallion":
		_disk(node, Vector3.ZERO, span * 0.46, 0.048, trim, true, 12)
		_disk(node, Vector3.BACK * 0.028, span * 0.33, 0.016, base, true, 9)
	else:
		_disk(node, Vector3(0, span * 0.22, 0.02), span * 0.18, span * 0.80, base, false, 10)
		_disk(node, Vector3(0, span * 0.55, 0.02), span * 0.19, 0.042, trim, false, 10)


static func projectile(parent: Node3D, shape: String) -> Node3D:
	var model := Node3D.new()
	parent.add_child(model)
	var color := Color("#a57446") if shape in ["broom", "trough", "mop", "boot"] else Color("#91a5ab")
	var trim := color.darkened(0.32)
	if shape == "boot":
		_box(model, Vector3(0, 0.12, 0), Vector3(0.13, 0.27, 0.13), color)
		_box(model, Vector3(0, 0.012, 0.072), Vector3(0.15, 0.11, 0.25), trim)
	else:
		_household_recipe(model, shape, "blunt", 0.35, color, trim)
	return model


static func _mesh_item(shape: String) -> Node3D:
	if _less_motion and is_web_asset.is_valid() and is_web_asset.call(shape):
		return null
	var path := GEAR_MODELS + shape + ".glb"
	if not packed_gear.has(path):
		if ResourceLoader.exists(path):
			packed_gear[path] = load(path)
		elif not _less_motion and request_web_asset.is_valid():
			request_web_asset.call(shape)
			return null
		else:
			return null
	var scene: PackedScene = packed_gear[path]
	return scene.instantiate() as Node3D if scene else null


static func _finish_item(model: Node3D, tint: Color) -> void:
	for child in model.find_children("*", "MeshInstance3D", true, false):
		var part := child as MeshInstance3D
		for surface in part.mesh.get_surface_count():
			var original := part.mesh.surface_get_material(surface) as StandardMaterial3D
			if original:
				var finish := original.duplicate() as StandardMaterial3D
				finish.albedo_color *= Color.WHITE.lerp(tint, .18)
				part.set_surface_override_material(surface, finish)


static func procedural_grip(shape: String) -> Vector3:
	match shape:
		"bow":
			return Vector3(.31, 0, 0)
		"crossbow":
			return Vector3(0, -.15, 0)
		"tome", "focus":
			return Vector3(0, .13, .06)
		_:
			return Vector3.ZERO


static func _fit_shield_handle(model: Node3D, shape: String) -> void:
	var blank_grip := Vector3.ZERO
	if not model.has_meta("textured") and shape != "pot_lid":
		blank_grip = Vector3(0, .13, .065)
	# Keep the shield plate beyond the knuckles; the rear handle remains in the palm.
	var clearance := SHIELD_CLEARANCE / model.scale.z
	for child in model.get_children():
		child.position += Vector3.BACK * clearance - blank_grip
	var grip := SHIELD_GRIP.instantiate() as Node3D
	model.add_child(grip)
	grip.scale.z = clearance / SHIELD_CLEARANCE


static func _weapon(node: Node3D, shape: String, steel: Color, trim: Color) -> void:
	var wood := Color("#644533")
	match shape:
		"sword", "rapier", "sabre", "dagger":
			var reach: float = {"sword": 0.70, "rapier": 0.83, "sabre": 0.67, "dagger": 0.35}[shape]
			var width: float = {"sword": 0.13, "rapier": 0.061, "sabre": 0.10, "dagger": 0.10}[shape]
			_box(node, Vector3.ZERO, Vector3(0.065, 0.20, 0.067), wood)
			_box(node, Vector3(0, 0.12, 0), Vector3(width + 0.15, 0.06, 0.08), trim)
			if shape == "rapier" or shape == "sabre":
				_box(node, Vector3(-0.11, 0.033, 0), Vector3(0.043, 0.18, 0.06), trim).rotation.z = -0.25
			_box(node, Vector3(0, 0.13 + reach * 0.39, 0), Vector3(width, reach * 0.78, 0.045), steel)
			var tip := _box(node, Vector3(0.043 if shape == "sabre" else 0, 0.13 + reach * 0.83, 0),
				Vector3(width * 0.78, reach * 0.28, 0.043), steel.lightened(0.15))
			tip.rotation.z = -0.38 if shape == "sabre" else -0.11
		"axe", "double_axe", "halberd", "hammer", "mace", "spear", "staff", "wand":
			var reach: float = {"axe": .68, "double_axe": .74, "hammer": .69, "mace": .66,
				"halberd": 1.12, "spear": 1.15, "staff": 1.13, "wand": .42}[shape]
			_box(node, Vector3(0, reach * 0.32, 0), Vector3(0.068, reach + 0.08, 0.061), wood)
			_box(node, Vector3(0, reach * 0.76, 0), Vector3(0.092, 0.12, 0.088), trim)
			var top := reach * 0.81
			match shape:
				"axe", "double_axe", "halberd":
					_axe_head(node, top, 1, steel)
					if shape == "double_axe":
						_axe_head(node, top, -1, steel)
					if shape == "halberd":
						_gem(node, Vector3(0, top + 0.20, 0), Vector3(0.10, 0.23, 0.06), steel)
				"spear":
					_gem(node, Vector3(0, top + 0.15, 0), Vector3(0.15, 0.33, 0.07), steel)
				"hammer":
					_box(node, Vector3(0, top, 0), Vector3(0.41, 0.19, 0.20), steel)
					for side in [-1, 1]:
						_box(node, Vector3(side * 0.21, top, 0), Vector3(0.065, 0.21, 0.22), trim)
				"mace":
					_disk(node, Vector3(0, top, 0), 0.14, 0.18, steel, false, 6)
					for index in range(4):
						var flange := _box(node, Vector3(0, top, 0), Vector3(0.34, 0.14, 0.04), trim)
						flange.rotation.y = index * PI / 4.0
				"staff", "wand":
					var crystal_size := Vector3(0.20, 0.30, 0.19) if shape == "staff" else Vector3(0.11, 0.15, 0.10)
					_gem(node, Vector3(0, top + 0.12, 0), crystal_size, trim)
					_disk(node, Vector3(0, top - 0.03, 0), crystal_size.x * 0.56, 0.068, steel, false, 8)
		"bow":
			_bow(node, steel, trim)
		"crossbow":
			var stock := _box(node, Vector3(0, -0.08, 0.25), Vector3(0.12, 0.13, 0.71), wood)
			stock.rotation.x = 0.05
			_box(node, Vector3(0, -0.15, 0), Vector3(0.085, 0.19, 0.10), wood)
			for side in [-1, 1]:
				_box(node, Vector3(0.22 * side, -0.02, 0.40), Vector3(0.44, 0.052, 0.08), steel).rotation.y = side * 0.22
			_box(node, Vector3(0, -0.01, 0.44), Vector3(0.84, 0.018, 0.018), trim)
		"sling":
			_box(node, Vector3(0, 0.13, 0), Vector3(0.075, 0.31, 0.07), wood)
			for side in [-1, 1]:
				_box(node, Vector3(0.095 * side, 0.34, 0), Vector3(0.061, 0.28, 0.064), steel).rotation.z = -side * 0.46
			_box(node, Vector3(0, 0.455, 0), Vector3(0.31, 0.026, 0.037), trim)


static func _axe_head(node: Node3D, top: float, side: int, metal: Color) -> void:
	_box(node, Vector3(side * 0.13, top, 0), Vector3(0.26, 0.17, 0.084), metal)
	_box(node, Vector3(side * 0.25, top + 0.022, 0), Vector3(0.084, 0.32, 0.066),
		metal.lightened(0.12)).rotation.z = side * 0.17


static func _bow(node: Node3D, wood: Color, trim: Color) -> void:
	var previous := Vector3(0.08, -0.53, 0)
	for index in range(1, 9):
		var y := index * 0.1325 - 0.53
		var point := Vector3(0.08 + 0.23 * (1.0 - pow(y / 0.53, 2)), y, 0)
		var limb := _box(node, (point + previous) * 0.5, Vector3(0.052, point.distance_to(previous) + 0.023, 0.05), wood)
		limb.rotation.z = -atan2(point.x - previous.x, point.y - previous.y)
		previous = point
	_box(node, Vector3(0.08, 0, 0), Vector3(0.013, 1.06, 0.013), Color("#ded4b9"))
	_box(node, Vector3(0.31, 0, 0), Vector3(0.065, 0.17, 0.07), trim)


static func _offhand(node: Node3D, shape: String, base: Color, trim: Color) -> void:
	match shape:
		"round_shield", "bone_shield":
			_disk(node, Vector3(0, 0.13, 0.13), 0.28, 0.085, trim, true, 14)
			_disk(node, Vector3(0, 0.13, 0.18), 0.247, 0.067, base, true, 14)
			_disk(node, Vector3(0, 0.13, 0.22), 0.10, 0.08, trim, true, 8)
			if shape == "bone_shield":
				for angle in [-0.65, 0.65]:
					_box(node, Vector3(0, 0.13, 0.24), Vector3(0.43, 0.043, 0.053), Color("#eadbb8")).rotation.z = angle
		"kite_shield", "tower_shield":
			var tower := shape == "tower_shield"
			for row in range(4):
				var width := 0.53 - (row * 0.122 if not tower else 0.0)
				var y := 0.37 - row * 0.15
				_box(node, Vector3(0, y, 0.12), Vector3(width, 0.155, 0.074), trim)
				_box(node, Vector3(0, y, 0.16), Vector3(width - 0.054, 0.136, 0.04), base)
			_box(node, Vector3(0, 0.15, 0.192), Vector3(0.068, 0.46, 0.041), trim)
		"focus":
			_gem(node, Vector3(0, 0.18, 0.12), Vector3(0.24, 0.34, 0.21), trim)
			_disk(node, Vector3(0, 0.02, 0.12), 0.13, 0.07, base, false, 8)
		"tome":
			_box(node, Vector3(0, 0.10, 0.13), Vector3(0.30, 0.39, 0.11), Color("#d9c9a4"))
			for z in [0.061, 0.195]:
				_box(node, Vector3(0, 0.10, z), Vector3(0.34, 0.42, 0.037), base)
			_box(node, Vector3(-0.17, 0.10, 0.13), Vector3(0.034, 0.42, 0.145), trim)
		"lantern":
			_box(node, Vector3(0, -0.17, 0.15), Vector3(0.21, 0.29, 0.19), Color("#efbc6b"))
			for y in [-0.34, 0.005]:
				_box(node, Vector3(0, y, 0.15), Vector3(0.27, 0.065, 0.25), base)
			for x in [-0.117, 0.117]:
				for z in [0.046, 0.254]:
					_box(node, Vector3(x, -0.17, z), Vector3(0.035, 0.31, 0.035), trim)
		"basket":
			_disk(node, Vector3(0, -0.29, 0.17), 0.22, 0.24, base, false, 12)
			for y in [-0.40, -0.30, -0.21]:
				_disk(node, Vector3(0, y, 0.17), 0.224, 0.035, trim, false, 12)
			for side in [-1.0, 1.0]:
				_box(node, Vector3(side * 0.12, -0.12, 0.13), Vector3(0.042, 0.19, 0.042), trim)
			_box(node, Vector3(0, -0.025, 0.13), Vector3(0.28, 0.042, 0.042), trim)
		"herbs":
			var original := HERBALIST.instantiate()
			for mesh in original.find_children("Herb *", "MeshInstance3D", true, false):
				var part := mesh as MeshInstance3D
				part.owner = null
				part.get_parent().remove_child(part)
				node.add_child(part)
				part.position -= Vector3(0.067, -0.385, 0.143)
			original.free()


static func _armour(node: Node3D, shape: String, base: Color, trim: Color, front: float) -> void:
	match shape:
		"coat", "robe":
			_box(node, Vector3(0, 0.74, -0.15), Vector3(0.44, 0.72, 0.065), base)
			for side in [-1, 1]:
				_box(node, Vector3(side * 0.19, 0.85, front - 0.035),
					Vector3(0.07, 0.52, 0.053), trim).rotation.z = side * 0.10
		"plate", "lamellar", "scales", "mail", "brigandine":
			var counts: Vector2i = {"plate": Vector2i(1, 3), "lamellar": Vector2i(3, 4),
				"scales": Vector2i(4, 4), "mail": Vector2i(5, 4), "brigandine": Vector2i(3, 3)}[shape]
			var panel := Vector3(0.36 / counts.x, 0.38 / counts.y, 0.064 if shape == "plate" else 0.045)
			for y in range(counts.y):
				for x in range(counts.x):
					var ox := (x + 0.5) * panel.x - 0.18
					var height := 0.78 + (y + 0.5) * panel.y
					var plate := _box(node, Vector3(ox, height, front - absf(ox) * 0.37),
						panel - Vector3(0.016, 0.013, 0), base.lightened(0.063 * ((x + y) % 3)))
					plate.rotation.x = -0.16 if shape == "scales" else 0.0
		"vest", "leather", "quilt":
			_box(node, Vector3(0, 0.84, front - 0.025), Vector3(0.32, 0.11, 0.045), base.darkened(0.22))
			_box(node, Vector3(0, 0.85, front + 0.008), Vector3(0.09, 0.082, 0.037), trim)
			for side in [-1, 1]:
				_box(node, Vector3(side * 0.11, 1.02, front - 0.011), Vector3(0.043, 0.24, 0.042), trim).rotation.z = side * 0.32
	if shape in ["plate", "lamellar", "brigandine"]:
		for side in [-1, 1]:
			_box(node, Vector3(side * 0.245, 1.23, 0.025), Vector3(0.19, 0.12, 0.25), base).rotation.z = -side * 0.19


static func _accessory(node: Node3D, shape: String, base: Color, trim: Color) -> void:
	match shape:
		"badge", "brooch":
			_disk(node, Vector3.ZERO, 0.077, 0.038, trim, true, 10)
			_disk(node, Vector3(0, 0, 0.023), 0.053, 0.021, base, true, 7)
		"chain", "amulet":
			for side in [-1, 1]:
				_box(node, Vector3(side * 0.055 - 0.05, -0.02, 0), Vector3(0.014, 0.17, 0.017), trim).rotation.z = -side * 0.60
			_gem(node, Vector3(-0.05, -0.111, 0.016), Vector3(0.092, 0.117, 0.044), base)
		"clasp":
			_box(node, Vector3.ZERO, Vector3(0.14, 0.072, 0.032), trim)
			_gem(node, Vector3(0, 0, 0.026), Vector3(0.056, 0.058, 0.032), base)
		"relic":
			_box(node, Vector3(0, -0.03, 0), Vector3(0.11, 0.15, 0.055), base)
			_box(node, Vector3(0, -0.03, 0.033), Vector3(0.035, 0.12, 0.018), trim)


static func _gem(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var mesh := SphereMesh.new()
	mesh.radial_segments = 4
	mesh.rings = 2
	var gem := _part(parent, mesh, at, color)
	gem.scale = size
	return gem


static func _disk(parent: Node3D, at: Vector3, radius: float, length: float, color: Color,
		forward: bool, segments: int) -> void:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = length
	mesh.radial_segments = segments
	var part := _part(parent, mesh, at, color)
	if forward:
		part.rotation.x = PI / 2.0


static func _box(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return _part(parent, mesh, at, color)


static func _part(parent: Node3D, mesh: Mesh, at: Vector3, color: Color) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.72
	part.mesh = mesh
	part.material_override = material
	parent.add_child(part)
	part.position = at
	return part
