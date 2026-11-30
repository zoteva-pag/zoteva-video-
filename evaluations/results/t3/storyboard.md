# Storyboard — Test 3 — Cinematic product launch

## Creative direction

- **Concept:** The archive becomes an answer. Weight -> light -> clarity.
- **Audience:** Nepali legal profession; launch film for social and events.
- **Tone:** Cinematic, restrained, assured. Slower cadence, more air.
- **Visual Language:** 3D for the two moments that need physical weight (the library, the scales); 2D brand system for product truth.
- **Motion Language:** Slow dollies and orbits; long holds; masked type; iris reveal for the name.
- **Color:** Warm library pools against navy; gold metal; cream reveal.
- **Typography:** Large serif, few words per frame.
- **Music:** Original procedural cinematic bed (D minor, slow swells), impact on the name.
- **Story Arc:** Heritage (volumes) -> burden (hours) -> turn (answers) -> reveal (name) -> promise (search, draft, decide) -> sign-off.

**Duration:** 35.30s · **FPS:** 30 · **Scenes:** 7 · **Alignment:** asr · **Voice offset:** 1.0s

## Scenes

### 1. library  `00:00.000 → 00:05.867`  (5.87s)

| Field | Detail |
|---|---|
| Voiceover | “For decades, Nepal's law has lived in volumes.” |
| Visual | 3D: a dim aisle of bound law volumes, gold bands catching warm pools of light. |
| Animation | Slow dolly down the aisle; English words reveal on the voice. |
| Camera | Dolly forward 3.2 m, shallow depth of field |
| Assets | blender/scenes/law_library.py |
| Sound effects | riser @ 00:01.000 (-26 dB) |
| Transition in | cut (0 f) |
| Technology | Blender (EEVEE) -> PNG sequence -> Remotion |
| Sync anchors | — |

### 2. weight  `00:05.867 → 00:10.967`  (5.10s)

| Field | Detail |
|---|---|
| Voiceover | “Thousands of judgments. Countless hours.” |
| Visual | Pure type on navy. |
| Animation | Two lines land word-by-word on the voice. |
| Camera | Slow push-in |
| Assets | — |
| Sound effects | impact @ 00:08.967 (-24 dB) |
| Transition in | blur (14 f) |
| Technology | Remotion |
| Sync anchors | hours @ +3.10s |

### 3. answers  `00:10.967 → 00:14.000`  (3.03s)

| Field | Detail |
|---|---|
| Voiceover | “Now, that knowledge answers you.” |
| Visual | The public precedent-search widget: query types, real NKP results return with highlights. |
| Animation | Typing, results cascade on 'answers'. |
| Camera | Push in |
| Assets | UI recreation: site precedent search |
| Sound effects | typing @ 00:11.167 (-24 dB); whoosh_soft @ 00:12.500 (-22 dB) |
| Transition in | zoom-through (16 f) |
| Technology | Remotion |
| Sync anchors | answers @ +1.53s |

### 4. reveal  `00:14.000 → 00:20.800`  (6.80s)

| Field | Detail |
|---|---|
| Voiceover | “Introducing Hello Wokil. Legal AI, built for Nepal.” |
| Visual | Name reveal on cream: logo + the site's positioning line. |
| Animation | Iris opens from navy to cream; logo settles; tagline rises. |
| Camera | Slow pull-out |
| Assets | Logo |
| Sound effects | swell @ 00:12.500 (-18 dB); impact @ 00:13.700 (-16 dB) |
| Transition in | iris (18 f) |
| Technology | Remotion |
| Sync anchors | name @ +1.57s |

### 5. promise  `00:20.800 → 00:25.467`  (4.67s)

| Field | Detail |
|---|---|
| Voiceover | “Search in minutes. Draft with sources.” |
| Visual | Two promise cards on navy, Nepali sub-lines from the site. |
| Animation | Cards rise on each phrase; icons draw. |
| Camera | Locked |
| Assets | Line icons |
| Sound effects | pop @ 00:21.100 (-22 dB); pop @ 00:23.300 (-22 dB) |
| Transition in | slide-up (16 f) |
| Technology | Remotion |
| Sync anchors | search @ +0.30s, draft @ +2.50s |

### 6. decide  `00:25.467 → 00:28.067`  (2.60s)

| Field | Detail |
|---|---|
| Voiceover | “Decide for yourself.” |
| Visual | 3D gold scales of justice; the imbalanced beam settles level. |
| Animation | Damped settle lands as the line completes. |
| Camera | Slow orbit |
| Assets | blender/scenes/scales_of_justice.py |
| Sound effects | chime @ 00:27.067 (-24 dB) |
| Transition in | fade (14 f) |
| Technology | Blender (EEVEE) -> PNG sequence -> Remotion |
| Sync anchors | — |

### 7. signoff  `00:28.067 → 00:35.300`  (7.23s)

| Field | Detail |
|---|---|
| Voiceover | “Hello Wokil, by Zoteva.” |
| Visual | Final card with CTA and maker. |
| Animation | Gold wipe; CTA and byline rise. |
| Camera | Very slow push |
| Assets | Logo |
| Sound effects | confirm @ 00:28.767 (-22 dB) |
| Transition in | wipe (18 f) |
| Technology | Remotion |
| Sync anchors | z @ +1.80s |

## Pre-render checks

- ✅ Pacing, coverage and transition variety checks passed.
- Scene types used: BlenderClip, Statement, SearchDemo, EndCard, TrustPillars
- Transitions: blur×1, zoom-through×1, iris×1, slide-up×1, fade×1, wipe×1
