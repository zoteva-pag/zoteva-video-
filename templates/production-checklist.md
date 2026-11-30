# Production checklist (tick in order)

## A Input analysis
- [ ] inspect_media.py run; warnings read (sample rate, clipping, SNR, long pauses)
- [ ] Script read; language(s) identified; brief filled

## B Product research
- [ ] product-knowledge.md read; "Last verified" acceptable or re-verified on the live site
- [ ] Every on-screen claim/figure mapped to a ✅ row (figures carry a source note)
- [ ] No real customer data in any planned visual

## C Creative direction
- [ ] Concept, tone, arc, format preset chosen; written into scene_plan.creative

## D Audio sync
- [ ] transcribe_audio.py (backend noted) + align_script.py run
- [ ] Guidance acted on (skips / ad-libs / substitutions / not-spoken sentences)

## E Storyboard
- [ ] scene_plan.json complete (type, sentences, anchors, transition, camera, sfx, storyboard)
- [ ] generate_timeline.py: zero unresolved warnings
- [ ] storyboard.md produced (shared for approval if required)

## F Assets
- [ ] Music: generated (mood/bpm/accents) or licensed track + licence saved
- [ ] Blender clips: still inspected, then sequence rendered at timeline fps
- [ ] Captures placed in media/

## G–H Implementation & preview
- [ ] Stills rendered for every aspect; each inspected against QC §Visual
- [ ] Fixes applied and stills re-checked
- [ ] (optional) preview video reviewed for beat timing

## I Final
- [ ] Final renders per aspect with --validate --thumbnail
- [ ] QC verdict PASS or warnings explained; contact sheet inspected
- [ ] Deliverables: MP4s, thumbnails, storyboard.md, QC JSON, project folder archived
