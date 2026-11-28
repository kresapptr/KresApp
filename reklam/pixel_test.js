// kres.app'i gerçek tarayıcıda açar, Pixel'in yüklenip PageView gönderdiğini kontrol eder.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  const hits = [];
  p.on('request', r => { const u = r.url(); if (u.includes('facebook.com/tr')) hits.push(u); });
  await p.goto('https://kres.app/?utm_source=pixel_test', { waitUntil: 'networkidle', timeout: 60000 });
  await p.waitForTimeout(5000);
  const html = await p.content();
  console.log('pixel.js sayfada:', html.includes('pixel.js'));
  console.log('fbq tanımlı:', await p.evaluate(() => typeof window.fbq));
  console.log('Meta istekleri:', hits.length);
  hits.forEach(h => { const u = new URL(h); console.log(' ', u.searchParams.get('ev'), u.searchParams.get('id')); });
  await b.close();
  process.exit(hits.some(h => h.includes('ev=PageView')) ? 0 : 1);
})();
