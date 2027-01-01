// 配信するファイルの点検（ビルドはないので、その代わり）：スクリプトの構文と、index.html・GLB の参照先がそろっているか
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const root = path.join(__dirname, '..'), html = fs.readFileSync(path.join(root, 'index.html'), 'utf8'), bad = [];
const refs = [...html.matchAll(/(?:src|href)="((?:js|assets)\/[^"]+)"/g)].map(m => m[1]);
for (const f of new Set(refs)) { if (!fs.existsSync(path.join(root, f))) bad.push('見つからない: ' + f); }
const js = fs.readdirSync(path.join(root, 'js')).filter(f => f.endsWith('.js'));
for (const f of js) { try { execFileSync(process.execPath, ['--check', path.join(root, 'js', f)], { stdio: 'pipe' }); } catch (e) { bad.push('構文エラー: js/' + f + '\n' + e.stderr); } if (!refs.includes('js/' + f)) bad.push('index.html から読まれていない: js/' + f); }
if (bad.length) { console.error(bad.join('\n')); process.exit(1); }
console.log(`OK：スクリプト ${js.length} 本、参照 ${new Set(refs).size} 件`);
