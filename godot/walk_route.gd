extends RefCounted

var points := PackedVector3Array()
var distances := PackedFloat64Array()
var length := 0.0


func clear() -> void:
	points.clear()
	distances.clear()
	length = 0.0


func add(point: Vector3) -> void:
	if not points.is_empty():
		var span := points[-1].distance_to(point)
		if span < 0.00001:
			return
		length += span
	points.append(point)
	distances.append(length)


func set_path(path: Array, heights: Array = []) -> void:
	clear()
	for index in path.size():
		var pair: Array = path[index]
		add(Vector3(pair[0], heights[index] if index < heights.size() else 0.0, pair[1]))


func at(distance: float) -> Vector3:
	if distance >= length:
		return points[-1]
	var next := clampi(distances.bsearch(distance), 1, points.size() - 1)
	var previous := next - 1
	var weight := (distance - distances[previous]) / (distances[next] - distances[previous])
	return points[previous].lerp(points[next], maxf(0.0, weight))


func append_walk(route: RefCounted, start: float, finish: float) -> void:
	if finish <= start:
		return
	for index in range(route.distances.bsearch(start, false), route.distances.bsearch(finish)):
		add(route.points[index])
	add(route.at(finish))


func discard_before(distance: float) -> void:
	var first := distances.bsearch(distance) - 1
	if first > 0:
		points = points.slice(first)
		distances = distances.slice(first)
