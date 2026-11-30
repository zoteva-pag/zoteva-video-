# Creative direction

The goal is work that looks *directed*: every frame has one idea, one focal point, and a reason
to exist at that moment of the voiceover.

## 1. Build the concept before any scene

Answer in one sentence each (they go into `scene_plan.json → creative`):
- **Concept** — the single metaphor or arc. ("The archive becomes an answer.")
- **Audience & context** — who watches, where, sound on/off, language. Vertical social = sound off → captions.
- **Tone** — 3 adjectives max. Legal products: authoritative, calm, precise. Never hype.
- **Story arc** — tension → turn → proof → promise → action.
- **Visual & motion language**, **colour**, **type**, **music**.

## 2. Format presets

| Format | Length | Shape | Pace (avg scene) | Proof style | Music |
|---|---|---|---|---|---|
| SaaS ad / intro | 15–35 s | hook ≤3 s → 3 proofs → CTA | 3–5 s | UI recreations | `saas` bed |
| Feature demo | 45–90 s | problem → feature walk (1 feature/scene) → trust → CTA | 5–8 s with internal beats | UI interactions synced to VO | `saas`/`calm` |
| Explainer | 60–120 s | question → how it works (diagram/steps) → example → recap | 6–9 s | steps, diagrams, UI | `calm` |
| Cinematic launch | 25–60 s | heritage/tension → reveal (name) → promise triad → sign-off | 4–7 s, long holds | 3D metaphor + 1 UI proof | `cinematic` |
| Brand intro | 20–40 s | values → what we do → who for → name | 4–6 s | type + metaphor | `cinematic`/`calm` |
| Social cut | 6–30 s | hook in first 1.5 s, captions on, 9:16 | 2–4 s | single strongest proof | `saas` |

## 3. Storytelling rules
- **Hook in the first 2 seconds**: a tension line or a striking image, never a logo.
- **One idea per scene**, introduced on the word that names it (use anchors).
- **Proof beats claims**: show the feature doing the thing the VO says, at the moment it is said.
- **Name reveal** after the problem is felt (launch) or immediately (ad ≤20 s).
- **End**: logo + one CTA + URL, held ≥2.5 s after the voice ends (timeline `tail`).
- Bilingual videos: on-screen Nepali should be the product's own verified copy; do not machine-translate
  marketing lines into Nepali. English headlines that mirror the VO can be synced word-by-word.

## 4. Visual hierarchy & composition
- One focal point per frame; secondary info ≤ 60% of its size/contrast.
- Landscape: text column left (≈36% width) + UI right, or centred statement. Portrait: headline top third,
  UI centre, captions lower safe zone (engine reserves it automatically when captions are on).
- Respect title-safe margins (engine: 8.5% sides landscape, 8% portrait; 12–17% top/bottom portrait).
- Minimum on-screen text: 28 px body at 1080p (≥ 36 px portrait); headlines 60–130 px.
- Max ~12 words on screen at once outside UI recreations.

## 5. Colour & light
- Use brand roles, not arbitrary colours: dark stage (navy), light stage (cream/paper), accent (gold),
  primary action (crimson only for CTAs/buttons), success (green).
- Alternate dark/light stages to chapter the story; never alternate every scene.
- Gradients only as the brand uses them (Hello Wokil: the hero radial navy). No rainbow/AI gradients,
  no neon glows, no lens flares on UI.

## 6. Typography
- Display serif for statements (Hello Wokil: Noto Serif Devanagari 600); sans for UI and captions.
- Kinetic type = masked word reveals synced to speech; emphasis by colour (gold on dark / crimson on light),
  not by size jumps. Never animate letter-by-letter Devanagari (conjuncts break) — grapheme-aware typing only.

## 7. Motion
- Ease-out (expo-like) for entrances, ease-in-out for camera; no bounce/overshoot on UI or type.
- Camera: gentle push-ins (≤6% for UI, ≤14% for emphasis). Pans clamp to overscan (engine enforces).
- Transitions communicate: `cut` (energy), `fade/blur` (time/thought), `wipe` (new chapter),
  `slide-up/left` (next item), `paper` (document), `iris` (reveal), `zoom-through` (going deeper).
  Never the same transition 3× in a row (timeline warns).

## 8. Avoid (hard no)
Generic AI aesthetics · random floating particles/orbs · glowing everything · stock footage of handshakes/gavels ·
PowerPoint fly-ins · fake dashboards · unreadable small text · unnecessary 3D · music louder than voice ·
logos on dark backgrounds when the logo needs a light one.

## 9. Studying references
When the user supplies reference videos: run `inspect_media.py`, extract frames
(`ffmpeg -i ref.mp4 -vf fps=1 ref_%03d.jpg`), and note pacing (cuts/min), type scale, colour roles,
transition vocabulary. Borrow principles, never copy shots, music or layouts.
