---
name: town-series
description: Develop Town Story Engine, plan Thai episodic stories, extend the cast and asset library, and check continuity across episodes. Use for Thai series planning and engine improvements.
---

# Town Series

Run from the repository root. Read series/README.md and the current cast. Keep engine changes on a development branch. Preserve the original movie workflow.

## Development and planning
- Default to planning only. Do not generate audio, frames, videos or uploads while developing the skill. Use synthetic arrays for tests.
- Find the latest user-approved state.json for this series. Keep separate continuities separate. Never replace an approved snapshot with a draft.
- Break dialogue into short beats, keeping wording intact. Name the speaker and distinguish an actual location from a location mentioned on the phone. Tag changes with scene and cut. Record questions with mystery and only use resolve after an actual answer. Reuse distinct IDs.
- Maintain character appearance and voice in a cast manifest. Verify asset origin, rig, material, placement and compatible format before adding a model. Do not imply a ledger entry animates a prop.
- Run python -m series SCRIPT NEW_DIR --simulate with --previous STATE when applicable. Review draft.srt, timeline.warnings and both JSON files and flag mismatches, possible subtitle overflow, unavailable sets and unresolved dependencies. Report unresolved mysteries without revealing their answers.
- Run python -m unittest discover -s series -t . after changes. Review the staged diff and avoid committing outputs or credentials.

## Production
Only switch to production when the user requests it. Confirm the approved script, state and voice source from context. Follow series/README.md. Online synthesis transmits dialogue. Check generated shots and audio duration before declaring a build ready. Never publish a clip as part of a skill update.

## Cinematic mode 6.0
Use --cinema --simulate for action narration. Review the route, actor spacing, camera, clues, timing and shot list. For production requested by the user, pass --cinema with the selected audio source. Inspect quality.json, captions, representative frames and dialogue. See series/README.md for supported action vocabulary and limits.

For 6.5 flat-ground runs, leave joint angles automatic to preserve foot planting. For a door interaction choose pose=reach and door=open or close, leaving the reaching elbow automatic. See series/README.md for waist, wrist and ankle overrides. Validate transforms with series.test_kinematics.

For 6.6 use [scene=bedroom camera=pan] for a solo establishing line. Keep scripted cinematic action cameras for stunts. Run series.test_decor after changing set dressing.
