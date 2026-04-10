#!/usr/bin/env node
/**
 * SciMotion Renderer — Puppeteer screencast → MP4
 *
 * Usage: node render.js [animation.html]
 *
 * Requires: puppeteer, ffmpeg
 * Reads manifest.json from ./audio/ for timing.
 */
const puppeteer = require('puppeteer');
const path = require('path');
const fs = require('fs');
const { execSync } = require('child_process');

const BASE = process.cwd();
const HTML_FILE = process.argv[2] || 'animation.html';
const HTML_PATH = path.resolve(BASE, HTML_FILE);
const AUDIO_DIR = path.join(BASE, 'audio');
const OUTPUT_DIR = path.join(BASE, 'output');
const MANIFEST = JSON.parse(fs.readFileSync(path.join(AUDIO_DIR, 'manifest.json'), 'utf8'));

const GAP = 0.8; // seconds between scenes
const EXTRA = 3;  // extra seconds after animation ends

(async () => {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });

  // Calculate total duration from manifest
  const sceneIds = Object.keys(MANIFEST).sort();
  let totalAudio = 0;
  for (const id of sceneIds) {
    totalAudio += MANIFEST[id].duration + GAP;
  }
  totalAudio -= GAP; // no gap after last scene
  const recordDuration = Math.ceil(totalAudio) + EXTRA;

  console.log(`🎬 Scenes: ${sceneIds.length}, Audio: ${totalAudio.toFixed(1)}s, Recording: ${recordDuration}s`);

  // 1. Screencast
  console.log('🚀 Launching browser...');
  const browser = await puppeteer.launch({
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage',
           '--disable-gpu', '--window-size=1920,1080'],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1920, height: 1080 });

  console.log('📄 Loading animation...');
  await page.goto(`file://${HTML_PATH}?render`, { waitUntil: 'networkidle0', timeout: 30000 });
  await page.waitForFunction('window.totalDuration > 0', { timeout: 10000 });

  const webmPath = path.join(OUTPUT_DIR, 'recording.webm');
  console.log('🔴 Recording...');
  const recorder = await page.screencast({ path: webmPath });
  await new Promise(r => setTimeout(r, recordDuration * 1000));
  await recorder.stop();
  await browser.close();
  console.log('⏹️ Recording done.');

  // 2. WebM → MP4
  const videoPath = path.join(OUTPUT_DIR, 'video-only.mp4');
  console.log('🔄 Converting WebM → MP4...');
  execSync(`ffmpeg -y -i "${webmPath}" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -r 30 "${videoPath}"`,
    { stdio: 'inherit' });

  // 3. Merge audio with gaps
  const audioPath = path.join(OUTPUT_DIR, 'audio-merged.mp3');
  console.log('🎵 Merging audio tracks...');
  let ffInputs = '';
  let filterParts = [];
  for (let i = 0; i < sceneIds.length; i++) {
    ffInputs += ` -i "${path.join(AUDIO_DIR, MANIFEST[sceneIds[i]].mp3)}"`;
    if (i > 0) filterParts.push(`aevalsrc=0:d=${GAP}[gap${i}]`);
  }
  let concatChain = '[0:a]';
  for (let i = 1; i < sceneIds.length; i++) concatChain += `[gap${i}][${i}:a]`;
  const n = sceneIds.length * 2 - 1;
  const fc = (filterParts.length ? filterParts.join(';') + ';' : '') +
    concatChain + `concat=n=${n}:v=0:a=1[outa]`;
  execSync(`ffmpeg -y ${ffInputs} -filter_complex "${fc}" -map "[outa]" -c:a libmp3lame -b:a 192k "${audioPath}"`,
    { stdio: 'inherit' });

  // 4. Merge video + audio
  const finalPath = path.join(OUTPUT_DIR, 'final.mp4');
  console.log('🎬 Merging video + audio...');
  execSync(`ffmpeg -y -i "${videoPath}" -i "${audioPath}" -c:v copy -c:a aac -b:a 192k -shortest "${finalPath}"`,
    { stdio: 'inherit' });

  const size = execSync(`du -sh "${finalPath}"`).toString().split('\t')[0];
  console.log(`\n✅ Done! ${finalPath} (${size})`);
})();
