// גרסת הענן: כותב את מדיניות הפרטיות ותנאי השימוש כ-HTML מלא (dist/privacy.html ו-dist/terms.html),
// כדי שגם מי שלא מריץ JavaScript, כמו אייג׳נטים ובוטים, יקבל את הטקסט. רץ אחרי vite build.
import { readFileSync, writeFileSync } from 'node:fs';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

const ROOT = '<div id="root"></div>';
const shell = readFileSync('dist/index.html', 'utf8');
if (!shell.includes(ROOT)) throw new Error('prerender: לא נמצא #root ב-dist/index.html');

const vite = await createServer({
  mode: 'production', appType: 'custom', optimizeDeps: { noDiscovery: true },
  server: { middlewareMode: true, hmr: false, ws: false },
});
try {
  for (const [file, component] of [['privacy', 'Privacy'], ['terms', 'Terms']]) {
    const page = (await vite.ssrLoadModule(`/src/${component}.jsx`)).default;
    const html = renderToStaticMarkup(createElement(page));
    const title = html.match(/<h1[^>]*>([^<]+)<\/h1>/)[1];
    writeFileSync(`dist/${file}.html`, shell
      .replace(/<title>[^<]*<\/title>/, () => `<title>${title} · גמלע Wise</title>`)
      .replace(ROOT, () => `<div id="root">${html}</div>`));
  }
} finally {
  await vite.close();
}
