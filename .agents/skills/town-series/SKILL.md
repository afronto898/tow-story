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

## 6.7 Action blocking and camera coverage

- For a quick scripted sprint, choose a clear lane, a short line and an explicit camera. Example `[scene=school pose=sprint camera=low zombie=yes] นนท์: เร็วเข้า!` works with the standard and cinema directors. Try follow for a full-body track or push for a reaction. The sprint uses a red sports wardrobe and the selected avatar's head. For other wardrobe or manual joint overrides use the classic rig.
- For a choreographed shot, block in seconds and studs using series.performance. Start with planted foot marks and a centre-of-mass path. Compress on takeoff and impact, put the leg recovery behind the hip, let the shoulders counter-rotate, then add head turns, gaze, blinks and a delayed settle. Match hands and feet across transitions. Match Pose.reach to the intended contact point before parenting a prop to Pose.hand.
- Frame the actor with series.lens.follow or Camera. Leave lead room and keep a stable horizon during locomotion. Reserve impact() for a visible collision. Check floor clearance, hand contact, projected head and prop bounds at frame rate. Render a contact sheet for production work to catch occlusion by set geometry.
- The 60 fps standalone choreography in series.stunt is a working template. Run `python -m unittest series.test_performance` for geometry tests and `python -m series.showreel output/room07` for a user-requested render into a fresh directory. Check quality.json, the 10 shot stills, both streams and the phone encode. The Thai dialogue pipeline remains 24 fps. Do not represent the hand-authored jump and pickup as actions inferred automatically from dialogue.

## 6.8 Offline effects and mixing

The CC0 bank contains 4,290 indexed takes. Run `python -S -m series.soundbank ฝีเท้า` or search for an English effect name before choosing a cue. Audition candidate MP3s with `python -m series.soundbank --player output/listen` in a new folder. Check the source page in the player if needed. The original files outside assets/sfx/cc0 have their own licensing notes.
- Choose effects that match the visible material and action. Use the primary impact at contact, vary repeated footfalls, and keep speech intelligible. Sprint automatically alternates steps in sync with its running cycle.
- Use `sound=กุญแจ+เปิดประตู@0.35` or specific IDs like `sound=fx143263_011`. Offsets are seconds from the start of the beat, including any lead-in. Keep offsets inside the recorded beat. The mixer fades tails cut by the next beat. Leave classic knock, phone and slam cues standalone.
- For a custom 60 fps sequence read `soundbank.samples(id, rate)` or layer a mono stem with `soundbank.layer(track, rate, spec, gain)`. Review sync at the final playback speed.
- Run `python -m unittest series.test_soundbank` to check package integrity, Thai cues, timing and dialogue isolation. Include the CC0 source mapping when exporting the library.
