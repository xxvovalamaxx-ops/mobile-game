class_name Wants
extends RefCounted
## What the one that lives here is short of just now, and so what a thing is worth to it.
##
## Three needs go up and down by themselves with how it lives: it gets hungry walking about, it is hurt when something
## has hurt it, and it is bored until its hands find something they do not know. What each kind makes of light, of sound
## and of soft things for its nest is in its genes (hunter_genes.gd). Of the things it knows only what they are made of
## and what they are for (items.gd), so nothing here names one: a new thing or a new creature needs no line in this file.

const HUNGRY_AWAKE := 1.0 / 560.0       # a second: from full to starving in about nine minutes on its feet
const HUNGRY_ASLEEP := 1.0 / 2400.0
const HEALS := 1.0 / 320.0
const BORED := 1.0 / 260.0
const STUN_HURTS := 0.5
const GLASS_HURTS := 0.05               # a second of walking on it with bare feet
const SOFT: Array[StringName] = [&"cloth"]
const PRICE := 0.38                     # what makes it let go of somebody, on a day like any other

var hunger := 0.4               # each 0..1
var pain := 0.0
var bored := 0.3
var took: Dictionary = {}       # item -> how often it has had one
var paid := 0                   # how often it let you go for something

var _was := 0


func _init(dice: RandomNumberGenerator) -> void:
	hunger = dice.randf_range(0.2, 0.8)
	bored = dice.randf_range(0.0, 0.7)


## A while of its life has gone by.
func live(h: Hunter, delta: float) -> void:
	var asleep := h.state == Hunter.State.DORMANT
	hunger = minf(1.0, hunger + delta * (HUNGRY_ASLEEP if asleep else HUNGRY_AWAKE))
	bored = minf(1.0, bored + delta * (0.0 if asleep else BORED))
	pain = maxf(0.0, pain - delta * HEALS)
	if h.state == Hunter.State.STUNNED and _was != h.state:
		pain = minf(1.0, pain + STUN_HURTS)
	if h._moving and Game.building != null and Game.building.surface_at(h.global_position) == &"glass":
		pain = minf(1.0, pain + delta * GLASS_HURTS)
	_was = h.state


## How much it would give for something it does not know: those that keep to their nest are the less curious ones.
func curiosity(genes: HunterGenes) -> float:
	return clampf(lerpf(0.75, 0.2, genes.territorial) + 0.3 * bored, 0.0, 1.0)


## What this thing is worth to it now. 0 is a stone; PRICE and more is a good day.
func worth(id: StringName, genes: HunterGenes) -> float:
	var d := Items.def(id)
	var made: StringName = d.get("material", &"wood")
	var soft := 1.0 if SOFT.has(made) else 0.0
	var new := 1.0 / (1.0 + 1.2 * float(took.get(id, 0)))
	var eats := 1.0 if Items.has_tag(id, &"food") else (0.55 if Items.has_tag(id, &"drink") else 0.0)
	var mends := 1.0 if Items.has_tag(id, &"medical") else 0.35 * soft
	# Shaken, it says what it is made of; held up, it shines or it does not.
	var rings := float(Items.IMPACT_LOUDNESS.get(made, 30.0)) / 50.0 * minf(genes.hearing, 1.0)
	var shines := (1.0 if Items.has_tag(id, &"powered") or Items.has_tag(id, &"light") else (0.35 if made == &"glass" else 0.0)) * maxf(genes.light_reaction, 0.0)
	return hunger * eats * genes.appetite + pain * mends + 0.45 * genes.territorial * soft * new + curiosity(genes) * new * clampf(0.8 * rings + shines, 0.0, 1.0)


## What it asks for letting go. More when it is furious, and a little more each time you have paid.
func price(h: Hunter) -> float:
	return (PRICE + 0.05 * minf(paid, 5.0)) * h.genes.greed + (0.18 if h.enraged > 0.0 else 0.0)


## So many nights have gone by: what it had before is half forgotten, and it has nothing to do again. What they did to its
## stomach and its wounds is in its record (neighbours.gd).
func sleep_on_it(nights: int) -> void:
	var left := pow(0.8, nights)
	paid = int(paid * left)
	for id: StringName in took.keys():
		took[id] = int(float(took[id]) * left + 0.5)
		if took[id] == 0:
			took.erase(id)
	bored = lerpf(1.0, bored, left)


## It has it now.
func have(id: StringName) -> void:
	if Items.has_tag(id, &"food") or Items.has_tag(id, &"drink"):
		hunger = maxf(0.0, hunger - (0.55 if Items.has_tag(id, &"food") else 0.25))
	if Items.has_tag(id, &"medical") or SOFT.has(Items.def(id).get("material", &"")):
		pain = maxf(0.0, pain - (0.6 if Items.has_tag(id, &"medical") else 0.2))
	if not took.has(id):
		bored = 0.0
	took[id] = int(took.get(id, 0)) + 1


## The best of them for it, and "" if there is nothing.
func best(ids: Array[StringName], genes: HunterGenes) -> StringName:
	var out: StringName = &""
	var most := -INF
	for id in ids:
		var w := worth(id, genes)
		if w > most:
			most = w
			out = id
	return out


func to_save() -> Dictionary:
	return {"hunger": hunger, "pain": pain, "bored": bored, "took": took.duplicate(), "paid": paid}


func from_save(d: Dictionary) -> void:
	hunger = clampf(SaveFile.field(d, "hunger", hunger), 0.0, 1.0)
	pain = clampf(SaveFile.field(d, "pain", pain), 0.0, 1.0)
	bored = clampf(SaveFile.field(d, "bored", bored), 0.0, 1.0)
	paid = maxi(SaveFile.field(d, "paid", 0), 0)
	took.clear()
	var had: Dictionary = SaveFile.field(d, "took", {})
	for id: Variant in had:
		if (id is StringName or id is String) and Items.DB.has(StringName(id)):
			took[StringName(id)] = SaveFile.field(had, id, 1)
