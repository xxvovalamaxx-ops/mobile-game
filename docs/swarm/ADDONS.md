# Add, never replace (owner, 23 December 2026). Read this after BRIEF.md; it overrides it where they differ.

"The whole purpose of a game ... you can just add it as a feature, as one more stuff to the game."

**The game you are given is finished and stays as it is.** What you make goes on top of it, with a switch.

1. **One line in `Extras.LIST`** (`src/core/extras.gd`): id, name (two or three words), one plain sentence that tells the player what it does, `"at_first": false`.
2. **Ask `Extras.on(&"your_id")` once, at the one place where your work is plugged in.** Keep the rest in a new file of your own. The other path is left word for word as it was.
   A shader asks through a uniform or a global that is neutral when off; it must give the same pixels as before.
3. **With every switch off** the pictures, sounds, rules, triangles, draws and loading time are the same as before you came. Nothing of yours is loaded, made or ticking.
4. It works by day **and** by night (`Night.is_day()`), alone and with every other extra on.
5. Repairs of plain faults (a gap, a flicker, a pop, a crash) are not extras. They just get repaired.
6. Taking something away because yours is nicer is not allowed. If two things cannot share a place, the switch chooses between them.

Pictures: `bash $Q/shots.sh OUT.jpg views 2 "--extras=your_id"` or `"--extras=your_id,night"`; also `all` and `none`.
Tests: add `tests/test_<you>.gd`. `bash $Q/tests.sh` runs with all switches off and must stay at 0 failed; your own test sets up what it needs itself.
Start with `git merge next-version` in your worktree. Budget of a view with everything on: 1.1 million triangles, 450 draws in the full game.

**The PC:** one heavy job at a time, always through `heavy.sh`; it blue-screened once with too much going on. While you wait, write and think.
**No code of `docs/PHASE4.md`.** No AI-made models, textures or sounds.
**What it is for:** it must look and behave as if a real ruin had been lifted out of the real world and put into the phone. A real person, 2 AM, freezing hands, one dying
torch: would this make them hold their breath? If not, leave it out.
