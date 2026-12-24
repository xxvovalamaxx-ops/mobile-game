class_name TorchCells
extends Resource
## The building's air in cells, and what light meets in each: made by tools/bake/torch_cells.py, used by TorchAir.

const PATH := "res://assets/baked/torch_cells.res"

@export var layout := 0
@export var cells := Vector3i.ONE
@export var origin := Vector3.ZERO
@export var size := 0.25
@export var air := PackedByteArray()           ## Per cell: how much gets through along x, y, z; a = the air is open.
@export var tints := PackedByteArray()         ## Per way and cell: the colour of what stands there, rgb.
