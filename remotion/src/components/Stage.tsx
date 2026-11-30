import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {EASE_IN_OUT, EASE_OUT, resolveAt} from '../lib/motion';
import {useBrand, useLayout, useSceneTiming} from '../lib/theme';

/** Scene background. dark = the site's hero navy (same gradient recipe); light = cream paper. */
export const Backdrop: React.FC<{theme?: string; grid?: boolean}> = ({theme = 'dark', grid = true}) => {
  const b = useBrand();
  const f = useCurrentFrame();
  const {u} = useLayout();
  const c = b.colors;
  if (theme === 'light' || theme === 'cream') {
    return (
      <AbsoluteFill style={{background: theme === 'light' ? c.cream : c.sand}}>
        <AbsoluteFill
          style={{
            background: `radial-gradient(90% 70% at 20% 0%, rgba(255,255,255,0.75) 0%, rgba(255,255,255,0) 60%)`,
          }}
        />
        <Grain opacity={0.05} />
      </AbsoluteFill>
    );
  }
  const drift = Math.sin(f / 140) * 3;
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(120% 90% at ${85 + drift}% 10%, ${c.navyGlow}e6 0%, ${c.navyGlow}00 60%), linear-gradient(165deg, ${c.navy2} 0%, ${c.navy} 100%)`,
      }}
    >
      {grid ? (
        <AbsoluteFill
          style={{
            backgroundImage: `linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px)`,
            backgroundSize: `${72 * u}px ${72 * u}px`,
            backgroundPosition: `${(f * 0.15) % (72 * u)}px 0px`,
            maskImage: 'radial-gradient(80% 70% at 50% 40%, black 0%, transparent 85%)',
            WebkitMaskImage: 'radial-gradient(80% 70% at 50% 40%, black 0%, transparent 85%)',
          }}
        />
      ) : null}
      <Grain opacity={0.06} />
      <AbsoluteFill style={{boxShadow: `inset 0 0 ${260 * u}px rgba(4,8,20,0.55)`}} />
    </AbsoluteFill>
  );
};

/** Static film grain (SVG turbulence) — breaks up gradient banding in H.264. */
export const Grain: React.FC<{opacity?: number}> = ({opacity = 0.05}) => (
  <AbsoluteFill style={{opacity, mixBlendMode: 'overlay', pointerEvents: 'none'}}>
    <svg width="100%" height="100%">
      <filter id="grain">
        <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} stitchTiles="stitch" />
        <feColorMatrix type="saturate" values="0" />
      </filter>
      <rect width="100%" height="100%" filter="url(#grain)" />
    </svg>
  </AbsoluteFill>
);

/** Incoming-scene transition. The outgoing scene stays underneath, so cuts land exactly on time. */
export const TransitionIn: React.FC<{type: string; frames: number; children: React.ReactNode}> = ({type, frames, children}) => {
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const b = useBrand();
  if (!frames || type === 'cut') return <AbsoluteFill>{children}</AbsoluteFill>;
  const p = interpolate(f, [0, frames], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: EASE_IN_OUT});
  const pe = interpolate(f, [0, frames], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: EASE_OUT});
  let style: React.CSSProperties = {};
  let edge: React.ReactNode = null;
  switch (type) {
    case 'fade':
      style = {opacity: p};
      break;
    case 'blur':
      style = {opacity: p, filter: `blur(${(1 - p) * 18}px)`};
      break;
    case 'slide-up':
      style = {transform: `translateY(${(1 - pe) * height}px)`, boxShadow: '0 -30px 80px rgba(0,0,0,0.35)'};
      break;
    case 'slide-left':
      style = {transform: `translateX(${(1 - pe) * width}px)`, boxShadow: '-30px 0 80px rgba(0,0,0,0.35)'};
      break;
    case 'paper':
      style = {
        transform: `perspective(${width * 2}px) translateX(${(1 - pe) * width * 0.6}px) rotateY(${(1 - pe) * -14}deg)`,
        transformOrigin: 'left center',
        opacity: interpolate(p, [0, 0.35], [0, 1], {extrapolateRight: 'clamp'}),
        boxShadow: '-40px 0 90px rgba(0,0,0,0.3)',
      };
      break;
    case 'wipe': {
      const x = (1 - p) * 100;
      style = {clipPath: `inset(0 0 0 ${x}%)`};
      edge = (
        <div
          style={{
            position: 'absolute',
            top: 0,
            bottom: 0,
            left: `${x}%`,
            width: 3,
            background: b.colors.gold,
            boxShadow: `0 0 24px ${b.colors.gold}`,
            opacity: p < 1 ? 1 : 0,
          }}
        />
      );
      break;
    }
    case 'iris':
      style = {clipPath: `circle(${p * 75}% at 50% 50%)`};
      break;
    case 'zoom-through':
      style = {opacity: p, transform: `scale(${1.14 - 0.14 * pe})`, filter: `blur(${(1 - p) * 10}px)`};
      break;
    default:
      style = {opacity: p};
  }
  return (
    <AbsoluteFill>
      <AbsoluteFill style={style}>{children}</AbsoluteFill>
      {edge}
    </AbsoluteFill>
  );
};

/**
 * Virtual camera. `camera` is a preset name or keyframes:
 *   [{at: 0, scale: 1, x: 0, y: 0}, {at: "anchor:results", scale: 1.25, x: -0.1, y: 0.05}]
 * x/y are fractions of the frame (positive x moves the view right = content left).
 */
export const Camera: React.FC<{camera: any; duration: number; children: React.ReactNode}> = ({camera, duration, children}) => {
  const f = useCurrentFrame();
  const {tf, anchors} = useSceneTiming();
  const {width, height} = useVideoConfig();
  const total = duration + tf;
  let keys: {at: number; scale: number; x: number; y: number; rot?: number}[];
  const preset = typeof camera === 'string' ? camera : null;
  if (preset === 'push-in') keys = [{at: 0, scale: 1, x: 0, y: 0}, {at: total, scale: 1.06, x: 0, y: 0}];
  else if (preset === 'push-in-strong') keys = [{at: 0, scale: 1, x: 0, y: 0}, {at: total, scale: 1.14, x: 0, y: 0.01}];
  else if (preset === 'pull-out') keys = [{at: 0, scale: 1.08, x: 0, y: 0}, {at: total, scale: 1, x: 0, y: 0}];
  else if (preset === 'drift-left') keys = [{at: 0, scale: 1.04, x: -0.012, y: 0}, {at: total, scale: 1.04, x: 0.012, y: 0}];
  else if (preset === 'drift-up') keys = [{at: 0, scale: 1.04, x: 0, y: -0.012}, {at: total, scale: 1.05, x: 0, y: 0.012}];
  else if (Array.isArray(camera))
    keys = camera.map((k: any) => ({
      at: resolveAt(k.at, anchors, duration, 0) + tf,
      scale: k.scale ?? 1,
      x: k.x ?? 0,
      y: k.y ?? 0,
      rot: k.rot ?? 0,
    }));
  else return <AbsoluteFill>{children}</AbsoluteFill>;
  keys.sort((a, b) => a.at - b.at);
  const at = keys.map((k) => k.at);
  // de-duplicate equal keyframe times (interpolate requires strictly increasing)
  for (let i = 1; i < at.length; i++) if (at[i] <= at[i - 1]) at[i] = at[i - 1] + 1;
  const val = (key: 'scale' | 'x' | 'y' | 'rot') =>
    keys.length === 1
      ? (keys[0] as any)[key] ?? 0
      : interpolate(
          f,
          at,
          keys.map((k) => (k as any)[key] ?? 0),
          {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: EASE_IN_OUT},
        );
  const s = Math.max(1, val('scale'));
  // Never reveal the frame edge: the visible shift (s*x*W) must stay within the overscan (s-1)/2.
  const lim = (s - 1) / (2 * s);
  const cx = Math.max(-lim, Math.min(lim, val('x')));
  const cy = Math.max(-lim, Math.min(lim, val('y')));
  return (
    <AbsoluteFill
      style={{
        transform: `scale(${s}) translate(${-cx * width}px, ${-cy * height}px) rotate(${val('rot')}deg)`,
        transformOrigin: '50% 50%',
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

/** Scene content layer: full frame minus the caption-safe zone at the bottom. */
export const Content: React.FC<{style?: React.CSSProperties; children: React.ReactNode}> = ({style, children}) => {
  const {reserve} = useLayout();
  return <AbsoluteFill style={{...style, bottom: reserve, height: 'auto'}}>{children}</AbsoluteFill>;
};
