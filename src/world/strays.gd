extends RefCounted
## How far each simpler version of each heavy mesh strays from the full one, as measured by tools/stray.
## The importer writes a figure of its own beside every version, and the engine chooses by it; that figure
## is wrong by anything from five to a thousand times.

const TABLE := "res://assets/models/own/strays.json"


## key_of() -> [[what the importer says, in metres, what it does, in millimetres], one for each version]
static func table() -> Dictionary:
	var found := load(TABLE) as JSON if ResourceLoader.exists(TABLE) else null
	return found.data if found != null else {}


## What a surface is known by: it changes with the model, so a stale row is never used.
static func key_of(mesh: ArrayMesh, surface: int) -> String:
	return "%d/%d/%d" % [mesh.surface_get_array_index_len(surface) / 3, mesh.surface_get_array_len(surface), roundi(mesh.get_aabb().get_longest_axis_size() * 1000.0)]
