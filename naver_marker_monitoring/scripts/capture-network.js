// Captures xhr/fetch network traffic from fin.land.naver.com/map by driving a
// real Chrome instance. Spawns chrome.exe directly with a TCP CDP port and
// attaches via playwright-core's connectOverCDP, instead of using
// playwright's own launch() (which crashes on this machine with
// STATUS_STACK_BUFFER_OVERRUN when it uses the default --remote-debugging-pipe
// transport — see the playwright_chrome_crash_workaround memory).
//
// Usage: node scripts/capture-network.js
// Output: capture_results.json in this directory (method/url/status/postData/headers/body
// for every xhr/fetch response seen).
//
// IMPORTANT: fin.land.naver.com rate-limits/blocks aggressively. Space out runs;
// don't loop this tightly while testing or the IP gets nginx-level blocked (403).

const { chromium } = require('playwright-core');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const CHROME_PATH = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const USER_DATA_DIR = path.join(__dirname, '..', '.chrome-profile-cdp');
const PORT = 9222;
const HEADLESS = false; // headless mode triggered 429s from this site's bot detection; headed did not

const results = [];

function waitForPort(port, timeoutMs) {
  return new Promise((resolve, reject) => {
    const start = Date.now();
    const tryOnce = () => {
      const http = require('http');
      const req = http.get(`http://127.0.0.1:${port}/json/version`, (res) => {
        res.resume();
        resolve();
      });
      req.on('error', () => {
        if (Date.now() - start > timeoutMs) reject(new Error('timeout waiting for CDP port'));
        else setTimeout(tryOnce, 300);
      });
    };
    tryOnce();
  });
}

(async () => {
  fs.mkdirSync(USER_DATA_DIR, { recursive: true });

  console.log('Spawning chrome.exe directly with --remote-debugging-port ...');
  const chromeArgs = [
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${USER_DATA_DIR}`,
    '--no-first-run',
    '--no-default-browser-check',
  ];
  if (HEADLESS) chromeArgs.push('--headless=new', '--disable-gpu');
  chromeArgs.push('about:blank');

  const chromeProc = spawn(CHROME_PATH, chromeArgs, { stdio: 'ignore', detached: false });
  chromeProc.on('exit', (code, sig) => console.log(`chrome.exe process exited early: code=${code} sig=${sig}`));

  await waitForPort(PORT, 20000);
  console.log('CDP port is up. Connecting with Playwright...');

  const browser = await chromium.connectOverCDP(`http://127.0.0.1:${PORT}`);
  browser.on('disconnected', () => console.log('EVENT: browser disconnected'));
  const context = browser.contexts()[0] || (await browser.newContext());
  const page = context.pages()[0] || (await context.newPage());
  page.on('crash', () => console.log('EVENT: page crashed'));
  page.on('close', () => console.log('EVENT: page closed'));
  page.on('pageerror', (err) => console.log('PAGEERROR:', err.message));

  page.on('response', async (res) => {
    const req = res.request();
    const type = req.resourceType();
    const url = req.url();
    if (type === 'xhr' || type === 'fetch') {
      let body = null;
      try {
        const ct = res.headers()['content-type'] || '';
        if (ct.includes('json')) {
          const text = await res.text();
          body = text.length > 3000 ? text.slice(0, 3000) + '...[truncated]' : text;
        }
      } catch (e) {
        body = `<error reading body: ${e.message}>`;
      }
      results.push({ method: req.method(), url, status: res.status(), postData: req.postData(), headers: req.headers(), body });
      console.log(`[${type}] ${req.method()} ${res.status()} ${url}`);
    }
  });

  console.log('Navigating to fin.land.naver.com/map ...');
  await page.goto('https://fin.land.naver.com/map', { waitUntil: 'domcontentloaded', timeout: 60000 });
  console.log('DOM loaded. Waiting for hydration ...');
  await page.waitForTimeout(5000);

  if (!page.isClosed()) {
    try {
      const box = page.viewportSize() || { width: 1280, height: 800 };
      const cx = box.width / 2;
      const cy = box.height / 2;
      await page.mouse.move(cx, cy);
      for (let i = 0; i < 5; i++) {
        if (page.isClosed()) throw new Error('closed mid-zoom');
        await page.mouse.wheel(0, -300); // zoom in enough to trigger marker/cluster loading
        await page.waitForTimeout(1200);
      }
      await page.mouse.move(cx, cy);
      await page.mouse.down();
      await page.mouse.move(cx + 150, cy + 100, { steps: 10 });
      await page.mouse.up();
      await page.waitForTimeout(3000);
    } catch (e) {
      console.log('Interaction step failed (page likely closed):', e.message);
    }
  }

  fs.writeFileSync(path.join(__dirname, '..', 'capture_results.json'), JSON.stringify(results, null, 2), 'utf-8');
  console.log(`Saved ${results.length} xhr/fetch entries to capture_results.json`);

  try { await browser.close(); } catch (e) {}
  chromeProc.kill();
})().catch((e) => {
  console.error('ERROR:', e);
  process.exit(1);
});
