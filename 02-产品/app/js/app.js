// 底稿 · 应用外壳与路由
import { api } from './api.js';
import { $, $$, esc, icon, toast, openDrawer, copyText, debounce } from './ui.js';

const NAV = [
  { id: 'dashboard', label: '驾驶舱', icon: 'grid', kicker: '工作台' },
  { id: 'vault', label: '上下文库', icon: 'layers', kicker: '资产' },
  { id: 'compiler', label: '上下文编译', icon: 'wand', kicker: '动作' },
  { id: 'review', label: '交付质检', icon: 'checkSquare', kicker: '动作' },
  { id: 'skills', label: '技能库', icon: 'sparkles', kicker: '资产' },
  { id: 'ledger', label: '工作台账', icon: 'clock', kicker: '记录' },
  { id: 'handoff', label: '交接包', icon: 'swap', kicker: '记录' },
  { id: 'settings', label: '设置', icon: 'settings', kicker: '系统' },
];

const VIEWS = {
  dashboard: () => import('./views/dashboard.js'),
  vault: () => import('./views/vault.js'),
  compiler: () => import('./views/compiler.js'),
  review: () => import('./views/review.js'),
  skills: () => import('./views/skills.js'),
  ledger: () => import('./views/ledger.js'),
  handoff: () => import('./views/handoff.js'),
  settings: () => import('./views/settings.js'),
};

let current = { name: '', params: {} };
let renderSeq = 0;

function parseHash() {
  const raw = location.hash.replace(/^#\/?/, '');
  const [path, qs] = raw.split('?');
  const name = path || 'dashboard';
  const params = {};
  if (qs) new URLSearchParams(qs).forEach((v, k) => { params[k] = v; });
  return { name: VIEWS[name] ? name : 'dashboard', params };
}

function renderNav() {
  const nav = $('#nav');
  nav.innerHTML = NAV.map((n, i) => `
    ${n.id === 'settings' ? '<div class="nav-sep"></div>' : ''}
    <button class="nav-item" data-nav="${n.id}" title="${n.label}">
      ${icon(n.icon)}
      <span class="nav-label">${n.label}</span>
      <span class="badge" data-badge="${n.id}"></span>
    </button>`).join('');
  nav.addEventListener('click', (e) => {
    const b = e.target.closest('[data-nav]');
    if (b) location.hash = '#/' + b.dataset.nav;
  });
}

async function updateBadges() {
  try {
    const h = await api.health();
    const c = h.counts;
    const set = (k, v) => { const el = document.querySelector(`[data-badge="${k}"]`); if (el) el.textContent = v || ''; };
    set('vault', c.items);
    set('skills', c.skills);
  } catch (e) { /* 忽略 */ }
}

export async function render() {
  const { name, params } = parseHash();
  current = { name, params };
  const seq = ++renderSeq;
  const nav = NAV.find(n => n.id === name) || NAV[0];

  $$('.nav-item').forEach(b => b.classList.toggle('active', b.dataset.nav === name));
  $('#crumb').innerHTML = `<span class="crumb-kicker">${esc(nav.kicker)}</span><h1 class="crumb-title">${esc(nav.label)}</h1>`;

  const view = $('#view');
  view.innerHTML = `<div class="empty" style="border-style:solid;background:transparent">
     <div class="empty-mark">·</div><p class="muted">正在打开…</p></div>`;
  try {
    const mod = await VIEWS[name]();
    if (seq !== renderSeq) return;
    await mod.render(view, params, { render, go, help: openHelp });
    if (seq !== renderSeq) return;
    view.scrollTop = 0;
    window.scrollTo({ top: 0 });
  } catch (e) {
    console.error(e);
    if (seq !== renderSeq) return;
    view.innerHTML = `<div class="card card-pad">
      <h3 class="section-title">这一页没能打开</h3>
      <p class="muted">${esc(e.message || '未知错误')}</p>
      <button class="btn btn-ink" onclick="location.reload()">重新加载</button>
    </div>`;
  }
}

export function go(path) {
  location.hash = '#/' + path.replace(/^#?\/?/, '');
}

/* ---------------- 命令面板 ---------------- */
let paletteOpen = false;

export function openPalette(initial = '') {
  if (paletteOpen) return;
  paletteOpen = true;
  const root = $('#palette-root');
  const mask = document.createElement('div');
  mask.className = 'palette-mask';
  mask.innerHTML = `
    <div class="palette">
      <div class="palette-input">
        ${icon('search')}
        <input id="paletteInput" placeholder="搜上下文、技能、交付物，或直接输入动作…" autocomplete="off">
        <kbd style="font-family:var(--mono);font-size:10px;color:var(--ink-3)">ESC</kbd>
      </div>
      <div class="palette-list" id="paletteList"></div>
    </div>`;
  root.appendChild(mask);
  requestAnimationFrame(() => mask.classList.add('show'));
  const input = mask.querySelector('#paletteInput');
  const list = mask.querySelector('#paletteList');
  input.value = initial;
  input.focus();

  const close = () => {
    paletteOpen = false;
    mask.classList.remove('show');
    setTimeout(() => mask.remove(), 140);
    document.removeEventListener('keydown', onKey);
  };
  const onKey = (e) => {
    if (e.key === 'Escape') { e.preventDefault(); close(); }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      const items = $$('.palette-item', list);
      if (!items.length) return;
      const idx = items.findIndex(i => i.classList.contains('on'));
      const next = e.key === 'ArrowDown' ? Math.min(items.length - 1, idx + 1) : Math.max(0, idx - 1);
      items.forEach(i => i.classList.remove('on'));
      items[next].classList.add('on');
      items[next].scrollIntoView({ block: 'nearest' });
    }
    if (e.key === 'Enter') {
      const on = list.querySelector('.palette-item.on') || list.querySelector('.palette-item');
      if (on) on.click();
    }
  };
  document.addEventListener('keydown', onKey);
  mask.addEventListener('click', (e) => { if (e.target === mask) close(); });

  const actions = [
    { kind: '动作', title: '质检一份稿', hint: '粘贴 AI 产出，跑 30+ 条规则', run: () => { close(); go('review?new=1'); }, icon: 'checkSquare' },
    { kind: '动作', title: '编译一个上下文包', hint: '按目的与预算生成开场白', run: () => { close(); go('compiler'); }, icon: 'wand' },
    { kind: '动作', title: '新建上下文条目', hint: '登记一条事实或设定', run: () => { close(); go('vault?new=1'); }, icon: 'plus' },
    { kind: '动作', title: '新建技能卡', hint: '把好方法存下来', run: () => { close(); go('skills?new=1'); }, icon: 'sparkles' },
    { kind: '动作', title: '记一笔工作台账', hint: '记录这次省了多少时间', run: () => { close(); go('ledger?new=1'); }, icon: 'clock' },
    { kind: '动作', title: '生成交接包', hint: '把一件事交给同事', run: () => { close(); go('handoff?new=1'); }, icon: 'swap' },
  ];

  const draw = async (q) => {
    const kw = (q || '').trim();
    let results = [];
    let acts = actions;
    if (kw) {
      acts = actions.filter(a => a.title.includes(kw) || a.kind.includes(kw));
      try {
        const r = await api.search(kw);
        results = [
          ...r.items.map(i => ({ kind: '上下文', title: i.title, sub: i.kind_label, run: () => { close(); go('vault?q=' + encodeURIComponent(kw)); } })),
          ...r.skills.map(s => ({ kind: '技能', title: s.name, sub: `v${s.version} · 用过 ${s.uses} 次`, run: () => { close(); go('skills?q=' + encodeURIComponent(kw)); } })),
          ...r.deliverables.map(d => ({ kind: '交付物', title: d.title, sub: `${d.last_score ?? '—'} 分`, run: () => { close(); go('review?q=' + encodeURIComponent(kw)); } })),
        ].slice(0, 18);
      } catch (e) { /* 忽略 */ }
    }
    let html = '';
    if (acts.length) {
      html += `<div class="palette-group">动作</div>`;
      html += acts.map(a => `<div class="palette-item" data-run="${actions.indexOf(a)}">
        <span class="p-kind">${a.kind}</span><span class="p-title">${esc(a.title)}</span>
        <span style="font-size:11px;color:var(--ink-3)">${esc(a.hint)}</span></div>`).join('');
    }
    if (results.length) {
      html += `<div class="palette-group">搜索结果</div>`;
      html += results.map((r, i) => `<div class="palette-item" data-res="${i}">
        <span class="p-kind">${esc(r.kind)}</span><span class="p-title">${esc(r.title)}</span>
        <span style="font-size:11px;color:var(--ink-3)">${esc(r.sub || '')}</span></div>`).join('');
    }
    if (!html) html = `<div class="palette-empty">没找到。换个词试试，或直接新建一条。</div>`;
    list.innerHTML = html;
    $$('.palette-item', list)[0]?.classList.add('on');
    $$('[data-run]', list).forEach(el => el.onclick = () => acts[+el.dataset.run].run());
    $$('[data-res]', list).forEach(el => el.onclick = () => results[+el.dataset.res].run());
  };

  draw(initial);
  input.oninput = debounce(() => draw(input.value), 180);
  input.onkeydown = (e) => { if (e.key === 'Enter' && !list.querySelector('.palette-item')) draw(input.value); };
}

/* ---------------- 使用手册 ---------------- */
function openHelp() {
  openDrawer({
    title: '十分钟上手底稿',
    sub: '它不是又一个聊天框，是你所有 AI 的"底稿台"',
    width: '620px',
    body: `<div class="md-doc" style="border:0;padding:0;max-height:none">
      <h2>这个产品解决什么</h2>
      <p>你换十个 AI，它都记得你；AI 交十份活，你都敢签字。</p>
      <h2>四步进入工作状态</h2>
      <h3>1. 先存三条背景</h3>
      <p>上下文库 → 新建：一条「我是谁」、一条「我的表达风格」、一条当前项目的「事实」。
      正文用"给 AI 看的口吻"写，越具体越好。</p>
      <h3>2. 编译一次，到处粘贴</h3>
      <p>上下文编译 → 选目的（写方案/写文案/做分析…）→ 选目标 AI → 选预算 → 复制。
      粘到 Claude、ChatGPT、豆包、WorkBuddy 任何一个都行。</p>
      <h3>3. 稿子回来先过一遍</h3>
      <p>交付质检 → 粘贴 → 跑。它会告诉你哪句有法律风险、哪个数字和事实库冲突、
      哪里还留着「待补充」。改完再跑一次，通过了盖章签收。</p>
      <h3>4. 好方法存成技能</h3>
      <p>技能库 → 新建，写清"什么时候用"和"怎么做"。用完可以导出成标准 SKILL.md，
      丢进 Claude Code、Cursor 或 Codex 都能直接用。</p>
      <h2>三个提高上限的用法</h2>
      <ul>
        <li><strong>给事实加校验口径</strong>：在事实正文末尾加一行
        <code>校验：单店加盟=18.8万元；保证金=5万元</code>，质检会自动抓数字冲突。</li>
        <li><strong>让 AI 主动来读你的库</strong>：设置 → MCP，把底稿接进 Claude Desktop，
        以后在 Claude 里说"按我们的口径写"，它真的读得到。</li>
        <li><strong>交接前跑一次</strong>：交接包会自动带上关键事实、已定决策、禁区，
        同事十分钟能接上你三个月的活。</li>
      </ul>
      <h2>它不会做什么</h2>
      <p>不替你写稿、不替你聊天、不上传你的任何数据。本地跑，数据只在这台电脑的
      <code>data/base.db</code> 里。</p>
    </div>`,
    foot: `<button class="btn" data-drawer-close>知道了</button>
           <button class="btn btn-ink" onclick="location.hash='#/vault?new=1'">先建第一条</button>`,
    onMount: (d) => {
      d.querySelectorAll('[data-drawer-close]').forEach(b => b.onclick = () => d.querySelector('.drawer-close').click());
    }
  });
}

/* ---------------- 全局事件 ---------------- */
document.addEventListener('click', (e) => {
  const t = e.target.closest('[data-action]');
  if (!t) return;
  const a = t.dataset.action;
  if (a === 'palette') { e.preventDefault(); openPalette(); }
  else if (a === 'refresh') { render(); updateBadges(); toast('已刷新'); }
  else if (a === 'quick-review') { go('review?new=1'); }
  else if (a === 'help') { openHelp(); }
});

document.addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    openPalette();
  }
});

window.addEventListener('hashchange', render);
window.addEventListener('DOMContentLoaded', async () => {
  renderNav();
  await render();
  updateBadges();
  try {
    const h = await api.health();
    const el = $('#sideStatus');
    if (el) el.innerHTML = `<i class="dot"></i><span>本地运行 · v${h.version}</span>`;
  } catch (e) { /* 忽略 */ }
});

export { current };
