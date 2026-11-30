// Fonts are bundled from npm (Fontsource, SIL OFL) so renders never depend on a font CDN.
import '@fontsource/noto-serif-devanagari/500.css';
import '@fontsource/noto-serif-devanagari/600.css';
import '@fontsource/noto-serif-devanagari/700.css';
import '@fontsource/noto-sans-devanagari/400.css';
import '@fontsource/noto-sans-devanagari/500.css';
import '@fontsource/noto-sans-devanagari/600.css';
import '@fontsource/noto-sans-devanagari/700.css';
import '@fontsource/noto-serif/600.css';
import '@fontsource/inter/400.css';
import '@fontsource/inter/500.css';
import '@fontsource/inter/600.css';
import '@fontsource/inter/700.css';
import '@fontsource/inter/800.css';

const FACES = [
  '500 40px "Noto Serif Devanagari"',
  '600 40px "Noto Serif Devanagari"',
  '700 40px "Noto Serif Devanagari"',
  '400 40px "Noto Sans Devanagari"',
  '500 40px "Noto Sans Devanagari"',
  '600 40px "Noto Sans Devanagari"',
  '700 40px "Noto Sans Devanagari"',
  '600 40px "Noto Serif"',
  '400 40px Inter',
  '600 40px Inter',
  '700 40px Inter',
];

/** Resolve when every face (both Devanagari and Latin subsets) is loaded. */
export const loadFonts = () =>
  Promise.all(FACES.flatMap((f) => [document.fonts.load(f, 'नजिर खोज १२३'), document.fonts.load(f, 'Hello Wokil 123')])).then(() => document.fonts.ready);
