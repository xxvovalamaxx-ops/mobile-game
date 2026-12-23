extends RefCounted
## How far each simpler version of each heavy mesh strays from the full one, as measured by tools/stray.
## The importer writes a figure of its own beside every version, and the engine chooses by it; that figure
## is wrong by anything from five to a thousand times.

const TABLE := "res://assets/models/own/strays.json"
const PLAIN := "res://assets/models/own/plain/%s.res"       # made by tools/stray/plain.py, one for each mesh worth it


## key_of() -> [[what the importer says (m), how far it moves (mm), how far the normals turn (degrees), how far
## the corner colours are off (0 to 1)], one for each version, finest first]
static func table() -> Dictionary:
	var found := load(TABLE) as JSON if ResourceLoader.exists(TABLE) else null
	return found.data if found != null else {}


## What a surface is known by: it changes with the model, so a stale row is never used.
static func key_of(mesh: ArrayMesh, surface: int) -> String:
	return "%d/%d/%d" % [mesh.surface_get_array_index_len(surface) / 3, mesh.surface_get_array_len(surface), roundi(mesh.get_aabb().get_longest_axis_size() * 1000.0)]


## The same for a whole mesh: its heaviest surface speaks for it.
static func mesh_key(mesh: ArrayMesh) -> String:
	var heaviest := 0
	for s in mesh.get_surface_count():
		if mesh.surface_get_array_index_len(s) > mesh.surface_get_array_index_len(heaviest):
			heaviest = s
	return key_of(mesh, heaviest).replace("/", "_")
