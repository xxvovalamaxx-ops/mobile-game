class_name Edition
extends RefCounted
## One source, two games. On a computer everything is drawn at full quality. The light edition, for
## phones, leaves out and simplifies what a small screen does not show. Everything that lowers quality
## asks here first, so with the switch off none of it happens.
##
## On: an export with the feature "mobile", the project setting below, or --light on the command line.

const SETTING := "afterward/light_edition"

static var _light := -1


static func light() -> bool:
	if _light < 0:
		_light = 1 if OS.has_feature("mobile") or bool(ProjectSettings.get_setting(SETTING, false)) or OS.get_cmdline_user_args().has("--light") else 0
	return _light == 1
