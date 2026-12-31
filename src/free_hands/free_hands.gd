class_name FreeHands
extends RefCounted
## The extra "Free hands": whatever is loose can be lifted, stacked, wedged and set against a door, and
## the one who stayed has to push. matter.gd has the rules, carry.gd the hands.
##
## This is the only place where it is plugged in: Extras.choose calls it once per start, and only
## with the switch on. Each of these extends one of the game's own classes and leaves it as it is.

static func plug_in() -> void:
	Extras.stand_in(Loose, FreeLoose)
	Extras.stand_in(Draggable, FreeDoor)
	Extras.stand_in(Thrown, FreeThrown)
	Extras.stand_in(Shatter, FreeShatter)
	Extras.stand_in(Building, FreeBuilding)
	Extras.stand_in(Player, FreePlayer)
	Extras.stand_in(HeldTorch, FreeHand)
	Extras.stand_in(Hud, FreeHud)
	Extras.stand_in(SaveGame, FreeSave)
	Extras.stand_in(Hunter, FreeHunter)
	Extras.stand_in(Nurse, FreeNurse)
