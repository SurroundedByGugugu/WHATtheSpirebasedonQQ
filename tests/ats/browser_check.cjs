// Run with node tests/ats/browser_check.cjs <path to playwright module>.
const { chromium } = require(process.argv[2] || 'playwright');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../..');
const web = path.join(root, 'web');
const responses = JSON.parse(execFileSync('python', ['-B', path.join(__dirname, 'browser_fixtures.py')], {
  cwd: root, encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' }
}));
(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  try {
    for (const width of [1440, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 1000 } });
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.route('http://spire.test/**', route => {
        const name = new URL(route.request().url()).pathname.slice(1) || 'index.html';
        return route.fulfill({ body: fs.readFileSync(path.join(web, name)),
          contentType: { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' }[path.extname(name)] });
      });
      await page.addInitScript(data => {
        window.Worker = class {
          postMessage(message) {
            const result = data[message.command || ''];
            if (!result) throw new Error('Missing fixture: ' + message.command);
            setTimeout(() => this.onmessage({ data: { type: 'result', result } }), 0);
          }
        };
      }, responses);
      await page.goto('http://spire.test/');
      await page.locator('#characters button').first().waitFor();
      assert.equal(await page.locator('#characters button').count(), 8);
      assert.equal(await page.locator('#ats-setup').isVisible(), false);
      await page.locator('#private-content').selectOption('original');
      await page.waitForFunction(() => document.querySelectorAll('#characters button').length === 4);
      await page.locator('#private-content').selectOption('ats');
      await page.locator('#ats-setup:not([hidden])').waitFor();
      assert.equal(await page.locator('#characters button').count(), 1);
      assert.equal(await page.locator('#characters button').isDisabled(), true);
      assert.match(await page.locator('#ats-setup-reason').innerText(), /待填充/);
      await page.screenshot({ path: path.join(__dirname, `ats-setup-${width}.png`), fullPage: true });
      async function command(text) {
        if (await page.locator('#action-dialog[open]').count()) await page.keyboard.press('Escape');
        await page.locator('#advanced-commands').evaluate(node => node.open = true);
        await page.locator('#command').fill(text);
        await page.locator('#command-form button').click();
        await page.waitForFunction(() => !document.getElementById('command').disabled);
      }
      await command('/card ats list');
      for (let i = 0; i < 10; i++) {
        await page.locator(`#ats-aurorians button[data-command="/card ats toggle aurorian.ats.ui_${i}"]`).click();
        await page.waitForFunction(n => document.querySelectorAll('#ats-aurorians [aria-pressed="true"]').length === n, i + 1);
      }
      assert.equal(await page.locator('#characters button').isEnabled(), true);
      await page.locator('#characters button').click();
      await page.locator('#game:not([hidden])').waitFor();
      await command('/card testroom battle');
      await command('/card view');
      assert.equal(await page.locator('#ats-grid .ats-tile').count(), 20);
      assert.equal(await page.locator('#ats-grid .ats-tile-rainbow').count(), 1);
      assert.match(await page.locator('#ats-distance').innerText(), /\+5.*1\.25/);
      const tiles = await page.locator('#ats-grid').innerText();
      await page.locator('[data-command="/card end"]').click();
      await page.waitForFunction(() => document.getElementById('ats-distance').textContent.includes('1.20'));
      assert.equal(await page.locator('#ats-grid').innerText(), tiles);
      assert.equal(await page.locator('#ats-grid').evaluate(node => new Set([...node.children].map(c => c.offsetTop)).size), 4);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await page.screenshot({ path: path.join(__dirname, `ats-${width}.png`), fullPage: true });
      await page.locator('#new-run').click();
      assert.equal(await page.locator('#private-content').isDisabled(), true);
      assert.equal(await page.locator('#ats-count').isDisabled(), true);
      assert.deepEqual(errors, []);
      await page.close();
      console.log(`PASS: ATS setup, selection, grid, distance, turn persistence and run lock at ${width}px.`);
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
