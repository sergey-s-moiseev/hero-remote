extends RefCounted

const MAX_LEVEL := 60.0
const MAX_GROWTH := 0.30


static func for_level(level: float) -> float:
	return 1.0 + MAX_GROWTH * (clampf(level, 1.0, MAX_LEVEL) - 1.0) / (MAX_LEVEL - 1.0)
