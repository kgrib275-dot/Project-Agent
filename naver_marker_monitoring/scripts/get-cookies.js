// Dumps cookies for fin.land.naver.com / land.naver.com from the persisted
// Chrome profile used by capture-network.js. Useful for testing whether the
// map APIs work via a bare HTTP client (no browser) using a real session's
// cookies, instead of driving a full browser on every poll.
//
// Usage: node scripts/get-cookies.js

const { chromium } = require('playwright-core');
const { spawn } = require('child_process');
const path = require('path');

const CHROME_PATH = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const USER_DATA_DIR = path.join(__dirname, '..', '.chrome-profile-cdp');
const PORT = 9222;

function waitForPort(port, timeoutMs) {
  return new Promise((resolve, reject) => {
    const start = Date.now();
    const tryOnce = () => {
      const http = require('http');
      const req = http.get(`http://127.0.0.1:${port}/json/version`, (res) => { res.resume(); resolve(); });
      req.on('error', () => {
        if (Date.now() - start > timeoutMs) reject(new Error('timeout'));
        else setTimeout(tryOnce, 300);
      });
    };
    tryOnce();
  });
}

(async () => {
  const chromeProc = spawn(CHROME_PATH, [
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${USER_DATA_DIR}`,
    '--headless=new',
    '--no-first-run',
    '--no-default-browser-check',
    'about:blank',
  ], { stdio: 'ignore' });

  await waitForPort(PORT, 20000);
  const browser = await chromium.connectOverCDP(`http://127.0.0.1:${PORT}`);
  const context = browser.contexts()[0];
  const cookies = await context.cookies('https://fin.land.naver.com');
  console.log(JSON.stringify(cookies, null, 2));
  await browser.close();
  chromeProc.kill();
})().catch(e => { console.error(e); process.exit(1); });
