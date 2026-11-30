import {Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {useSceneTiming} from './theme';

// Motion language: calm, precise, editorial. Ease-out for entrances, in-out for camera.
// No bounce/overshoot on UI or type (springs are critically damped).
export const EASE_OUT = Easing.bezier(0.16, 1, 0.3, 1); // expo-like settle
export const EASE_IN_OUT = Easing.bezier(0.65, 0, 0.35, 1);
export const EASE_SOFT = Easing.bezier(0.33, 1, 0.68, 1);

/** Frame relative to the scene's narrative start (negative while the transition plays in). */
export function useSceneFrame() {
  const f = useCurrentFrame();
  const {tf} = useSceneTiming();
  return f - tf;
}

/** Resolve a timing spec: number (frames), "anchor:name", "name" (anchor) or "+12" relative to an anchor-less start. */
export function useAt(spec: number | string | undefined, fallback = 0): number {
  const {anchors, duration} = useSceneTiming();
  if (spec === undefined || spec === null) return fallback;
  if (typeof spec === 'number') return spec;
  if (spec.startsWith('anchor:')) return anchors[spec.slice(7)] ?? fallback;
  if (spec.endsWith('%')) return Math.round((parseFloat(spec) / 100) * duration);
  if (anchors[spec] !== undefined) return anchors[spec];
  const n = Number(spec);
  return Number.isFinite(n) ? n : fallback;
}

export function resolveAt(spec: any, anchors: Record<string, number>, duration: number, fallback = 0): number {
  if (spec === undefined || spec === null) return fallback;
  if (typeof spec === 'number') return spec;
  const s = String(spec);
  if (s.startsWith('anchor:')) return anchors[s.slice(7)] ?? fallback;
  if (s.endsWith('%')) return Math.round((parseFloat(s) / 100) * duration);
  if (anchors[s] !== undefined) return anchors[s];
  const n = Number(s);
  return Number.isFinite(n) ? n : fallback;
}

/** 0..1 progress of an entrance starting at `start` lasting `dur` frames. */
export function prog(frame: number, start: number, dur: number, ease = EASE_OUT) {
  return interpolate(frame, [start, start + dur], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: ease,
  });
}

export function useSpring(start: number, damping = 200, durationInFrames?: number) {
  const f = useSceneFrame();
  const {fps} = useVideoConfig();
  return spring({frame: f - start, fps, config: {damping, mass: 1, stiffness: 120}, durationInFrames});
}

export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
