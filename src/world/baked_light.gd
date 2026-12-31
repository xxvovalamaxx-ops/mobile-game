class_name BakedLight
extends Resource
## Daylight worked out ahead of time by a path tracer (tools/bake/), so the
## phone only looks it up: a lightmap for the shell of the building, and a
## grid of light samples through its air for everything else, moving or not.
##
## Both carry two layers. RGB is the daylight that is always there (skylight,
## boarded windows, holes in the roof). Alpha is what the street adds when the
## front door stands wide open, scaled at runtime by how far it is.

const PATH := "res://assets/baked/clinic_light.res"

@export var layout := 0                       ## Fingerprint of the shell this was baked for.
@export var atlas: Texture2D                  ## Shell lightmap, RGBA half float.
@export var lean: Texture2D                   ## Which way the light at that spot comes from.
@export var age: Texture2D                    ## What the years did there: r water, g plaster lost, b growth, a dust (tools/bake/age.py).
@export var charts := PackedVector4Array()    ## Per shell face: atlas x, y, w, h in texels (w = 0: never seen).
@export var zones := PackedStringArray()      ## Per shell face: the room it faces.
@export var air_data := PackedByteArray()     ## Six-direction light grid, RGBA half float, stacked along depth.
@export var air_origin := Vector3.ZERO
@export var air_size := Vector3.ONE
@export var air_cells := Vector3i.ONE

var air: ImageTexture3D

## The baked light for this exact shell, or null if the building has changed
## since (bake again: see tools/bake/README.md).
static func load_for(shell_layout: int) -> BakedLight:
	if not ResourceLoader.exists(PATH):
		return null
	var b := load(PATH) as BakedLight
	if b == null or b.layout != shell_layout:
		push_warning("Baked light is for a different building layout. Falling back to live lamps; see tools/bake/README.md.")
		return null
	return b


## Hand the light grid to every shader that asks for it.
func publish() -> void:
	if air == null:
		var slices: Array[Image] = []
		var bytes := air_cells.x * air_cells.y * 8
		for i in air_cells.z * 6:
			slices.append(Image.create_from_data(air_cells.x, air_cells.y, false, Image.FORMAT_RGBAH, air_data.slice(i * bytes, (i + 1) * bytes)))
		air = ImageTexture3D.new()
		air.create(Image.FORMAT_RGBAH, air_cells.x, air_cells.y, slices.size(), false, slices)
	RenderingServer.global_shader_parameter_set(&"air_light", air)
	RenderingServer.global_shader_parameter_set(&"air_origin", air_origin)
	RenderingServer.global_shader_parameter_set(&"air_size", air_size)
	RenderingServer.global_shader_parameter_set(&"air_cells", Vector3(air_cells))
	RenderingServer.global_shader_parameter_set(&"shell_light", atlas)
	RenderingServer.global_shader_parameter_set(&"shell_lean", lean)
	RenderingServer.global_shader_parameter_set(&"shell_age", age)


## x = daylight, y = through the front door, z = the least light there ever is,
## w = 1 once there is baked light to use.
static func set_levels(day: float, door: float, least: float, on: bool) -> void:
	RenderingServer.global_shader_parameter_set(&"light_levels", Vector4(day, door, least, 1.0 if on else 0.0))
