extends Node3D

const CatalogHero = preload("res://assets/catalog_hero.gd")
const HeroAvatar = preload("res://assets/hero_avatar.gd")
const HeroPreview = preload("res://hero_preview.gd")
const HeroCreator = preload("res://hero_creator.gd")
const HeroEquipment = preload("res://hero_equipment.gd")
const EncounterModel = preload("res://encounter_model.gd")
const PlaceDetails = preload("res://place_details.gd")
const Town = preload("res://town.gd")
const WalkRoute = preload("res://walk_route.gd")
const StreetLife = preload("res://street_life.gd")
const Terrain = preload("res://terrain_view.gd")
const SignVisuals = preload("res://sign_visuals.gd")
const ActorPerformance = preload("res://actor_performance.gd")
const CLASS_ICONS = preload("res://assets/class_icons.png")
const CLASS_ICON_SIZE := 32
const ACTOR_NAME_PRIORITY := 10
const ACTOR_NAME_HEIGHT := 2.43
const FIGHT_PLACES := {
	"field": ["training"], "forest": ["forest", "boar", "fungus"], "antechamber": ["dungeon", "crawler"],
	"creek": ["rat"], "quarry": ["fungus"],
	"boss_room": ["boss"], "pantry": ["rat", "crawler", "mimic"], "records_vault": ["crawler", "sporeling", "mimic"],
	"cistern": ["bat", "crawler", "mimic"], "pump_room": ["rat", "bat"], "reliquary": ["seal_guard"],
	"archive": ["sporeling", "dungeon"], "maintenance": ["crawler"], "exit_passage": ["bat"],
	"warden_room": ["warden"], "overseer_room": ["overseer"],
}
const NEW_MOBS := ["boar", "fungus", "mimic", "bat", "rat", "seal_guard", "sporeling", "crawler", "warden", "overseer",
	"dwarf_guard", "forge_sentinel", "bastion_captain", "furnace_keeper", "fortress_castellan"]
const PACK_OFFSETS := [Vector3(1.48, 0, -0.62), Vector3(-1.63, 0, -1.54), Vector3(1.63, 0, 1.58), Vector3(-1.54, 0, 1.48)]
const CHEST_OFFSET := Vector3(1.20, 0, 0.70)
const RARE_ENEMIES := {
	"boss": {"color": Color("#ffd18a"), "scale": 1.48},
	"warden": {"color": Color("#e5b2ff"), "scale": 1.38},
	"overseer": {"color": Color("#ffd18a"), "scale": 1.44},
	"seal_guard": {"color": Color("#e5b2ff"), "scale": 1.33},
	"bastion_captain": {"color": Color("#e8c183"), "scale": 1.23},
	"furnace_keeper": {"color": Color("#ff9976"), "scale": 1.31},
	"fortress_castellan": {"color": Color("#d4b4ff"), "scale": 1.15},
}
const GUILD_SHELL = preload("res://assets/guild_shell.glb")
const GUILD_ROOF = preload("res://assets/guild_roof.glb")
const GUILD_ROOMS := {
	"guild_reception": preload("res://assets/guild_archive.glb"),
	"guild_training": preload("res://assets/guild_guard.glb"),
	"guild_office": preload("res://assets/guild_office.glb"),
}
const ACTORS := {
	"training": preload("res://assets/training.glb"),
	"forest": preload("res://assets/forest.glb"),
	"dungeon": preload("res://assets/dungeon.glb"),
}
const HUMANOID_ENEMIES := {
	"boss": ["male", 2, "scholar", "#57385c", "#c49656", "staff", ""],
	"warden": ["male", 1, "healer", "#477d74", "#8bddbb", "staff", ""],
	"overseer": ["male", 0, "scholar", "#3e3b57", "#bb668b", "mace", ""],
	"dwarf_guard": ["male", 2, "guard", "#745147", "#bb8c4c", "axe", "round_shield"],
	"forge_sentinel": ["male", 2, "plate", "#493c44", "#d27646", "hammer", ""],
	"bastion_captain": ["female", 2, "guard", "#665054", "#e3a957", "sword", "kite_shield"],
	"furnace_keeper": ["female", 0, "plate", "#513a3a", "#ff8344", "staff", ""],
	"fortress_castellan": ["male", 2, "plate", "#414957", "#b99f69", "sword", "tower_shield"],
}
const GUILD_POSTS := {
	"guild_reception": Vector3(0.37, 0, -2.22),
	"guild_training": Vector3(1.33, 0, -0.47),
	"guild_office": Vector3(1.80, 0, -1.60),
	"guild_kennel": Vector3(0.91, 0, -0.83),
}
const TABLE_SERVICE := {
	"tavern_server": [Vector3(0.56, 0, -2.78), Vector3(1.07, 0, -2.54), Vector3(0.33, 0, -2.05),
		Vector3(0.99, 0, -1.05), Vector3(0.15, 0, -1.48), Vector3(0.27, 0, -2.39)],
	"guild_server": [Vector3(56.47, 0, 17.87), Vector3(57.16, 0, 18.93), Vector3(57.01, 0, 17.89),
		Vector3(60.22, 0, 17.92), Vector3(60.71, 0, 20.09), Vector3(60.22, 0, 17.92)],
}
const SURFACE_POSTS := ["ferry", "quarry_office", "west_post", "charcoal_camp", "forest_camp", "east_post"]
const TICKS_PER_SECOND := 4.0
const CAMERA_OFFSET := Vector3(0.8, 14.8, 12.4)
const TOWN_FOCUS := Vector3(0.0, 0.35, -2.45)
const TOWN_FOLLOW := 0.24

var stage := Node3D.new()
var avatar := HeroAvatar.new()
var places := PlaceDetails.new()
var sun := DirectionalLight3D.new()
var environment := Environment.new()
var camera := Camera3D.new()
var points := {}
var town_points := {}
var town: Node3D
var street_life := StreetLife.new()
var npc_locations := {}
var surface_built := false
var guild: Node3D
var guild_roof: Node3D
var guild_details: Node3D
var guild_label: Label3D
var place_labels := {}
var selection: MeshInstance3D
var guild_radius := 0.0
var dungeon_details: Node3D
var dungeon_rooms := {}
var chest_posts := {}
var adventurer_walkers := {}
var party_trail := WalkRoute.new()
var party_downstairs := false
var guild_open := false
var solo_outings := {}
var resting := false
var dining := false
var dining_since := 0.0
var guild_tablemate := ""
var dungeon_floor: Node3D
var floor_signature := ""
var dungeon_open := false
var night := false
var surface_floor: MeshInstance3D
var praying := false
var prayer_weight := 0.0
var outdoor_mobs := {}
var chests := {}
var chest_visit := {}
var corpse_models := {}
var recent_corpses: Array = []
var map_signature := ""
var last_payload := ""
var combat_actor: Node3D
var combat_label := Label3D.new()
var underground_mobs := {}
var dungeon_actors := Node3D.new()
var idle_clock := 0.0
var npcs := {}
var last_round_event := 0
var last_talk_event := 0
var performance := ActorPerformance.new()
var live_combat: Variant
var encounters: Array = []
var enemy_names := {}
var room_encounters: Array = []
var adventurers := {}
var companion_pets := {}
var party_members := {}
var guild_waiting := {}
var deferred_defeat: Dictionary = {}
var last_sign_event := 0
var sign_light := OmniLight3D.new()
var prayer_light := OmniLight3D.new()

var has_position := false
var location := ""
var travel: Dictionary = {}
var pending_travel: Dictionary = {}
var hero_route := WalkRoute.new()
var visual_distance := 0.0
var paused := false
var snapshot_tick := 0.0
var snapshot_age := 0.0
var render_tick := 0.0
var ground_position := Vector3.ZERO
var camera_focus := TOWN_FOCUS
var camera_scale := 1.0


func _ready() -> void:
	if OS.has_feature("web"):
		match JavaScriptBridge.eval("location.search"):
			"?creator":
				set_process(false)
				add_child(HeroCreator.new())
				return
			"?equipment":
				set_process(false)
				add_child(HeroEquipment.new())
				return
	add_child(stage)
	add_child(places)
	add_child(dungeon_actors)
	add_child(street_life)
	add_child(camera)
	camera.fov = 46.0
	camera.far = 130.0
	_update_camera(0.0, true)

	var lighting := WorldEnvironment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#fff3ee")
	environment.ambient_light_energy = 0.32
	lighting.environment = environment
	add_child(lighting)
	sun.rotation_degrees = Vector3(-52, -42, 0)
	sun.light_color = Color("#fff0de")
	sun.light_energy = 0.68
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 35.0
	add_child(sun)
	var floor_mesh := BoxMesh.new()
	floor_mesh.size = Vector3(400, 0.2, 400)
	surface_floor = mesh_instance(self, floor_mesh, Vector3(0, -0.16, 0), Terrain.GRASS)

	add_child(avatar)
	add_child(combat_label)
	_style_actor_name(combat_label)
	combat_label.font_size = 32
	combat_label.pixel_size = 0.008
	combat_label.outline_size = 8
	combat_label.hide()
	add_child(performance)
	performance.impact.connect(_announce_impact)
	var ring := TorusMesh.new()
	ring.inner_radius = 0.47
	ring.outer_radius = 0.51
	ring.rings = 32
	ring.ring_segments = 8
	selection = mesh_instance(avatar, ring, Vector3.UP * 0.037, Color("#ffe1a1"))
	selection.material_override.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	selection.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sign_light.omni_range = 5.0
	sign_light.light_energy = 0.0
	avatar.add_child(sign_light)
	sign_light.position = Vector3(0, 1.2, 0)
	prayer_light.omni_range = 2.7
	prayer_light.light_color = Color("#94d5e7")
	prayer_light.light_energy = 0.0
	avatar.add_child(prayer_light)
	prayer_light.position = Vector3(0, 1.05, 0)
	if OS.has_feature("web"):
		add_child(HeroPreview.new(_make_preview_actor))
		JavaScriptBridge.eval("window.parent.postMessage('hero-remote-scene-ready', window.location.origin)")
	else:
		var args := OS.get_cmdline_user_args()
		if not args.is_empty():
			var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
			if data is Dictionary:
				apply_snapshot(data)


func mesh_instance(parent: Node, shape: Mesh, where: Vector3, color: Color) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	node.mesh = shape
	node.material_override = material
	parent.add_child(node)
	node.position = where
	return node


func rebuild_map(map_data: Dictionary, street_looks: Dictionary = {}) -> void:
	for child in stage.get_children():
		stage.remove_child(child)
		child.queue_free()
	points.clear()
	town_points.clear()
	dungeon_rooms.clear()
	chest_posts.clear()
	dungeon_floor = null
	floor_signature = ""
	place_labels.clear()
	chests.clear()
	guild_details = Node3D.new()
	stage.add_child(guild_details)
	dungeon_details = Node3D.new()
	stage.add_child(dungeon_details)
	var buildings: Dictionary = map_data.get("terrain", {}).get("town_buildings", {})
	var biome: String = map_data.get("dungeon", {}).get("biome", "")
	var town_labels := {}
	for node in map_data.get("nodes", []):
		var center := Vector3(node.x, 0.0, node.y)
		var arrival: Array = node.get("arrival", [node.x, node.y])
		points[node.id] = Vector3(arrival[0], float(node.get("height", 0)), arrival[1])
		if node.id == "crossroads":
			continue
		if node.zone == "town" or buildings.has(node.id):
			town_points[node.id] = center
			town_labels[node.id] = node.label
			continue
		var guild_room: bool = node.zone == "guild" and node.id != "guild_gate"
		var dungeon_room: bool = node.zone == "dungeon" and node.id != "dungeon_entry"
		var interior := guild_room or dungeon_room
		var parent: Node3D = guild_details if guild_room else dungeon_details if dungeon_room else stage
		if guild_room and GUILD_ROOMS.has(node.id):
			var scene: PackedScene = GUILD_ROOMS[node.id]
			var model: Node3D = scene.instantiate()
			parent.add_child(model)
			model.position = center
		if node.id == "guild_board":
			places.build_guild(guild_details, center, map_data.get("terrain", {}).get("guild_furnishings", []))
		elif node.id == "guild_kennel":
			places.build_kennel(guild_details, center)
		if dungeon_room:
			dungeon_rooms[node.id] = true
			var fixtures: Array = node.get("fixtures", [])
			places.build_dungeon_room(dungeon_details, node.id, fixtures, biome, node.get("supply", false))
			if not fixtures.is_empty():
				chest_posts[node.id] = Vector3(fixtures[0][0], 0, fixtures[0][1])
		var label := Label3D.new()
		label.text = node.label
		label.font_size = 40
		label.pixel_size = 0.010 if interior else 0.012
		if node.id == "guild_gate":
			guild_label = label
		elif node.id == "dungeon_entry":
			places.build_dungeon_entrance(parent, center)
		elif node.get("entrance", false):
			places.build_fortress_gate(parent, center, node.get("locked", true))
		elif node.id == "dungeon_landing" or node.get("portal", false):
			places.build_portal(parent, center)
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		parent.add_child(label)
		place_labels[node.id] = label
		label.position = center + Vector3(0, 4.5 if node.get("entrance", false) else
			3.04 if node.id == "dungeon_entry" else 1.98, 0)
	if not surface_built and map_data.has("terrain"):
		var terrain := Terrain.new()
		add_child(terrain)
		terrain.build(map_data.terrain)
		town = Town.new()
		add_child(town)
		town.build(town_points, map_data.terrain, town_labels)
		street_life.build(map_data.terrain.get("street_loops", {}), street_looks)
		if map_data.terrain.has("guild") and points.has("guild_gate"):
			_build_guild(map_data.terrain.guild)
		surface_built = true


func _build_guild(spec: Array) -> void:
	guild = GUILD_SHELL.instantiate()
	add_child(guild)
	guild.position = Vector3(spec[0], 0.0, spec[1])
	guild_radius = spec[2]
	guild_roof = GUILD_ROOF.instantiate()
	guild.add_child(guild_roof)


func _new_actor(kind: String, identity: String = "") -> Node3D:
	var model := _make_actor(kind)
	if model == null:
		return null
	add_child(model)
	if model is HeroAvatar:
		_configure_enemy(model, kind, identity)
	return model


func _make_actor(kind: String) -> Node3D:
	var model: Node3D
	if HUMANOID_ENEMIES.has(kind):
		model = HeroAvatar.new()
		if kind == "dwarf_guard":
			model.scale = Vector3(1.12, 0.83, 1.12)
	elif kind in NEW_MOBS:
		model = EncounterModel.new(kind)
	elif ACTORS.has(kind):
		model = ACTORS[kind].instantiate()
	else:
		return null
	if kind in ["dungeon", "seal_guard"]:
		_dress_creature(model, kind)
	model.rotation.y = -0.16
	if RARE_ENEMIES.has(kind):
		model.scale *= float(RARE_ENEMIES[kind].scale)
	return model


func _make_preview_actor(kind: String) -> Node3D:
	var model := _make_actor(kind)
	if model is HeroAvatar:
		model.ready.connect(_configure_enemy.bind(model, kind, kind), CONNECT_ONE_SHOT)
	return model


func _dress_creature(model: Node3D, kind: String) -> void:
	var layer := CatalogHero.make_garment("male", 0, "guard" if kind == "dungeon" else "plate")
	if layer == null:
		return
	layer.skin = null
	layer.skeleton = NodePath()
	layer.scale = Vector3(1.52, 1.78, 1.52) if kind == "dungeon" else Vector3(2.26, 2.05, 2.12)
	layer.position.y = -0.015 if kind == "dungeon" else -0.26
	model.add_child(layer)
	if kind == "dungeon":
		var ragged := model.find_child("Ragged_vest", true, false) as MeshInstance3D
		if ragged:
			ragged.hide()


func _configure_enemy(actor: HeroAvatar, kind: String, identity: String) -> void:
	var kit: Array = HUMANOID_ENEMIES[kind]
	var signature := identity.hash()
	var gear := {"outfit": "starter_outfit", "main_hand": null, "off_hand": null}
	var palette := {"color": kit[3], "accent": kit[4]}
	var details := {"outfit": {"visual": {"style": kit[2], "color": kit[3], "accent": kit[4]}}}
	for slot in ["main_hand", "off_hand"]:
		var shape: String = kit[5] if slot == "main_hand" else kit[6]
		if not shape.is_empty():
			gear[slot] = shape
			details[slot] = {"visual": {"shape": shape, "level": 1, "scale": 0.86,
				"color": "#aab0b5" if slot == "main_hand" else palette.color, "accent": palette.accent}}
	var look := {"model": "catalog", "torso": kit[1], "arms": kit[1], "legs": kit[1],
		"face": signature % 10, "hair": (signature >> 4) % 10,
		"skin": (signature >> 8) % 4, "hair_color": (signature >> 12) % 4}
	if kind == "warden":
		look["skin_variant"] = "drowned"
	actor.configure(kit[0], gear, details, false, look)


func position_mobs(entries: Array, combat: Variant) -> void:
	for mob in outdoor_mobs.values():
		mob.hide()
	var occupied := {}
	for entry in entries:
		var key := _mob_key(entry.kind, entry.location, 0)
		if not outdoor_mobs.has(key):
			outdoor_mobs[key] = _new_actor(entry.kind)
		var mob: Node3D = outdoor_mobs[key]
		mob.position = Vector3(entry.position[0], 0.0, entry.position[1])
		mob.show()
	for entry in room_encounters:
		if points.has(entry.location):
			var members: Array = entry.get("members", [])
			for index in range(members.size()):
				var kind: String = members[index]
				var slot := int(entry.get("first_slot", 0)) + index
				occupied[_mob_key(kind, entry.location, slot)] = true
				_place_room_mob(kind, entry.location, slot)

	for key in underground_mobs:
		underground_mobs[key].visible = occupied.has(key)
	if is_instance_valid(combat_actor):
		var previous_plate := combat_actor.get_node_or_null("RareNameplate") as Label3D
		if previous_plate != null:
			previous_plate.show()
	combat_actor = null
	combat_label.hide()
	if combat == null:
		return
	var kind: String = str(combat.enemy_id).get_slice("-", 0)
	if not dungeon_rooms.has(location):
		combat_actor = outdoor_mobs.get(_mob_key(kind, location, 0))
		if combat_actor != null:
			combat_actor.show()
			_set_combat_label(kind, combat)
		return
	if not ACTORS.has(kind) and not kind in NEW_MOBS and not HUMANOID_ENEMIES.has(kind):
		return
	var slot: Variant = combat.get("slot")
	if kind == "mimic":
		slot = -1
	combat_actor = _place_room_mob(kind, location, 0 if slot == null else int(slot))
	_set_combat_label(kind, combat)


func _style_actor_name(label: Label3D) -> void:
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.render_priority = ACTOR_NAME_PRIORITY
	label.outline_render_priority = ACTOR_NAME_PRIORITY - 1


func _set_combat_label(kind: String, combat: Dictionary) -> void:
	var label: String = enemy_names.get(kind, "Противник")
	var stats: Dictionary = combat
	if (not stats.has("enemy_hp") and live_combat is Dictionary
			and live_combat.get("enemy_id") == combat.get("enemy_id")
			and live_combat.get("slot") == combat.get("slot")):
		stats = live_combat
	if stats.has("enemy_hp") and stats.has("enemy_max_hp"):
		label += " · " + str(int(stats.enemy_hp)) + " / " + str(int(stats.enemy_max_hp))
	var rare_plate := combat_actor.get_node_or_null("RareNameplate") as Label3D
	combat_label.modulate = Color.WHITE
	if rare_plate != null:
		label = ("✹ " if kind in ["boss", "overseer"] else "✦ ") + label
		combat_label.modulate = rare_plate.modulate
		rare_plate.hide()
	combat_label.text = label
	combat_label.position = combat_actor.position + Vector3.UP * 2.38
	combat_label.show()


func _mob_key(kind: String, room: String, slot: int) -> String:
	return "%s:%s:%d" % [room, kind, slot]


func _place_room_mob(kind: String, room: String, slot := 0) -> Node3D:
	var key := _mob_key(kind, room, slot)
	if not underground_mobs.has(key):
		var model := _new_actor(kind, key)
		model.reparent(dungeon_actors)
		if RARE_ENEMIES.has(kind):
			var rarity: Dictionary = RARE_ENEMIES[kind]
			var nameplate := Label3D.new()
			nameplate.name = "RareNameplate"
			var mark := "✹" if kind in ["boss", "overseer"] else "✦"
			nameplate.text = "%s %s" % [mark, enemy_names.get(kind, "")]
			nameplate.modulate = rarity.color
			nameplate.outline_modulate = Color("#331e26")
			_style_actor_name(nameplate)
			nameplate.pixel_size = 0.009
			nameplate.font_size = 40
			nameplate.position.y = 2.02
			model.add_child(nameplate)
		underground_mobs[key] = model
	var mob: Node3D = underground_mobs[key]
	if not performance.round_active() or performance.opponent != mob:
		mob.position = _room_mob_post(room, slot)
		var offset: Vector3 = mob.position - points[room]
		mob.rotation.y = atan2(-offset.x, -offset.z)
	mob.show()
	return mob


func _room_mob_post(room: String, slot: int) -> Vector3:
	if slot == -1:
		return chest_posts.get(room, points[room] + CHEST_OFFSET)
	return points[room] + PACK_OFFSETS[clampi(slot, 0, PACK_OFFSETS.size() - 1)]


func position_chests(entries: Array) -> void:
	var visible_rooms := {}
	for chest in entries:
		var room: String = chest.location
		if not points.has(room):
			continue
		visible_rooms[room] = true
		if not chests.has(room):
			var model := EncounterModel.new("chest")
			dungeon_details.add_child(model)
			model.position = _room_mob_post(room, -1)
			model.rotation.y = atan2(-CHEST_OFFSET.x, -CHEST_OFFSET.z)
			chests[room] = model
		if chest.open:
			chests[room].open_chest()
	for room in chests.keys():
		if not visible_rooms.has(room):
			chests[room].queue_free()
			chests.erase(room)


func _set_corpses(entries: Array) -> void:
	recent_corpses = entries
	var remaining := {}
	for corpse in entries:
		var id: String = corpse.enemy_id
		remaining[id] = true
		if corpse_models.has(id) or not points.has(corpse.location):
			continue
		var kind: String = corpse.kind
		var model := _new_actor(kind, _mob_key(kind, corpse.location, int(corpse.get("slot", 0))))
		var field_mob: Node3D = outdoor_mobs.get(_mob_key(kind, corpse.location, 0))
		var outdoor_position: Variant = corpse.get("position")
		model.position = Vector3(outdoor_position[0], 0, outdoor_position[1]) if outdoor_position is Array \
			else _room_mob_post(corpse.location, int(corpse.get("slot", 0)))
		var offset: Vector3 = model.position - points[corpse.location]
		model.rotation.y = field_mob.rotation.y if field_mob != null else atan2(-offset.x, -offset.z)
		if kind == "forest":
			model.scale.y = 0.19
		elif kind == "boar" or kind == "rat":
			model.rotate_object_local(Vector3.FORWARD, 1.37)
			model.position.y = 0.42 if kind == "boar" else 0.30
		else:
			model.rotate_object_local(Vector3.RIGHT, -PI / 2.0)
			model.position.y = 0.47 if kind == "fungus" else 0.30
		corpse_models[id] = model
	for id in corpse_models.keys():
		if not remaining.has(id):
			corpse_models[id].queue_free()
			corpse_models.erase(id)
	_update_corpses()


func _update_corpses() -> void:
	for corpse in recent_corpses:
		if not corpse_models.has(corpse.enemy_id):
			continue
		var staging_death: bool = performance.round_active() and performance.opponent_id == corpse.enemy_id
		var outdoors: bool = corpse.get("position") is Array
		var inside := dungeon_open
		corpse_models[corpse.enemy_id].visible = not staging_death and (outdoors or inside)


func position_npcs(entries: Array) -> void:
	for npc in entries:
		var look: Dictionary = npc.get("look", {})
		if look.is_empty():
			continue
		if TABLE_SERVICE.has(npc.id):
			if not npcs.has(npc.id):
				var server := HeroAvatar.new()
				add_child(server)
				var in_tavern: bool = npc.id == "tavern_server"
				server.prepare_table_service(look, Color("#dfc6a1") if in_tavern else Color("#ad8c5d"))
				var nameplate := Label3D.new()
				nameplate.text = npc.label
				_style_actor_name(nameplate)
				nameplate.font_size = 40
				nameplate.pixel_size = 0.0055
				nameplate.position.y = ACTOR_NAME_HEIGHT
				server.add_child(nameplate)
				npcs[npc.id] = server
				npc_locations[npc.id] = npc.location
			continue
		if not points.has(npc.location):
			continue
		if not npcs.has(npc.id):
			var actor := HeroAvatar.new()
			add_child(actor)
			actor.configure(look.gender, look.equipment, look.equipment_details, false, look.appearance)
			actor.rotation.y = 0.36 if npc.id == "guard" else -0.16
			npcs[npc.id] = actor
		npc_locations[npc.id] = npc.location
		if GUILD_POSTS.has(npc.location):
			npcs[npc.id].position = points[npc.location] + GUILD_POSTS[npc.location]
			npcs[npc.id].visible = guild != null and not guild_roof.visible
		elif town != null and town.rooms.has(npc.location):
			npcs[npc.id].position = town.npc_position(npc.location, npc.id)
			npcs[npc.id].visible = town.room_is_open(npc.location)
		elif npc.location in SURFACE_POSTS:
			npcs[npc.id].position = points[npc.location] + Vector3(0.95, 0, 0.52)
			npcs[npc.id].visible = not dungeon_open
		else:
			npcs[npc.id].hide()


func _update_table_service(delta: float) -> void:
	for id in TABLE_SERVICE:
		var server: Node3D = npcs.get(id)
		if server == null or not server.visible:
			continue
		var route: Array = TABLE_SERVICE[id]
		var clock := render_tick / TICKS_PER_SECOND / 3.0
		var index := posmod(floori(clock), route.size())
		var next_index := (index + 1) % route.size()
		var from: Vector3 = route[index]
		var to: Vector3 = route[next_index]
		if id == "tavern_server":
			from = town.tavern_seat([from.x, from.z])
			to = town.tavern_seat([to.x, to.z])
		var next := from.lerp(to, smoothstep(0.12, 0.87, fposmod(clock, 1.0)))
		var stride := server.position.distance_to(next)
		server.position = next
		var facing := to - from
		server.rotation.y = lerp_angle(server.rotation.y, atan2(facing.x, facing.z), 1.0 - exp(-delta * 8.0))
		if stride > 5.0:
			stride = 0.0
		server.animate(delta, stride, stride / maxf(delta, 0.001), "idle", 1.0)
		server.carry_tray()


func _set_adventurers(members: Array, waiting: Array) -> void:
	var previous := party_members
	party_members = {}
	guild_waiting.clear()
	solo_outings.clear()
	for member in members:
		party_members[member.id] = true
	for member in waiting:
		if member.get("outing") is Dictionary:
			solo_outings[member.id] = member.outing
		else:
			guild_waiting[member.id] = true
	for member in members + waiting:
		var id: String = member.id
		if not adventurers.has(id):
			var model := HeroAvatar.new()
			add_child(model)
			var nameplate := Label3D.new()
			nameplate.text = member.name
			nameplate.modulate = Color(member.get("class_color", "#ffffff"))
			_style_actor_name(nameplate)
			nameplate.pixel_size = 0.009
			nameplate.font_size = 32
			nameplate.position.y = ACTOR_NAME_HEIGHT
			model.add_child(nameplate)
			if member.has("class_icon"):
				var icon := Sprite3D.new()
				icon.texture = CLASS_ICONS
				icon.region_enabled = true
				icon.region_rect = Rect2(int(member.class_icon) * CLASS_ICON_SIZE, 0, CLASS_ICON_SIZE, CLASS_ICON_SIZE)
				icon.modulate = nameplate.modulate
				icon.billboard = nameplate.billboard
				icon.no_depth_test = nameplate.no_depth_test
				icon.render_priority = nameplate.render_priority
				icon.pixel_size = nameplate.pixel_size
				icon.position = nameplate.position
				var font: Font = ThemeDB.get_default_theme().default_font
				var text_width := font.get_string_size(nameplate.text, HORIZONTAL_ALIGNMENT_LEFT, -1, nameplate.font_size).x
				nameplate.offset.x = CLASS_ICON_SIZE / 2.0
				icon.offset.x = -text_width / 2.0
				model.add_child(icon)
			adventurers[id] = model
			var guild_route := WalkRoute.new()
			guild_route.set_path(member.get("guild_path", []))
			adventurer_walkers[id] = {"guild": guild_route, "guild_distance": 0.0,
				"trail_distance": 0.0, "solo_route": WalkRoute.new(), "solo_distance": 0.0,
				"solo_leg": {}, "solo_tick": -1.0, "last_end": -1, "initialized": false,
				"joining": false, "leaving": false}
			model.hide()
		var model: Node3D = adventurers[id]
		model.configure(member.get("gender", "male"), member.get("equipment", {}), member.get("equipment_details", {}), false,
			member.get("appearance", {}))
		if member.get("pet") is String and not companion_pets.has(id):
			var pet := _new_actor(member.pet)
			pet.scale *= 0.68
			companion_pets[id] = pet
		var walk: Dictionary = adventurer_walkers[id]
		if party_members.has(id) and not previous.has(id):
			walk.joining = walk.initialized and location == "guild_board"
			walk.trail_distance = party_trail.length
			if not walk.joining:
				model.position = party_trail.at(party_trail.length)
			walk.initialized = true
			walk.solo_leg = {}
			walk.solo_tick = -1.0
		elif previous.has(id) and not party_members.has(id):
			walk.leaving = not walk.joining and not party_trail.points.is_empty()
			walk.leave_distance = party_trail.length
			if travel.get("destination") == location and not travel.get("portal", false):
				walk.leave_distance += maxf(0.0, hero_route.length - visual_distance)
			walk.joining = false
			walk.last_end = -1
		elif not walk.initialized and guild_waiting.has(id):
			model.position = walk.guild.at(0.0)
			walk.initialized = true


func _update_adventurers(delta: float) -> void:
	var index := 0
	var first_trail_distance := party_trail.length
	for id in adventurers:
		var model: HeroAvatar = adventurers[id]
		var walk: Dictionary = adventurer_walkers[id]
		var pet: Node3D = companion_pets.get(id)
		var previous := model.position
		var support: String = performance.assistance.get(id, "") if performance.round_active() else ""
		var action := "idle"
		var elapsed := 1.0
		var on_trail := false
		if walk.leaving:
			var next_distance := minf(walk.leave_distance, party_trail.length)
			walk.trail_distance = move_toward(walk.trail_distance, next_distance, 4.6 * delta)
			model.position = party_trail.at(walk.trail_distance)
			walk.leaving = walk.trail_distance < walk.leave_distance
			on_trail = true
		elif party_members.has(id):
			index += 1
			if walk.joining:
				first_trail_distance = minf(first_trail_distance, walk.trail_distance)
				_walk_guild(model, walk, walk.guild.length, delta)
				walk.joining = walk.guild_distance < walk.guild.length
				model.visible = guild_open
			else:
				var waiting_at_transition: bool = party_downstairs or travel.get("portal", false)
				var target := party_trail.length if waiting_at_transition and index == 1 else 					maxf(party_trail.distances[0], party_trail.length - (index - int(waiting_at_transition)) * 0.86)
				walk.trail_distance = move_toward(walk.trail_distance, maxf(walk.trail_distance, target), 5.8 * delta)
				model.position = party_trail.at(walk.trail_distance)
				on_trail = true
			match support:
				"assist_shoot", "assist_hunt":
					action = "shoot"
				"assist_spell", "assist_heal":
					action = "magic"
				"assist_attack":
					action = "attack"
				"assist_guard":
					action = "defend"
			if not support.is_empty():
				elapsed = performance.round_age
		elif solo_outings.has(id):
			_update_solo_walk(model, walk, solo_outings[id], delta)
			var outing: Dictionary = solo_outings[id]
			if outing.get("fighting", false):
				action = "attack"
				elapsed = fposmod(idle_clock / 1.5, 1.0)
		elif not walk.solo_leg.is_empty():
			_finish_outing_walk(model, walk, delta)
		else:
			model.visible = guild_open
			_walk_guild(model, walk, 0.0, delta)
		if on_trail:
			first_trail_distance = minf(first_trail_distance, walk.trail_distance)
			model.visible = _adventurer_visible(model.position, false)
		model.set_seated(false)
		var motion := model.position - previous
		var step := motion.length() if motion.length() < 1.0 else 0.0
		if model.visible:
			var facing := motion if step > 0.0001 else Vector3.ZERO
			if combat_actor != null and party_members.has(id) and facing.is_zero_approx():
				facing = (avatar.position if support == "assist_heal" else combat_actor.position) - model.position
			if Vector2(facing.x, facing.z).length_squared() > 0.00001:
				model.rotation.y = lerp_angle(model.rotation.y, atan2(facing.x, facing.z), 1.0 - exp(-delta * 12.0))
			model.animate(delta, step, step / maxf(delta, 0.001), action, elapsed)
			if solo_outings.get(id, {}).get("praying", false):
				model.prayer_pose(1.0, idle_clock)
		if pet != null:
			pet.visible = model.visible and on_trail and party_members.has(id)
			if pet.visible:
				var pet_at := maxf(party_trail.distances[0], walk.trail_distance - 0.74)
				pet.position = party_trail.at(pet_at)
				pet.rotation.y = model.rotation.y
				var lunge := 0.0
				if support == "assist_hunt" and combat_actor != null:
					lunge = sin(clampf(performance.round_age / 0.64, 0, 1) * PI)
					var prey := combat_actor.position - pet.position
					pet.rotation.y = atan2(prey.x, prey.z)
				pet.animate_pet(delta, step, step / maxf(delta, 0.001), lunge)
			elif guild_waiting.has(id) and location == "guild_kennel" and guild_open:
				pet.show()
				pet.position = points.guild_kennel + Vector3(-0.59, 0, -0.43)
				pet.rotation.y = -0.72
				pet.animate_pet(delta, 0.0, 0.0, 0.0)
	party_trail.discard_before(first_trail_distance - 2.6)


func _adventurer_visible(at: Vector3, independent: bool) -> bool:
	if dungeon_open:
		return not independent
	if guild != null and at.distance_to(guild.position) < guild_radius:
		return guild_open
	if town != null:
		var room: String = town.interior_at(at)
		return room.is_empty() or town.room_is_open(room)
	return true


func _walk_guild(model: Node3D, walk: Dictionary, goal: float, delta: float) -> void:
	walk.guild_distance = move_toward(walk.guild_distance, goal, 3.5 * delta)
	model.position = walk.guild.at(walk.guild_distance)


func _finish_outing_walk(model: Node3D, walk: Dictionary, delta: float) -> void:
	var route: WalkRoute = walk.solo_route
	walk.solo_distance = _advance_walk(walk.solo_distance, route.length, route.length, walk.solo_leg, delta)
	model.position = route.at(walk.solo_distance)
	model.visible = _adventurer_visible(model.position, true)
	if walk.solo_distance >= route.length:
		walk.guild_distance = walk.guild.length
		walk.solo_leg = {}
		walk.solo_tick = -1.0


func _update_solo_walk(model: Node3D, walk: Dictionary, outing: Dictionary, delta: float) -> void:
	var point: Variant = outing.get("position")
	if not point is Array:
		model.hide()
		walk.solo_tick = -1.0
		walk.solo_leg = {}
		return
	var next: Dictionary = outing.travel if outing.get("travel") is Dictionary else {}
	if outing.location == "tavern_upper":
		model.hide()
		return
	if walk.solo_tick < 0.0:
		var at := Vector3(point[0], 0, point[1])
		if walk.initialized and outing.location == "guild_board" and walk.guild_distance < walk.guild.length:
			_walk_guild(model, walk, walk.guild.length, delta)
			model.visible = guild_open
			return
		model.position = at
		walk.solo_tick = float(outing.tick)
		walk.initialized = true
		walk.last_end = int(outing.tick)
		if not next.is_empty():
			walk.last_end = int(next.start_tick)
	else:
		walk.solo_tick = minf(walk.solo_tick + delta * TICKS_PER_SECOND, float(outing.tick) + 1.0)
	if walk.solo_leg.is_empty():
		var available: Array = outing.get("completed", []).duplicate()
		if not next.is_empty():
			available.append(next)
		for leg in available:
			if int(leg.end_tick) > walk.last_end:
				walk.solo_leg = leg
				walk.solo_distance = 0.0
				_load_walk_route(walk.solo_route, leg)
				break
	if not walk.solo_leg.is_empty():
		var leg: Dictionary = walk.solo_leg
		var route: WalkRoute = walk.solo_route
		var goal := _leg_fraction(leg, walk.solo_tick) * route.length
		walk.solo_distance = _advance_walk(walk.solo_distance, goal, route.length, leg, delta)
		model.position = route.at(walk.solo_distance)
		if walk.solo_distance >= route.length:
			walk.last_end = int(leg.end_tick)
			walk.solo_leg = {}
	else:
		var at := Vector3(point[0], 0, point[1])
		# Recovery and portal exits are server-side scene transitions.
		if not model.position.is_equal_approx(at) and (outing.location == "hospital" or outing.location == "dungeon_entry"
				or outing.location == "fortress_gate"):
			model.position = at
	if outing.location == "guild_board" and next.is_empty() and walk.solo_leg.is_empty():
		walk.guild_distance = walk.guild.length
	model.visible = _adventurer_visible(model.position, true)


func _announce_impact() -> void:
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.parent.postMessage('hero-remote-impact', window.location.origin)")


func _incoming_round(snapshot: Dictionary, at: String) -> Dictionary:
	var result := {}
	for event in snapshot.get("events", []):
		if event.kind != "round_resolved" or int(event.seq) <= last_round_event:
			continue
		last_round_event = int(event.seq)
		if float(event.tick) < float(snapshot.get("tick", 0)) - 7:
			continue
		for actor_id in event.details.choices:
			if str(actor_id).get_slice("-", 0) in FIGHT_PLACES.get(at, []):
				result = {"details": event.details, "enemy_id": actor_id, "slot": event.details.get("room_slot")}
	return result


func apply_snapshot(snapshot: Dictionary) -> void:
	if not deferred_defeat.is_empty():
		deferred_defeat = snapshot
		return
	var graph: Dictionary = snapshot.get("known_map", {})
	var signature := JSON.stringify(graph.get("nodes", []))
	if signature != map_signature:
		rebuild_map(graph, snapshot.get("street_looks", {}))
		map_signature = signature
	var dungeon: Dictionary = graph.get("dungeon", {})
	var next_floor := JSON.stringify(dungeon)
	if next_floor != floor_signature:
		if is_instance_valid(dungeon_floor):
			dungeon_details.remove_child(dungeon_floor)
			dungeon_floor.queue_free()
		dungeon_floor = Node3D.new()
		dungeon_details.add_child(dungeon_floor)
		places.build_dungeon_floor(dungeon_floor, dungeon.get("tiles", []), dungeon.get("openings", []),
			dungeon.get("biome", ""))
		floor_signature = next_floor
	var next_location: String = snapshot.get("location", "")
	if not points.has(next_location):
		return
	var defeated_here: bool = (
		has_position and not paused and not snapshot.get("paused", false)
		and combat_actor != null and location != next_location and int(snapshot.get("recovery_end_tick", 0)) > 0
	)
	var recent := _incoming_round(snapshot, location if defeated_here else next_location)
	if defeated_here and not recent.is_empty():
		performance.play_round(recent.details, combat_actor, recent.enemy_id, avatar.ranged_weapon)
		deferred_defeat = snapshot
		return
	if location != next_location:
		performance.stop_talk()
	resting = next_location == "tavern_upper" and int(snapshot.get("rest_until", 0)) > int(snapshot.get("tick", 0))
	avatar.configure(str(snapshot.get("gender", "male")), snapshot.get("equipment", {}),
		snapshot.get("equipment_details", {}), resting, snapshot.get("appearance", {}))
	var activity: Variant = snapshot.get("pastime")
	dining = activity is Dictionary and activity.get("action") in ["tavern_drink", "guild_chat"] \
		and activity.get("target") == next_location and int(activity.get("until", 0)) > int(snapshot.get("tick", 0))
	dining_since = float(activity.get("started", snapshot.get("tick", 0))) if dining else 0.0
	guild_tablemate = str(activity.get("speaker_id", "")) if dining else ""
	avatar.set_seated(dining)
	var next_travel: Variant = snapshot.get("travel")
	if next_travel is not Dictionary or not points.has(next_travel.origin) or (
			not next_travel.get("portal", false) and next_travel.get("path", []).is_empty()):
		next_travel = {}
	var next_visit: Variant = snapshot.get("chest_visit")
	chest_visit = next_visit if next_visit is Dictionary else {}
	var was_paused := paused
	paused = snapshot.get("paused", false)
	night = snapshot.get("is_night", false)
	praying = snapshot.get("praying", false)
	snapshot_tick = float(snapshot.get("tick", 0))
	snapshot_age = 0.0
	var zone_changed: bool = dungeon_rooms.has(location) != dungeon_rooms.has(next_location)
	var used_portal: bool = travel.get("portal", false) and travel.get("destination") == next_location
	var discontinuity: bool = zone_changed or used_portal or (
		location != next_location and (travel.is_empty() or travel.destination != next_location)
		and (pending_travel.is_empty() or pending_travel.destination != next_location)
	)
	location = next_location
	if not has_position or discontinuity or was_paused or paused:
		var same_leg: bool = not travel.is_empty() and not next_travel.is_empty() and (
			travel.start_tick == next_travel.start_tick and travel.origin == next_travel.origin)
		var before := visual_distance
		pending_travel = {}
		_set_travel(next_travel)
		render_tick = snapshot_tick
		visual_distance = _route_fraction() * hero_route.length
		avatar.position = _route_position(visual_distance) if chest_visit.is_empty() else _chest_position(snapshot_tick)
		ground_position = avatar.position
		if not has_position or discontinuity:
			_reset_party_trail()
		elif same_leg and "tavern_upper" not in [travel.origin, travel.destination]:
			party_trail.append_walk(hero_route, before, visual_distance)
		var snap_camera := not has_position or discontinuity
		has_position = true
		_update_camera(0.0, snap_camera)
	elif not next_travel.is_empty() and next_travel.start_tick != travel.get("start_tick", -1):
		if travel.get("destination") == next_travel.origin and visual_distance < hero_route.length - 0.001:
			pending_travel = next_travel
		else:
			pending_travel = {}
			_set_travel(next_travel)
	elif next_travel.is_empty() and (travel.get("destination") != location or not chest_visit.is_empty()):
		pending_travel = {}
		_set_travel({})

	enemy_names = snapshot.get("enemy_names", {})
	encounters = snapshot.get("encounters", [])
	room_encounters = snapshot.get("room_encounters", [])
	live_combat = snapshot.get("combat")
	var visible_combat: Variant = live_combat
	if not recent.is_empty():
		visible_combat = recent
	elif performance.round_active():
		visible_combat = {"enemy_id": performance.opponent_id, "slot": performance.opponent_slot}
	position_mobs(encounters, visible_combat)
	position_chests(snapshot.get("chests", []))
	position_npcs(snapshot.get("npcs", []))
	_set_adventurers(snapshot.get("party", []), snapshot.get("guild_adventurers", []))
	places.update_board(snapshot.get("quest"), snapshot.get("guild_adventurers", []))
	if combat_actor != null and not recent.is_empty():
		performance.play_round(recent.details, combat_actor, recent.enemy_id, avatar.ranged_weapon)
		_show_arrows(recent.details.get("assistance", {}), combat_actor.position)
		if performance.hero_action == "shoot":
			var shape: String = snapshot.get("equipment_details", {}).get("main_hand", {}).get("shape", "")
			_show_projectile(avatar.position + Vector3.UP * 1.05, combat_actor.position, shape == "sling")
	_set_corpses(snapshot.get("corpses", []))
	var conversation: Variant = snapshot.get("conversation")
	var talk_event := int(conversation.seq) if conversation is Dictionary else 0
	var speaker: Node3D
	if talk_event > 0:
		var id: String = conversation.npc
		speaker = adventurers.get(id)
		if npc_locations.get(id) == location:
			speaker = npcs.get(id)
	if talk_event != last_talk_event:
		last_talk_event = talk_event
		performance.stop_talk()
		if speaker != null:
			performance.play_talk(speaker)
	for event in snapshot.get("events", []):
		if event.kind == "sign" and int(event.seq) > last_sign_event:
			last_sign_event = int(event.seq)
			if int(event.tick) >= int(snapshot_tick) - 8:
				var target := avatar.position
				if event.details.effect.begins_with("foe_") and combat_actor != null:
					target = combat_actor.position
				sign_light.light_color = SignVisuals.play(self, target, event.details.effect, int(event.seq))
				sign_light.light_energy = 3.2


func _show_arrows(assistance: Dictionary, target: Vector3) -> void:
	for id in assistance:
		if assistance[id] not in ["assist_shoot", "assist_hunt"] or not adventurers.has(id):
			continue
		_show_projectile(adventurers[id].position + Vector3.UP * 1.05, target)


func _show_projectile(origin: Vector3, target: Vector3, pellet := false) -> void:
	var end := target + Vector3.UP * 0.79
	if origin.distance_squared_to(end) < 0.01:
		return
	var mesh := BoxMesh.new()
	mesh.size = Vector3(0.09, 0.09, 0.09) if pellet else Vector3(0.035, 0.035, 0.46)
	var projectile := mesh_instance(self, mesh, origin, Color("#b6b1a3") if pellet else Color("#e6ba75"))
	projectile.look_at(end)
	projectile.hide()
	var flight := create_tween()
	flight.tween_interval(0.18)
	flight.tween_callback(projectile.show)
	flight.tween_property(projectile, "position", end, 0.17)
	flight.tween_callback(projectile.queue_free)


func _set_travel(leg: Dictionary) -> void:
	travel = leg
	visual_distance = 0.0
	_load_walk_route(hero_route, travel)


func _load_walk_route(route: WalkRoute, leg: Dictionary) -> void:
	route.clear()
	if leg.is_empty():
		return
	if leg.get("portal", false):
		var start: Vector3 = points[leg.origin]
		var height := 0.27 if leg.origin == "dungeon_entry" else 0.30
		route.add(start)
		route.add(start + Vector3(0, height, -1.47))
	else:
		route.set_path(leg.path, leg.get("heights", []))


func _travel_span(leg: Dictionary) -> float:
	return maxf(1.0, float(leg.end_tick) - float(leg.start_tick))


func _leg_fraction(leg: Dictionary, tick: float) -> float:
	return clampf((tick - float(leg.start_tick)) / _travel_span(leg), 0.0, 1.0)


func _route_fraction() -> float:
	return 0.0 if travel.is_empty() else _leg_fraction(travel, render_tick)


func _route_position(distance: float) -> Vector3:
	return points[location] if hero_route.points.is_empty() else hero_route.at(distance)


func _advance_walk(distance: float, goal: float, length: float, leg: Dictionary, delta: float) -> float:
	var speed_limit := length * TICKS_PER_SECOND / _travel_span(leg) * 1.3
	var approach := absf(goal - distance) * (1.0 - exp(-delta * 15.0))
	var next := move_toward(distance, goal, minf(approach, speed_limit * delta))
	return goal if absf(next - goal) < 0.001 else next


func _reset_party_trail() -> void:
	party_trail.clear()
	party_downstairs = location == "tavern_upper" or travel.get("destination") == "tavern_upper"
	party_trail.add(points.tavern if party_downstairs else ground_position)
	for id in adventurer_walkers:
		var walk: Dictionary = adventurer_walkers[id]
		walk.leaving = false
		if party_members.has(id):
			walk.trail_distance = 0.0
			walk.joining = false
			adventurers[id].position = party_trail.at(0.0)


func _update_camera(delta: float, snap: bool) -> void:
	var guild_distance := INF
	var guild_weight := 0.0
	var site_focus := Vector3.ZERO
	guild_open = false
	dungeon_open = dungeon_rooms.has(location)
	if dungeon_details != null:
		dungeon_details.visible = dungeon_open
	if surface_floor != null:
		surface_floor.visible = not dungeon_open
	for mob in outdoor_mobs.values():
		if dungeon_open:
			mob.hide()
	if guild != null:
		guild_distance = ground_position.distance_to(guild.position)
		guild_open = guild_distance < guild_radius + 1.0
		guild_roof.visible = not guild_open
		guild_details.visible = guild_open
		if guild_label != null:
			guild_label.visible = not guild_open
		guild_weight = 1.0 - smoothstep(guild_radius + 1.8, guild_radius + 8.5, guild_distance)
		site_focus = guild.position
	var edge: float = 0.0 if not has_position or town_points.has(location) else 1.0
	if not travel.is_empty():
		var from: float = 0.0 if town_points.has(travel.origin) else 1.0
		var to: float = 0.0 if town_points.has(travel.destination) else 1.0
		edge = lerpf(from, to, smoothstep(0.0, 1.0, _route_fraction()))
	var frame := get_viewport().get_visible_rect().size
	var aspect := frame.x / maxf(frame.y, 1.0)
	var follow_x := lerpf(0.72, TOWN_FOLLOW, smoothstep(0.65, 1.38, aspect))
	var town_focus := TOWN_FOCUS.lerp(ground_position, TOWN_FOLLOW)
	town_focus.x = lerpf(TOWN_FOCUS.x, ground_position.x, follow_x)
	var focus := town_focus.lerp(ground_position, edge)
	var distance_scale := 1.0
	if town != null:
		var room: String = town.show_room_at(ground_position)
		if not room.is_empty():
			focus = town.room_focus(room)
			if room == "tavern":
				focus.y += ground_position.y
			distance_scale = 0.56 if room == "tavern" else 0.46
			if room == "tavern" and dining:
				focus = town.tavern_seat([1.16, -1.77]) + Vector3.UP * 0.39
				distance_scale = 0.47
		for id in npc_locations:
			var post: String = npc_locations[id]
			if post in SURFACE_POSTS:
				npcs[id].visible = not dungeon_open
			else:
				npcs[id].visible = guild_open if GUILD_POSTS.has(post) or post == "guild_board" else town.room_is_open(post)
	if guild_weight > 0.0:
		var framing := lerpf(1.34, 1.53, smoothstep(guild_radius - 1.0, guild_radius + 1.0, guild_distance))
		distance_scale = lerpf(1.0, maxf(framing, minf(1.68, 1.89 / maxf(aspect, 0.85))), guild_weight)
		focus = focus.lerp(site_focus + Vector3(0.0, 0.6, 0.0), guild_weight * 0.84)
	if location == "dungeon_entry":
		focus = ground_position + Vector3(0, 0.80, -2.01)
		distance_scale = 0.87
	if dungeon_open:
		focus = ground_position + Vector3.UP * 0.48
		distance_scale = minf(distance_scale, 0.88)
	elif guild_open and location == "guild_board":
		focus = ground_position.lerp(guild.position, 0.42) + Vector3(0, 0.48, 0.8)
		distance_scale = minf(distance_scale, 0.96)
		if dining:
			focus = _hero_table_seat() + Vector3(0, 0.40, -0.55)
			distance_scale = minf(distance_scale, 0.68)
	var background := Color("#1c232b") if dungeon_open else Color("#151c34") if night else Color("#263d36")
	if environment.background_color != background:
		environment.background_color = background
		environment.ambient_light_color = Color("#bdc9d1") if dungeon_open else Color("#b5bfed") if night else Color("#fff3ee")
		environment.ambient_light_energy = 0.43 if dungeon_open else 0.38 if night else 0.32
		sun.light_color = Color("#b9c9ff") if night and not dungeon_open else Color("#fff0de")
		sun.light_energy = 0.42 if dungeon_open else 0.31 if night else 0.68
	_update_corpses()
	dungeon_actors.visible = dungeon_open
	if combat_actor != null and combat_actor.position.distance_squared_to(ground_position) < 32.0:
		focus = ground_position.lerp(combat_actor.position, 0.48) + Vector3.UP * 0.32
		distance_scale = minf(distance_scale, 0.67)
	if has_position:
		selection.visible = not performance.round_active() and not resting and not dining
	for id in place_labels:
		if id != "dungeon_entry" and id != "guild_gate":
			place_labels[id].visible = (combat_actor == null or id != location) and (id != "guild_board" or not guild_open)
	var easing := 1.0 - exp(-delta * 3.5)
	camera_focus = focus if snap else camera_focus.lerp(focus, easing)
	camera_scale = distance_scale if snap else lerpf(camera_scale, distance_scale, easing)
	camera.position = camera_focus + CAMERA_OFFSET * camera_scale
	camera.look_at(camera_focus)


func _chest_fraction(tick: float) -> float:
	return clampf((tick - float(chest_visit.start_tick)) /
		maxf(1.0, float(chest_visit.end_tick) - float(chest_visit.start_tick)), 0.0, 1.0)


func _chest_position(tick: float) -> Vector3:
	var center: Vector3 = points[location]
	var post := _room_mob_post(location, -1).move_toward(center, 0.78)
	match chest_visit.phase:
		"approach":
			return center.lerp(post, smoothstep(0.0, 0.78, _chest_fraction(tick)))
		"return":
			return post.lerp(center, smoothstep(0.0, 1.0, _chest_fraction(tick)))
		_:
			return post


func _hero_table_seat() -> Vector3:
	if location == "tavern":
		return town.tavern_seat(Town.HERO_TAVERN_SEAT)
	return Vector3(62.72, 0, 21.14) if guild_tablemate == "party_vara" else Vector3(59.29, 0, 19.89)


func _pose_at_table() -> void:
	avatar.rotation.y = (town.rooms.tavern.anchor.rotation.y + PI / 2.0) if location == "tavern" else PI - 0.37
	avatar.sit_at_table((render_tick - dining_since) / TICKS_PER_SECOND, _hero_table_seat() - avatar.position)


func _process(delta: float) -> void:
	if OS.has_feature("web"):
		var raw: Variant = JavaScriptBridge.eval("window.parent.heroRemoteSnapshot || ''")
		if raw is String and not raw.is_empty() and raw != last_payload:
			last_payload = raw
			var snapshot: Variant = JSON.parse_string(raw)
			if snapshot is Dictionary:
				apply_snapshot(snapshot)
	if not has_position:
		return
	sign_light.light_energy = move_toward(sign_light.light_energy, 0.0, delta * 12.0)
	if paused:
		_update_camera(delta, false)
		_update_table_service(delta)
		if dining:
			_pose_at_table()
		_update_adventurers(0.0)
		return

	snapshot_age += delta
	var estimated_tick := snapshot_tick + snapshot_age * TICKS_PER_SECOND
	# Correct timing drift through playback speed so a late packet never
	# reverses a step or jumps the pose to another part of the cycle.
	var clock_error := estimated_tick - render_tick - delta * TICKS_PER_SECOND
	render_tick += delta * (TICKS_PER_SECOND + clampf(clock_error * 3.0, -1.0, 1.0))
	var previous := avatar.position
	if not travel.is_empty():
		var before := visual_distance
		visual_distance = _advance_walk(visual_distance, _route_fraction() * hero_route.length,
			hero_route.length, travel, delta)
		avatar.position = _route_position(visual_distance)
		var private_stairs := "tavern_upper" in [travel.origin, travel.destination]
		party_downstairs = private_stairs
		if not private_stairs:
			party_trail.append_walk(hero_route, before, visual_distance)
		if visual_distance >= hero_route.length and not pending_travel.is_empty():
			_set_travel(pending_travel)
			pending_travel = {}
	elif not chest_visit.is_empty():
		avatar.position = _chest_position(render_tick)
	else:
		avatar.position = points[location]
	ground_position = avatar.position
	if travel.is_empty() and location != "tavern_upper":
		party_downstairs = false
		party_trail.add(ground_position)
	if combat_label.visible and is_instance_valid(combat_actor):
		combat_label.position = combat_actor.position + Vector3.UP * 2.38
	var step := avatar.position - previous
	var speed := step.length() / maxf(delta, 0.0001)
	if speed > 0.08:
		var yaw := atan2(step.x, step.z)
		avatar.rotation.y = lerp_angle(avatar.rotation.y, yaw, 1.0 - exp(-delta * 12.0))
	elif combat_actor != null:
		var facing := combat_actor.position - avatar.position
		avatar.rotation.y = lerp_angle(avatar.rotation.y, atan2(facing.x, facing.z), 1.0 - exp(-delta * 12.0))
		var enemy_yaw := atan2(-facing.x, -facing.z)
		combat_actor.rotation.y = lerp_angle(combat_actor.rotation.y, enemy_yaw, 1.0 - exp(-delta * 8.0))
	idle_clock += delta
	street_life.advance(delta)
	var slime: Node3D = outdoor_mobs.get(_mob_key("forest", "forest", 0))
	if slime != null and slime.visible:
		slime.scale.y = 1.0 + sin(idle_clock * 4.0) * 0.07
	for key in underground_mobs:
		var mob: Node3D = underground_mobs[key]
		if not mob.visible:
			continue
		if ":bat:" in key:
			mob.flap(idle_clock)
		elif mob is HeroAvatar and (not performance.round_active() or performance.opponent != mob):
			mob.animate(delta, 0.0, 0.0, "idle", 1.0)
	_update_camera(delta, false)
	for id in npcs:
		var npc: Node3D = npcs[id]
		if npc.visible:
			npc.rotation.z = sin(idle_clock * 1.7 + npc.position.x) * 0.021
			if npc is HeroAvatar and not TABLE_SERVICE.has(id):
				npc.animate(delta, 0.0, 0.0, "idle", 1.0)
	_update_table_service(delta)
	var action := performance.hero_action if performance.round_active() else "idle"
	var time := performance.round_age
	if chest_visit.get("phase") == "approach" and _chest_fraction(render_tick) >= 0.78:
		action = "distract"
		time = 0.30
	avatar.animate(delta, step.length(), speed, action, time)
	if resting and town != null:
		var bed: Vector3 = town.tavern_seat([1.52, -1.98]) + Vector3.UP * 3.07
		avatar.rotation.y = town.rooms.tavern.anchor.rotation.y
		avatar.present(bed - avatar.position, -PI / 2.0)
	elif dining:
		_pose_at_table()
	_update_adventurers(delta)
	if performance.talker != null and speed < 0.15:
		performance.animate_talk(delta, avatar)
	var kneeling: bool = praying and town != null and town.room_is_open("temple") and speed < 0.12
	prayer_weight = lerpf(prayer_weight, 1.0 if kneeling else 0.0, 1.0 - exp(-delta * 8.0))
	prayer_light.light_energy = 1.1 * prayer_weight
	if prayer_weight > 0.005:
		if kneeling:
			var altar: Vector3 = town.rooms.temple.anchor.to_global(Vector3(0, 0, -2.86))
			var facing := altar - avatar.position
			avatar.rotation.y = lerp_angle(avatar.rotation.y, atan2(facing.x, facing.z), 1.0 - exp(-delta * 10.0))
		avatar.prayer_pose(prayer_weight, idle_clock)
	if performance.round_active():
		performance.animate_round(delta, avatar)
		if not performance.round_active():
			if not deferred_defeat.is_empty():
				var next := deferred_defeat
				deferred_defeat = {}
				apply_snapshot(next)
			else:
				position_mobs(encounters, live_combat)
