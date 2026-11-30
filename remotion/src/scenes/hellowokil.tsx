/**
 * Hello Wokil product-UI scenes.
 * These are faithful RECREATIONS of interfaces published on hellowokil.com (the public
 * precedent-search widget, the 3-step drafting demo, the hearing desk sample) and of the
 * app's own layout. Default copy/data is taken verbatim from the public site; case numbers
 * in the hearing desk are fictional exactly as the site labels them. Do not invent new
 * product features here — add a scene only for a capability verified in product-knowledge.md.
 */
import React from 'react';
import {AbsoluteFill, interpolate} from 'remotion';
import {Backdrop, Content} from '../components/Stage';
import {FadeUp, Kicker, KineticText, Line} from '../components/Kinetic';
import {Caret, Cursor, Icon, Pill, typed} from '../components/Primitives';
import {EASE_IN_OUT, EASE_OUT, prog, resolveAt, useSceneFrame} from '../lib/motion';
import {toDeva, useBrand, useLayout, useSceneTiming} from '../lib/theme';

const useAnchor = () => {
  const {anchors, duration} = useSceneTiming();
  return (spec: any, fb = 0) => resolveAt(spec, anchors, duration, fb);
};

const Heading: React.FC<{kicker?: string; lines?: Line[]; dark?: boolean; align?: 'left' | 'center'; start?: number}> = ({kicker, lines, dark = true, align, start = 4}) => {
  const b = useBrand();
  const {isPortrait} = useLayout();
  if (!lines?.length && !kicker) return null;
  return (
    <div style={{marginBottom: 0}}>
      {kicker ? <Kicker text={kicker} at={2} color={dark ? b.colors.gold : b.colors.goldDeep} size={isPortrait ? 34 : 28} /> : null}
      {lines?.length ? (
        <KineticText lines={lines.map((l) => ({...l, size: (l.size ?? 70) * (isPortrait ? 0.95 : 1)}))} sync="voice" start={start} align={align ?? (isPortrait ? 'center' : 'left')} color={dark ? '#fff' : b.colors.ink} emphasisColor={dark ? b.colors.gold : b.colors.crimson} underline={false} />
      ) : null}
    </div>
  );
};

/* ================================================================== SearchDemo */
const DEFAULT_RESULTS = [
  {cite: ['ने.का.प. २०६७', 'नि.नं. ८४००'], title: 'जग्गा खिचोला।', snippet: 'जग्गा खिचोलामा दावी गर्नु पहिला त्यस्तो सम्पत्तिमा दावी गर्ने व्यक्तिको हक स्थापित भएको हुनुपर्दछ । आफ्नो नाममा दर्ता भई हक स्थापित नै...', hits: ['जग्गा', 'खिचोलामा']},
  {cite: ['ने.का.प. २०३२', 'नि.नं. ९२५'], title: 'जग्गा खिचोला', snippet: 'आफू मोही भई कमाएको भनेको जग्गाको मोहियानी हकसम्मको खिचोला गऱ्यो भन्ने नभई जग्गामा खिचोला गरेकाले खिचोला मेटाई पाउँ भन्ने दावी...', hits: ['जग्गाको', 'खिचोला', 'जग्गामा']},
  {cite: ['ने.का.प. २०६७', 'नि.नं. ८४७६'], title: 'लुटपीट।', snippet: 'कसैको जग्गा खिचोला गर्नु र जग्गाको बाली लैजानु वेग्ला वेग्लै वारदात र विषय हुन् । अर्काको जग्गा खिचोला गरी बाली लगाएको अवस्थामा...', hits: ['जग्गा', 'खिचोला', 'जग्गाको']},
];

function highlight(text: string, hits: string[], p: number, gold: string) {
  const parts = text.split(/(\s+)/);
  return parts.map((w, i) => {
    const hit = hits.some((h) => w.replace(/[।,]/g, '') === h);
    if (!hit) return <span key={i}>{w}</span>;
    return (
      <span key={i} style={{background: `linear-gradient(90deg, rgba(217,183,121,0.28) ${p * 100}%, transparent ${p * 100}%)`, borderRadius: 4, padding: '0 3px', color: p > 0.5 ? '#fff' : undefined}}>
        {w}
      </span>
    );
  });
}

export const SearchDemo: React.FC<{
  kicker?: string;
  lines?: Line[];
  label?: string;
  query?: string;
  examples?: (string | {text: string; at?: any})[];
  count?: string;
  results?: typeof DEFAULT_RESULTS;
  queryGlowAt?: any;
  typeAt?: any;
  resultsAt?: any;
  selectAt?: any;
  button?: string;
}> = ({kicker, lines, label = 'नजिर खोज', query = 'जग्गा खिचोला', examples = ['jagga khichola', 'नि.नं. ११३९९', 'सार्वजनिक जग्गा'], count = '९२९ मध्ये ३ नतिजा', results = DEFAULT_RESULTS, queryGlowAt, typeAt, resultsAt, selectAt, button = 'खोज्नुहोस्'}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u, W, H, padX, isPortrait} = useLayout();
  const at = useAnchor();
  const {duration} = useSceneTiming();
  const t0 = at(typeAt, 14);
  const tq = typed(query, f, t0, 9);
  const r0 = Math.max(at(resultsAt, tq.endFrame + 10), tq.endFrame + 6);
  const sel = at(selectAt, Math.min(duration - 30, r0 + 60));
  const cardW = isPortrait ? W - padX * 1.2 : Math.min(kicker || lines ? W * 0.54 : W * 0.62, 1240 * u);
  const fs = isPortrait ? 1.25 : 1.15;
  const shown = isPortrait ? results.slice(0, 3) : results;
  const cardP = prog(f, 0, 24);
  const btnPress = f >= tq.endFrame + 2 && f < tq.endFrame + 10 ? 0.95 : 1;
  const btnX = 0;
  const glow = queryGlowAt !== undefined ? prog(f, at(queryGlowAt), 10) * (1 - prog(f, at(queryGlowAt) + 30, 20)) : 0;
  const resOpen = prog(f, r0 - 6, 22, EASE_IN_OUT); // results area grows when results arrive (no empty box)
  return (
    <AbsoluteFill>
      <Backdrop theme="dark" />
      <Content style={{flexDirection: isPortrait ? 'column' : 'row', alignItems: 'center', justifyContent: 'center', gap: (isPortrait ? 60 : 70) * u, padding: `0 ${padX * (isPortrait ? 0.6 : 1)}px`}}>
        {kicker || lines ? (
          <div style={{flex: isPortrait ? undefined : 1, maxWidth: isPortrait ? '100%' : W * 0.34}}>
            <Heading kicker={kicker} lines={lines} />
          </div>
        ) : null}
        <div
          style={{
            width: cardW,
            background: 'rgba(10,18,40,0.72)',
            border: `${1.5 * u}px solid rgba(255,255,255,0.12)`,
            borderRadius: 30 * u,
            padding: `${34 * u}px ${30 * u}px ${26 * u}px`,
            boxShadow: `0 ${40 * u}px ${120 * u}px rgba(0,0,0,0.45)`,
            opacity: cardP,
            transform: `translateY(${(1 - cardP) * 60 * u}px)`,
            fontFamily: b.fonts.body,
          }}
        >
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 22 * u}}>
            <span style={{color: b.colors.gold, fontWeight: 600, fontSize: 22 * u * fs}}>{label}</span>
            <span style={{color: b.colors.steel, fontSize: 20 * u * fs, opacity: prog(f, r0 + 10, 14)}}>{count}</span>
          </div>
          <div style={{display: 'flex', alignItems: 'center', background: 'rgba(255,255,255,0.05)', border: `${1.5 * u}px solid ${glow > 0.01 ? `rgba(217,183,121,${0.3 + 0.7 * glow})` : 'rgba(255,255,255,0.14)'}`, boxShadow: glow > 0.01 ? `0 0 0 ${4 * u * glow}px rgba(217,183,121,0.18)` : 'none', borderRadius: 18 * u, padding: `${10 * u}px ${10 * u}px ${10 * u}px ${24 * u}px`, height: 76 * u * fs}}>
            <span style={{flex: 1, color: '#fff', fontSize: 28 * u * fs, fontWeight: 500}}>
              {tq.shown}
              {!tq.done || f < r0 ? <Caret color={b.colors.gold} h={30 * u * fs} /> : null}
            </span>
            <span style={{background: b.colors.crimson, color: '#fff', fontWeight: 600, fontSize: 22 * u * fs, padding: `${14 * u}px ${24 * u}px`, borderRadius: 14 * u, transform: `scale(${btnPress})`, marginLeft: btnX}}>{button}</span>
          </div>
          <div style={{display: 'flex', alignItems: 'center', gap: 12 * u, marginTop: 18 * u, flexWrap: 'wrap', opacity: interpolate(f, [r0, r0 + 12], [1, 0.55], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>
            <span style={{color: b.colors.steel, fontSize: 18 * u * fs}}>उदाहरण</span>
            {examples.map((ex, k) => {
              const e = typeof ex === 'string' ? {text: ex} : ex;
              const e0 = e.at !== undefined ? at(e.at) : null;
              const hp = e0 !== null ? prog(f, e0, 8) * (1 - prog(f, e0 + 36, 16)) : 0;
              return (
                <span key={k} style={{color: hp > 0.5 ? '#fff' : b.colors.mist, fontSize: 19 * u * fs, border: `${1.5 * u}px solid ${hp > 0.01 ? `rgba(217,183,121,${0.25 + 0.75 * hp})` : 'rgba(255,255,255,0.14)'}`, background: `rgba(217,183,121,${0.16 * hp})`, borderRadius: 10 * u, padding: `${8 * u}px ${14 * u}px`, transform: `scale(${1 + 0.06 * hp})`}}>
                  {e.text}
                </span>
              );
            })}
          </div>
          <div style={{marginTop: 18 * u * resOpen, maxHeight: resOpen * 1400 * u, overflow: 'hidden'}}>
            {shown.map((r, i) => {
              const s0 = r0 + i * 7;
              const p = prog(f, s0, 18);
              const hp = prog(f, s0 + 14, 22, EASE_IN_OUT);
              const checked = i === 0 && f >= sel;
              return (
                <div key={i} style={{display: 'flex', gap: 24 * u, padding: `${20 * u}px ${6 * u}px`, borderTop: `${1 * u}px solid rgba(255,255,255,0.1)`, opacity: p, transform: `translateY(${(1 - p) * 22 * u}px)`, background: checked ? 'rgba(217,183,121,0.06)' : 'transparent', borderRadius: 8 * u}}>
                  {!isPortrait ? (
                    <div style={{width: 130 * u, flexShrink: 0, color: b.colors.gold, fontWeight: 600, fontSize: 19 * u, lineHeight: 1.5}}>
                      {r.cite[0]}
                      <br />
                      {r.cite[1]}
                    </div>
                  ) : null}
                  <div style={{flex: 1}}>
                    {isPortrait ? <div style={{color: b.colors.gold, fontWeight: 600, fontSize: 20 * u * fs, marginBottom: 4 * u}}>{r.cite.join(' · ')}</div> : null}
                    <div style={{color: '#fff', fontWeight: 700, fontSize: 23 * u * fs, marginBottom: 6 * u}}>{r.title}</div>
                    <div style={{color: b.colors.mist, fontSize: 19 * u * fs, lineHeight: 1.6}}>{highlight(r.snippet, r.hits, hp, b.colors.gold)}</div>
                  </div>
                  <div style={{width: 34 * u, height: 34 * u, flexShrink: 0, borderRadius: 9 * u, border: `${2 * u}px solid ${checked ? b.colors.gold : 'rgba(255,255,255,0.3)'}`, background: checked ? b.colors.gold : 'transparent', display: 'flex', alignItems: 'center', justifyContent: 'center', alignSelf: 'center'}}>
                    {checked ? <Icon name="check" size={26 * u} color={b.colors.navy} at={sel} stroke={3} /> : null}
                  </div>
                </div>
              );
            })}
          </div>
          <div style={{color: b.colors.steel, fontSize: 18 * u * fs, marginTop: 10 * u * resOpen, opacity: prog(f, sel, 14), maxHeight: resOpen * 60 * u, overflow: 'hidden'}}>काम लाग्ने नजिरमा थिचेर राख्नुहोस्।</div>
        </div>
      </Content>
    </AbsoluteFill>
  );
};

/* ================================================================== CaseInput */
export const CaseInput: React.FC<{
  kicker?: string;
  lines?: Line[];
  quote?: string;
  chips?: {icon: string; text: string; at?: any}[];
  typeAt?: any;
  sendAt?: any;
  button?: string;
}> = ({kicker, lines, quote = '“छिमेकीले मेरो जग्गा मिचेर तारबार लगायो। फिरादपत्र चाहियो।”', chips = [
  {icon: 'doc', text: 'नेपाली, English वा Romanized मा'},
  {icon: 'mic', text: 'लेख्न मन नभए बोलेर भन्नुहोस्'},
  {icon: 'clip', text: 'वा कागजको PDF, Word वा फोटो राख्नुहोस्'},
], typeAt, sendAt, button = 'Niti AI लाई दिनुहोस्'}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u, W, padX, isPortrait} = useLayout();
  const at = useAnchor();
  const t0 = at(typeAt, 10);
  const tq = typed(quote, f, t0, 22);
  const s0 = at(sendAt, tq.endFrame + 20);
  const cardW = isPortrait ? W - padX * 1.2 : Math.min(W * 0.46, 940 * u);
  const fs = isPortrait ? 1.25 : 1.24;
  const cp = prog(f, 0, 24);
  return (
    <AbsoluteFill>
      <Backdrop theme="light" />
      <Content style={{flexDirection: isPortrait ? 'column' : 'row', alignItems: 'center', justifyContent: 'center', gap: 70 * u, padding: `0 ${padX * (isPortrait ? 0.6 : 1)}px`}}>
        {kicker || lines ? (
          <div style={{flex: isPortrait ? undefined : 1, maxWidth: isPortrait ? '100%' : W * 0.36}}>
            <Heading kicker={kicker} lines={lines} dark={false} />
          </div>
        ) : null}
        <div style={{width: cardW, background: b.colors.paper, borderRadius: 30 * u, padding: 40 * u, boxShadow: `0 ${30 * u}px ${80 * u}px rgba(18,26,46,0.12)`, border: `${1.5 * u}px solid ${b.colors.line}`, opacity: cp, transform: `translateY(${(1 - cp) * 50 * u}px)`, fontFamily: b.fonts.body}}>
          <div style={{background: b.colors.cream, border: `${1.5 * u}px solid ${b.colors.line}`, borderRadius: 20 * u, padding: 26 * u}}>
            <div style={{fontWeight: 600, color: b.colors.ink, fontSize: 21 * u * fs, marginBottom: 14 * u}}>नमुना मुद्दा</div>
            <div style={{background: '#fff', border: `${1.5 * u}px solid ${b.colors.line}`, borderRadius: 14 * u, padding: `${18 * u}px ${22 * u}px`, minHeight: 64 * u, color: b.colors.ink, fontSize: 25 * u * fs, lineHeight: 1.55}}>
              {tq.shown}
              {f < s0 ? <Caret color={b.colors.crimson} h={28 * u} /> : null}
            </div>
          </div>
          <div style={{marginTop: 30 * u, display: 'flex', flexDirection: 'column', gap: 16 * u}}>
            {chips.map((c, i) => {
              const c0 = at(c.at, 8 + i * 10);
              const p = prog(f, c0, 16);
              return (
                <div key={i} style={{display: 'flex', alignItems: 'center', gap: 16 * u, opacity: p, transform: `translateX(${(1 - p) * -20 * u}px)`}}>
                  <span style={{color: b.colors.goldDeep, fontWeight: 600, fontSize: 21 * u * fs, width: 40 * u}}>({['क', 'ख', 'ग', 'घ'][i]})</span>
                  <Icon name={c.icon} size={30 * u * fs} color={b.colors.slate} at={c0} />
                  <span style={{color: b.colors.ink, fontSize: 24 * u * fs}}>{c.text}</span>
                </div>
              );
            })}
          </div>
          <div style={{display: 'flex', justifyContent: 'flex-end', marginTop: 30 * u, paddingTop: 24 * u, borderTop: `${1.5 * u}px solid ${b.colors.line}`}}>
            <span style={{background: f >= s0 ? b.colors.navy2 : b.colors.ink, color: '#fff', fontWeight: 600, fontSize: 23 * u * fs, padding: `${16 * u}px ${30 * u}px`, borderRadius: 14 * u, transform: `scale(${f >= s0 && f < s0 + 8 ? 0.95 : 1})`}}>{button}</span>
          </div>
        </div>
      </Content>
    </AbsoluteFill>
  );
};

/* ================================================================== NitiProgress */
export const NitiProgress: React.FC<{
  kicker?: string;
  lines?: Line[];
  steps?: string[];
  activeStep?: number;
  items?: {text: string; at?: any}[];
  done?: string;
  doneAt?: any;
}> = ({kicker, lines, steps = ['मुद्दाको कुरा लेख्नुहोस्', 'Niti AI ले आफैँ खोज्छ', 'जाँचेर निकाल्नुहोस्'], activeStep = 2, items = [{text: 'तथ्य निकालियो'}, {text: 'मिल्दो नजिर खोजियो'}, {text: 'लागू हुने कानून खोजियो'}], done = 'मस्यौदा तयार भयो। अब जाँच्नुहोस्।', doneAt}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u, W, padX, isPortrait} = useLayout();
  const at = useAnchor();
  const {duration} = useSceneTiming();
  const cardW = isPortrait ? W - padX * 1.2 : Math.min(W * 0.46, 940 * u);
  const fs = isPortrait ? 1.25 : 1.24;
  const times = items.map((it, i) => at(it.at, 16 + i * Math.max(18, Math.floor((duration - 60) / items.length))));
  const d0 = at(doneAt, Math.min(duration - 26, times[times.length - 1] + 26));
  return (
    <AbsoluteFill>
      <Backdrop theme="light" />
      <Content style={{flexDirection: isPortrait ? 'column' : 'row', alignItems: 'center', justifyContent: 'center', gap: 70 * u, padding: `0 ${padX * (isPortrait ? 0.6 : 1)}px`}}>
        {kicker || lines ? (
          <div style={{flex: isPortrait ? undefined : 1, maxWidth: isPortrait ? '100%' : W * 0.36}}>
            <Heading kicker={kicker} lines={lines} dark={false} />
          </div>
        ) : null}
        <div style={{width: cardW, fontFamily: b.fonts.body}}>
          {/* step header */}
          <div style={{display: 'flex', justifyContent: 'space-between', position: 'relative', marginBottom: 40 * u, opacity: prog(f, 0, 16)}}>
            <div style={{position: 'absolute', top: 27 * u, left: '12%', right: '12%', height: 2 * u, background: b.colors.line}}>
              <div style={{height: '100%', width: `${prog(f, 4, 30) * 50}%`, background: b.colors.ink}} />
            </div>
            {steps.map((s, i) => {
              const active = i + 1 === activeStep;
              const past = i + 1 < activeStep;
              return (
                <div key={i} style={{display: 'flex', flexDirection: 'column', alignItems: 'center', width: '33%', zIndex: 1}}>
                  <div style={{width: 56 * u, height: 56 * u, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 22 * u, background: active ? b.colors.crimson : past ? b.colors.ink : '#fff', color: active || past ? '#fff' : b.colors.muted, border: active || past ? 'none' : `${2 * u}px solid ${b.colors.line}`, transform: `scale(${active ? 1 + 0.06 * Math.sin(f / 8) * (1 - prog(f, d0, 10)) : 1})`}}>
                    {toDeva(i + 1)}
                  </div>
                  <div style={{marginTop: 12 * u, fontSize: 19 * u * fs, color: active ? b.colors.ink : b.colors.muted, fontWeight: active ? 700 : 500, textAlign: 'center'}}>{s}</div>
                </div>
              );
            })}
          </div>
          {/* agent card */}
          <div style={{background: b.colors.ink, borderRadius: 22 * u, padding: `${18 * u}px ${30 * u}px ${22 * u}px`, boxShadow: `0 ${30 * u}px ${80 * u}px rgba(18,26,46,0.25)`, opacity: prog(f, 4, 20), transform: `translateY(${(1 - prog(f, 4, 24)) * 40 * u}px)`}}>
            {items.map((it, i) => {
              const t = times[i];
              const working = f >= t - 20 && f < t;
              const ok = f >= t;
              return (
                <div key={i} style={{display: 'flex', alignItems: 'center', gap: 20 * u, padding: `${22 * u}px 0`, borderBottom: `${1 * u}px solid rgba(255,255,255,0.1)`, opacity: f >= t - 24 ? 1 : 0.35}}>
                  <div style={{width: 40 * u, height: 40 * u, borderRadius: '50%', background: ok ? b.colors.gold : 'transparent', border: ok ? 'none' : `${2.5 * u}px solid rgba(217,183,121,0.6)`, borderTopColor: working ? b.colors.gold : undefined, transform: working ? `rotate(${f * 18}deg)` : undefined, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                    {ok ? <Icon name="check" size={26 * u} color={b.colors.ink} at={t} stroke={3} /> : null}
                  </div>
                  <span style={{color: '#fff', fontWeight: 600, fontSize: 25 * u * fs}}>{it.text}</span>
                  <span style={{marginLeft: 'auto', color: b.colors.gold, fontSize: 30 * u}}>+</span>
                </div>
              );
            })}
            <div style={{color: b.colors.gold, fontWeight: 600, fontSize: 22 * u * fs, paddingTop: 20 * u, opacity: prog(f, d0, 16)}}>{done}</div>
          </div>
        </div>
      </Content>
    </AbsoluteFill>
  );
};

/* ================================================================== DraftReview */
export const DraftReview: React.FC<{
  kicker?: string;
  lines?: Line[];
  court?: string;
  docTitle?: string;
  parties?: string;
  rows?: {k: string; v: string; empty?: boolean}[];
  note?: string;
  pending?: string;
  approve?: string;
  approved?: string;
  approveAt?: any;
  exportAt?: any;
  emptyAt?: any;
}> = ({kicker, lines, court = 'श्री काठमाडौं जिल्ला अदालतमा चढाएको', docTitle = 'फिरादपत्र', parties = 'वादी विरुद्ध प्रतिवादी', rows = [
  {k: 'मुद्दा', v: 'जग्गा खिचोला'},
  {k: 'नजिर', v: 'ने.का.प. २०८२, नि.नं. ११३९९'},
  {k: 'दफा', v: 'मुलुकी देवानी संहिता, दफा २७७'},
  {k: 'बिगो रु.', v: '[..........]', empty: true},
], note = 'बिगो नखुलेकाले रातो कोष्ठकमा खाली छ। Niti AI ले अनुमान गर्दैन।', pending = 'जाँच्न बाँकी', approve = 'जाँचेँ, approve गर्नुहोस्', approved = 'Approve भयो', approveAt, exportAt, emptyAt}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u, W, H, padX, isPortrait} = useLayout();
  const at = useAnchor();
  const {duration} = useSceneTiming();
  const ap = at(approveAt, Math.round(duration * 0.6));
  const ex = at(exportAt, Math.min(duration - 24, ap + 30));
  const em = at(emptyAt, 30);
  const paperW = isPortrait ? W - padX * 2 : Math.min(W * 0.5, 980 * u);
  const fs = isPortrait ? 1.2 : 1.2;
  const pp = prog(f, 0, 26);
  const isApproved = f >= ap;
  // cursor targets the approve button (bottom-right of the paper column)
  const colLeft = isPortrait ? (W - paperW) / 2 : W - padX - paperW;
  const btnX = colLeft + paperW * 0.62;
  const btnY = isPortrait ? H * 0.74 : H * 0.8;
  return (
    <AbsoluteFill>
      <Backdrop theme="cream" />
      <Content style={{flexDirection: isPortrait ? 'column' : 'row', alignItems: 'center', justifyContent: isPortrait ? 'center' : 'space-between', gap: 60 * u, padding: `0 ${padX}px`}}>
        {kicker || lines ? (
          <div style={{flex: isPortrait ? undefined : 1, maxWidth: isPortrait ? '100%' : W * 0.36}}>
            <Heading kicker={kicker} lines={lines} dark={false} />
          </div>
        ) : null}
        <div style={{width: paperW, fontFamily: b.fonts.body}}>
          <div style={{background: '#fff', borderRadius: 8 * u, padding: `${44 * u}px ${46 * u}px`, boxShadow: `0 ${30 * u}px ${70 * u}px rgba(18,26,46,0.16), 0 ${2 * u}px ${6 * u}px rgba(18,26,46,0.08)`, borderLeft: `${4 * u}px solid ${b.colors.line}`, opacity: pp, transform: `translateY(${(1 - pp) * 80 * u}px) rotate(${(1 - pp) * -1.5}deg)`}}>
            <div style={{textAlign: 'center', color: b.colors.ink, fontSize: 22 * u * fs, fontWeight: 600}}>{court}</div>
            <div style={{textAlign: 'center', color: b.colors.ink, fontSize: 30 * u * fs, fontWeight: 700, fontFamily: b.fonts.display, textDecoration: 'underline', textUnderlineOffset: 8 * u, margin: `${12 * u}px 0 ${8 * u}px`}}>{docTitle}</div>
            <div style={{textAlign: 'center', color: b.colors.slate, fontSize: 20 * u * fs, marginBottom: 18 * u}}>{parties}</div>
            {rows.map((r, i) => {
              const r0 = 12 + i * 8;
              const p = prog(f, r0, 16);
              const pulse = r.empty ? 0.5 + 0.5 * Math.sin(Math.max(0, f - em) / 6) : 0;
              return (
                <div key={i} style={{display: 'flex', justifyContent: 'space-between', padding: `${16 * u}px 0`, borderTop: `${1 * u}px solid ${b.colors.line}`, fontSize: 21 * u * fs, opacity: p}}>
                  <span style={{color: b.colors.muted}}>{r.k}</span>
                  {r.empty ? (
                    <span style={{color: b.colors.crimson, background: b.colors.crimsonTint, padding: `${2 * u}px ${10 * u}px`, borderRadius: 6 * u, outline: f >= em ? `${2 * u}px solid rgba(179,38,62,${0.25 + 0.5 * pulse * (1 - prog(f, ap, 10))})` : 'none', outlineOffset: 3 * u}}>{r.v}</span>
                  ) : (
                    <span style={{color: b.colors.ink, fontWeight: 500}}>{r.v}</span>
                  )}
                </div>
              );
            })}
            <div style={{borderTop: `${1 * u}px solid ${b.colors.line}`, paddingTop: 22 * u, color: b.colors.muted, fontSize: 19 * u * fs}}>अधिवक्ताको दस्तखत ..........</div>
          </div>
          <div style={{display: 'flex', alignItems: 'center', gap: 16 * u, marginTop: 26 * u, opacity: prog(f, 20, 16)}}>
            <span style={{opacity: 1 - prog(f, ap, 8), width: isApproved ? 0 : undefined, overflow: 'hidden', whiteSpace: 'nowrap'}}>
              <Pill text={pending} bg={b.colors.sand} color={b.colors.ink} size={21 * fs} />
            </span>
            <div style={{flex: 1, textAlign: 'center', border: `${2 * u}px solid ${isApproved ? b.colors.green : b.colors.crimson}`, background: isApproved ? b.colors.green : 'transparent', color: isApproved ? '#fff' : b.colors.crimson, borderRadius: 16 * u, padding: `${16 * u}px 0`, fontWeight: 600, fontSize: 22 * u * fs, transform: `scale(${f >= ap && f < ap + 8 ? 0.97 : 1})`}}>
              {isApproved ? '✓ ' + approved : approve}
            </div>
          </div>
          <FadeUp at={em} style={{color: b.colors.muted, fontSize: 19 * u * fs, marginTop: 16 * u}}>{note}</FadeUp>
        </div>
      </Content>
      {/* Word export chip */}
      <div style={{position: 'absolute', right: isPortrait ? W * 0.5 - 150 * u : padX - 20 * u, top: isPortrait ? H * 0.14 : H * 0.12, opacity: prog(f, ex, 16), transform: `translateY(${(1 - prog(f, ex, 22)) * 30 * u}px)`}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 14 * u, background: '#fff', borderRadius: 16 * u, padding: `${14 * u}px ${22 * u}px`, boxShadow: `0 ${20 * u}px ${50 * u}px rgba(18,26,46,0.18)`, fontFamily: b.fonts.ui, fontWeight: 600, color: '#1F4E9E', fontSize: 24 * u}}>
          <Icon name="word" size={40 * u} color="#1F4E9E" at={ex} />
          Word मा निकाल्नुहोस् (.docx)
        </div>
      </div>
      <Cursor path={[{at: ap - 30, x: btnX + 160 * u, y: btnY + 120 * u}, {at: ap - 2, x: btnX, y: btnY}, {at: ap, x: btnX, y: btnY, click: true}, {at: ap + 30, x: btnX + 30 * u, y: btnY + 20 * u}]} />
    </AbsoluteFill>
  );
};

/* ================================================================== HearingDesk */
export const HearingDesk: React.FC<{
  kicker?: string;
  lines?: Line[];
  title?: string;
  sampleNote?: string;
  days?: {d: string; n: string; tag?: string; dot?: boolean; today?: boolean}[];
  cases?: {no: string; court: string; status: string; at?: any}[];
}> = ({kicker, lines, title = 'आज अदालत जानु छैन · भोलि १ पेशी', sampleNote = 'नमुना डेस्क (मुद्दा नम्बर बनावटी हुन्)', days = [
  {d: 'आज', n: '१३', tag: 'बिदा', today: true},
  {d: 'सोम', n: '१४', dot: true},
  {d: 'मंगल', n: '१५'},
  {d: 'बुध', n: '१६'},
  {d: 'बिहि', n: '१७'},
  {d: 'शुक्र', n: '१८'},
  {d: 'शनि', n: '१९', tag: 'बिदा'},
], cases = [
  {no: '०८३-CP-०००१', court: 'काठमाडौं जिल्ला अदालत, भोलि पेशी', status: 'पेशी सूचीमा परेको'},
  {no: '०८२-CP-०००२', court: 'नयाँ पेशी तोकिएको मिति आफैँ आयो', status: 'पात्रोमा बस्यो'},
  {no: '०८२-CR-०००३', court: 'हिजोको पेशीमा आदेश भयो', status: 'आफैँ थपियो'},
]}) => {
  const f = useSceneFrame();
  const b = useBrand();
  const {u, W, padX, isPortrait} = useLayout();
  const at = useAnchor();
  const cardW = isPortrait ? W - padX * 1.2 : Math.min(W * 0.58, 1120 * u);
  const fs = isPortrait ? 1.2 : 1.18;
  const visDays = isPortrait ? days.slice(0, 5) : days;
  return (
    <AbsoluteFill>
      <Backdrop theme="light" />
      <Content style={{flexDirection: isPortrait ? 'column' : 'row', alignItems: 'center', justifyContent: 'center', gap: 70 * u, padding: `0 ${padX * (isPortrait ? 0.6 : 1)}px`}}>
        {kicker || lines ? (
          <div style={{flex: isPortrait ? undefined : 1, maxWidth: isPortrait ? '100%' : W * 0.34}}>
            <Heading kicker={kicker} lines={lines} dark={false} />
          </div>
        ) : null}
        <div style={{width: cardW, fontFamily: b.fonts.body, background: '#fff', borderRadius: 28 * u, padding: 36 * u, boxShadow: `0 ${30 * u}px ${80 * u}px rgba(18,26,46,0.12)`, border: `${1.5 * u}px solid ${b.colors.line}`, opacity: prog(f, 0, 20), transform: `translateY(${(1 - prog(f, 0, 24)) * 50 * u}px)`}}>
          <div style={{color: b.colors.muted, fontSize: 18 * u * fs}}>आज, मंसिर १३</div>
          <div style={{color: b.colors.ink, fontFamily: b.fonts.display, fontWeight: 700, fontSize: 32 * u * fs, margin: `${6 * u}px 0 ${22 * u}px`}}>{title}</div>
          <div style={{display: 'grid', gridTemplateColumns: `repeat(${visDays.length}, 1fr)`, gap: 10 * u}}>
            {visDays.map((d, i) => {
              const p = prog(f, 6 + i * 3, 14);
              const red = d.tag === 'बिदा';
              return (
                <div key={i} style={{borderRadius: 14 * u, border: `${d.today ? 3 : 1.5}px solid ${d.today ? b.colors.crimson : b.colors.line}`, background: red ? b.colors.crimsonTint : '#fff', padding: `${12 * u}px 0`, textAlign: 'center', opacity: p, transform: `translateY(${(1 - p) * 14 * u}px)`}}>
                  <div style={{fontSize: 17 * u * fs, color: red ? b.colors.crimson : b.colors.muted}}>{d.d}</div>
                  <div style={{fontSize: 30 * u * fs, fontWeight: 700, color: red ? b.colors.crimson : b.colors.ink, fontFamily: b.fonts.display}}>{d.n}</div>
                  <div style={{height: 20 * u, fontSize: 15 * u, color: b.colors.crimson}}>{d.tag ?? (d.dot ? <span style={{display: 'inline-block', width: 10 * u, height: 10 * u, borderRadius: '50%', background: '#2B4FD8'}} /> : '')}</div>
                </div>
              );
            })}
          </div>
          <div style={{marginTop: 24 * u}}>
            {cases.map((c, i) => {
              const c0 = at(c.at, 24 + i * 16);
              const p = prog(f, c0, 18);
              const tag = prog(f, c0 + 12, 14);
              return (
                <div key={i} style={{display: 'flex', alignItems: 'center', gap: 18 * u, padding: `${18 * u}px ${20 * u}px`, background: '#F6F5F1', borderRadius: 16 * u, marginBottom: 12 * u, opacity: p, transform: `translateX(${(1 - p) * 40 * u}px)`}}>
                  <Icon name="calendar" size={36 * u} color={b.colors.slate} at={c0} />
                  <div style={{flex: 1}}>
                    <div style={{fontWeight: 700, color: b.colors.ink, fontSize: 22 * u * fs, fontFamily: b.fonts.ui}}>{c.no}</div>
                    <div style={{color: b.colors.slate, fontSize: 19 * u * fs}}>{c.court}</div>
                  </div>
                  <span style={{opacity: tag, transform: `scale(${0.9 + 0.1 * tag})`}}>
                    <Pill text={c.status} bg={b.colors.greenTint} color={b.colors.green} size={17 * fs} />
                  </span>
                </div>
              );
            })}
          </div>
          <div style={{color: b.colors.muted, fontSize: 15 * u * fs, marginTop: 8 * u}}>{sampleNote}</div>
        </div>
      </Content>
    </AbsoluteFill>
  );
};
