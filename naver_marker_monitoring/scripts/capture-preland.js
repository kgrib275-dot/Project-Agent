// One-shot network capture for a single pre.land.naver.com complex detail page.
// Same direct chrome.exe + connectOverCDP approach as capture-network.js (see
// playwright_chrome_crash_workaround memory) — a SINGLE page visit only, no
// zoom/pan looping, to stay well clear of the rate-limit/block seen previously
// on fin.land.naver.com.
//
// Usage: node scripts/capture-preland.js <url>
// Output: preland_capture_results.json in this directory.

const { chromium } = require('playwright-core');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const CHROME_PATH = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const USER_DATA_DIR = path.join(__dirname, '..', '.chrome-profile-cdp');
const PORT = 9222;
const TARGET_URL = process.argv[2];

if (!TARGET_URL) {
  console.error('Usage: node scripts/capture-preland.js <url>');
  process.exit(1);
}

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
    'about:blank',
  ];

  const chromeProc = spawn(CHROME_PATH, chromeArgs, { stdio: 'ignore', detached: false });
  chromeProc.on('exit', (code, sig) => console.log(`chrome.exe process exited early: code=${code} sig=${sig}`));

  await waitForPort(PORT, 20000);
  console.log('CDP port is up. Connecting with Playwright...');

  const browser = await chromium.connectOverCDP(`http://127.0.0.1:${PORT}`);
  const context = browser.contexts()[0] || (await browser.newContext());
  const page = context.pages()[0] || (await context.newPage());

  page.on('response', async (res) => {
    const req = res.request();
    const type = req.resourceType();
    const url = req.url();
    if ((type === 'xhr' || type === 'fetch') && url.includes('/api/')) {
      let body = null;
      try {
        const ct = res.headers()['content-type'] || '';
        if (ct.includes('json')) {
          const text = await res.text();
          body = text.length > 4000 ? text.slice(0, 4000) + '...[truncated]' : text;
        }
      } catch (e) {
        body = `<error reading body: ${e.message}>`;
      }
      results.push({ method: req.method(), url, status: res.status(), postData: req.postData(), body });
      console.log(`[${type}] ${req.method()} ${res.status()} ${url}`);
    }
  });

  console.log(`Navigating to ${TARGET_URL} ...`);
  await page.goto(TARGET_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
  console.log('DOM loaded. Waiting for hydration ...');
  await page.waitForTimeout(8000);
  try {
    await page.waitForLoadState('networkidle', { timeout: 8000 });
  } catch (e) {
    console.log('networkidle wait timed out (continuing):', e.message);
  }
  await page.waitForTimeout(2000);

  fs.writeFileSync(path.join(__dirname, '..', 'preland_capture_results.json'), JSON.stringify(results, null, 2), 'utf-8');
  console.log(`Saved ${results.length} api entries to preland_capture_results.json`);

  try { await browser.close(); } catch (e) {}
  chromeProc.kill();
})().catch((e) => {
  console.error('ERROR:', e);
  process.exit(1);
});
