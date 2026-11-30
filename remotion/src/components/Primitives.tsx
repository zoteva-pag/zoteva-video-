import React from 'react';
import {Img, interpolate, staticFile} from 'remotion';
import {EASE_IN_OUT, EASE_OUT, prog, useSceneFrame} from '../lib/motion';
import {useBrand, useLayout} from '../lib/theme';

/** Line icons drawn as SVG paths, stroke animates in (no clip-art, no emoji). */
const ICONS: Record<string, string[]> = {
  shield: ['M12 3l7 3v5c0 4.5-3 8.5-7 10-4-1.5-7-5.5-7-10V6l7-3z', 'M8.5 12l2.5 2.5 4.5-5'],
  lock: ['M6 11h12v9H6z', 'M8.5 11V8a3.5 3.5 0 017 0v3', 'M12 15v2'],
  check: ['M5 12.5l4.5 4.5L19 7.5'],
  user: ['M12 12a4 4 0 100-8 4 4 0 000 8z', 'M4.5 20c1.2-3.6 4-5.5 7.5-5.5s6.3 1.9 7.5 5.5'],
  approve: ['M9 11a3.5 3.5 0 100-7 3.5 3.5 0 000 7z', 'M3 20c.9-3.2 3.1-5 6-5 1.4 0 2.6.4 3.6 1.1', 'M14.5 18l2.2 2.2L21 16'],
  search: ['M11 18a7 7 0 100-14 7 7 0 000 14z', 'M16.5 16.5L21 21'],
  scale: ['M12 4v16', 'M7 20h10', 'M5 7h14', 'M5 7l-3 6a3 3 0 006 0L5 7z', 'M19 7l-3 6a3 3 0 006 0l-3-6z'],
  doc: ['M7 3h7l5 5v13H7z', 'M14 3v5h5', 'M10 13h6', 'M10 17h6'],
  calendar: ['M4 6h16v14H4z', 'M4 10h16', 'M8 3v5', 'M16 3v5'],
  mic: ['M12 3a3 3 0 013 3v5a3 3 0 01-6 0V6a3 3 0 013-3z', 'M6 11a6 6 0 0012 0', 'M12 17v4'],
  clip: ['M15.5 7.5l-6.8 6.8a2 2 0 002.8 2.8l7.5-7.5a4 4 0 00-5.6-5.6L5.6 11.8a6 6 0 008.5 8.5L20 14.5'],
  book: ['M4 5a2 2 0 012-2h13v16H6a2 2 0 00-2 2z', 'M4 19V5', 'M9 7h6'],
  word: ['M6 3h9l4 4v14H6z', 'M8.5 10l1.5 6 2-5 2 5 1.5-6'],
  clock: ['M12 21a9 9 0 100-18 9 9 0 000 18z', 'M12 7v5l3 2'],
};

export const Icon: React.FC<{name: string; size: number; color: string; at?: number; stroke?: number}> = ({name, size, color, at = 0, stroke = 1.6}) => {
  const f = useSceneFrame();
  const p = prog(f, at, 26, EASE_IN_OUT);
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      {(ICONS[name] || ICONS.doc).map((d, i) => (
        <path key={i} d={d} stroke={color} strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
      ))}
    </svg>
  );
};

/** Pointer that glides between keyframes and "presses" on clicks. */
export const Cursor: React.FC<{path: {at: number; x: number; y: number; click?: boolean}[]; scale?: number}> = ({path, scale = 1}) => {
  const f = useSceneFrame();
  const {u} = useLayout();
  if (!path.length) return null;
  const ats = path.map((p) => p.at);
  for (let i = 1; i < ats.length; i++) if (ats[i] <= ats[i - 1]) ats[i] = ats[i - 1] + 1;
  const x = path.length > 1 ? interpolate(f, ats, path.map((p) => p.x), {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: EASE_IN_OUT}) : path[0].x;
  const y = path.length > 1 ? interpolate(f, ats, path.map((p) => p.y), {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: EASE_IN_OUT}) : path[0].y;
  let press = 0;
  let ring = 0;
  path.forEach((p, i) => {
    if (p.click) {
      const t = f - ats[i];
      if (t >= 0 && t < 10) press = Math.sin((t / 10) * Math.PI);
      if (t >= 0 && t < 18) ring = t / 18;
    }
  });
  const vis = prog(f, ats[0] - 8, 8);
  const s = 34 * u * scale;
  return (
    <div style={{position: 'absolute', left: x, top: y, opacity: vis, pointerEvents: 'none', zIndex: 50}}>
      {ring > 0 ? (
        <div
          style={{
            position: 'absolute',
            left: -s * ring,
            top: -s * ring,
            width: s * 2 * ring,
            height: s * 2 * ring,
            borderRadius: '50%',
            border: `${2 * u}px solid rgba(255,255,255,${0.7 * (1 - ring)})`,
          }}
        />
      ) : null}
      <svg width={s} height={s} viewBox="0 0 24 24" style={{transform: `scale(${1 - press * 0.15})`, transformOrigin: '0 0', filter: 'drop-shadow(0 4px 8px rgba(0,0,0,0.35))'}}>
        <path d="M4 2.5l15 9.2-6.6 1.4 3.9 7.1-2.6 1.4-3.9-7.1L4 19.3z" fill="#fff" stroke="#111" strokeWidth={1.2} strokeLinejoin="round" />
      </svg>
    </div>
  );
};

export const Logo: React.FC<{height: number; plate?: boolean; at?: number}> = ({height, plate, at = 0}) => {
  const b = useBrand();
  const f = useSceneFrame();
  const {u} = useLayout();
  const p = prog(f, at, 26, EASE_OUT);
  if (!b.logo) return <div style={{fontFamily: b.fonts.ui, fontWeight: 800, fontSize: height * 0.6, color: b.colors.ink}}>{b.name}</div>;
  const img = <Img src={staticFile(b.logo)} style={{height, display: 'block'}} />;
  return (
    <div style={{opacity: p, transform: `translateY(${(1 - p) * 16 * u}px) scale(${0.96 + 0.04 * p})`}}>
      {plate ? (
        <div style={{background: b.colors.cream, padding: `${height * 0.16}px ${height * 0.24}px`, borderRadius: height * 0.16, boxShadow: '0 20px 60px rgba(0,0,0,0.35)'}}>{img}</div>
      ) : (
        img
      )}
    </div>
  );
};

export const Pill: React.FC<{text: string; bg: string; color: string; size?: number; style?: React.CSSProperties}> = ({text, bg, color, size = 22, style}) => {
  const b = useBrand();
  const {u} = useLayout();
  return (
    <span style={{display: 'inline-block', background: bg, color, fontFamily: b.fonts.body, fontWeight: 600, fontSize: size * u, padding: `${0.35 * size * u}px ${0.8 * size * u}px`, borderRadius: 999, ...style}}>
      {text}
    </span>
  );
};

/** Text that types in character-by-character (grapheme-safe for Devanagari). */
export function typed(text: string, frame: number, start: number, cps = 14, fps = 30) {
  const seg = (Intl as any).Segmenter ? Array.from(new (Intl as any).Segmenter('ne', {granularity: 'grapheme'}).segment(text), (s: any) => s.segment) : Array.from(text);
  const n = Math.max(0, Math.min(seg.length, Math.floor(((frame - start) / fps) * cps)));
  return {shown: seg.slice(0, n).join(''), done: n >= seg.length, endFrame: start + Math.ceil((seg.length / cps) * fps)};
}

export const Caret: React.FC<{color: string; h: number}> = ({color, h}) => {
  const f = useSceneFrame();
  return <span style={{display: 'inline-block', width: Math.max(2, h * 0.06), height: h, background: color, marginLeft: h * 0.08, verticalAlign: 'middle', opacity: Math.floor(f / 15) % 2 ? 0 : 1}} />;
};
