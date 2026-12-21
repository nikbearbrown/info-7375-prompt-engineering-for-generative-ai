// Checks every relative Markdown link in the repo: the target file exists and, for #anchors into Markdown, the heading
// exists (GitHub's slug rules: lowercase, punctuation dropped, spaces to dashes). Writes packet/link-check.md.
// Usage: node scripts/check_links.js   (exit 1 if any link is broken)
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const SKIP = new Set(['.git', 'node_modules', 'vendor', '.impeccable']);
// Files the connector and the release workflow create at run time (C17): named in the docs, never in the repo.
const RUNTIME = new Set(['latest.json', 'update.json']);
const walk = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => SKIP.has(e.name) ? [] : e.isDirectory() ? walk(path.join(d, e.name)) : e.name.endsWith('.md') ? [path.join(d, e.name)] : []);
const slug = h => h.trim().toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, '').replace(/\s/g, '-');
const anchors = f => new Set(fs.readFileSync(f, 'utf8').split('\n').filter(l => /^#{1,6}\s/.test(l)).map(l => slug(l.replace(/^#+\s*/, ''))));

// Cited files are looked up everywhere but .git and node_modules (vendored files such as a LICENSE.txt count).
const all = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => ['.git', 'node_modules'].includes(e.name) ? [] : e.isDirectory() ? [path.join(d, e.name) + '/', ...all(path.join(d, e.name))] : [path.join(d, e.name)]);
const paths = all(ROOT).map(p => '/' + path.relative(ROOT, p).replaceAll('\\', '/') + (p.endsWith('/') ? '/' : ''));
const cited = p => paths.some(x => x.endsWith('/' + p));   // `core/agent.js` names proxa-web/js/core/agent.js
// Review reports record an earlier state, and this script's own report quotes paths: neither is re-checked for paths.
const HISTORY = /^(audit\/review-|packet\/link-check\.md)/;
const rows = [];
for (const file of walk(ROOT)) {
  const text = fs.readFileSync(file, 'utf8').replace(/```[\s\S]*?```/g, '');
  for (const [, target] of text.matchAll(/\]\(([^)\s]+)\)/g)) {
    if (/^[a-z]+:/i.test(target)) continue;   // external links are not checked
    const [p, hash] = target.split('#');
    const dest = p ? path.resolve(path.dirname(file), decodeURIComponent(p)) : file;
    let problem = fs.existsSync(dest) ? '' : 'missing file';
    if (!problem && hash && dest.endsWith('.md') && !anchors(dest).has(hash)) problem = `no heading #${hash}`;
    rows.push({ from: path.relative(ROOT, file).replaceAll('\\', '/'), target, problem });
  }
  // File paths cited in `code` must exist too: relative to the file or the repo root, or (a bare name) anywhere.
  // Patterns with *, < or spaces are placeholders and are skipped.
  const from = path.relative(ROOT, file).replaceAll('\\', '/');
  if (HISTORY.test(from)) continue;
  for (const [, p] of text.matchAll(/`([\w.\/-]+\.(?:md|js|json|html|txt|csv|png|ps1|sh|css|mjs)|[\w.-]+(?:\/[\w.-]+)+\/)`/g)) {
    if (p === 'Node.js') continue;   // the runtime, not a file
    if (RUNTIME.has(p)) continue;    // written by the program or the release at run time, never in the repo
    const found = [path.dirname(file), ROOT].some(b => fs.existsSync(path.resolve(b, p))) || cited(p);
    rows.push({ from, target: p, problem: found ? '' : 'cited path not found' });
  }
}
const bad = rows.filter(r => r.problem);
const out = `# Link check\n\n\`node scripts/check_links.js\`, ${new Date().toISOString()}: ${rows.length} relative links in ${new Set(rows.map(r => r.from)).size} files, ${bad.length} broken.\n\n`
  + (bad.length ? '| File | Link | Problem |\n|---|---|---|\n' + bad.map(r => `| ${r.from} | \`${r.target}\` | ${r.problem} |`).join('\n') + '\n' : '');
fs.writeFileSync(path.join(ROOT, 'packet/link-check.md'), out);
console.log(out);
process.exitCode = bad.length ? 1 : 0;
