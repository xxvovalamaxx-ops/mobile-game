class_name FreeShatter
extends Shatter
## Broken glass that was never an item (a jar off a shelf), broken china, and glass on the upper floor,
## which crunches there as it does below.

var _plain := false          # without what an item's own glass held: lid, label, fruit
var _china := false


## Break a thing nobody could put in a pack, cut like the item `like`.
static func plain(like: StringName, from: Transform3D, velocity: Vector3, change: Vector3, china: bool = false) -> void:
	var s := Shatter.burst(like, from, velocity, change) as FreeShatter
	if s != null:            # it joins the building after this step, so there is time to say so
		s._plain = true
		s._china = china


func _ready() -> void:
	if not _plain:
		super()
		return
	# The glass comes first in the list of pieces, so their numbers stay what they were.
	var shape: StringName = Items.def(item_id).get("shape", &"bottle")
	var all := Shatter.cut(shape)
	Shatter._cut[shape] = all.filter(func(p: Dictionary) -> bool: return p.kind == &"glass")
	super()
	Shatter._cut[shape] = all
	if _china:
		_whiten(self)


func _crumble(spot: Vector3, def: Dictionary) -> void:
	super(spot, def)
	var b := Game.building as FreeBuilding
	if b != null and absf(spot.y - Building.UP) < 0.4:
		b.glass_upstairs.append(Rect2(spot.x - 0.75, spot.z - 0.75, 1.5, 1.5))


func _lay() -> void:
	super()
	if _china:
		_whiten(self)


static func _whiten(node: Node) -> void:
	for mi: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mi.material_override = Mats.flat(Color(0.42, 0.40, 0.34), 0.35)


func to_save() -> Dictionary:
	var d := super()
	if _plain:
		d["plain"] = true
		d["china"] = _china
	return d


func from_save(d: Dictionary) -> void:
	super(d)
	_plain = SaveFile.field(d, "plain", false)
	_china = SaveFile.field(d, "china", false)
