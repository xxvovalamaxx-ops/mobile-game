class_name HunterGenes
extends Resource
## Behaviour genes. A creature is one of a few base bodies plus these numbers,
## so new variants are data, not new code.

@export var hearing := 1.0          ## >1 hears quieter things
@export var smell := 1.0            ## >1 follows older tracks, 0 none at all (the extra `tracks`)
@export var persistence := 1.0      ## how long it keeps searching
@export var territorial := 0.6      ## 0 roams anywhere .. 1 keeps close to its nest
@export var speed := 1.0
@export var light_reaction := 0.0   ## -1 flees light, 0 blind, +1 drawn to light
@export var ambusher := 0.0         ## chance to go still and wait instead of searching
@export var door_patience := 2.0    ## seconds it takes to work a closed door open
# What only its arms, its stomach and its nerves know. 1 is ordinary; the record it has (neighbours.gd) moves them.
@export var strength := 1.0         ## how hard it pushes, against a door and whatever holds it
@export var appetite := 1.0         ## what something to eat is worth to it
@export var startle := 1.0          ## how easily a noise takes its mind off what it has in its hand
@export var greed := 1.0            ## what it asks for letting somebody go


## Hunter #1: blind, hunts by sound alone, keeps to its building.
static func sound_hunter() -> HunterGenes:
	var g := HunterGenes.new()
	g.hearing = 1.0
	g.persistence = 1.0
	g.territorial = 0.6
	g.light_reaction = 0.0
	return g


## The lodger (lodger.gd): it hears next to nothing, smells nothing, and light is all it goes by.
static func keeper() -> HunterGenes:
	var g := HunterGenes.new()
	g.hearing = 0.1
	g.smell = 0.0
	g.territorial = 1.0
	g.light_reaction = 1.0
	g.door_patience = 0.9
	return g


## Hunter #2, the night nurse: sees light, hardly hears, goes anywhere, and is patient.
static func light_hunter() -> HunterGenes:
	var g := HunterGenes.new()
	g.hearing = 0.35
	g.smell = 0.0
	g.persistence = 1.25
	g.territorial = 0.2
	g.speed = 0.92
	g.light_reaction = 1.0
	g.door_patience = 1.4
	return g
