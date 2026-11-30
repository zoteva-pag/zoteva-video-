import React from 'react';
import {Composition} from 'remotion';
import {Main, MainProps} from './Main';

const SAMPLE: MainProps = {
  timeline: {
    fps: 30,
    durationInFrames: 150,
    voice: null,
    scenes: [
      {id: 'hello', type: 'KineticHeadline', from: 0, durationInFrames: 150, transition: 'cut', transitionFrames: 0, camera: 'push-in',
        props: {kicker: 'Hello Wokil', lines: [{text: 'घण्टौँको नजिर खोज,'}, {text: 'अब मिनेटमै।', emphasis: ['मिनेटमै।']}]}, anchors: {}, words: []},
    ],
  },
};

export const Root: React.FC = () => (
  <Composition
    id="Main"
    component={Main as any}
    width={1920}
    height={1080}
    fps={30}
    durationInFrames={150}
    defaultProps={SAMPLE as any}
    calculateMetadata={({props}: any) => ({
      fps: props.timeline.fps ?? 30,
      durationInFrames: props.timeline.durationInFrames ?? 150,
      width: props.width ?? 1920,
      height: props.height ?? 1080,
    })}
  />
);
