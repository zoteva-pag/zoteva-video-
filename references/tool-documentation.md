# Technology research, comparison & final architecture

Research date: 2026-11-29. Versions verified from npm/PyPI/vendor pages on that date.

## Composition engine
| Option | Strengths | Weaknesses | Verdict |
|---|---|---|---|
| **Remotion 4.0.547** (React) | Frame-exact, data-driven, any CSS/SVG/Canvas/WebGL, real fonts and complex scripts via Chrome (Devanagari shaping correct), Studio for previews, Node API for automation, multi-aspect from one composition | Headless Chrome render speed; **licence: free for individuals and companies ≤3 people; companies of 4+ need a Company License** ("Remotion for Creators" seat $25/mo, or "Automators" $0.01/render, $100/mo min) | **Primary engine** — check Zoteva's headcount and buy the right licence |
| MoviePy 2.x | Simple Python edits | Weak typography/animation, slow, no design system | Not used |
| FFmpeg 6/7 | Encoding, mixing, filters, QC (ebur128, blackdetect, freezedetect, silencedetect) | Not a design tool | **Post-production + QC** |
| DaVinci Resolve scripting | Pro colour/edit | Scripting needs Studio + running GUI; not headless | Optional manual hand-off (ProRes export) |
| Motion Canvas | Code-driven animation | Smaller ecosystem, less suited to data-driven multi-aspect renders | Not used |

## Graphics & motion
| Option | Use here |
|---|---|
| HTML/CSS/SVG in Remotion | All UI recreations, kinetic type, icons (stroke-drawn SVG), transitions |
| Lottie (`@remotion/lottie`, MIT runtime) | Drop-in for designer-made After Effects animations (logo stings) — supported by adding a scene; none required for current scenes |
| Rive | Great for interactive app animations; Remotion integration exists (`@remotion/rive`) — use only if Zoteva already has .riv assets |
| Three.js / WebGL (`@remotion/three`) | Light 3D inside Remotion (e.g. floating document planes). Prefer it over Blender for simple, stylised 3D |
| Blender 5.3 (latest) / 5.2 LTS; tested on 4.0.2 | Physically lit hero shots (library, scales). Headless `blender -b -P`, GPL tool (renders are yours) |
| AI image generation | Only for abstract backgrounds/textures with the user's approved provider; never for UI, logos, people or "product screenshots". Not required by current scenes |
| AI video generation (image→video) | Rejected for product content: cannot guarantee UI fidelity or brand accuracy; could be used for abstract b-roll with explicit approval and licence check |

## Speech & audio
| Option | Nepali | Word timestamps | Cost/licence | Verdict |
|---|---|---|---|---|
| ElevenLabs Scribe (API) | yes — vendor reports the lowest Nepali WER among compared models | yes (word/character) | paid API | **Preferred for Nepali** |
| OpenAI whisper-1 (API) | fair | yes | paid API | English/backup |
| faster-whisper (Whisper large-v3, local) | usable with large-v3 | yes | MIT, free, GPU recommended | **Preferred offline** |
| pocketsphinx 5 (local) | no | yes + forced alignment | BSD, bundled model | **English offline alignment** (tested) |
| Energy/DP aligner (this skill) | yes (language-agnostic) | sentence/phrase exact, words approximate | own code | **Always-available fallback** (tested ±10 ms) |
| Kokoro-82M (TTS, local) | no Nepali voice | n/a | Apache-2.0 | Scratch/test VO only |
| ElevenLabs SFX / TTS | — | — | paid API | Optional bespoke SFX; never replace the user's VO |
| Procedural synth (this skill) | — | — | own code, no third-party rights | **Default SFX + music beds** |

## Final architecture
```
                    ┌──────────── product profile (knowledge.md, brand.json, logo, ui-reference)
inputs ─ inspect ─ transcribe ─ align ─ scene_plan (Claude: creative + storyboard) ─ timeline
                                                         │
               generate_sfx (music, sfx) ─ mix_audio ─────┤
               blender_render (optional 3D PNG seq) ──────┤
                                                         ▼
                         Remotion engine (scenes registry, brand context, camera, transitions,
                          kinetic type, UI recreations, captions) ─ stills ─ preview ─ final
                                                         ▼
                                FFmpeg mux ─ validate_video (automated QC + contact sheet)
```
Why this split: Claude makes the creative decisions in a small JSON plan; deterministic scripts do everything
measurable (timing, mixing, rendering, QC), so videos are reproducible and every number can be re-checked.

## MCP & integrations
- No MCP server is required: everything runs from scripts. Installing this skill does **not** connect Blender,
  Remotion or APIs — they are local programs/keys (see installation.md).
- Useful when available: a browser tool (product research and UI reference captures), a file bridge to the
  user's machine (deliver renders), Google Drive/Notion connectors (brand assets, scripts).
- Blender MCP servers (community) control a running GUI Blender over a socket — good for interactive
  modelling sessions; this pipeline uses headless scripts instead.
- Remotion also offers Lambda/Cloud Run rendering for scale; out of scope until volume requires it.
