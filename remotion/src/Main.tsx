import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, Sequence, staticFile} from 'remotion';
import {loadFonts} from './fonts';
import {SCENES} from './registry';
import {Camera, TransitionIn} from './components/Stage';
import {Captions} from './scenes/core';
import {BrandContext, CaptionReserveContext, mergeBrand, SceneTimingProvider} from './lib/theme';

export type MainProps = {
  timeline: any;
  brand?: any;
  assetsBase?: string; // public/ sub-folder holding this project's media
  previewAudio?: boolean;
  width?: number;
  height?: number;
  showSafeArea?: boolean;
};

const MissingScene: React.FC<{type: string}> = ({type}) => (
  <AbsoluteFill style={{background: '#300', color: '#fff', fontSize: 60, justifyContent: 'center', alignItems: 'center'}}>Unknown scene type: {type}</AbsoluteFill>
);

export const Main: React.FC<MainProps> = ({timeline, brand, assetsBase = '', previewAudio = false, width, height, showSafeArea}) => {
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    loadFonts()
      .then(() => continueRender(handle))
      .catch((err) => {
        console.error(err);
        continueRender(handle);
      });
  }, [handle]);
  const b = mergeBrand(brand);
  const portrait = (height ?? 1080) > (width ?? 1920);
  const prefix = (p: string) => (assetsBase && !p.startsWith('products/') ? `${assetsBase}/${p}` : p);
  return (
    <BrandContext.Provider value={b}>
      <CaptionReserveContext.Provider value={Boolean(timeline.captions?.enabled)}>
      <AbsoluteFill style={{background: b.colors.navy}}>
        {timeline.scenes.map((s: any, i: number) => {
          const Comp = SCENES[s.type];
          const tf = s.transitionFrames || 0;
          const props = {...s.props};
          for (const k of ['dir', 'src']) if (typeof props[k] === 'string') props[k] = prefix(props[k]);
          const tfx = s.from - tf < 0 ? s.from : tf;
          // Entrances start ~60% into the incoming transition (no empty stage during wipes/slides).
          // Anchors and word times shift by the same amount, so voice-synced beats keep their exact frame.
          const lead = Math.round(tfx * 0.6);
          const anchors = Object.fromEntries(Object.entries(s.anchors || {}).map(([k, v]: any) => [k, v + lead]));
          const words = (s.words || []).map((w: any) => ({...w, from: w.from + lead, to: w.to + lead}));
          return (
            <Sequence key={s.id + i} from={Math.max(0, s.from - tf)} durationInFrames={s.durationInFrames + tfx} name={`${i + 1}. ${s.id} (${s.type})`}>
              <SceneTimingProvider value={{tf: tfx - lead, duration: s.durationInFrames + lead, anchors, words}}>
                <TransitionIn type={s.transition} frames={s.from - tf < 0 ? 0 : tf}>
                  <Camera camera={s.camera} duration={s.durationInFrames}>
                    {Comp ? <Comp {...props} /> : <MissingScene type={s.type} />}
                  </Camera>
                </TransitionIn>
              </SceneTimingProvider>
            </Sequence>
          );
        })}
        {timeline.captions?.enabled ? <Captions lines={portrait ? timeline.captions.portrait : timeline.captions.landscape} /> : null}
        {previewAudio && timeline.voice?.src ? (
          <Sequence from={Math.round(timeline.voice.delay * timeline.fps)}>
            <Audio src={staticFile(prefix(timeline.voice.src))} />
          </Sequence>
        ) : null}
        {showSafeArea ? <AbsoluteFill style={{border: '2px dashed rgba(255,0,0,0.6)', margin: '5%'}} /> : null}
      </AbsoluteFill>
      </CaptionReserveContext.Provider>
    </BrandContext.Provider>
  );
};
