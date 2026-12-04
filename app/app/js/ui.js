// 底稿 · UI 基础件

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

export function esc(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

const ICONS = {
  grid: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>',
  layers: '<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 13 9 5 9-5"/><path d="m3 17 9 5 9-5"/>',
  wand: '<path d="m4 20 10-10"/><path d="M14 4v3M18.5 5.5l-2 2M20 10h-3M17 15.5l-2-2"/><circle cx="14" cy="10" r="1.6"/>',
  check: '<path d="m4 12 5 5L20 6"/>',
  checkSquare: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="m8 12 3 3 5-6"/>',
  sparkles: '<path d="M12 3v4M12 17v4M3 12h4M17 12h4"/><path d="M6.3 6.3 8.5 8.5M15.5 15.5l2.2 2.2M17.7 6.3 15.5 8.5M8.5 15.5l-2.2 2.2"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  swap: '<path d="M4 8h13l-3-3M20 16H7l3 3"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1-1.5 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h8"/>',
  download: '<path d="M12 3v12"/><path d="m7 11 5 5 5-5"/><path d="M4 20h16"/>',
  upload: '<path d="M12 16V4"/><path d="m7 9 5-5 5 5"/><path d="M4 20h16"/>',
  trash: '<path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M6 7v13h12V7"/><path d="M10 11v6M14 11v6"/>',
  edit: '<path d="M4 20h4l10-10-4-4L4 16v4Z"/><path d="m13 6 4 4"/>',
  archive: '<rect x="3" y="4" width="18" height="4" rx="1"/><path d="M5 8v12h14V8"/><path d="M10 12h4"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  chevronDown: '<path d="m6 9 6 6 6-6"/>',
  chevronRight: '<path d="m9 6 6 6-6 6"/>',
  alert: '<path d="M12 3 2 21h20L12 3Z"/><path d="M12 9v5M12 17v.5"/>',
  shield: '<path d="M12 3 5 6v6c0 5 3.5 8 7 9 3.5-1 7-4 7-9V6l-7-3Z"/>',
  book: '<path d="M4 4h7a3 3 0 0 1 3 3v13a2.5 2.5 0 0 0-2.5-2.5H4V4Z"/><path d="M20 4h-3a3 3 0 0 0-3 3v13a2.5 2.5 0 0 1 2.5-2.5H20V4Z"/>',
  pin: '<path d="M12 17v4"/><path d="M8 3h8l-1 7 3 3v2H6v-2l3-3-1-7Z"/>',
  star: '<path d="m12 3 2.6 5.6 6.1.7-4.5 4.2 1.2 6-5.4-3-5.4 3 1.2-6L3.3 9.3l6.1-.7L12 3Z"/>',
  refresh: '<path d="M21 12a9 9 0 1 1-2.6-6.4"/><path d="M21 3v6h-6"/>',
  file: '<path d="M14 3H6v18h12V7l-4-4Z"/><path d="M14 3v4h4"/>',
  fix: '<path d="m14 7 3 3"/><path d="M5 19 15 9l-3-3L2 16v3h3Z"/><path d="M17 3v4M21 7h-4"/>',
  key: '<circle cx="8" cy="12" r="4"/><path d="M12 12h9l-2 2M17 12v3"/>',
  database: '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
  terminal: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m7 9 3 3-3 3M13 15h4"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.5"/>',
  eye: '<path d="M2 12s3.6-6 10-6 10 6 10 6-3.6 6-10 6-10-6-10-6Z"/><circle cx="12" cy="12" r="2.6"/>',
  filter: '<path d="M3 5h18l-7 8v6l-4-2v-4L3 5Z"/>',
  more: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
  send: '<path d="m3 11 18-8-8 18-2-8-8-2Z"/>',
  print: '<path d="M6 9V3h12v6"/><rect x="3" y="9" width="18" height="8" rx="1"/><path d="M6 14h12v7H6v-7Z"/>',
  bolt: '<path d="M13 2 4 14h7l-1 8 9-12h-7l1-8Z"/>',
};

export function icon(name, cls = 'ico') {
  const p = ICONS[name] || ICONS.info;
  return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true">${p}</svg>`;
}

/* ---------------- 格式化 ---------------- */
export function fmtDate(ts, withTime = false) {
  if (!ts) return '—';
  const s = String(ts).replace('T', ' ');
  return withTime ? s.slice(0, 16) : s.slice(0, 10);
}

export function fmtRel(ts) {
  if (!ts) return '';
  const d = new Date(String(ts).replace(' ', 'T'));
  if (isNaN(d)) return String(ts).slice(0, 10);
  const diff = (Date.now() - d.getTime()) / 1000;
  if (diff < 60) return '刚刚';
  if (diff < 3600) return Math.floor(diff / 60) + ' 分钟前';
  if (diff < 86400) return Math.floor(diff / 3600) + ' 小时前';
  if (diff < 86400 * 30) return Math.floor(diff / 86400) + ' 天前';
  return `${d.getMonth() + 1}月${d.getDate()}日`;
}

export function fmtNum(n) {
  n = Number(n || 0);
  if (n >= 10000) return (n / 10000).toFixed(n >= 100000 ? 0 : 1) + ' 万';
  return n.toLocaleString('zh-CN');
}

export function fmtMinutes(m) {
  m = Number(m || 0);
  if (m < 60) return `${m} 分钟`;
  const h = m / 60;
  return (h >= 10 ? h.toFixed(0) : h.toFixed(1)) + ' 小时';
}

/* ---------------- Toast ---------------- */
export function toast(msg, type = '') {
  const root = $('#toast-root');
  const el = document.createElement('div');
  el.className = 'toast ' + type;
  el.innerHTML = (type === 'ok' ? icon('check') : type === 'bad' ? icon('alert') : icon('info')) + `<span>${esc(msg)}</span>`;
  root.appendChild(el);
  setTimeout(() => {
    el.style.transition = 'opacity .3s, transform .3s';
    el.style.opacity = '0';
    el.style.transform = 'translateY(6px)';
    setTimeout(() => el.remove(), 320);
  }, 2600);
}

/* ---------------- 抽屉 ---------------- */
let drawerEls = null;

export function openDrawer({ title, sub = '', body = '', foot = '', onMount, width }) {
  closeDrawer(true);
  const root = $('#drawer-root');
  const mask = document.createElement('div');
  mask.className = 'drawer-mask';
  const d = document.createElement('div');
  d.className = 'drawer';
  if (width) d.style.width = width;
  d.innerHTML = `
    <div class="drawer-head">
      <div>
        <div class="drawer-title">${esc(title)}</div>
        ${sub ? `<div class="drawer-sub">${esc(sub)}</div>` : ''}
      </div>
      <button class="drawer-close" data-drawer-close>${icon('x')}</button>
    </div>
    <div class="drawer-body"></div>
    ${foot ? `<div class="drawer-foot">${foot}</div>` : ''}
  `;
  d.querySelector('.drawer-body').innerHTML = body;
  root.appendChild(mask);
  root.appendChild(d);
  requestAnimationFrame(() => { mask.classList.add('show'); d.classList.add('show'); });
  const close = () => closeDrawer();
  mask.addEventListener('click', close);
  d.querySelector('[data-drawer-close]').addEventListener('click', close);
  const onKey = (e) => { if (e.key === 'Escape') { close(); } };
  document.addEventListener('keydown', onKey);
  drawerEls = { mask, d, onKey };
  if (onMount) onMount(d);
  return d;
}

export function closeDrawer(immediate = false) {
  if (!drawerEls) return;
  const { mask, d, onKey } = drawerEls;
  document.removeEventListener('keydown', onKey);
  drawerEls = null;
  if (immediate) { mask.remove(); d.remove(); return; }
  mask.classList.remove('show');
  d.classList.remove('show');
  setTimeout(() => { mask.remove(); d.remove(); }, 220);
}

export function drawerBody() { return drawerEls ? drawerEls.d.querySelector('.drawer-body') : null; }
export function drawerFoot() { return drawerEls ? drawerEls.d.querySelector('.drawer-foot') : null; }
export function drawerRoot() { return drawerEls ? drawerEls.d : null; }

/* ---------------- 确认框 ---------------- */
export function confirmDialog({ title, message, confirmText = '确认', cancelText = '取消', danger = false }) {
  return new Promise((resolve) => {
    const root = $('#modal-root');
    const mask = document.createElement('div');
    mask.className = 'modal-mask';
    mask.innerHTML = `
      <div class="modal">
        <div class="modal-head">${esc(title)}</div>
        <div class="modal-body">${message || ''}</div>
        <div class="modal-foot">
          <button class="btn" data-no>${esc(cancelText)}</button>
          <button class="btn ${danger ? 'btn-accent' : 'btn-ink'}" data-yes>${esc(confirmText)}</button>
        </div>
      </div>`;
    root.appendChild(mask);
    requestAnimationFrame(() => mask.classList.add('show'));
    const done = (v) => {
      mask.classList.remove('show');
      setTimeout(() => mask.remove(), 160);
      resolve(v);
    };
    mask.querySelector('[data-yes]').onclick = () => done(true);
    mask.querySelector('[data-no]').onclick = () => done(false);
    mask.addEventListener('click', (e) => { if (e.target === mask) done(false); });
    const onKey = (e) => {
      if (e.key === 'Escape') { document.removeEventListener('keydown', onKey); done(false); }
      if (e.key === 'Enter') { document.removeEventListener('keydown', onKey); done(true); }
    };
    document.addEventListener('keydown', onKey);
  });
}

/* ---------------- 复制 ---------------- */
export async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (e) {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
      return true;
    } catch (e2) {
      return false;
    }
  }
}

/* ---------------- 下载 ---------------- */
export function downloadText(filename, text, type = 'text/plain;charset=utf-8') {
  const blob = new Blob([text], { type });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/* ---------------- 空状态 ---------------- */
export function emptyState({ mark = '空', title, desc = '', action = '' }) {
  return `<div class="empty">
    <div class="empty-mark">${esc(mark)}</div>
    <h3>${esc(title)}</h3>
    ${desc ? `<p>${desc}</p>` : ''}
    ${action}
  </div>`;
}

/* ---------------- 极简 Markdown ---------------- */
export function mdLite(text) {
  const src = String(text || '');
  const lines = src.split('\n');
  let out = [];
  let inList = false;
  let inCode = false;
  let codeBuf = [];
  for (const raw of lines) {
    const line = raw;
    if (line.trim().startsWith('```')) {
      if (inCode) {
        out.push(`<pre class="code-block">${esc(codeBuf.join('\n'))}</pre>`);
        codeBuf = []; inCode = false;
      } else {
        inCode = true;
      }
      continue;
    }
    if (inCode) { codeBuf.push(line); continue; }
    const h = line.match(/^(#{1,4})\s+(.*)$/);
    if (h) {
      if (inList) { out.push('</ul>'); inList = false; }
      out.push(`<h${h[1].length}>${inline(h[2])}</h${h[1].length}>`);
      continue;
    }
    if (/^\s*[-*]\s+/.test(line)) {
      if (!inList) { out.push('<ul>'); inList = true; }
      out.push(`<li>${inline(line.replace(/^\s*[-*]\s+/, ''))}</li>`);
      continue;
    }
    if (/^\s*\d+[.、]\s+/.test(line)) {
      if (!inList) { out.push('<ul>'); inList = true; }
      out.push(`<li>${inline(line.replace(/^\s*\d+[.、]\s+/, ''))}</li>`);
      continue;
    }
    if (inList) { out.push('</ul>'); inList = false; }
    if (!line.trim()) { continue; }
    if (/^>\s?/.test(line)) { out.push(`<blockquote>${inline(line.replace(/^>\s?/, ''))}</blockquote>`); continue; }
    out.push(`<p>${inline(line)}</p>`);
  }
  if (inList) out.push('</ul>');
  if (inCode && codeBuf.length) out.push(`<pre class="code-block">${esc(codeBuf.join('\n'))}</pre>`);
  return out.join('\n');
}

function inline(s) {
  return esc(s)
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code>$1</code>');
}

/* ---------------- 其他 ---------------- */
export function debounce(fn, ms = 220) {
  let t;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
}

export function sevBadge(sev) {
  const map = { blocker: '阻断', major: '主要', minor: '次要', info: '提示' };
  return `<span class="sev-badge sev-${sev}">${map[sev] || sev}</span>`;
}

export function kindTag(kind, label) {
  return `<span class="kind-tag kind-${esc(kind)}"><i></i>${esc(label || kind)}</span>`;
}

export function scoreRing(score, tone) {
  const r = 56, c = 2 * Math.PI * r;
  const off = c * (1 - Math.max(0, Math.min(100, score)) / 100);
  return `<div class="ring ${tone || ''}">
    <svg viewBox="0 0 132 132">
      <circle class="track" cx="66" cy="66" r="${r}"/>
      <circle class="bar" cx="66" cy="66" r="${r}" stroke-dasharray="${c}" stroke-dashoffset="${c}"/>
    </svg>
    <div class="ring-num">${score}<small>／100</small></div>
  </div>`;
}

export function animateRing(root) {
  requestAnimationFrame(() => {
    root.querySelectorAll('.ring .bar').forEach((el) => {
      const total = parseFloat(el.getAttribute('stroke-dasharray')) || 1;
      const cur = parseFloat(el.getAttribute('stroke-dashoffset')) || 0;
      el.style.strokeDashoffset = total;
      requestAnimationFrame(() => { el.style.strokeDashoffset = cur; });
    });
  });
}
