#!/usr/bin/env node
// Node.js 22+ · no npm dependencies. All mutations are confined to send().
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';

const help = [
  'node bridge.mjs plan release.json',
  'node bridge.mjs upload release.json <game.zip> [--send]',
  'node bridge.mjs itch-snapshot',
  'node bridge.mjs tap-stats release.json <metric> <YYYY-MM-DD> <YYYY-MM-DD>',
].join('\n');
const apiKey = (process.env.ITCH_API_KEY ?? '').trim();
const redact = value => apiKey ? value.replaceAll(apiKey, '[REDACTED]') : value;
const json = value => console.log(redact(JSON.stringify(value, (key, v) =>
  /(^|[_-])(token|secret|cookie|password|authorization|api[_-]?key)($|[_-])/i.test(key)
    ? '[REDACTED]' : v, 2)));
class InputError extends Error {}
function requireThat(ok, message) {
  if (!ok) throw new InputError(message);
}

function readRelease(file, statsOnly = false) {
  let r;
  try {
    const s = fs.statSync(file);
    if (s.isFile() && s.size < 128 * 1024)
      r = JSON.parse(fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, ''));
  } catch { /* Report a safe error without printing untrusted JSON. */ }
  requireThat(r && typeof r === 'object' && !Array.isArray(r), '无法读取发布单。请检查文件路径和 UTF-8 JSON 格式。');
  requireThat(r.platform === 'tap' || (!statsOnly && r.platform === 'itch'), statsOnly
    ? 'tap-stats 需要 TapTap 发布单。' : '仅支持 platform 为 itch 或 tap。');
  const base = { platform: r.platform };
  if (r.platform === 'itch') {
    requireThat(typeof r.target === 'string' && /^[a-z0-9][a-z0-9-]{0,62}\/[a-z0-9][a-z0-9_-]{0,127}:[a-z0-9][a-z0-9_-]{0,63}$/.test(r.target),
      'itch.io 的 target 应为小写的 username/game:html5。');
    base.target = r.target;
  } else {
    for (const key of ['devId', 'appId']) {
      requireThat(typeof r[key] === 'string' && /^[a-zA-Z0-9][a-zA-Z0-9_-]{0,127}$/.test(r[key]),
        '请填写有效的 TapTap ' + key + ' 字符串。');
      base[key] = r[key];
    }
  }
  if (statsOnly) return base;
  requireThat(typeof r.version === 'string' && /^[a-zA-Z0-9][a-zA-Z0-9._+-]{0,79}$/.test(r.version),
    '请填写有效的版本号，例如 1.0.0。');
  requireThat(typeof r.filename === 'string' && /^[^\\/:\x00-\x1f]{1,240}\.zip$/i.test(r.filename),
    'filename 应为 ZIP 文件名，不带目录。例如 game.zip。');
  requireThat(!r.sha256 || typeof r.sha256 === 'string' && /^[\da-f]{64}$/i.test(r.sha256),
    '发布单中的 sha256 格式有误。');
  return { ...base, version: r.version, filename: r.filename, ...(r.sha256 ? { sha256: r.sha256.toLowerCase() } : {}) };
}

// Read central directory only. Never unpack, import or run the uploaded game.
function inspectZip(file) {
  const s = fs.lstatSync(file);
  requireThat(s.isFile() && s.size >= 22, '请选择非空的本地 ZIP 文件，不支持目录或符号链接。');
  const invalid = 'ZIP 目录无效，或为不支持的 ZIP64 / 分卷包。请重新导出普通 ZIP。';
  const fd = fs.openSync(file, 'r');
  function read(offset, length) {
    const b = Buffer.alloc(length);
    requireThat(fs.readSync(fd, b, 0, length, offset) === length, invalid);
    return b;
  }
  try {
    const n = Math.min(s.size, 65535 + 22);
    const end = read(s.size - n, n);
    let e = n - 22;
    while (e >= 0 && !(end.readUInt32LE(e) === 0x06054b50 && e + 22 + end.readUInt16LE(e + 20) === n)) e--;
    requireThat(e >= 0 && end.readUInt32LE(e + 4) === 0, invalid);
    const count = end.readUInt16LE(e + 10);
    const len = end.readUInt32LE(e + 12);
    const offset = end.readUInt32LE(e + 16);
    requireThat(count && count < 65535 && count === end.readUInt16LE(e + 8)
      && len <= 32 * 1024 * 1024 && offset + len === s.size - n + e, invalid);
    const cd = read(offset, len);
    let i = 0, entries = 0;
    for (let j = 0; j < count; j++) {
      requireThat(i + 46 <= len && cd.readUInt32LE(i) === 0x02014b50, invalid);
      const a = cd.readUInt16LE(i + 28);
      const next = i + 46 + a + cd.readUInt16LE(i + 30) + cd.readUInt16LE(i + 32);
      requireThat(a && next <= len, invalid);
      const name = cd.toString('utf8', i + 46, i + 46 + a);
      requireThat(!(cd.readUInt16LE(i + 8) & 1) && !/^[\\/]|[:\\\x00-\x1f]/.test(name)
        && !name.split('/').includes('..') && (cd.readUInt16LE(i + 40) & 0xf000) !== 0xa000,
        'ZIP 含加密、符号链接或不安全路径，请检查后重新打包。');
      if (name === 'index.html') {
        entries++;
        requireThat(cd.readUInt32LE(i + 24) > 0, '根目录的 index.html 为空。');
      }
      i = next;
    }
    requireThat(i === len, invalid);
    requireThat(entries === 1, 'ZIP 根目录需要且只能有一个 index.html，请直接压缩构建目录内的文件。');
    return { bytes: s.size, entries: count };
  } finally { fs.closeSync(fd); }
}
async function verifyPackage(r, file) {
  requireThat(path.basename(file) === r.filename, '实际 ZIP 文件名与发布单 filename 不一致，请核对版本。');
  let contents;
  const h = createHash('sha256');
  try {
    contents = inspectZip(file);
    for await (const chunk of fs.createReadStream(file)) h.update(chunk);
  } catch (e) {
    if (e instanceof InputError) throw e;
    throw new InputError('无法读取 ZIP。请检查路径、格式和读取权限。');
  }
  const sha256 = h.digest('hex');
  requireThat(!r.sha256 || sha256 === r.sha256, 'ZIP 与发布单指定的 SHA-256 不一致，已停止。');
  return { ...contents, sha256 };
}

// On Windows, invoke npm's installed JS bin directly, never cmd.exe or a shell.
function executable(tool) {
  if (process.platform !== 'win32') return [tool];
  for (const dir of (process.env.PATH ?? '').split(path.delimiter)) {
    if (!path.isAbsolute(dir)) continue;
    const exe = path.join(dir, tool + '.exe');
    if (fs.existsSync(exe)) return [exe];
    if (tool !== 'taptap-cli') continue;
    const root = path.join(dir, 'node_modules', '@taptap', 'cli');
    const manifest = path.join(root, 'package.json');
    if (!fs.existsSync(manifest)) continue;
    const { bin } = JSON.parse(fs.readFileSync(manifest, 'utf8'));
    const entry = typeof bin === 'string' ? bin : bin?.[tool];
    if (!entry) continue;
    const script = path.resolve(root, entry);
    if (script.startsWith(root + path.sep) && fs.existsSync(script))
      return script.endsWith('.exe') ? [script] : [process.execPath, script];
  }
  throw new InputError('找不到 ' + tool + '。请按 BRIDGE.md 安装并检查 PATH。');
}
function run(tool, args, capture = false) {
  const [bin, ...prefix] = executable(tool);
  const env = { ...process.env };
  for (const key of Object.keys(env)) if (key.toUpperCase() === 'ITCH_API_KEY') delete env[key];
  const p = spawnSync(bin, [...prefix, ...args], {
    env, shell: false, windowsHide: true, encoding: 'utf8', maxBuffer: 16 * 1024 * 1024,
    stdio: ['ignore', capture ? 'pipe' : 'ignore', 'ignore'],
    timeout: capture ? 60_000 : 30 * 60_000,
  });
  requireThat(p.error?.code !== 'ENOENT', '找不到 ' + tool + '，请先安装并配置 PATH。');
  requireThat(!p.error && p.status === 0, tool + ' 执行失败或超时。请核对登录、版本和权限。若已尝试上传，请在平台核对结果后再重试。');
  if (!capture) return;
  let result;
  try { result = JSON.parse(p.stdout.trim()); } catch { /* Do not echo raw CLI output. */ }
  requireThat(result && typeof result === 'object' && result.ok !== false && result.success !== false && !result.error,
    'TapTap 未返回成功的 JSON，检查 CLI 版本、权限、指标和日期。');
  return result;
}

async function itchGames() {
  requireThat(apiKey, '请将 itch.io 只读接口凭据放入当前进程的 ITCH_API_KEY 环境变量。');
  let response, body;
  try {
    response = await fetch('https://api.itch.io/profile/games', {
      headers: { Authorization: 'Bearer ' + apiKey, Accept: 'application/json' },
      redirect: 'error', signal: AbortSignal.timeout(20_000),
    });
    if (response.ok) body = await response.json();
  } catch { throw new InputError('itch.io 请求失败。请检查网络和响应格式。'); }
  requireThat(response.ok, 'itch.io HTTP ' + response.status + '，请核对凭据及 profile:games 权限。');
  requireThat(Array.isArray(body?.games), 'itch.io 响应格式不符，已停止。');
  return body.games.map(g => ({
    id: g.id, title: g.title, url: g.url, published: g.published ?? null,
    views_count: g.views_count ?? null, downloads_count: g.downloads_count ?? null,
    purchases_count: g.purchases_count ?? null,
    earnings: Array.isArray(g.earnings)
      ? g.earnings.map(({ currency, amount, amount_formatted }) => ({ currency, amount, amount_formatted })) : null,
  }));
}
function matchesTarget(game, target) {
  const [user, slug] = target.split(':')[0].split('/');
  try {
    const u = new URL(game.url);
    return ['https:', 'http:'].includes(u.protocol) && u.host === user + '.itch.io'
      && u.pathname.replace(/\/$/, '') === '/' + slug;
  } catch { return false; }
}
const tapIds = r => ['--dev-id', r.devId, '--app-id', r.appId];
async function send(r, file) {
  if (r.platform === 'itch') {
    const matches = (await itchGames()).filter(g => matchesTarget(g, r.target));
    requireThat(matches.length === 1 && matches[0].published === false,
      '只能推送到本账号有权限且能核实未发布的 itch.io 草稿。公开、未匹配或状态不明的项目已停止。');
    run('butler', ['push', file, r.target, '--userversion', r.version, '--hidden']);
  } else {
    const args = ['upload-h5-package', file, ...tapIds(r)];
    run('taptap-cli', [...args, '--dry-run']);
    run('taptap-cli', [...args, '--yes']);
  }
}
function tapStats(r, metric, start_date, end_date) {
  const metrics = ['pv', 'position', 'launcher_button', 'mini_device', 'mini_ret', 'mini_conversion', 'mini_duration'];
  requireThat(metrics.includes(metric), '支持的 metric 为 ' + metrics.join('、'));
  const valid = d => /^\d{4}-\d{2}-\d{2}$/.test(d) && Number.isFinite(Date.parse(d))
    && new Date(d).toISOString().slice(0, 10) === d;
  requireThat(valid(start_date) && valid(end_date) && start_date <= end_date, '请输入正确的起止日期，格式为 YYYY-MM-DD。');
  const q = { metric, start_date, end_date };
  const data = run('taptap-cli', ['dashboard-stats', 'get', ...tapIds(r), '--format', 'json', '--data', JSON.stringify(q)], true);
  json({ ...r, kind: 'daily', ...q, capturedAt: new Date().toISOString(), data });
}
async function main([action, ...args]) {
  requireThat(Number(process.versions.node.split('.')[0]) >= 22, '需要 Node.js 22 或更高版本。');
  if (!action || action === '--help' || action === '-h') return console.log(help);
  if (action === 'itch-snapshot' && !args.length)
    return json({ platform: 'itch', kind: 'cumulative', games: await itchGames(), capturedAt: new Date().toISOString() });
  if (action === 'tap-stats' && args.length === 4)
    return tapStats(readRelease(args[0], true), ...args.slice(1));
  const sending = action === 'upload' && args.length === 3 && args[2] === '--send';
  requireThat(action === 'plan' && args.length === 1 || action === 'upload' && args.length === 2 || sending, help);
  const release = readRelease(args[0]);
  const info = {
    release, tool: release.platform === 'itch' ? 'butler' : 'taptap-cli',
    scope: release.platform === 'itch' ? '仅核对未发布草稿后隐藏上传' : '仅上传 H5 开发版本，不提审',
  };
  if (action === 'plan') return json({ status: 'plan', ...info });
  const file = path.resolve(args[1]);
  const archive = await verifyPackage(release, file);
  if (!sending) return json({ status: 'local-preview', ...info, archive });
  await send(release, file);
  json({ status: 'upload-command-succeeded', ...info, archive, next: '请在平台后台核实版本、可见性与解析结果。' });
}
main(process.argv.slice(2)).catch(e => {
  console.error(redact(e instanceof InputError ? e.message : '本地执行失败，请检查 CLI 安装与文件权限。'));
  process.exitCode = 1;
});
