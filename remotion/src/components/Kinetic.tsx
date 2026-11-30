import React from 'react';
import {interpolate} from 'remotion';
import {EASE_OUT, prog, resolveAt, useSceneFrame} from '../lib/motion';
import {useBrand, useLayout, useSceneTiming} from '../lib/theme';

const norm = (s: string) =>
  s
    .normalize('NFC')
    .toLowerCase()
    .replace(/[\p{P}\p{S}]/gu, '');

export type Line = {text: string; emphasis?: string[]; size?: number; font?: 'display' | 'body' | 'ui'; weight?: number; color?: string; at?: number | string};

/**
 * Word-by-word kinetic typography.
 * sync="voice": each on-screen word appears when that word is spoken (from alignment),
 * sync="stagger": words cascade from `start` every `stagger` frames.
 * Devanagari-safe masks (extra vertical room for matras/conjuncts).
 */
export const KineticText: React.FC<{
  lines: Line[];
  sync?: 'voice' | 'stagger';
  start?: number;
  stagger?: number;
  dur?: number;
  align?: 'left' | 'center';
  color?: string;
  emphasisColor?: string;
  lineHeight?: number;
  maxWidth?: number;
  underline?: boolean | string; // true or the emphasis word to underline
  exitAt?: number;
}> = ({lines, sync = 'stagger', start = 4, stagger = 3, dur = 16, align = 'left', color, emphasisColor, lineHeight = 1.18, maxWidth, underline, exitAt}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u} = useLayout();
  const {words, anchors, duration} = useSceneTiming();
  // assign reveal frames
  let wi = 0;
  let last = start - stagger;
  const plan = lines.map((ln) => {
    if (ln.at !== undefined) last = Math.max(last, resolveAt(ln.at, anchors, duration, last) - stagger);
    return ln.text.split(/\s+/).filter(Boolean).map((w) => {
      let at = last + stagger;
      if (sync === 'voice' && words?.length) {
        const n = norm(w);
        for (let k = wi; k < Math.min(words.length, wi + 6); k++) {
          if (norm(words[k].text) === n || (n.length > 3 && norm(words[k].text).startsWith(n.slice(0, 4)))) {
            at = Math.max(words[k].from - 4, start);
            wi = k + 1;
            break;
          }
        }
      }
      at = Math.max(at, last + 1);
      last = at;
      return {w, at};
    });
  });
  const exitP = exitAt !== undefined ? prog(f, exitAt, 12) : 0;
  const lastAt = last;
  return (
    <div style={{textAlign: align, maxWidth: maxWidth, color: color ?? '#fff', opacity: 1 - exitP, transform: `translateY(${-exitP * 30 * u}px)`}}>
      {lines.map((ln, li) => {
        const size = (ln.size ?? 96) * u;
        const font = b.fonts[ln.font ?? 'display'];
        const emph = new Set((ln.emphasis || []).map(norm));
        return (
          <div key={li} style={{fontFamily: font, fontSize: size, fontWeight: ln.weight ?? 600, lineHeight, letterSpacing: '-0.01em', color: ln.color, textWrap: 'balance'} as React.CSSProperties}>
            {plan[li].map(({w, at}, k) => {
              const p = prog(f, at, dur, EASE_OUT);
              const isE = emph.has(norm(w));
              return (
                <React.Fragment key={k}>
                  <span style={{display: 'inline-block', overflow: 'hidden', padding: '0.22em 0.05em 0.16em', margin: '-0.22em -0.05em -0.16em', verticalAlign: 'top'}}>
                    <span
                      style={{
                        display: 'inline-block',
                        transform: `translateY(${(1 - p) * 105}%)`,
                        opacity: interpolate(p, [0, 0.4], [0, 1], {extrapolateRight: 'clamp'}),
                        color: isE ? emphasisColor ?? b.colors.gold : undefined,
                      }}
                    >
                      {w}
                    </span>
                  </span>
                  {k < plan[li].length - 1 ? ' ' : ''}
                </React.Fragment>
              );
            })}
          </div>
        );
      })}
      {underline ? (
        <div
          style={{
            height: 5 * u,
            borderRadius: 3 * u,
            marginTop: 26 * u,
            background: `linear-gradient(90deg, ${b.colors.gold}, ${b.colors.gold}cc)`,
            width: `${prog(f, lastAt + 4, 26) * 46}%`,
            marginLeft: align === 'center' ? 'auto' : 0,
            marginRight: align === 'center' ? 'auto' : 0,
          }}
        />
      ) : null}
    </div>
  );
};

/** Small uppercase-ish label used above headlines (the site's gold kicker). */
export const Kicker: React.FC<{text: string; at?: number; color?: string; size?: number}> = ({text, at = 0, color, size = 30}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u} = useLayout();
  const p = prog(f, at, 18);
  return (
    <div
      style={{
        fontFamily: b.fonts.body,
        fontWeight: 600,
        fontSize: size * u,
        color: color ?? b.colors.gold,
        letterSpacing: '0.02em',
        opacity: p,
        transform: `translateY(${(1 - p) * 14 * u}px)`,
        marginBottom: 22 * u,
      }}
    >
      {text}
    </div>
  );
};

export const FadeUp: React.FC<{at: number; dist?: number; dur?: number; children: React.ReactNode; style?: React.CSSProperties}> = ({at, dist = 24, dur = 18, children, style}) => {
  const f = useSceneFrame();
  const {u} = useLayout();
  const p = prog(f, at, dur);
  return <div style={{...style, opacity: p, transform: `translateY(${(1 - p) * dist * u}px)`}}>{children}</div>;
};
