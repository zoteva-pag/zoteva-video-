# Motion design & scene catalogue

All scenes are React components in `remotion/src/scenes/`, registered in `registry.ts`, and fully
driven by `props` in `scene_plan.json`. Sizes are in "u" (1u = 1px at 1080 short side), so every
scene adapts to 16:9, 9:16, 1:1 and 4:5.

## Timing primitives available in every scene
- `anchors`: phrase → frame (relative to the scene's narrative start). Any `at`/`*At` prop accepts a
  frame number, an anchor name, `"anchor:name"`, or a percentage `"60%"`.
- `words`: the scene's spoken words with frames → `KineticText sync="voice"`.
- `camera`: preset (`static`, `push-in`, `push-in-strong`, `pull-out`, `drift-left`, `drift-up`) or keyframes
  `[{"at":0,"scale":1},{"at":"results","scale":1.08,"x":0.03,"y":0.02}]` (clamped so edges never show).
- `transition` (incoming): `cut fade blur slide-up slide-left paper wipe iris zoom-through`.
- `theme`: `dark` (brand navy stage) / `light` (cream) / `cream` (sand).

## Core scenes (any product)
| Type | Use for | Key props |
|---|---|---|
| `KineticHeadline` | hooks, statements, chapter titles | `kicker`, `lines[{text,emphasis[],size,at}]`, `sync`, `sub`, `subAt`, `align`, `underline`, `theme` |
| `Statement` | centred value line | same as KineticHeadline (centred) |
| `StatsCounter` | verified figures | `stats[{value,label,at,suffix}]`, `numerals deva|latin`, `range{from,to}`, `note` (source!) |
| `TrustPillars` | principles, triads | `items[{icon,title,body,at}]`, `theme` |
| `ArchiveShelf` | archive/heritage metaphor (2D) | `lines`, `label`, `yearFrom/To`, `counterLabel/To/At` |
| `VideoClip` | real app footage (capture_app.py) | `src`, `url`, `sync{mark,at}`, `startFrom`, `playbackRate`, `callouts[{x,y,w,h,label,at,until}]` (dims the rest), `blurs[]`, `frame browser|none|full`, `kicker`, `lines` — holds first/last frame automatically |
| `Screenshot` | real captures with callouts | `src`, `callouts[{x,y,w,h,label,at}]`, `caption` |
| `BlenderClip` | 3D PNG sequences | `dir`, `frames`, `fps`, `overlay{lines,position,sync}` |
| `EndCard` | logo, tagline, CTA | `tagline`, `cta`, `ctaAt`, `url`, `byline` |
Icons (`icon`): shield, lock, check, user, approve, search, scale, doc, calendar, mic, clip, book, word, clock.

## Hello Wokil UI recreations (`scenes/hellowokil.tsx`)
Built from the public site's own widgets; default data is verbatim public sample data.
| Type | Recreates | Beats (props) |
|---|---|---|
| `SearchDemo` | homepage precedent search widget | `query`, `typeAt`, `resultsAt`, `selectAt`, `results[]`, `count`, `examples` |
| `CaseInput` | drafting demo step 1 (case in your own words) | `quote`, `typeAt`, `chips[{icon,text,at}]`, `sendAt` |
| `NitiProgress` | drafting demo step 2 (Niti AI checklist) | `items[{text,at}]`, `doneAt`, `activeStep` |
| `DraftReview` | drafting demo step 3 (plaint, empty unknown field, approve, Word export) | `rows[]`, `emptyAt`, `approveAt`, `exportAt` (set 99999 to hide) |
| `HearingDesk` | "मुद्दा" tab sample hearing desk (fictional numbers, labelled) | `days[]`, `cases[{no,court,status,at}]` |
Optional `kicker` + `lines` on each add a VO-synced headline column.

## Adding a scene (product-specific UI or new idea)
1. Study the real screen (capture → `products/<p>/ui-reference/`).
2. Create the component in `scenes/<product>.tsx`; use `useSceneFrame()`, `useLayout()`, `useBrand()`,
   `prog()`, `resolveAt()`; wrap content in `<Backdrop/>` + `<Content>` (caption-safe).
3. Register in `registry.ts`; document props here; render stills in 16:9 and 9:16 before using it.

## Motion rules (engine defaults)
- Entrances 14–26 frames, expo ease-out; staggers 3–10 frames; nothing bounces.
- Typing: grapheme-safe (`Intl.Segmenter`), 9–22 chars/s; caret blinks at 2 Hz.
- UI beats land exactly on anchors: the viewer hears it and sees it in the same frame.
- One moving focal element at a time; background motion ≤ 3% drift.
- Count-ups ~50 frames ease-out; always show the source note when numbers are exact.
