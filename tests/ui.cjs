// Smoke checks against a running local studio using Playwright and Chrome.
// Use RF_UI_SCREENSHOTS for optional screenshots and RF_UI_EDIT=1 for the
// create/edit/export test in a disposable local data directory.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const url = process.env.RF_UI_URL || 'http://127.0.0.1:8765';
const shots = process.env.RF_UI_SCREENSHOTS;

async function check() {
  if (shots) fs.mkdirSync(shots, { recursive: true });
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const errors = [];
  try {
    const page = await browser.newPage({ viewport: { width: 1420, height: 1020 } });
    page.setDefaultTimeout(12000);
    page.on('pageerror', (err) => errors.push(err.message));
    await page.addInitScript(() => {
      localStorage.setItem('rf.language', sessionStorage.getItem('checkHebrew') ? 'he' : 'en');
      localStorage.setItem('rf.theme', sessionStorage.getItem('checkHebrew') ? 'light' : 'dark');
    });
    const capture = async (name) => {
      await page.evaluate(async () => await document.fonts.ready);
      await page.waitForTimeout(280);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      assert.ok(overflow <= 1, name + ' layout out of bounds by ' + overflow + 'px');
      if (shots) await page.screenshot({ path: path.join(shots, name + '.png'), fullPage: true });
    };
    await page.goto(url);
    await page.getByText('Local engine online').waitFor();
    await capture('studio');
    await page.getByRole('button', { name: 'Try a brief' }).click();
    await page.getByText('Earth at a standstill').click();
    assert.match(await page.locator('#brief').inputValue(), /Earth/);
    await page.getByRole('button', { name: 'Advanced' }).click();
    await page.locator('#preset-select').selectOption('Science and Space');
    await capture('advanced');
    await page.getByRole('button', { name: 'Advanced' }).click();
    const demo = page.getByRole('button', { name: 'Play demonstration' });
    if (await demo.isVisible()) {
      await demo.click();
      await page.waitForFunction(() => document.querySelector('.demo-player')?.currentTime > 0);
      await page.getByRole('button', { name: /עברית · 10s/ }).click();
      await page.waitForFunction(() => document.querySelector('.demo-player')?.currentSrc.includes('/hebrew/') &&
        document.querySelector('.demo-player').currentTime > 0);
      await page.keyboard.press('Escape');
    }
    if (process.env.RF_UI_EDIT === '1') {
      await page.getByRole('link', { name: 'Asset library' }).click();
      await page.getByRole('button', { name: 'Upload media' }).click();
      await page.locator('input[type=file]').setInputFiles(path.resolve('examples/earth/thumbnail.jpg'));
      await page
        .getByLabel('Source and license')
        .fill('Local ReelForge demonstration. Blue Marble imagery by NASA/GSFC.');
      await page.getByRole('button', { name: 'Add to library' }).click();
      await page.getByRole('heading', { name: 'thumbnail.jpg' }).first().waitFor();
      if (process.env.RF_UI_SPEECH === '1') {
        await page.getByRole('button', { name: 'Upload media' }).click();
        await page.locator('input[type=file]').setInputFiles(path.resolve('examples/earth/dialogue/01.wav'));
        await page.getByLabel('Media role').selectOption('voiceover');
        await page.getByLabel('Source and license').fill('ReelForge local demonstration speech.');
        await page.getByRole('button', { name:'Add to library' }).click();
        await page.getByRole('heading', {name:'01.wav'}).first().waitFor();
      }
      await page.getByRole('link', { name: 'Production studio' }).click();
      await page.getByRole('button', { name: 'Advanced' }).click();
      await page.getByLabel('Production mode').selectOption('demo');
      await page.getByLabel('Duration (seconds)').fill('6');
      await page.getByLabel('Resolution').selectOption('720');
      await page.getByRole('button', { name: 'Generate video' }).click();
      await page.waitForURL(/projects\/.+/);
      await page.locator('.project-video').waitFor({ timeout: 150000 });
      await page.waitForFunction(() => document.querySelector('.project-video')?.readyState >= 2);
      const [archive] = await Promise.all([
        page.waitForEvent('download'),
        page.getByRole('link', { name: 'Project archive' }).click(),
      ]);
      assert.equal(await archive.failure(), null);
      assert.match(archive.suggestedFilename(), /\.zip$/);
      await capture('editor');
      await page.getByRole('tab', { name: 'Layers & effects' }).click();
      await page.getByLabel('Color and effects').selectOption('cool');
      await page.getByLabel('Overlay asset').selectOption({ index: 1 });
      await page.getByRole('button', { name: 'Add point' }).click();
      await page.getByLabel('X %').fill('35');
      await page.getByRole('button', { name: 'Add point' }).click();
      await page.getByLabel('X %').last().fill('60');
      await capture('layers');
      await page.getByRole('tab', { name: 'Scene', exact: true }).click();
      const items = page.locator('.timeline button');
      const initialCount = await items.count();
      await page.getByRole('button', {name:'Add scene'}).click();
      assert.equal(await items.count(), initialCount + 1);
      await page.getByRole('button', {name:'Move earlier'}).click();
      assert.equal(await items.first().getAttribute('class'), 'selected');
      await page.getByRole('button', {name:'Remove scene'}).click();
      assert.equal(await items.count(), initialCount);
      await page.getByLabel('Scene title').fill('A new opening');
      await page.getByRole('button', { name: 'Undo' }).click();
      assert.notEqual(await page.getByLabel('Scene title').inputValue(), 'A new opening');
      await page.getByRole('button', { name: 'Redo' }).click();
      await page.getByRole('button', { name: 'Save version' }).click();
      await page.getByText('Version saved.').waitFor();
      await page.getByRole('tab', { name: 'Layers & effects' }).click();
      assert.equal(await page.getByLabel('Color and effects').inputValue(), 'cool');
      assert.equal(await page.getByLabel('X %').last().inputValue(), '60');
      await page.getByRole('button', { name: 'Render cut' }).click();
      await page.locator('.project-video').waitFor({ timeout: 150000 });
      await page.waitForFunction(() => document.querySelector('.project-video')?.readyState >= 2);
      await capture('rendered-overlay');
      await page.getByRole('tab', { name: 'Revision chat' }).click();
      await page.getByLabel('Revision request').fill('Make the music quieter');
      await page.getByRole('button', { name: 'Apply revision' }).click();
      await page.waitForFunction(() => document.querySelector('textarea')?.value === '');
      await page.getByRole('tab', { name: 'Sound & captions' }).click();
      assert.ok(Number(await page.getByLabel('Music volume').inputValue()) < 0.16);
      if (process.env.RF_UI_SPEECH === '1') {
        await page.getByLabel('Scene recording').selectOption({index:1});
        await page.getByRole('button', {name:'Transcribe recording'}).click();
        await page.getByText('Review transcript', {exact:true}).waitFor({timeout:90000});
        await page.getByLabel('Word 1', {exact:true}).fill('Just imagine');
        await page.getByRole('button',{name:'Split timing'}).first().click();
        assert.equal(await page.getByLabel('Word 2',{exact:true}).inputValue(),'imagine');
        await capture('transcript');
        await page.getByRole('button', {name:'Use transcript and timings'}).click();
        await page.getByLabel('Caption style').selectOption('bold');
        await page.getByLabel('Dark caption background').check();
        await page.getByRole('button', {name:'Save & preview'}).click();
        await page.locator('.project-video').waitFor({timeout:150000});
        await page.waitForFunction(() => document.querySelector('.project-video')?.videoHeight === 640);
        await capture('draft-preview');
        const id = page.url().split('/').pop();
        const summary = await (await page.request.get(url + '/api/projects/' + id)).json();
        assert.equal(summary.preview_quality?.passed, true, JSON.stringify(summary.preview_quality));
      }
      await page.getByRole('button', { name: 'Manage project' }).click();
      await page.getByText('Delete project', { exact: true }).click();
      await page.getByText('Delete project', { exact: true }).click();
      await page.waitForURL(/#\/projects$/);
    }
    for (const route of ['projects', 'assets', 'styles', 'brands', 'settings']) {
      await page.locator('nav a[href="#/' + route + '"],.side-bottom a[href="#/' + route + '"]').click();
      await page.waitForURL('**/#/' + route);
      await capture(route);
    }
    await page.getByRole('button', { name: 'Test connection' }).first().click();
    await page.locator('.provider [role=status]').first().waitFor();
    await page.getByRole('link', { name: 'Production studio' }).click();
    await page.setViewportSize({ width: 390, height: 844 });
    await capture('mobile');
    // Using a temporary page preference avoids mutating the studio's language on disk.
    await page.evaluate(() => sessionStorage.setItem('checkHebrew', '1'));
    await page.reload();
    await page.waitForSelector('html[dir=rtl][data-theme=light]');
    await capture('hebrew');
    await page.getByRole('button', { name: 'פתיחת ניווט' }).click();
    await page.getByRole('link', { name: 'ספריית מדיה' }).click();
    await page.getByRole('heading', { name: 'ספריית מדיה' }).waitFor();
    await capture('hebrew-assets');
    assert.deepEqual(errors, []);
    console.log(
      'PASS: studio, presets, library routes, provider test, mobile, Hebrew RTL, light theme' +
        (process.env.RF_UI_EDIT === '1'
          ? ', upload, local render, archive, edit, undo, redo, layers, overlay rerender, revision and deletion'
          : '') + (process.env.RF_UI_SPEECH === '1' ? ', transcript editing and preview playback' : ''),
    );
  } finally {
    await browser.close();
  }
}

check().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
