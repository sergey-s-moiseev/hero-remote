extends Node

signal pack_loaded

var _catalog: Dictionary = {}
var _base_url := ""
var _directory: String
var _manifest: String
var _queue: Array[String] = []
var _known := {}
var _retry_at := {}
var _active := ""
var _http := HTTPRequest.new()

func _init(directory := "gear/", manifest := "web-gear.json") -> void:
	_directory = directory
	_manifest = manifest


func _ready() -> void:
	var content: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://" + _manifest))
	if not content is Dictionary:
		return
	_catalog = content
	_base_url = str(JavaScriptBridge.eval("new URL(%s, location.href).href" % JSON.stringify(_directory)))
	add_child(_http)
	_http.timeout = 90.0
	_http.body_size_limit = 12 * 1024 * 1024
	_http.request_completed.connect(_received)

func has_asset(asset: String) -> bool:
	return _catalog.has(asset)


func request_asset(asset: String, priority := false) -> void:
	var pack := str(_catalog.get(asset, ""))
	if pack.is_empty() or Time.get_ticks_msec() < int(_retry_at.get(pack, 0)):
		return
	if _known.has(pack):
		if priority and _queue.has(pack):
			_queue.erase(pack)
			_queue.push_front(pack)
		return
	_known[pack] = true
	if priority:
		_queue.push_front(pack)
	else:
		_queue.append(pack)
	_next()


func _next() -> void:
	if not _active.is_empty() or _queue.is_empty():
		return
	_active = _queue.pop_front()
	_http.download_file = "/tmp/web-" + _active + ".pck"
	if _http.request(_base_url + _active + ".pck") != OK:
		_received(HTTPRequest.RESULT_REQUEST_FAILED, 0, [], PackedByteArray())


func _received(result: int, code: int, _headers: PackedStringArray, _body: PackedByteArray) -> void:
	var pack := _active
	_active = ""
	if result == HTTPRequest.RESULT_SUCCESS and code == 200 and ProjectSettings.load_resource_pack(_http.download_file, false):
		pack_loaded.emit()
	else:
		_known.erase(pack)
		_retry_at[pack] = Time.get_ticks_msec() + 15000
		DirAccess.remove_absolute(_http.download_file)
	_next.call_deferred()
