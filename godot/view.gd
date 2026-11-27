extends Node3D

const HeroAvatar = preload("res://assets/hero_avatar.gd")
const HeroPreview = preload("res://hero_preview.gd")
const EncounterModel = preload("res://encounter_model.gd")
const PlaceDetails = preload("res://place_details.gd")
const Town = preload("res://town.gd")
const StreetLife = preload("res://street_life.gd")
const Terrain = preload("res://terrain_view.gd")
const ActorPerformance = preload("res://actor_performance.gd")
const FIGHT_PLACES := {
	"field": ["training"], "forest": ["forest", "boar", "fungus"], "antechamber": ["dungeon"],
	"boss_room": ["boss"], "pantry": ["mimic"], "records_vault": ["mimic"],
	"cistern": ["bat", "mimic"], "pump_room": ["rat"], "reliquary": ["seal_guard"],
}
const NEW_MOBS := ["boar", "fungus", "mimic", "bat", "rat", "seal_guard"]
const CHEST_OFFSET := Vector3(1.20, 0, 0.70)
const ROOM_OFFSETS := {"bat": Vector3(-1.28, 0, 0.57), "rat": Vector3(1.43, 0, 0.48),
	"seal_guard": Vector3(1.48, 0, 0.55), "mimic": CHEST_OFFSET}
const RARE_ENEMIES := {
	"boss": {"title": "✹ Начальник смены", "color": Color("#ffd18a"), "scale": 1.48},
	"seal_guard": {"title": "✦ Печатный голем", "color": Color("#e5b2ff"), "scale": 1.33},
}
const ADVENTURER_APPEARANCE := {
	"party_taya": ["female", "fine_outfit", "rolling_pin"],
	"party_klim": ["male", "starter_outfit", "fine_rolling_pin"],
	"party_vara": ["female", "guard_outfit", "rolling_pin"],
}
const GUILD_SHELL = preload("res://assets/guild_shell.glb")
const GUILD_ROOF = preload("res://assets/guild_roof.glb")
const GUILD_ROOMS := {
	"guild_reception": preload("res://assets/guild_archive.glb"),
	"guild_training": preload("res://assets/guild_guard.glb"),
	"guild_office": preload("res://assets/guild_office.glb"),
	"archive": preload("res://assets/guild_archive.glb"),
	"antechamber": preload("res://assets/guild_guard.glb"),
	"boss_room": preload("res://assets/guild_office.glb"),
	"pantry": preload("res://assets/guild_pantry.glb"),
	"exit_passage": preload("res://assets/guild_exit_passage.glb"),
	"records_vault": preload("res://assets/guild_records_vault.glb"),
	"cistern": preload("res://assets/guild_cistern.glb"),
	"maintenance": preload("res://assets/guild_maintenance.glb"),
}
const ACTORS := {
	"clerk": preload("res://assets/clerk.glb"),
	"guild_registrar": preload("res://assets/guild_registrar.glb"),
	"guild_instructor": preload("res://assets/guild_instructor.glb"),
	"guild_ranker": preload("res://assets/guild_ranker.glb"),
	"innkeeper": preload("res://assets/innkeeper.glb"),
	"caretaker": preload("res://assets/caretaker.glb"),
	"guard": preload("res://assets/guard.glb"),
	"blacksmith": preload("res://assets/caretaker.glb"),
	"training": preload("res://assets/training.glb"),
	"forest": preload("res://assets/forest.glb"),
	"dungeon": preload("res://assets/dungeon.glb"),
	"boss": preload("res://assets/boss.glb"),
}
const GUILD_POSTS := {
	"guild_reception": Vector3(0.37, 0, -2.22),
	"guild_training": Vector3(1.33, 0, -0.47),
	"guild_office": Vector3(1.80, 0, -1.60),
}
const TICKS_PER_SECOND := 4.0
const CAMERA_OFFSET := Vector3(0.8, 14.8, 12.4)
const TOWN_FOCUS := Vector3(0.0, 0.35, -2.45)
const TOWN_FOLLOW := 0.24

var stage := Node3D.new()
var avatar := HeroAvatar.new()
var places := PlaceDetails.new()
var sun := DirectionalLight3D.new()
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
var dungeon: Node3D
var dungeon_roof: Node3D
var dungeon_details: Node3D
var dungeon_label: Label3D
var dungeon_radius := 0.0
var praying := false
var prayer_weight := 0.0
var outdoor_mobs := {}
var chests := {}
var corpse_models := {}
var recent_corpses: Array = []
var map_signature := ""
var last_payload := ""
var combat_actor: Node3D
var underground_mobs := {}
var idle_clock := 0.0
var npcs := {}
var last_round_event := 0
var last_talk_event := 0
var performance := ActorPerformance.new()
var live_combat: Variant
var encounters: Array = []
var room_encounters: Array = []
var adventurers := {}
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
var route_points := PackedVector3Array()
var route_distances := PackedFloat32Array()
var route_length := 0.0
var visual_distance := 0.0
var paused := false
var snapshot_tick := 0.0
var snapshot_age := 0.0
var render_tick := 0.0
var ground_position := Vector3.ZERO
var camera_focus := TOWN_FOCUS
var camera_scale := 1.0


func _ready() -> void:
	add_child(stage)
	add_child(places)
	add_child(street_life)
	add_child(camera)
	camera.fov = 46.0
	camera.far = 130.0
	_update_camera(0.0, true)

	var lighting := WorldEnvironment.new()
	var environment := Environment.new()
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
	mesh_instance(self, floor_mesh, Vector3(0, -0.16, 0), Terrain.GRASS)

	add_child(avatar)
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
		add_child(HeroPreview.new())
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


func rebuild_map(map_data: Dictionary) -> void:
	for child in stage.get_children():
		stage.remove_child(child)
		child.queue_free()
	points.clear()
	town_points.clear()
	place_labels.clear()
	chests.clear()
	guild_details = Node3D.new()
	stage.add_child(guild_details)
	dungeon_details = Node3D.new()
	stage.add_child(dungeon_details)
	for node in map_data.get("nodes", []):
		var center := Vector3(node.x, 0.0, node.y)
		var arrival: Array = node.get("arrival", [node.x, node.y])
		points[node.id] = Vector3(arrival[0], 0.0, arrival[1])
		if node.zone == "town":
			town_points[node.id] = center
			continue
		var guild_room: bool = node.zone == "guild" and node.id != "guild_gate"
		var dungeon_room: bool = node.zone == "dungeon" and node.id != "dungeon_entry"
		var interior := guild_room or dungeon_room
		var parent: Node3D = guild_details if guild_room else dungeon_details if dungeon_room else stage
		if interior and GUILD_ROOMS.has(node.id):
			var scene: PackedScene = GUILD_ROOMS[node.id]
			var model: Node3D = scene.instantiate()
			parent.add_child(model)
			model.position = center
		if node.id == "guild_board":
			places.build_guild(guild_details, center)
		if dungeon_room:
			places.build_dungeon_room(dungeon_details, node.id, center)
		var label := Label3D.new()
		label.text = node.label
		label.font_size = 40
		label.pixel_size = 0.010 if interior else 0.012
		if node.id == "guild_gate":
			guild_label = label
		elif node.id == "dungeon_entry":
			dungeon_label = label
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		parent.add_child(label)
		place_labels[node.id] = label
		label.position = center + Vector3(0, 1.98, 0)
	places.build_dungeon_paths(dungeon_details, map_data.get("dungeon_paths", []))
	if not surface_built and map_data.has("terrain"):
		var terrain := Terrain.new()
		add_child(terrain)
		terrain.build(map_data.terrain)
		town = Town.new()
		add_child(town)
		town.build(town_points, map_data.terrain)
		street_life.build(map_data.terrain.get("street_loops", {}))
		if map_data.terrain.has("guild") and points.has("guild_gate"):
			_build_guild(map_data.terrain.guild)
		if map_data.terrain.has("dungeon"):
			_build_dungeon(map_data.terrain.dungeon)
		surface_built = true


func _build_guild(spec: Array) -> void:
	guild = GUILD_SHELL.instantiate()
	add_child(guild)
	guild.position = Vector3(spec[0], 0.0, spec[1])
	guild_radius = spec[2]
	guild_roof = GUILD_ROOF.instantiate()
	guild.add_child(guild_roof)


func _build_dungeon(spec: Array) -> void:
	dungeon = GUILD_SHELL.instantiate()
	add_child(dungeon)
	dungeon.position = Vector3(spec[0], 0.0, spec[1])
	dungeon_radius = spec[2]
	dungeon_roof = GUILD_ROOF.instantiate()
	dungeon.add_child(dungeon_roof)
	for visual in dungeon.find_children("*", "MeshInstance3D", true, false):
		for index in range(visual.mesh.get_surface_count()):
			var original: StandardMaterial3D = visual.mesh.surface_get_material(index)
			if original != null:
				var tinted: StandardMaterial3D = original.duplicate()
				tinted.albedo_color = original.albedo_color.lerp(Color("#59535f"), 0.59).darkened(0.24)
				visual.set_surface_override_material(index, tinted)


func _new_actor(kind: String) -> Node3D:
	var model: Node3D = EncounterModel.new(kind) if kind in NEW_MOBS else ACTORS[kind].instantiate()
	add_child(model)
	model.rotation.y = -0.16 if kind != "guard" else 0.36
	if RARE_ENEMIES.has(kind):
		model.scale *= float(RARE_ENEMIES[kind].scale)
	return model


func position_mobs(entries: Array, combat: Variant) -> void:
	for mob in outdoor_mobs.values():
		mob.hide()
	for mob in underground_mobs.values():
		mob.hide()
	for entry in entries:
		if not outdoor_mobs.has(entry.kind):
			outdoor_mobs[entry.kind] = _new_actor(entry.kind)
		var mob: Node3D = outdoor_mobs[entry.kind]
		mob.position = Vector3(entry.position[0], 0.0, entry.position[1])
		mob.show()
	for entry in room_encounters:
		if points.has(entry.location):
			_place_room_mob(entry.kind, entry.location)

	combat_actor = null
	if combat == null:
		return
	var kind: String = str(combat.enemy_id).get_slice("-", 0)
	var local_mob: Node3D = outdoor_mobs.get(kind)
	if local_mob != null:
		local_mob.show()
		combat_actor = local_mob
		return
	if not ACTORS.has(kind) and not kind in NEW_MOBS:
		return
	combat_actor = _place_room_mob(kind, location)


func _place_room_mob(kind: String, room: String) -> Node3D:
	if not underground_mobs.has(kind):
		var model := _new_actor(kind)
		if RARE_ENEMIES.has(kind):
			var rarity: Dictionary = RARE_ENEMIES[kind]
			var nameplate := Label3D.new()
			nameplate.text = rarity.title
			nameplate.modulate = rarity.color
			nameplate.outline_modulate = Color("#331e26")
			nameplate.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			nameplate.pixel_size = 0.009
			nameplate.font_size = 40
			nameplate.position.y = 2.02
			model.add_child(nameplate)
		underground_mobs[kind] = model
	var mob: Node3D = underground_mobs[kind]
	var offset: Vector3 = ROOM_OFFSETS.get(kind, Vector3(1.55, 0, -0.70))
	mob.position = points[room] + offset
	mob.rotation.y = atan2(-offset.x, -offset.z)
	mob.show()
	return mob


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
			model.position = points[room] + CHEST_OFFSET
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
		var model := _new_actor(kind)
		var field_mob: Node3D = outdoor_mobs.get(kind)
		var offset: Vector3 = ROOM_OFFSETS.get(kind, Vector3(1.55, 0, -0.70))
		var outdoor_position: Variant = corpse.get("position")
		model.position = Vector3(outdoor_position[0], 0, outdoor_position[1]) if outdoor_position is Array \
			else points[corpse.location] + offset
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
		var inside: bool = dungeon_roof != null and not dungeon_roof.visible
		corpse_models[corpse.enemy_id].visible = not staging_death and (outdoors or inside)


func position_npcs(entries: Array) -> void:
	for npc in entries:
		if not points.has(npc.location) or not ACTORS.has(npc.id):
			continue
		if not npcs.has(npc.id):
			npcs[npc.id] = _new_actor(npc.id)
		npc_locations[npc.id] = npc.location
		if GUILD_POSTS.has(npc.location):
			npcs[npc.id].position = points[npc.location] + GUILD_POSTS[npc.location]
			npcs[npc.id].visible = guild != null and not guild_roof.visible
		elif town != null and town.rooms.has(npc.location):
			npcs[npc.id].position = town.npc_position(npc.location, npc.id)
			npcs[npc.id].visible = town.room_is_open(npc.location)
		else:
			npcs[npc.id].hide()


func _set_adventurers(members: Array, waiting: Array) -> void:
	var previous := party_members
	party_members = {}
	guild_waiting.clear()
	for member in members:
		party_members[member.id] = true
	for member in waiting:
		guild_waiting[member.id] = true
	for member in members + waiting:
		var id: String = member.id
		if not ADVENTURER_APPEARANCE.has(id):
			continue
		if not adventurers.has(id):
			var model := HeroAvatar.new()
			add_child(model)
			var nameplate := Label3D.new()
			nameplate.text = member.name
			nameplate.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			nameplate.pixel_size = 0.009
			nameplate.font_size = 32
			nameplate.position.y = 1.98
			model.add_child(nameplate)
			adventurers[id] = model
		var model: Node3D = adventurers[id]
		var style: Array = ADVENTURER_APPEARANCE[id]
		var gear := {"outfit": style[1], "main_hand": style[2], "off_hand": "pot_lid" if id == "party_vara" else null}
		gear.merge(member.get("equipment", {}), true)
		model.configure(style[0], gear)
		if not party_members.has(id):
			var post: Array = member.guild_position
			model.position = Vector3(post[0], 0, post[1])
			model.rotation.y = 0.48 if id == "party_taya" else PI
		elif not previous.has(id):
			model.position = avatar.position + avatar.basis * Vector3(0.7, 0, -0.8)


func _update_adventurers(delta: float, speed: float) -> void:
	var index := 0
	for id in adventurers:
		var model: Node3D = adventurers[id]
		if not party_members.has(id):
			model.visible = guild_waiting.has(id) and guild_roof != null and not guild_roof.visible
			if model.visible:
				model.animate(delta, 0, 0, "idle", 1)
				if id != "party_taya":
					model.sit_at_table()
			continue
		index += 1
		model.show()
		var side := -1.0 if index == 1 else 1.0
		var target := avatar.position + avatar.basis * Vector3(side * 0.73, 0, -1.12)
		if route_length > 0 and speed > 0.10:
			target = _route_position(maxf(0.0, visual_distance - (0.88 + index * 0.77)))
			target += avatar.basis.x * side * 0.26
		var previous := model.position
		model.position = target if previous.distance_to(target) > 5.0 else previous.lerp(target, 1.0 - exp(-delta * 7.0))
		model.rotation.y = lerp_angle(model.rotation.y, avatar.rotation.y, 1.0 - exp(-delta * 9.0))
		var step := previous.distance_to(model.position)
		var support: String = performance.assistance.get(id, "")
		var action := "attack" if support == "assist_attack" else ("magic" if support == "assist_heal" else "defend")
		model.animate(delta, step, step / maxf(delta, 0.001), action, performance.round_age if not support.is_empty() else 1.0)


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
				result = {"details": event.details, "enemy_id": actor_id}
	return result


func apply_snapshot(snapshot: Dictionary) -> void:
	if not deferred_defeat.is_empty():
		deferred_defeat = snapshot
		return
	var graph: Dictionary = snapshot.get("known_map", {})
	var signature := JSON.stringify(graph)
	if signature != map_signature:
		rebuild_map(graph)
		map_signature = signature
	var next_location: String = snapshot.get("location", "")
	if not points.has(next_location):
		return
	var defeated_here: bool = has_position and not paused and not snapshot.get("paused", false) and combat_actor != null and location != next_location and next_location == "temple"
	var recent := _incoming_round(snapshot, location if defeated_here else next_location)
	if defeated_here and not recent.is_empty():
		performance.play_round(recent.details, combat_actor, recent.enemy_id)
		deferred_defeat = snapshot
		return
	if location != next_location:
		performance.stop_talk()
	avatar.configure(str(snapshot.get("gender", "male")), snapshot.get("equipment", {}))
	var next_travel: Variant = snapshot.get("travel")
	if next_travel is not Dictionary or not points.has(next_travel.origin) or not points.has(next_travel.destination):
		next_travel = {}
	var was_paused := paused
	paused = snapshot.get("paused", false)
	praying = snapshot.get("praying", false)
	snapshot_tick = float(snapshot.get("tick", 0))
	snapshot_age = 0.0
	var discontinuity: bool = (
		location != next_location and (travel.is_empty() or travel.destination != next_location)
		and (pending_travel.is_empty() or pending_travel.destination != next_location)
	)
	location = next_location
	if not has_position or discontinuity or was_paused or paused:
		pending_travel = {}
		_set_travel(next_travel)
		render_tick = snapshot_tick
		visual_distance = _route_fraction() * route_length
		avatar.position = _route_position(visual_distance)
		ground_position = avatar.position
		var snap_camera := not has_position or discontinuity
		has_position = true
		_update_camera(0.0, snap_camera)
	elif not next_travel.is_empty() and next_travel.start_tick != travel.get("start_tick", -1):
		if travel.get("destination") == next_travel.origin and visual_distance < route_length - 0.001:
			pending_travel = next_travel
		else:
			pending_travel = {}
			_set_travel(next_travel)
	elif next_travel.is_empty() and travel.get("destination") != location:
		pending_travel = {}
		_set_travel({})

	encounters = snapshot.get("encounters", [])
	room_encounters = snapshot.get("room_encounters", [])
	live_combat = snapshot.get("combat")
	var visible_combat: Variant = live_combat
	if visible_combat == null and not recent.is_empty():
		visible_combat = recent
	elif visible_combat == null and performance.round_active():
		visible_combat = {"enemy_id": performance.opponent_id}
	position_mobs(encounters, visible_combat)
	position_chests(snapshot.get("chests", []))
	position_npcs(snapshot.get("npcs", []))
	_set_adventurers(snapshot.get("party", []), snapshot.get("guild_adventurers", []))
	places.update_board(snapshot.get("quest"), snapshot.get("guild_adventurers", []))
	if combat_actor != null and not recent.is_empty():
		performance.play_round(recent.details, combat_actor, recent.enemy_id)
	_set_corpses(snapshot.get("corpses", []))
	var conversation: Variant = snapshot.get("conversation")
	if conversation is Dictionary and int(conversation.seq) > last_talk_event:
		last_talk_event = int(conversation.seq)
		if npcs.has(conversation.npc) and npc_locations.get(conversation.npc) == location:
			performance.play_talk(npcs[conversation.npc])
	for event in snapshot.get("events", []):
		if event.kind == "sign" and int(event.seq) > last_sign_event:
			last_sign_event = int(event.seq)
			sign_light.light_color = Color("#f4cd7a") if event.details.kind_of_sign == "positive" else Color("#8f87fc")
			sign_light.light_energy = 4.0


func _set_travel(leg: Dictionary) -> void:
	travel = leg
	route_points.clear()
	route_distances.clear()
	route_length = 0.0
	visual_distance = 0.0
	if travel.is_empty():
		return
	for pair in travel.get("path", []):
		route_points.append(Vector3(pair[0], 0.0, pair[1]))
	if route_points.size() < 2:
		route_points = PackedVector3Array([points[travel.origin], points[travel.destination]])
	route_distances.append(0.0)
	for i in range(1, route_points.size()):
		route_length += route_points[i - 1].distance_to(route_points[i])
		route_distances.append(route_length)


func _travel_span() -> float:
	return maxf(1.0, float(travel.end_tick) - float(travel.start_tick))


func _route_fraction() -> float:
	if travel.is_empty():
		return 0.0
	return clampf((render_tick - float(travel.start_tick)) / _travel_span(), 0.0, 1.0)


func _route_position(distance: float) -> Vector3:
	if route_points.is_empty():
		return points[location]
	for i in range(1, route_points.size()):
		if distance <= route_distances[i]:
			var span := maxf(route_distances[i] - route_distances[i - 1], 0.00001)
			return route_points[i - 1].lerp(route_points[i], (distance - route_distances[i - 1]) / span)
	return route_points[-1]


func _update_camera(delta: float, snap: bool) -> void:
	var guild_distance := INF
	var guild_weight := 0.0
	var site_focus := Vector3.ZERO
	var guild_open := false
	var dungeon_open := false
	if guild != null:
		guild_distance = ground_position.distance_to(guild.position)
		guild_open = guild_distance < guild_radius + 1.0
		guild_roof.visible = not guild_open
		guild_details.visible = guild_open
		if guild_label != null:
			guild_label.visible = not guild_open
		guild_weight = 1.0 - smoothstep(guild_radius + 1.8, guild_radius + 8.5, guild_distance)
		site_focus = guild.position
	if dungeon != null:
		var distance := ground_position.distance_to(dungeon.position)
		dungeon_open = distance < dungeon_radius + 1.0
		dungeon_roof.visible = not dungeon_open
		dungeon_details.visible = dungeon_open
		if dungeon_label != null:
			dungeon_label.visible = not dungeon_open
		var dungeon_weight := 1.0 - smoothstep(dungeon_radius + 1.8, dungeon_radius + 8.5, distance)
		if dungeon_weight > guild_weight:
			guild_weight = dungeon_weight
			guild_distance = distance
			site_focus = dungeon.position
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
			distance_scale = 0.53 if room == "tavern" else 0.46
		for id in npc_locations:
			var post: String = npc_locations[id]
			npcs[id].visible = guild_open if GUILD_POSTS.has(post) else town.room_is_open(post)
	if guild_weight > 0.0:
		var framing := lerpf(1.34, 1.53, smoothstep(guild_radius - 1.0, guild_radius + 1.0, guild_distance))
		distance_scale = lerpf(1.0, maxf(framing, minf(1.68, 1.89 / maxf(aspect, 0.85))), guild_weight)
		focus = focus.lerp(site_focus + Vector3(0.0, 0.6, 0.0), guild_weight * 0.84)
	if dungeon_open:
		focus = ground_position + Vector3.UP * 0.48
		distance_scale = minf(distance_scale, 0.88)
	elif guild_open and location == "guild_board":
		focus = ground_position.lerp(guild.position, 0.42) + Vector3(0, 0.48, 0.8)
		distance_scale = minf(distance_scale, 0.96)
	sun.light_energy = 0.42 if dungeon_open else 0.68
	_update_corpses()
	for mob in underground_mobs.values():
		mob.visible = dungeon_open and (mob == combat_actor or _room_mob_present(mob))
	if combat_actor != null and combat_actor.position.distance_squared_to(ground_position) < 32.0:
		focus = ground_position.lerp(combat_actor.position, 0.48) + Vector3.UP * 0.32
		distance_scale = minf(distance_scale, 0.67)
	if has_position:
		selection.visible = not performance.round_active()
	for id in place_labels:
		if id != "dungeon_entry" and id != "guild_gate":
			place_labels[id].visible = (combat_actor == null or id != location) and (id != "guild_board" or not guild_open)
	var easing := 1.0 - exp(-delta * 3.5)
	camera_focus = focus if snap else camera_focus.lerp(focus, easing)
	camera_scale = distance_scale if snap else lerpf(camera_scale, distance_scale, easing)
	camera.position = camera_focus + CAMERA_OFFSET * camera_scale
	camera.look_at(camera_focus)


func _room_mob_present(mob: Node3D) -> bool:
	for entry in room_encounters:
		if underground_mobs.get(entry.kind) == mob:
			return true
	return false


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
		_update_adventurers(delta, 0.0)
		return

	snapshot_age += delta
	var estimated_tick := snapshot_tick + snapshot_age * TICKS_PER_SECOND
	# Correct timing drift through playback speed so a late packet never
	# reverses a step or jumps the pose to another part of the cycle.
	var clock_error := estimated_tick - render_tick - delta * TICKS_PER_SECOND
	render_tick += delta * (TICKS_PER_SECOND + clampf(clock_error * 3.0, -1.0, 1.0))
	var previous := avatar.position
	if not travel.is_empty():
		var speed_limit := route_length * TICKS_PER_SECOND / _travel_span() * 1.3
		var goal := _route_fraction() * route_length
		var approach := absf(goal - visual_distance) * (1.0 - exp(-delta * 15.0))
		# Smooth progress along the route. Smoothing the world position
		# would cut corners and could carry the hero through a blocker.
		visual_distance = move_toward(visual_distance, goal, minf(approach, speed_limit * delta))
		if absf(visual_distance - goal) < 0.001:
			visual_distance = goal
		avatar.position = _route_position(visual_distance)
		if visual_distance >= route_length and not pending_travel.is_empty():
			_set_travel(pending_travel)
			pending_travel = {}
	ground_position = avatar.position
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
	for npc in npcs.values():
		npc.rotation.z = sin(idle_clock * 1.7 + npc.position.x) * 0.021
	var slime: Node3D = outdoor_mobs.get("forest")
	if slime != null and slime.visible:
		slime.scale.y = 1.0 + sin(idle_clock * 4.0) * 0.07
	if underground_mobs.has("bat") and underground_mobs.bat.visible:
		underground_mobs.bat.flap(idle_clock)
	_update_camera(delta, false)
	if performance.talker != null:
		if speed < 0.15 and avatar.position.distance_to(points[location]) < 0.32:
			performance.animate_talk(delta, avatar)
		elif performance.talk_age > 0.0:
			performance.stop_talk()
	var action := performance.hero_action if performance.round_active() else "idle"
	var time := performance.round_age
	if performance.talker != null and performance.talk_age > 0.65:
		action = "talk"
		time = performance.talk_age - 0.65
	avatar.animate(delta, step.length(), speed, action, time)
	_update_adventurers(delta, speed)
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
