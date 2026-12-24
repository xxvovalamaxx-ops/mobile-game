# The paper version

Open `index.html` in a browser and play. No server, no install.

- `lives.js` makes the people, then their things.
- `street.js` is the house and its rules. Every event stores what caused it, so any mark can be traced back.
- `house.js` draws it. `play.js` is the page.

This is a test of the rules, not of the game. It has no walls, no light and almost no sound.

## Check the numbers yourself
Run from `tests/` with Node, about a minute at most each:

| Command | What it measures |
|---|---|
| `node loop.js saver` | Lit windows, people lost, bedroom visits over 20 nights (also `sleeper`, `ordinary`, `careless`, `unsure`, `slow`) |
| `node pair.js` | Same house, same luck, one act changed: does the rest of the house differ? |
| `node thin.js ordinary` | How many marks a morning holds, how often nothing happened |
| `node use.js` | How often each thing you do leaves a mark. It only counts causes, so trust `pair.js` more |
| `node fly.js` | Prints chains nobody wrote |
| `node blind.js`, `node blind2.js` | Make the lists for the "real home or shuffled?" test, in `out/` |
