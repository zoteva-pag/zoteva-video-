import React from 'react';
import {AbsoluteFill, continueRender, delayRender, Freeze, Img, interpolate, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {getVideoMetadata} from '@remotion/media-utils';
import {Backdrop, Content} from '../components/Stage';
import {FadeUp, Kicker, KineticText, Line} from '../components/Kinetic';
import {Icon, Logo, Pill} from '../components/Primitives';
import {EASE_IN_OUT, EASE_OUT, prog, resolveAt, useSceneFrame} from '../lib/motion';
import {fmtNum, toDeva, useBrand, useLayout, useSceneTiming} from '../lib/theme';

const useAnchor = () => {
  const {anchors, duration} = useSceneTiming();
  return (spec: any, fb = 0) => resolveAt(spec, anchors, duration, fb);
};

/* ------------------------------------------------------------------ KineticHeadline */
export const KineticHeadline: React.FC<{
  theme?: string;
  kicker?: string;
  lines: Line[];
  sub?: string;
  subAt?: any;
  sync?: 'voice' | 'stagger';
  align?: 'left' | 'center';
  underline?: boolean;
  start?: any;
  exitAt?: any;
}> = ({theme = 'dark', kicker, lines, sub, subAt, sync = 'stagger', align, underline = true, start, exitAt}) => {
  const b = useBrand();
  const {u, padX, isPortrait, W} = useLayout();
  const at = useAnchor();
  const al = align ?? (isPortrait ? 'center' : 'left');
  const dark = theme === 'dark';
  const scaledLines = lines.map((l) => ({...l, size: (l.size ?? 112) * (isPortrait ? 0.82 : 1)}));
  return (
    <AbsoluteFill>
      <Backdrop theme={theme} />
      <Content style={{justifyContent: 'center', alignItems: al === 'center' ? 'center' : 'flex-start', padding: `0 ${padX}px`}}>
        <div style={{maxWidth: W - padX * 2}}>
          {kicker ? <Kicker text={kicker} at={at(start, 2)} color={dark ? b.colors.gold : b.colors.goldDeep} /> : null}
          <KineticText
            lines={scaledLines}
            sync={sync}
            start={at(start, 6)}
            align={al}
            color={dark ? '#fff' : b.colors.ink}
            emphasisColor={dark ? b.colors.gold : b.colors.crimson}
            underline={underline}
            exitAt={exitAt !== undefined ? at(exitAt) : undefined}
          />
          {sub ? (
            <FadeUp at={at(subAt, 40)} style={{marginTop: 34 * u, fontFamily: b.fonts.body, fontSize: (isPortrait ? 34 : 38) * u, lineHeight: 1.5, color: dark ? b.colors.mist : b.colors.slate, maxWidth: 1100 * u, textAlign: al, marginLeft: al === 'center' ? 'auto' : 0, marginRight: al === 'center' ? 'auto' : 0}}>
              {sub}
            </FadeUp>
          ) : null}
        </div>
      </Content>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ StatsCounter */
export const StatsCounter: React.FC<{
  theme?: string;
  kicker?: string;
  stats: {value: number; label: string; suffix?: string; at?: any}[];
  range?: {from: string; to: string};
  note?: string;
  numerals?: 'deva' | 'latin';
}> = ({theme = 'dark', kicker, stats, range, note, numerals}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u, padX, isPortrait, orientation} = useLayout();
  const at = useAnchor();
  const {duration} = useSceneTiming();
  const nm = numerals ?? b.numerals ?? 'deva';
  const cols = orientation === 'landscape' ? Math.min(stats.length, 4) : 2;
  const dark = theme === 'dark';
  return (
    <AbsoluteFill>
      <Backdrop theme={theme} />
      <Content style={{padding: `0 ${padX}px`, justifyContent: 'center'}}>
        {kicker ? <Kicker text={kicker} at={2} color={dark ? b.colors.gold : b.colors.goldDeep} size={isPortrait ? 34 : 30} /> : null}
        <div style={{display: 'grid', gridTemplateColumns: `repeat(${cols}, 1fr)`, gap: `${(isPortrait ? 70 : 40) * u}px ${36 * u}px`}}>
          {stats.map((s, i) => {
            const s0 = at(s.at, 8 + i * 10);
            const p = prog(f, s0, 50, EASE_OUT);
            const v = interpolate(p, [0, 1], [0, s.value]);
            return (
              <div key={i} style={{opacity: prog(f, s0, 14), transform: `translateY(${(1 - prog(f, s0, 20)) * 30 * u}px)`}}>
                <div style={{height: 2 * u, background: dark ? 'rgba(255,255,255,0.14)' : b.colors.line, marginBottom: 26 * u, position: 'relative'}}>
                  <div style={{position: 'absolute', left: 0, top: 0, height: 2 * u, width: `${p * 100}%`, background: b.colors.gold}} />
                </div>
                <div style={{fontFamily: b.fonts.display, fontWeight: 600, fontSize: (isPortrait ? 112 : 104) * u, color: dark ? '#fff' : b.colors.ink, lineHeight: 1.1, fontVariantNumeric: 'tabular-nums'}}>
                  {fmtNum(v, nm)}
                  {s.suffix ? <span style={{color: b.colors.gold}}>{s.suffix}</span> : null}
                </div>
                <div style={{fontFamily: b.fonts.body, fontSize: (isPortrait ? 32 : 28) * u, color: dark ? b.colors.mist : b.colors.slate, marginTop: 10 * u, lineHeight: 1.4}}>{s.label}</div>
              </div>
            );
          })}
        </div>
        {range ? (
          <div style={{marginTop: 70 * u, opacity: prog(f, 20, 20)}}>
            <div style={{height: 3 * u, background: dark ? 'rgba(255,255,255,0.12)' : b.colors.line, borderRadius: 3 * u, overflow: 'hidden'}}>
              <div style={{height: '100%', width: `${prog(f, 20, Math.max(40, duration - 40), EASE_IN_OUT) * 100}%`, background: b.colors.gold}} />
            </div>
            <div style={{display: 'flex', justifyContent: 'space-between', marginTop: 12 * u, fontFamily: b.fonts.body, fontSize: 24 * u, color: dark ? b.colors.steel : b.colors.muted}}>
              <span>{range.from}</span>
              <span>{range.to}</span>
            </div>
          </div>
        ) : null}
        {note ? <FadeUp at={30} style={{marginTop: 30 * u, fontFamily: b.fonts.body, fontSize: 20 * u, color: dark ? b.colors.steel : b.colors.muted}}>{note}</FadeUp> : null}
      </Content>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ TrustPillars */
export const TrustPillars: React.FC<{theme?: string; kicker?: string; scale?: number; items: {icon: string; title: string; body?: string; at?: any}[]}> = ({theme = 'light', kicker, items, scale = 1}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u, padX, isPortrait} = useLayout();
  const at = useAnchor();
  const dark = theme === 'dark';
  return (
    <AbsoluteFill>
      <Backdrop theme={theme} />
      <Content style={{padding: `0 ${padX}px`, justifyContent: 'center'}}>
        {kicker ? <Kicker text={kicker} at={2} color={dark ? b.colors.gold : b.colors.goldDeep} size={isPortrait ? 34 : 30} /> : null}
        <div style={{display: 'flex', flexDirection: isPortrait ? 'column' : 'row', gap: 30 * u}}>
          {items.map((it, i) => {
            const s0 = at(it.at, 6 + i * 14);
            const p = prog(f, s0, 22);
            const active = f >= s0;
            return (
              <div
                key={i}
                style={{
                  flex: 1,
                  background: dark ? 'rgba(255,255,255,0.05)' : b.colors.paper,
                  border: `${1.5 * u}px solid ${dark ? 'rgba(255,255,255,0.12)' : b.colors.line}`,
                  borderRadius: 26 * u,
                  padding: `${(isPortrait ? 38 : 46) * u * scale}px ${40 * u * scale}px`,
                  opacity: p,
                  transform: `translateY(${(1 - p) * 40 * u}px)`,
                  boxShadow: dark ? 'none' : `0 ${24 * u}px ${60 * u}px rgba(18,26,46,0.08)`,
                  display: 'flex',
                  flexDirection: isPortrait ? 'row' : 'column',
                  gap: 26 * u,
                  alignItems: isPortrait ? 'center' : 'flex-start',
                }}
              >
                <div style={{width: 84 * u * scale, height: 84 * u * scale, flexShrink: 0, borderRadius: 22 * u, background: dark ? 'rgba(217,183,121,0.14)' : b.colors.greenTint, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                  {active ? <Icon name={it.icon} size={46 * u * scale} color={dark ? b.colors.gold : b.colors.green} at={s0 + 4} /> : null}
                </div>
                <div>
                  <div style={{fontFamily: b.fonts.display, fontWeight: 600, fontSize: (isPortrait ? 44 : 40) * u * scale, color: dark ? '#fff' : b.colors.ink, lineHeight: 1.3}}>{it.title}</div>
                  {it.body ? <div style={{fontFamily: b.fonts.body, fontSize: (isPortrait ? 28 : 26) * u * scale, color: dark ? b.colors.mist : b.colors.slate, marginTop: 12 * u, lineHeight: 1.5}}>{it.body}</div> : null}
                </div>
              </div>
            );
          })}
        </div>
      </Content>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ EndCard */
export const EndCard: React.FC<{tagline?: string; cta?: string; url?: string; ctaAt?: any; byline?: string}> = ({tagline, cta, url, ctaAt, byline}) => {
  const f = useSceneFrame();
  const {duration} = useSceneTiming();
  const b = useBrand();
  const {u, isPortrait} = useLayout();
  const at = useAnchor();
  const c0 = at(ctaAt, 24);
  const press = f > c0 + 30 && f < c0 + 40 ? 0.97 : 1;
  return (
    <AbsoluteFill>
      <Backdrop theme="light" />
      <Content style={{justifyContent: 'center', alignItems: 'center', flexDirection: 'column', gap: 40 * u, transform: `scale(${1 + 0.035 * prog(f, 0, Math.max(30, duration), EASE_IN_OUT)})`}}>
        <Logo height={(isPortrait ? 300 : 260) * u} at={0} />
        {tagline ? (
          <FadeUp at={12} style={{fontFamily: b.fonts.display, fontWeight: 600, fontSize: (isPortrait ? 52 : 50) * u, color: b.colors.ink, textAlign: 'center', padding: `0 ${60 * u}px`, lineHeight: 1.35}}>
            {tagline}
          </FadeUp>
        ) : null}
        <div style={{width: `${prog(f, 14, 26) * 220 * u}px`, height: 4 * u, background: b.colors.gold, borderRadius: 4 * u}} />
        {cta ? (
          <FadeUp at={c0}>
            <div style={{transform: `scale(${press})`, background: b.colors.crimson, color: '#fff', fontFamily: b.fonts.body, fontWeight: 600, fontSize: 38 * u, padding: `${22 * u}px ${54 * u}px`, borderRadius: 18 * u, boxShadow: `0 ${18 * u}px ${40 * u}px rgba(179,38,62,0.28)`}}>
              {cta}
            </div>
          </FadeUp>
        ) : null}
        {url ? <FadeUp at={c0 + 8} style={{fontFamily: b.fonts.ui, fontWeight: 600, fontSize: 34 * u, color: b.colors.slate, letterSpacing: '0.01em'}}>{url}</FadeUp> : null}
        {byline ? <FadeUp at={c0 + 14} style={{fontFamily: b.fonts.ui, fontSize: 24 * u, color: b.colors.muted}}>{byline}</FadeUp> : null}
      </Content>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ BlenderClip (PNG sequence) */
export const BlenderClip: React.FC<{
  dir: string; // folder under public/ with frame_0001.png ...
  frames: number;
  fps?: number;
  pattern?: string; // default frame_####.png
  fit?: 'cover' | 'contain';
  bg?: string;
  overlay?: {kicker?: string; lines: Line[]; position?: 'bottom' | 'center' | 'top'; sync?: 'voice' | 'stagger'; start?: any};
  playback?: number;
}> = ({dir, frames, fps: clipFps, pattern = 'frame_####.png', fit = 'cover', bg, overlay, playback = 1}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const b = useBrand();
  const {u, padX, padBottom, padTop, isPortrait} = useLayout();
  const at = useAnchor();
  const idx = Math.min(frames, Math.max(1, Math.floor((f * (clipFps ?? fps) * playback) / fps) + 1));
  const name = pattern.replace(/#+/, (m) => String(idx).padStart(m.length, '0'));
  return (
    <AbsoluteFill style={{background: bg ?? b.colors.navy}}>
      <Img src={staticFile(`${dir}/${name}`)} style={{width: '100%', height: '100%', objectFit: fit}} />
      {overlay ? (
        <>
          <AbsoluteFill style={{background: overlay.position === 'top' ? 'linear-gradient(180deg, rgba(8,14,30,0.75) 0%, rgba(8,14,30,0) 45%)' : 'linear-gradient(0deg, rgba(8,14,30,0.8) 0%, rgba(8,14,30,0) 55%)'}} />
          <AbsoluteFill style={{justifyContent: overlay.position === 'center' ? 'center' : overlay.position === 'top' ? 'flex-start' : 'flex-end', alignItems: isPortrait ? 'center' : 'flex-start', padding: `${padTop}px ${padX}px ${padBottom}px`}}>
            {overlay.kicker ? <Kicker text={overlay.kicker} at={at(overlay.start, 4)} /> : null}
            <KineticText lines={overlay.lines.map((l) => ({...l, size: (l.size ?? 92) * (isPortrait ? 0.85 : 1)}))} sync={overlay.sync ?? 'voice'} start={at(overlay.start, 6)} align={isPortrait ? 'center' : 'left'} underline={false} />
          </AbsoluteFill>
        </>
      ) : null}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ Screenshot (real capture) */
export const Screenshot: React.FC<{
  src: string;
  theme?: string;
  caption?: string;
  callouts?: {x: number; y: number; w: number; h: number; label?: string; at?: any}[]; // fractions of the image
  frame?: 'browser' | 'none';
}> = ({src, theme = 'dark', caption, callouts = [], frame = 'browser'}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u, W, H, isPortrait} = useLayout();
  const at = useAnchor();
  const boxW = isPortrait ? W * 0.9 : W * 0.78;
  const p = prog(f, 0, 26);
  return (
    <AbsoluteFill>
      <Backdrop theme={theme} />
      <Content style={{justifyContent: 'center', alignItems: 'center', flexDirection: 'column', gap: 34 * u}}>
        <div style={{width: boxW, borderRadius: 22 * u, overflow: 'hidden', boxShadow: `0 ${40 * u}px ${100 * u}px rgba(0,0,0,0.4)`, opacity: p, transform: `translateY(${(1 - p) * 50 * u}px)`, background: '#fff'}}>
          {frame === 'browser' ? (
            <div style={{height: 44 * u, background: '#EDEFF3', display: 'flex', alignItems: 'center', gap: 10 * u, paddingLeft: 18 * u}}>
              {['#E5484D', '#F5A524', '#30A46C'].map((c) => (
                <div key={c} style={{width: 13 * u, height: 13 * u, borderRadius: '50%', background: c}} />
              ))}
            </div>
          ) : null}
          <div style={{position: 'relative'}}>
            <Img src={staticFile(src)} style={{width: '100%', display: 'block'}} />
            {callouts.map((c, i) => {
              const s0 = at(c.at, 20 + i * 20);
              const cp = prog(f, s0, 18);
              return (
                <div key={i} style={{position: 'absolute', left: `${c.x * 100}%`, top: `${c.y * 100}%`, width: `${c.w * 100}%`, height: `${c.h * 100}%`, border: `${3 * u}px solid ${b.colors.crimson}`, borderRadius: 12 * u, opacity: cp, transform: `scale(${1.08 - 0.08 * cp})`}}>
                  {c.label ? <Pill text={c.label} bg={b.colors.crimson} color="#fff" size={20} style={{position: 'absolute', top: -46 * u, left: 0, whiteSpace: 'nowrap'}} /> : null}
                </div>
              );
            })}
          </div>
        </div>
        {caption ? <FadeUp at={16} style={{fontFamily: b.fonts.body, fontSize: 32 * u, color: theme === 'dark' ? b.colors.mist : b.colors.slate}}>{caption}</FadeUp> : null}
      </Content>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ ArchiveShelf (2D library metaphor) */
export const ArchiveShelf: React.FC<{kicker?: string; lines?: Line[]; yearFrom?: number; yearTo?: number; label?: string; sync?: 'voice' | 'stagger'; counterLabel?: string; counterTo?: number; counterAt?: any}> = ({
  kicker,
  lines = [],
  yearFrom = 2015,
  yearTo = 2082,
  label = 'ने.का.प.',
  sync = 'voice',
  counterLabel,
  counterTo,
  counterAt,
}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u, W, H, padX, isPortrait} = useLayout();
  const at = useAnchor();
  const {duration} = useSceneTiming();
  const years = Array.from({length: yearTo - yearFrom + 1}, (_, i) => yearFrom + i);
  const spineW = 58 * u;
  const rows = isPortrait ? 3 : 2;
  const perRow = Math.ceil(years.length / rows);
  const pan = interpolate(f, [0, duration], [0, -spineW * 10], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: EASE_IN_OUT});
  const shelfTop = isPortrait ? H * 0.5 : H * 0.48;
  const c0 = at(counterAt, 20);
  return (
    <AbsoluteFill>
      <Backdrop theme="dark" grid={false} />
      <AbsoluteFill style={{top: shelfTop, height: H - shelfTop}}>
        {Array.from({length: rows}).map((_, r) => (
          <div key={r} style={{position: 'absolute', top: r * 250 * u, left: 0, display: 'flex', transform: `translateX(${pan * (r % 2 ? 0.7 : 1) + (r % 2 ? -spineW * 3 : 0)}px)`}}>
            {years.slice(r * perRow, (r + 1) * perRow).concat(years.slice(0, 6)).map((y, i) => {
              const k = r * perRow + i;
              const p = prog(f, 2 + (k % 24) * 1.2, 22);
              const h = (200 + ((y * 37) % 3) * 12) * u;
              const shade = ['#1A2C59', '#16264D', '#1E3366', '#13234A'][(y * 7) % 4];
              return (
                <div key={i} style={{width: spineW, height: h, marginRight: 6 * u, marginTop: 220 * u - h, background: `linear-gradient(90deg, ${shade} 0%, #22386E 45%, ${shade} 100%)`, borderRadius: `${4 * u}px ${4 * u}px 0 0`, border: '1px solid rgba(255,255,255,0.06)', opacity: p, transform: `translateY(${(1 - p) * 60 * u}px)`, display: 'flex', flexDirection: 'column', alignItems: 'center', paddingTop: 18 * u, gap: 10 * u, boxShadow: `inset -${6 * u}px 0 ${10 * u}px rgba(0,0,0,0.25)`}}>
                  <div style={{width: '70%', height: 2 * u, background: b.colors.gold, opacity: 0.8}} />
                  <div style={{writingMode: 'vertical-rl', fontFamily: b.fonts.body, fontWeight: 600, fontSize: 20 * u, color: b.colors.gold, letterSpacing: '0.04em'}}>{label} {toDeva(y)}</div>
                  <div style={{width: '70%', height: 2 * u, background: b.colors.gold, opacity: 0.8, marginTop: 'auto', marginBottom: 16 * u}} />
                </div>
              );
            })}
          </div>
        ))}
        <AbsoluteFill style={{background: `linear-gradient(180deg, rgba(14,26,51,0) 0%, ${b.colors.navy} 92%)`}} />
      </AbsoluteFill>
      <AbsoluteFill style={{padding: `${isPortrait ? H * 0.15 : H * 0.15}px ${padX}px 0`, alignItems: isPortrait ? 'center' : 'flex-start'}}>
        {kicker ? <Kicker text={kicker} at={2} /> : null}
        <KineticText lines={lines.map((l) => ({...l, size: (l.size ?? 96) * (isPortrait ? 0.82 : 1)}))} sync={sync} start={4} align={isPortrait ? 'center' : 'left'} underline={false} />
        {counterLabel ? (
          <FadeUp at={c0} style={{marginTop: 30 * u, display: 'flex', alignItems: 'center', gap: 18 * u, fontFamily: b.fonts.body, fontSize: 34 * u, color: b.colors.mist}}>
            <Icon name="clock" size={44 * u} color={b.colors.gold} at={c0} />
            <span style={{fontFamily: b.fonts.display, fontWeight: 600, color: '#fff', fontSize: 52 * u}}>{toDeva(Math.round(interpolate(prog(f, c0, 60), [0, 1], [0, counterTo ?? 0])))}</span>
            <span>{counterLabel}</span>
          </FadeUp>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ Captions overlay */
export const Captions: React.FC<{lines: {text: string; start: number; end: number; words: {w: string; start: number; end: number}[]}[]}> = ({lines}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const b = useBrand();
  const {u, isPortrait, H} = useLayout();
  const t = f / fps;
  const cur = lines.find((l) => t >= l.start - 0.05 && t <= l.end + 0.1);
  if (!cur) return null;
  const p = Math.min(1, (t - cur.start + 0.05) / 0.15);
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: isPortrait ? H * 0.2 : 70 * u}}>
      <div style={{background: 'rgba(10,16,34,0.78)', padding: `${12 * u}px ${26 * u}px`, borderRadius: 14 * u, fontFamily: b.fonts.body, fontWeight: 600, fontSize: (isPortrait ? 46 : 40) * u, color: '#fff', maxWidth: '86%', textAlign: 'center', lineHeight: 1.4, opacity: p, transform: `translateY(${(1 - p) * 8 * u}px)`}}>
        {cur.words.map((w, i) => (
          <span key={i} style={{color: t >= w.start && t <= w.end + 0.08 ? b.colors.gold : '#fff'}}>
            {w.w}
            {i < cur.words.length - 1 ? ' ' : ''}
          </span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ VideoClip (real screen recording) */
export const VideoClip: React.FC<{
  src: string;
  theme?: string;
  frame?: 'browser' | 'none' | 'full';
  url?: string;
  startFrom?: number; // seconds into the recording at scene start
  playbackRate?: number; // UI recordings may be sped up (never the voice)
  sync?: {mark: number; at: any}; // put recording second `mark` exactly on spoken anchor `at`
  callouts?: {x: number; y: number; w: number; h: number; label?: string; at?: any; until?: any}[]; // fractions of the video
  blurs?: {x: number; y: number; w: number; h: number}[]; // extra redaction boxes (fractions)
  kicker?: string;
  lines?: Line[];
}> = ({src, theme = 'dark', frame = 'browser', url, startFrom = 0, playbackRate = 1, sync, callouts = [], blurs = [], kicker, lines}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {fps} = useVideoConfig();
  const {u, W, H, isPortrait, padX} = useLayout();
  const at = useAnchor();
  const {tf} = useSceneTiming();
  const [clipDur, setClipDur] = React.useState<number | null>(null);
  const [handle] = React.useState(() => delayRender('video-metadata'));
  React.useEffect(() => {
    getVideoMetadata(staticFile(src))
      .then((m) => setClipDur(m.durationInSeconds))
      .catch(() => setClipDur(null))
      .finally(() => continueRender(handle));
  }, [src, handle]);
  let start = startFrom;
  if (sync) start = sync.mark - (at(sync.at, 0) / fps) * playbackRate;
  // Sequence-relative timing: the Sequence begins tf frames before the narrative start.
  const offsetSec = start - (tf / fps) * playbackRate; // recording time at sequence frame 0
  const holdFrames = offsetSec < 0 ? Math.round((-offsetSec / playbackRate) * fps) : 0; // freeze first frame until then
  const startFrame = Math.max(0, Math.round(offsetSec * fps));
  const playFrames = clipDur ? Math.max(1, Math.floor(((clipDur * fps - startFrame) / playbackRate)) - 1) : 100000;
  const lastFrame = clipDur ? Math.max(0, Math.floor(clipDur * fps) - 2) : 0;
  const vstyle: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover', display: 'block'};
  const video = (
    <AbsoluteFill>
      {holdFrames > 0 ? (
        <Sequence durationInFrames={holdFrames} layout="none">
          <Freeze frame={0}>
            <OffthreadVideo src={staticFile(src)} muted style={vstyle} />
          </Freeze>
        </Sequence>
      ) : null}
      <Sequence from={holdFrames} durationInFrames={playFrames} layout="none">
        <OffthreadVideo src={staticFile(src)} startFrom={startFrame} playbackRate={playbackRate} muted style={vstyle} />
      </Sequence>
      {clipDur ? (
        <Sequence from={holdFrames + playFrames} layout="none">
          <Freeze frame={lastFrame}>
            <OffthreadVideo src={staticFile(src)} muted style={vstyle} />
          </Freeze>
        </Sequence>
      ) : null}
    </AbsoluteFill>
  );
  const full = frame === 'full';
  const boxW = full ? W : isPortrait ? W - padX * 0.8 : W * (lines || kicker ? 0.66 : 0.84);
  const p = prog(f, -6, 24);
  const chrome = frame === 'browser' ? 46 * u : 0;
  const media = (
    <div style={{position: 'relative', width: '100%', aspectRatio: '16 / 9', background: '#fff'}}>
      {video}
      {blurs.map((r, i) => (
        <div key={'b' + i} style={{position: 'absolute', left: `${r.x * 100}%`, top: `${r.y * 100}%`, width: `${r.w * 100}%`, height: `${r.h * 100}%`, backdropFilter: 'blur(14px)', WebkitBackdropFilter: 'blur(14px)', background: 'rgba(240,240,240,0.35)', borderRadius: 6 * u}} />
      ))}
      {callouts.map((c, i) => {
        const s0 = at(c.at, 20 + i * 20);
        const e0 = c.until !== undefined ? at(c.until, 1e9) : 1e9;
        const cp = prog(f, s0, 16) * (1 - prog(f, e0, 12));
        return (
          <div key={'c' + i} style={{position: 'absolute', left: `${c.x * 100}%`, top: `${c.y * 100}%`, width: `${c.w * 100}%`, height: `${c.h * 100}%`, border: `${3 * u}px solid ${b.colors.gold}`, borderRadius: 12 * u, boxShadow: `0 0 0 ${4000 * u}px rgba(8,14,30,${0.35 * cp})`, opacity: cp, transform: `scale(${1.06 - 0.06 * cp})`}}>
            {c.label ? <Pill text={c.label} bg={b.colors.gold} color={b.colors.navy} size={22} style={{position: 'absolute', top: -50 * u, left: 0, whiteSpace: 'nowrap'}} /> : null}
          </div>
        );
      })}
    </div>
  );
  if (full) return <AbsoluteFill style={{background: '#000'}}>{media}</AbsoluteFill>;
  return (
    <AbsoluteFill>
      <Backdrop theme={theme} />
      <Content style={{flexDirection: isPortrait ? 'column' : 'row', justifyContent: 'center', alignItems: 'center', gap: 50 * u, padding: `0 ${padX * 0.6}px`}}>
        {kicker || lines ? (
          <div style={{maxWidth: isPortrait ? '100%' : W * 0.24, textAlign: isPortrait ? 'center' : 'left'}}>
            {kicker ? <Kicker text={kicker} at={2} color={theme === 'dark' ? b.colors.gold : b.colors.goldDeep} /> : null}
            {lines ? <KineticText lines={lines.map((l) => ({...l, size: (l.size ?? 60) * (isPortrait ? 0.95 : 1)}))} sync="voice" start={4} align={isPortrait ? 'center' : 'left'} color={theme === 'dark' ? '#fff' : b.colors.ink} underline={false} /> : null}
          </div>
        ) : null}
        <div style={{width: boxW, borderRadius: 18 * u, overflow: 'hidden', boxShadow: `0 ${40 * u}px ${100 * u}px rgba(0,0,0,0.45)`, opacity: p, transform: `translateY(${(1 - p) * 40 * u}px)`}}>
          {frame === 'browser' ? (
            <div style={{height: chrome, background: '#E9ECF1', display: 'flex', alignItems: 'center', gap: 10 * u, padding: `0 ${16 * u}px`}}>
              {['#E5484D', '#F5A524', '#30A46C'].map((c) => (
                <div key={c} style={{width: 12 * u, height: 12 * u, borderRadius: '50%', background: c}} />
              ))}
              {url ? <div style={{marginLeft: 16 * u, flex: 1, height: 28 * u, borderRadius: 8 * u, background: '#fff', color: '#5F667B', fontFamily: b.fonts.ui, fontSize: 16 * u, display: 'flex', alignItems: 'center', paddingLeft: 12 * u}}>{url}</div> : null}
            </div>
          ) : null}
          {media}
        </div>
      </Content>
    </AbsoluteFill>
  );
};
