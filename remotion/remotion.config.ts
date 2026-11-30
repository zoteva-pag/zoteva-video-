import {Config} from '@remotion/cli/config';

// Quality-first defaults. render_video.py passes explicit flags too.
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(95);
Config.setPixelFormat('yuv420p');
Config.setCodec('h264');
Config.setCrf(16);
Config.setChromiumOpenGlRenderer('swangle');
