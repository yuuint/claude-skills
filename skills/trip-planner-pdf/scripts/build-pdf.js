#!/usr/bin/env node
/**
 * HTML → PDF（puppeteer-core／ページ番号・フッタ付き）
 *
 *   npm install puppeteer-core        # 初回のみ。Chromium はダウンロードしない
 *   node build-pdf.js <input.html> [output.pdf] [--footer "文書名 ／ Rev.1"]
 *
 * インストール済みの Chrome を使うため、追加のブラウザ取得は発生しない。
 * ページ番号が不要なら build-pdf.sh（依存ゼロ）で足りる。
 */

const fs = require('fs');
const path = require('path');

const CHROME_CANDIDATES = [
  process.env.CHROME_PATH,
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Chromium.app/Contents/MacOS/Chromium',
  '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
  '/usr/bin/chromium-browser',
].filter(Boolean);

function findChrome() {
  const found = CHROME_CANDIDATES.find((p) => fs.existsSync(p));
  if (!found) {
    throw new Error('Chrome が見つかりません。CHROME_PATH を設定してください。');
  }
  return found;
}

async function main() {
  const args = process.argv.slice(2);
  const footerIdx = args.indexOf('--footer');
  const footerText = footerIdx >= 0 ? args[footerIdx + 1] : '';
  const positional = args.filter((a, i) => {
    if (a === '--footer') return false;
    if (footerIdx >= 0 && i === footerIdx + 1) return false;
    return true;
  });

  const input = positional[0];
  if (!input || !fs.existsSync(input)) {
    console.error('使い方: node build-pdf.js <input.html> [output.pdf] [--footer "テキスト"]');
    process.exit(1);
  }
  const inputAbs = path.resolve(input);
  const output = path.resolve(positional[1] || inputAbs.replace(/\.html$/, '.pdf'));

  let puppeteer;
  try {
    puppeteer = require('puppeteer-core');
  } catch {
    console.error('puppeteer-core がありません。`npm install puppeteer-core` を実行するか、');
    console.error('ページ番号が不要なら build-pdf.sh を使ってください。');
    process.exit(1);
  }

  const browser = await puppeteer.launch({
    executablePath: findChrome(),
    args: ['--no-sandbox', '--disable-gpu'],
  });

  try {
    const page = await browser.newPage();
    await page.goto('file://' + inputAbs, { waitUntil: 'networkidle0' });

    const style = 'font-size:7pt; color:#8b95a1; width:100%; padding:0 12mm;'
      + ' font-family:"Hiragino Sans","Noto Sans JP",sans-serif;';

    await page.pdf({
      path: output,
      format: 'A4',
      printBackground: true,
      margin: { top: '14mm', bottom: '16mm', left: '12mm', right: '12mm' },
      displayHeaderFooter: true,
      headerTemplate: '<div></div>',
      footerTemplate:
        `<div style="${style} display:flex; justify-content:space-between;">` +
        `<span>${escapeHtml(footerText)}</span>` +
        `<span><span class="pageNumber"></span> / <span class="totalPages"></span></span>` +
        `</div>`,
    });
  } finally {
    await browser.close();
  }

  const kb = Math.round(fs.statSync(output).size / 1024);
  console.log(`✅ ${output}（${kb} KB）`);
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}

main().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
