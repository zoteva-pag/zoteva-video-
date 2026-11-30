// Bundle once, then render stills and/or the video through the Remotion Node API.
// Usage: node render.mjs --props props.json [--out video.mp4] [--stills 10,200,400 --stills-dir dir]
//        [--scale 0.5] [--codec h264|h265|prores] [--crf 16] [--preset medium] [--frames 0-299]
//        [--concurrency 2] [--muted]
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition, ensureBrowser} from '@remotion/renderer';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const args = Object.fromEntries(
  process.argv.slice(2).reduce((acc, a, i, arr) => {
    if (a.startsWith('--')) acc.push([a.slice(2), arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : true]);
    return acc;
  }, []),
);
const inputProps = JSON.parse(fs.readFileSync(args.props, 'utf8'));
const browserExecutable = process.env.REMOTION_CHROME || null;
const chromiumOptions = {gl: 'swangle'};

const t0 = Date.now();
if (!browserExecutable) await ensureBrowser();
const serveUrl = await bundle({entryPoint: path.join(here, 'src/index.ts'), publicDir: path.join(here, 'public')});
const composition = await selectComposition({serveUrl, id: 'Main', inputProps, browserExecutable, chromiumOptions});
console.log(`bundled in ${((Date.now() - t0) / 1000).toFixed(1)}s — ${composition.width}x${composition.height} @${composition.fps} ${composition.durationInFrames}f`);

if (args.stills) {
  const dir = args['stills-dir'] || '.';
  fs.mkdirSync(dir, {recursive: true});
  for (const fr of String(args.stills).split(',').map(Number)) {
    const out = path.join(dir, `still_${String(fr).padStart(5, '0')}.jpg`);
    await renderStill({composition, serveUrl, inputProps, frame: fr, output: out, imageFormat: 'jpeg', jpegQuality: 92, browserExecutable, chromiumOptions, scale: Number(args['still-scale'] || 1)});
    console.log('still', out);
  }
}

if (args.out) {
  const codec = args.codec || 'h264';
  let frameRange = null;
  if (args.frames) {
    const [a, b] = String(args.frames).split('-').map(Number);
    frameRange = [a, b];
  }
  let last = -1;
  const tmp = args.out.replace(/(\.\w+)$/, '.partial$1');
  await renderMedia({
    composition,
    serveUrl,
    codec,
    outputLocation: tmp,
    inputProps,
    crf: codec === 'prores' ? undefined : Number(args.crf || (codec === 'h265' ? 20 : 16)),
    x264Preset: codec === 'h264' ? args.preset || 'medium' : undefined,
    pixelFormat: codec === 'prores' ? 'yuva444p10le' : 'yuv420p',
    colorSpace: codec === 'prores' ? undefined : 'bt709', // proper limited-range BT.709 (avoids full-range yuvj420p)
    proResProfile: codec === 'prores' ? '4444' : undefined,
    imageFormat: 'jpeg',
    jpegQuality: 95,
    scale: Number(args.scale || 1),
    muted: Boolean(args.muted),
    concurrency: args.concurrency ? Number(args.concurrency) : null,
    frameRange,
    browserExecutable,
    chromiumOptions,
    onProgress: ({progress}) => {
      const p = Math.floor(progress * 20);
      if (p !== last) {
        last = p;
        process.stdout.write(`render ${Math.round(progress * 100)}% (${((Date.now() - t0) / 1000).toFixed(0)}s)\n`);
      }
    },
  });
  fs.renameSync(tmp, args.out); // only a complete render gets the final name
  console.log(`video -> ${args.out} in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
}
