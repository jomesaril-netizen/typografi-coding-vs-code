import { chromium } from 'playwright-core';
import { spawn, execFileSync } from 'node:child_process';
import { mkdtemp, rm, copyFile, access } from 'node:fs/promises';
import { constants } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { once } from 'node:events';
import { parseArgs } from 'node:util';

const {positionals, values} = parseArgs({
  allowPositionals:true,
  options:{
    fps:{type:'string'},
    'with-audio':{type:'boolean'},
  },
});
const [html, output] = positionals;
const rawFps = values.fps;
if (positionals.length !== 2 || !output.toLowerCase().endsWith('.mp4') ||
    (rawFps !== undefined && !['30', '60'].includes(rawFps))) {
  throw Error('Usage: node scripts/render.mjs input.html output.mp4 [--fps 30|60] [--with-audio]');
}
await access(html);
const work = await mkdtemp(path.join(tmpdir(), 'typografi-'));
let browser, encoder;
try {
  browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  const page = await browser.newPage({viewport:{width:576,height:1024}});
  await page.goto(pathToFileURL(path.resolve(html)).href + '?render');
  const { duration, offset, audio, cues, fps: stageFps, silent } = await page.evaluate(() => song);
  if (!(Number.isFinite(duration) && duration > 0 && Number.isFinite(offset) && offset >= 0 && cues.length)) {
    throw Error('Invalid duration, offset, or empty cue list');
  }
  let last = 0;
  for (const cue of cues) {
    if (!(cue.code && last <= cue.at && cue.at < cue.end && cue.end <= duration)) throw Error('Invalid cue: ' + cue.code);
    last = cue.end;
    if (cue.words) {
      if (!Array.isArray(cue.words) || !cue.words.length) throw Error('Empty lyric row');
      const literal = cue.words.map(w=>w.word.replaceAll('\\','\\\\').replaceAll('"','\\"')).join(' ');
      if (cue.code !== 'sing!("'+literal+'");' || cue.at !== cue.words[0].start || cue.end !== cue.words.at(-1).end) {
        throw Error('Teks atau timing berbeda dari sumber kata. Koreksi kata dan bangun ulang cue.');
      }
      let pos = Array.from('sing!("').length, previousEnd = cue.at;
      const expected = [];
      for (const [i,w] of cue.words.entries()) {
        if (!(w.start >= previousEnd && w.start < w.end)) throw Error('Waktu kata tumpang tindih');
        if (w.start > previousEnd) expected.push([w.start,pos]);
        pos += (i ? 1 : 0) + Array.from(w.word.replaceAll('\\','\\\\').replaceAll('"','\\"')).length;
        expected.push([w.end,pos]);
        previousEnd = w.end;
      }
      expected.pop();
      if (cue.initialCount !== 7 || cue.sungCount !== pos || JSON.stringify(cue.marks)!==JSON.stringify(expected)) {
        throw Error('Jangkar ketikan berbeda dari waktu kata; buat ulang dengan prepare.py');
      }
    }
    let time = cue.at, count = cue.initialCount ?? 0;
    for (const [t,n] of cue.marks || []) {
      if (!(time < t && t < last && Number.isInteger(n) && count <= n && n <= Array.from(cue.code).length)) throw Error('Invalid mark: ' + cue.code);
      time = t; count = n;
    }
  }
  const frameMethod = await page.evaluate(()=>typeof window.dashboardFrame==='function'
    ? 'dashboardFrame' : typeof window.macroFrame==='function' ? 'macroFrame' : null);
  const fps = rawFps ? Number(rawFps) : stageFps ?? (frameMethod === 'macroFrame' ? 30 : 60);
  await page.evaluate(async()=>{
    await document.fonts.ready;
    await window.outroReady;
  });
  const args = ['-v','error','-f','image2pipe','-framerate',String(fps),'-vcodec','mjpeg','-i','pipe:0'];
  if (values['with-audio'] && !audio) throw Error('No audio file declared by this project');
  if (audio && (!silent || values['with-audio'])) {
    const file = path.resolve(path.dirname(html),audio);
    await access(file);
    const length = Number(execFileSync(process.env.FFPROBE || 'ffprobe',['-v','error','-show_entries','format=duration','-of','csv=p=0',file],{encoding:'utf8'}).trim());
    if (!(length + 0.025 >= offset + duration)) throw Error('Audio ends before clip');
    args.push('-ss',String(offset),'-i',file,'-map','0:v:0','-map','1:a:0','-c:a','aac','-b:a','192k');
  } else {
    args.push('-an');
  }
  const temp = path.join(work,'render.mp4');
  args.push('-t',String(duration),'-c:v','libx264','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',temp);
  encoder = spawn(process.env.FFMPEG || 'ffmpeg',args,{stdio:['pipe','ignore','inherit'],windowsHide:true});
  const closed = once(encoder,'close');
  closed.catch(()=>{});
  encoder.stdin.on('error',()=>{});
  for (let i=0;i<Math.ceil(duration*fps);i++) {
    let frame;
    if (frameMethod) {
      await page.evaluate(({method,t})=>window[method](t),{method:frameMethod,t:i/fps});
      frame=await page.screenshot({type:'jpeg',quality:96});
    } else {
      const jpg=await page.evaluate(t=>{
        window.drawFrame(t);
        return document.querySelector('canvas').toDataURL('image/jpeg',0.96).split(',')[1];
      },i/fps);
      frame=Buffer.from(jpg,'base64');
    }
    await new Promise((resolve,reject)=>encoder.stdin.write(frame,err=>err?reject(err):resolve()));
  }
  encoder.stdin.end();
  if ((await closed)[0] !== 0) throw Error('FFmpeg render failed');
  await copyFile(temp,output,constants.COPYFILE_EXCL);
} finally {
  encoder?.kill();
  await browser?.close();
  await rm(work,{recursive:true,force:true});
}
