# The sky's data

`assets/baked/sky/air.res` is made once, offline, from these (all paths of results are up to you, `DIR` below):

1. `python tools/sky/air.py DIR all`: the physics of the air, about four minutes, in parts that keep their results.
2. `python tools/sky/pack.py DIR BIN/air.bin` (from inside `tools/sky`): five lobes, beams, the table of the sky.
3. `python -I tools/sky/stars.py vb.tsv BIN`: the stars. `vb.tsv` comes from Wikidata (CC0) with this query, for example at https://qlever.dev/wikidata:

   ```
   PREFIX p: <http://www.wikidata.org/prop/>  PREFIX ps: <http://www.wikidata.org/prop/statement/>  PREFIX pq: <http://www.wikidata.org/prop/qualifier/>
   PREFIX wd: <http://www.wikidata.org/entity/>  PREFIX wdt: <http://www.wikidata.org/prop/direct/>
   SELECT ?s ?v ?band ?ra ?dec WHERE { VALUES ?band { wd:Q4892529 wd:Q6746395 } ?s p:P1215 ?m . ?m ps:P1215 ?v . ?m pq:P1227 ?band .
     ?s wdt:P6257 ?ra . ?s wdt:P6258 ?dec . FILTER(?v < 8.6) }
   ```
   Entity addresses cut down to their Q numbers.
4. `python tools/sky/moon.py clementine.png BIN`: the moon's face from the USGS map server (public domain):
   `https://planetarymaps.usgs.gov/cgi-bin/mapserv?map=/maps/earth/moon_simp_cyl.map&SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&STYLES=&SRS=EPSG:4326&FORMAT=image/png&LAYERS=uv_v2&BBOX=-180,-90,180,90&WIDTH=2048&HEIGHT=1024`
5. `python tools/sky/clouds.py BIN`: the pattern the clouds are cut from.
6. `godot --headless --path . -s res://tools/sky/build.gd -- BIN`: all of it into one file.

`stand.py` prints when the moon rises on every day of October 2126 (why the story begins on the 5th). `tests/x_bench_sky.tscn` shows the sky alone.
