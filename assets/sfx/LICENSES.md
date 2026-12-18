# Sound effect sources

- `step_*`, `hit_*`, `punch*`, `metal*`, `wood_knock`, `plate`, `cloth`, `door_*`, `ui_*`: Kenney "Impact Sounds", "RPG Audio", "Interface Sounds" (kenney.nl), CC0 1.0 public domain.
- `bodyfall_*`, `whoosh_*`, `bird_*`, `fire_alarm`, `bus_pass`, `amb_*`: BigSoundBank.com (Joseph Sardin), royalty-free, free for commercial use. Do not resell the raw sounds.

Rebuild with `python bounce/tools/build_sfx_lib.py <kenney_extract_dir> <bigsoundbank_mp3_dir>`.

## Offline extension in cc0/

The four bank archives contain 4,290 MP3 edits from 123 submissions marked CC0 on OpenGameArt. The original uploads are listed by slug under `sources` in [catalog.json](cc0/catalog.json). Each clip records a source slug, title, duration, group and archive. Its source page is `https://opengameart.org/content/{slug}`. The player links to these pages. The audio edits are mono, resampled to 44.1 kHz, trimmed and level-adjusted. These edits are also offered under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

The extension is separate from the existing Kenney and BigSoundBank WAV collection. Its CC0 label applies only to this extension. Use the player or the CLI described in series/README.md to access the new files.
