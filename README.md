# Zoteva Video Studio — Claude Agent Skill

Give Claude three things — **product info, a script, a voice recording** — and it produces a
professional, audio-synchronised product video in 16:9, 9:16, 1:1 and 4:5, with storyboard,
original music/SFX, optional 3D shots, and an automated QC report.

Built for **Hello Wokil** (Zoteva AI's legal platform for Nepal) and structured so any other Zoteva
product can be added as a profile in `products/`.

## What's inside
```
zoteva-video-studio/
├── SKILL.md                     main workflow (phases A–I) — what Claude follows
├── references/                  loaded on demand (progressive disclosure)
│   creative-direction · audio-analysis · motion-design · video-production
│   blender-workflow · sound-design · quality-control · tool-documentation · installation
├── scripts/                     working automation (Python)
│   inspect_media · transcribe_audio · align_script · generate_timeline · generate_storyboard
│   generate_sfx · mix_audio · blender_render · render_video · validate_video · synth_voice
├── remotion/                    the React/Remotion video engine (scenes, camera, transitions, captions)
├── blender/                     headless procedural 3D scenes (law_library, scales_of_justice) + lib
├── products/
│   ├── hello-wokil/             product-knowledge.md · brand.json · logo.png · ui-reference/
│   └── _template/               start here for another Zoteva product
├── assets/sfx/                  original, licence-free sound effects (regenerable)
├── templates/                   brief · storyboard · checklist · scene-plan example
└── evaluations/                 3 production tests + audio-sync test, results and QC reports
```

## Install
1. Unzip to `~/.claude/skills/zoteva-video-studio/` (Claude Code) or upload the ZIP as a skill in Claude.
2. `pip install numpy scipy soundfile pillow rapidfuzz pocketsphinx` · install FFmpeg and Node 18+.
3. `cd zoteva-video-studio/remotion && npm install`
4. Optional: Blender 4.2+ (3D), `ELEVENLABS_API_KEY` (best Nepali transcription), `OPENAI_API_KEY`,
   `pip install faster-whisper` (local Whisper). Details: `references/installation.md`.
5. Licensing: Remotion is free for individuals/companies ≤3 people; larger companies need a Remotion Company License.

## Use
Ask Claude, e.g.: *"Make a 30-second Hello Wokil ad from voice.wav and script.txt, 16:9 and 9:16."*
Claude follows SKILL.md: inspect → research check → creative direction → align audio → storyboard →
assets → stills review → final render → QC.

Manual run of the same pipeline:
```
S=path/to/zoteva-video-studio/scripts; cd my-project   # contains voice.wav, script.txt
python3 $S/inspect_media.py voice.wav
python3 $S/transcribe_audio.py voice.wav --lang ne --script script.txt --out words.json
python3 $S/align_script.py --audio voice.wav --script script.txt --words words.json --out alignment.json
# write scene_plan.json (see templates/scene-plan.example.json)
python3 $S/generate_timeline.py --plan scene_plan.json --alignment alignment.json --out timeline.json
python3 $S/generate_storyboard.py --plan scene_plan.json --timeline timeline.json --out storyboard.md
python3 $S/generate_sfx.py music --mood saas --duration <timeline seconds> --out music.wav
python3 $S/render_video.py . --mode stills --aspect 16:9
python3 $S/render_video.py . --mode final --aspect 16:9 9:16 --validate --thumbnail
```

## Honest limits
- Nepali word-level timing needs an ASR key (ElevenLabs recommended); without one, sentence/phrase timing is
  exact (tested ±10 ms) and word timing inside sentences is approximate.
- UI scenes are recreations of real public screens; for features without a public screen, supply a real
  screen recording from a demo account (`Screenshot`/clip scenes) rather than inventing UI.
- The bundled logo was extracted from the website PNG (376×176); supply the master logo for 4K/large use.
- Generated music is original and safe to use but simple; use a licensed track for flagship campaigns.
