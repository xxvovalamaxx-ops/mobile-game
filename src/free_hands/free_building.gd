class_name FreeBuilding
extends Building
## The same building, in which the crates and the kitchen's crockery are things of their own.

const CRATE := "wooden_crate_01"
const CRATE_KG := 9.0
const SACK_SOFT := 0.7

## What a hand can lift of the kitchen's ware: [material, kilograms, name, round]. The rest is fixed, or too big to be ware.
const WARE := {
	"cup": [&"china", 0.2, "Cup", true], "bowl": [&"china", 0.4, "Bowl", true], "plate": [&"china", 0.45, "Plate", true], "plates": [&"china", 1.5, "Plates", true],
	"shard": [&"china", 0.06, "Piece of a plate", false], "jar_dark": [&"glass", 0.5, "Jar", true], "jar_green": [&"glass", 0.45, "Jar", true], "jar_amber": [&"glass", 0.4, "Jar", true],
	"tin_tea": [&"metal", 0.25, "Tea tin", false], "tin_sugar": [&"metal", 0.4, "Sugar tin", false], "tin_salt": [&"metal", 0.45, "Salt tin", true],
	"fork": [&"metal", 0.04, "Fork", false], "knife": [&"metal", 0.06, "Knife", false], "kettle": [&"metal", 0.9, "Kettle", false],
	"candles": [&"organic", 0.12, "Candle ends", false], "towel": [&"cloth", 0.25, "Towel", false], "carton_low": [&"card", 0.4, "Carton", false],
}

var stills: Dictionary = {}               # draw zone -> Still: small things nothing has touched yet
var glass_upstairs: Array[Rect2] = []     # where glass broke on the upper floor


func assemble() -> void:
	super()
	Still.flush(self)


## Two crates in the corridor stand there as if somebody had put them there: so they can be taken away.
func _model(model: String, pos: Vector3, yaw: float = 0.0, solid: bool = true, only: String = "", height: float = 0.0, nav: bool = true, layers: int = 1) -> Node3D:
	if model == CRATE and solid:
		var crate := _loose(model, pos + Vector3.UP * (0.005 if pos.y > 0.1 else 0.0), yaw, &"wood", CRATE_KG, false)
		crate.display_name = "Crate"
		return crate
	var out := super(model, pos, yaw, solid, only, height, nav, layers)
	if model == "trashbag":
		Matter.pad(out, SACK_SOFT)
	return out


func small_thing(id: String, xf: Transform3D, shadow: bool) -> bool:
	if not WARE.has(id):
		return false
	var w: Array = WARE[id]
	Still.add(self, DressKitchen.piece("kitchenware/ware", id), Mats.get_mat(&"kit_ware"), xf, w[0], w[1], w[2], w[3], shadow)
	return true


func surface_at(pos: Vector3) -> StringName:
	if pos.y > UP - 0.6:
		for r in glass_upstairs:
			if r.has_point(Vector2(pos.x, pos.z)):
				return &"glass"
	return super(pos)
