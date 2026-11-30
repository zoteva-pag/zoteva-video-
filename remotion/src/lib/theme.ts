import React, {createContext, useContext} from 'react';
import {useVideoConfig} from 'remotion';

export type Brand = {
  name: string;
  url: string;
  logo?: string; // path under /public
  logoNeedsLightBg?: boolean;
  colors: Record<string, string>;
  fonts: {display: string; body: string; ui: string};
  numerals?: 'deva' | 'latin';
};

// Defaults = Hello Wokil (measured from hellowokil.com computed styles, Nov 2026).
export const HELLO_WOKIL: Brand = {
  name: 'Hello Wokil',
  url: 'hellowokil.com',
  logo: 'products/hello-wokil/logo.png',
  logoNeedsLightBg: true,
  colors: {
    navy: '#0E1A33',
    navy2: '#13234A',
    navyGlow: '#203566',
    ink: '#121A2E',
    cream: '#F7F4ED',
    paper: '#FFFFFF',
    sand: '#EFEADF',
    gold: '#D9B779',
    goldDeep: '#8A6A2C',
    crimson: '#B3263E',
    crimsonTint: '#FDECEF',
    green: '#0F6E5A',
    greenTint: '#E8F5F0',
    slate: '#4A5168',
    muted: '#5F667B',
    line: '#E4DFD3',
    mist: '#C8D0E4',
    steel: '#9AA6C4',
  },
  fonts: {
    display: "'Noto Serif Devanagari', 'Noto Serif', Georgia, serif",
    body: "'Noto Sans Devanagari', 'Inter', system-ui, sans-serif",
    ui: "'Inter', 'Noto Sans Devanagari', system-ui, sans-serif",
  },
  numerals: 'deva',
};

export const BrandContext = createContext<Brand>(HELLO_WOKIL);
export const CaptionReserveContext = createContext<boolean>(false);
export const useBrand = () => useContext(BrandContext);

export function mergeBrand(b?: Partial<Brand>): Brand {
  if (!b) return HELLO_WOKIL;
  return {
    ...HELLO_WOKIL,
    ...b,
    colors: {...HELLO_WOKIL.colors, ...(b.colors || {})},
    fonts: {...HELLO_WOKIL.fonts, ...(b.fonts || {})},
  } as Brand;
}

/** Responsive layout: everything is sized in `u` (1u = 1px at 1080 short side). */
export function useLayout() {
  const {width: W, height: H} = useVideoConfig();
  const u = Math.min(W, H) / 1080;
  const orientation: 'landscape' | 'portrait' | 'square' = W > H * 1.1 ? 'landscape' : H > W * 1.1 ? 'portrait' : 'square';
  // title-safe margins (broadcast 90% title safe, plus platform UI room on vertical)
  const padX = orientation === 'landscape' ? W * 0.085 : W * 0.075;
  const padTop = orientation === 'portrait' ? H * 0.12 : H * 0.1;
  const padBottom = orientation === 'portrait' ? H * 0.17 : H * 0.1;
  const captions = useContext(CaptionReserveContext);
  // bottom zone kept free for burned-in captions (and platform UI on vertical video)
  const reserve = captions ? (orientation === 'portrait' ? H * 0.2 : H * 0.11) : 0;
  // `isPortrait` = stacked layouts (portrait AND square); side-by-side only in true landscape.
  return {W, H, u, orientation, padX, padTop, padBottom, reserve, isPortrait: orientation !== 'landscape'};
}

const DEVA = ['०', '१', '२', '३', '४', '५', '६', '७', '८', '९'];
export const toDeva = (s: string | number) => String(s).replace(/[0-9]/g, (d) => DEVA[+d]);
export const fmtNum = (n: number, numerals: 'deva' | 'latin' = 'deva') => {
  const s = Math.round(n).toLocaleString('en-US');
  return numerals === 'deva' ? toDeva(s) : s;
};

export const SceneTimingContext = createContext<{tf: number; duration: number; anchors: Record<string, number>; words: any[]}>({
  tf: 0,
  duration: 1,
  anchors: {},
  words: [],
});
export const SceneTimingProvider = SceneTimingContext.Provider;
export const useSceneTiming = () => useContext(SceneTimingContext);

export const e = React.createElement;
