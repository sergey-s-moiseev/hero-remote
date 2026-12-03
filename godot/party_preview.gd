extends HBoxContainer

const HeroEquipment = preload("res://hero_equipment.gd")
const EquipmentVisual = preload("res://equipment_visuals.gd")
const SLOT_COUNT := 2

var viewports: Array[SubViewport] = []
var previews: Array[HeroEquipment] = []
var occupied: Array[bool] = [false, false]
var last_request := ""
var last_gear_revision := -1
var member_revision := -1
var reported: Array = []


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_theme_constant_override("separation", 0)
	for index in SLOT_COUNT:
		var column := SubViewportContainer.new()
		column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		column.stretch = true
		column.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(column)
		var viewport := SubViewport.new()
		viewport.own_world_3d = true
		viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
		column.add_child(viewport)
		viewports.append(viewport)
		previews.append(null)


func _process(delta: float) -> void:
	var raw: Variant = JavaScriptBridge.eval("window.parent.heroRemoteParty || ''")
	if raw is not String or raw.is_empty():
		if not last_request.is_empty():
			last_request = ""
			configure_members([], -1)
		return
	if raw != last_request or last_gear_revision != EquipmentVisual.gear_revision:
		var request: Variant = JSON.parse_string(raw)
		if request is not Dictionary:
			return
		last_request = raw
		configure_members(request.members, int(request.revision))
		last_gear_revision = EquipmentVisual.gear_revision
	var ready: Array[bool] = []
	for index in SLOT_COUNT:
		ready.append(occupied[index] and previews[index].advance_preview(delta))
	if ready != reported:
		reported = ready
		_notify_ready.call_deferred(member_revision, ready)


func configure_members(members: Array, revision: int) -> void:
	if member_revision != revision:
		member_revision = revision
		reported = []
	for index in SLOT_COUNT:
		var look: Variant = members[index] if index < members.size() else null
		occupied[index] = look is Dictionary
		viewports[index].render_target_update_mode = SubViewport.UPDATE_ALWAYS if occupied[index] else SubViewport.UPDATE_DISABLED
		if not occupied[index]:
			continue
		if previews[index] == null:
			var preview := HeroEquipment.new()
			viewports[index].add_child(preview)
			preview.set_process(false)
			previews[index] = preview
		previews[index].apply_look(look)


func _notify_ready(revision: int, ready: Array) -> void:
	await RenderingServer.frame_post_draw
	if member_revision != revision:
		return
	var message := JSON.stringify({"type": "hero-remote-party-ready", "revision": revision, "ready": ready})
	JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % message)
