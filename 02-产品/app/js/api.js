// 底稿 · API 客户端
const BASE = '';

async function req(method, path, body) {
  const opt = { method, headers: {} };
  if (body !== undefined) {
    opt.headers['Content-Type'] = 'application/json';
    opt.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(BASE + path, opt);
  } catch (e) {
    throw new Error('连不上本地服务，请确认启动窗口还开着');
  }
  let json;
  try {
    json = await res.json();
  } catch (e) {
    throw new Error('服务返回了非 JSON 内容（HTTP ' + res.status + '）');
  }
  if (!res.ok || !json.ok) {
    const msg = json?.error?.message || `请求失败（${res.status}）`;
    const err = new Error(msg);
    err.code = json?.error?.code;
    err.status = res.status;
    throw err;
  }
  return json.data;
}

export const api = {
  health: () => req('GET', '/api/health'),
  settings: {
    get: () => req('GET', '/api/settings'),
    save: (data) => req('POST', '/api/settings', data),
  },
  overview: () => req('GET', '/api/overview'),

  items: {
    list: (qs = {}) => {
      const p = new URLSearchParams();
      Object.entries(qs).forEach(([k, v]) => { if (v) p.set(k, v); });
      return req('GET', '/api/items' + (p.toString() ? '?' + p : ''));
    },
    get: (id) => req('GET', `/api/items/${id}`),
    create: (d) => req('POST', '/api/items', d),
    update: (id, d) => req('PUT', `/api/items/${id}`, d),
    remove: (id) => req('DELETE', `/api/items/${id}`),
    archive: (id) => req('POST', `/api/items/${id}/archive`),
    duplicate: (id) => req('POST', `/api/items/${id}/duplicate`),
    touch: (id) => req('POST', `/api/items/${id}/touch`),
  },

  packs: {
    list: () => req('GET', '/api/packs'),
    compile: (d) => req('POST', '/api/packs/compile', d),
    save: (d) => req('POST', '/api/packs', d),
    get: (id) => req('GET', `/api/packs/${id}`),
    remove: (id) => req('DELETE', `/api/packs/${id}`),
  },

  skills: {
    list: (qs = {}) => {
      const p = new URLSearchParams();
      Object.entries(qs).forEach(([k, v]) => { if (v) p.set(k, v); });
      return req('GET', '/api/skills' + (p.toString() ? '?' + p : ''));
    },
    get: (id) => req('GET', `/api/skills/${id}`),
    create: (d) => req('POST', '/api/skills', d),
    update: (id, d) => req('PUT', `/api/skills/${id}`, d),
    remove: (id) => req('DELETE', `/api/skills/${id}`),
    use: (id) => req('POST', `/api/skills/${id}/use`),
  },

  rules: {
    list: () => req('GET', '/api/rules'),
    create: (d) => req('POST', '/api/rules', d),
    update: (id, d) => req('PUT', `/api/rules/${id}`, d),
    remove: (id) => req('DELETE', `/api/rules/${id}`),
  },

  review: (d) => req('POST', '/api/review', d),
  deliverables: {
    list: () => req('GET', '/api/deliverables'),
    get: (id) => req('GET', `/api/deliverables/${id}`),
    ship: (id) => req('POST', `/api/deliverables/${id}/ship`),
    remove: (id) => req('DELETE', `/api/deliverables/${id}`),
  },
  reviewGet: (id) => req('GET', `/api/reviews/${id}`),

  ledger: {
    list: () => req('GET', '/api/ledger'),
    add: (d) => req('POST', '/api/ledger', d),
    remove: (id) => req('DELETE', `/api/ledger/${id}`),
  },

  handoffs: {
    list: () => req('GET', '/api/handoffs'),
    create: (d) => req('POST', '/api/handoffs', d),
    get: (id) => req('GET', `/api/handoffs/${id}`),
    remove: (id) => req('DELETE', `/api/handoffs/${id}`),
  },

  search: (q) => req('GET', '/api/search?q=' + encodeURIComponent(q)),
  activity: () => req('GET', '/api/activity'),
  backup: () => req('GET', '/api/backup'),
  restore: (payload) => req('POST', '/api/restore', { confirm: 'RESTORE', payload }),
};

export function downloadUrl(path) {
  const a = document.createElement('a');
  a.href = path;
  a.download = '';
  document.body.appendChild(a);
  a.click();
  a.remove();
}
