// Génère les icônes PNG de l'appli à partir de dessins SVG, avec le navigateur de Playwright.
// Usage : node scripts/icons.cjs (depuis app/). Les PNG produits sont commités.
const { chromium } = require('playwright');
const path = require('path');

const out = path.join(__dirname, '..', 'public', 'icons');
const svg = (rounded, scale) => `
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="${rounded ? 112 : 0}" fill="#a3283a"/>
  <g transform="translate(256 256) scale(${scale}) translate(-256 -256)">
    <g fill="none" stroke="#fff4dc" stroke-width="46" stroke-linecap="round" stroke-linejoin="round">
      <path d="M256 132V380M112 140L200 256L112 372M400 140L312 256L400 372M200 256H312"/>
    </g>
  </g>
</svg>`;

const targets = [
  { file: 'icon-192.png', size: 192, rounded: true, scale: 1 },
  { file: 'icon-512.png', size: 512, rounded: true, scale: 1 },
  // « maskable » : fond plein, dessin dans la zone sûre centrale (Android découpe l'icône)
  { file: 'icon-maskable-512.png', size: 512, rounded: false, scale: 0.75 },
  { file: 'apple-touch-icon.png', size: 180, rounded: false, scale: 0.85 },
];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  for (const t of targets) {
    await page.setViewportSize({ width: t.size, height: t.size });
    await page.setContent(`<html><body style="margin:0">${svg(t.rounded, t.scale).replace('<svg ', `<svg width="${t.size}" height="${t.size}" `)}</body></html>`);
    await page.screenshot({ path: path.join(out, t.file), omitBackground: true });
    console.log(t.file);
  }
  await browser.close();
})();
