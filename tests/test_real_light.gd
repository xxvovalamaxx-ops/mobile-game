extends RefCounted
## Checks for the extra "heavens" as far as it is the lead's: the eye, the mixing of the traced light, the walls the sun meets.
## With `--extras=heavens` the whole run plays under it. Called by run_tests.gd (`t`).


func run(t: Node) -> void:
	print("\n== the real sun and moon")
	var was := [Eye.open, Eye.rods]
	Eye.settle(1.0)
	var day := Eye.open
	Eye.settle(1e-6)
	var night := Eye.open
	t.check(night > day * 1000.0 and night * 1e-6 < day * 0.1, "the eye opens a thousandfold at night, and night is still darker than day", "%.2f, %.0f" % [day, night])
	Eye.adapt(1.0, 1.0)
	var shut := Eye.open
	Eye.settle(1.0)
	Eye.adapt(1e-6, 1.0)
	t.check(night / shut > 2.5 and Eye.open / day < 2.5, "it closes in a second and takes far longer to open", "%.1f, %.2f" % [night / shut, Eye.open / day])
	Eye.open = was[0]
	Eye.rods = was[1]
	t.check(t.main.real_light != null if Heavens.on else t.main.real_light == null and is_instance_valid(t.main._sun), "the real light runs with the extra, and only then")
	var light := HeavensLight.load_for(t.b.shell_layout())
	if light == null:
		t.check(false, "the sky was traced for this very building (tools/bake/heavens_all.sh)")
		return
	var worst := 0.0
	var most := 0
	var last := PackedFloat32Array()
	var jump := 0.0
	for i in 200:
		var bearing := 95.0 + 170.0 * i / 199.0
		var parts := light.weigh(PackedVector3Array([Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]), Vector3.ZERO,
				[[Heavens.of_compass(bearing, 0.5 * sin(PI * i / 199.0)), Vector3.ONE]])
		var whole := PackedFloat32Array()
		whole.resize(light.ways.size())
		var sum := 0.0
		for k in range(6, parts.size() / 4):
			sum += parts[k * 4]
			whole[int(parts[k * 4 + 3]) - 6] = parts[k * 4]
		worst = maxf(worst, absf(sum - 1.0))
		most = maxi(most, parts.size() / 4)
		if not last.is_empty():
			for k in whole.size():
				jump = maxf(jump, absf(whole[k] - last[k]))
		last = whole
	t.check(worst < 0.001 and most * 2 - 6 <= HeavensLight.MOST, "a sun anywhere on its path is shared among the traced ones and stays one sun", "%.4f off, %d parts" % [worst, most])
	t.check(jump < 0.06, "and moves on without a jump", "%.3f" % jump)
	var even := light.weigh(PackedVector3Array([Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE]), Vector3.ONE * 0.1, [])
	var lobby := light.seen_at(Vector3(4.5, 1.6, 11.0), even)
	var store := light.seen_at(Vector3(13.0, 1.6, 1.8), even)
	t.check(lobby > store * 4.0 and lobby < 0.6, "under the skylight it is far brighter than in the storeroom", "%.4f, %.5f" % [lobby, store])
