// Run inside the owned synthetic browser fixture. Never contact the player service.
import fs from 'node:fs/promises';
import path from 'node:path';

export async function checkDesktopArt(page, width, check, snap) {
  function scripts() {
    return page.evaluate(() => performance.getEntriesByType('resource')
      .map(item => new URL(item.name).pathname)
      .filter(name => /^\/assets\/phaser-.*\.js$/i.test(name)));
  }
  const before = await scripts();
  check('dashboard loads no Phaser bundle', before, [], before.length === 0);
  await page.getByRole('button', { name: '进入经典关卡', exact: true }).click();
  const canvas = page.locator('.game-canvas-host[data-assets-ready="true"] canvas');
  await canvas.waitFor();
  const loaded = await scripts();
  const bounds = await canvas.boundingBox();
  check('classic engine loaded on demand', { loaded, bounds }, 'Phaser and visible canvas',
    loaded.length > 0 && bounds?.width > 0 && bounds?.height > 0);
  await snap(page, 'classic-' + width);
  await page.locator('.v5-play-nav').getByRole('button', { name: '我的关卡', exact: true }).click();
  await page.locator('.v5-generator select').first().waitFor();

  if (width === 1280) {
    const dir = path.resolve('frontend/public');
    const files = (await fs.readdir(dir, {recursive: true})).filter(f => f.endsWith('.webp'))
      .map(p => '/' + p.split(path.sep).join('/')).sort();
    // Decode sequential small batches. Check all themes, even assets absent on this random playthrough.
    const decoded = await page.evaluate(async urls => {
      const failed = [];
      for (let i = 0; i < urls.length; i += 4) {
        await Promise.all(urls.slice(i, i + 4).map(async url => {
          const img = new Image();
          try {
            img.src = url;
            await img.decode();
            if (!img.naturalWidth || !img.naturalHeight) failed.push(url);
          } catch { failed.push(url); }
        }));
      }
      return { files: urls.length, failed };
    }, files);
    check('browser decodes complete runtime WebP set', decoded, '186 successful WebP decodes',
      decoded.files === 186 && !decoded.failed.length);
  }
}

export async function checkGeneratedArt(page, width, check, snap) {
  const scene = page.locator('.v5-scene[data-loading-textures="false"][data-missing-textures="0"]');
  await scene.locator('canvas').waitFor();
  await page.waitForFunction(() => document.querySelector('.v5-scene')?.dataset.textures?.length > 0);
  const current = await scene.evaluate(el => ({
    theme: el.dataset.theme, background: el.dataset.background,
    textureCount: el.dataset.textures.split(' ').length,
    hotspots: el.querySelectorAll('.v5-hotspots button').length
  }));
  check('generated scene has matching theme and textures', current, 'library archive without missing assets',
    current.theme === 'library-archive' && current.background.endsWith('.webp')
    && current.textureCount > 1 && current.hotspots > 0);
  await snap(page, 'generated-' + width);
}
