// 上下文库
import { api } from '../api.js';
import {
  esc, icon, toast, openDrawer, closeDrawer, confirmDialog, copyText, fmtRel, fmtDate,
  emptyState, kindTag, debounce, drawerBody, drawerFoot,
} from '../ui.js';
import { KIND_LABEL, KIND_ORDER, KIND_HINT, SENS_LABEL, SENS_TONE } from '../consts.js';

const TEMPLATES = {
  identity: {
    title: '我是谁',
    body: '我是：\n做这行几年：\n我最擅长：\n我不接的活：\n我做事的原则：',
  },
  company: {
    title: '我们公司',
    body: '公司/团队：\n做什么：\n多大规模：\n对外统一说法：\n不能对外说的：',
  },
  project: {
    title: '当前项目',
    body: '客户/项目：\n现在到哪一步了：\n这次要交付什么：\n目标：\n决策人是谁：',
  },
  fact: {
    title: '一条不能写错的事实',
    body: '事实：\n口径（对外怎么说）：\n有效期：\n来源：\n校验：关键项=数值单位',
  },
  decision: {
    title: '一个已经定下的决策',
    body: '决定：\n理由：\n代价/取舍：\n什么情况下会推翻：\n复盘时间：',
  },
  style: {
    title: '我的表达风格',
    body: '句式偏好：\n常用结构：\n禁止出现的词：\n称呼习惯：\n一个正面例子：',
  },
  glossary: {
    title: '术语：xxx',
    body: '正确写法 => 错误写法1,错误写法2\n说明：',
  },
  person: {
    title: '关键人物：xxx',
    body: '身份：\n他最在意什么：\n他讨厌什么：\n沟通建议：',
  },
};

export async function render(view, params, ctx) {
  const state = {
    q: params.q || '',
    kind: params.kind || (params.filter === 'fact' ? 'fact' : params.filter === 'project' ? 'project' : ''),
    filter: ['stale', 'expired'].includes(params.filter) ? params.filter : '',
    items: [],
    selected: new Set(),
    selectMode: false,
  };

  view.innerHTML = `
    <div class="toolbar">
      <div class="search-inline">
        ${icon('search')}
        <input id="itemSearch" placeholder="搜标题、正文、标签…" value="${esc(state.q)}">
      </div>
      <button class="btn btn-sm" id="selToggle">${icon('checkSquare')} 批量选择</button>
      <div class="spacer"></div>
      <button class="btn btn-sm" id="btnImport">${icon('upload')} 导入 .md</button>
      <button class="btn btn-accent btn-sm" id="btnNew">${icon('plus')} 新建条目</button>
    </div>
    <div class="chips" id="chips" style="margin-bottom:18px"></div>
    <div id="listArea"></div>
    <div id="selArea"></div>
  `;

  const listArea = view.querySelector('#listArea');
  const chips = view.querySelector('#chips');

  async function load() {
    const r = await api.items.list({ q: state.q, kind: state.kind, filter: state.filter });
    state.items = r.items;
    paintChips();
    paintList();
  }

  function paintChips() {
    const counts = {};
    state.items.forEach(i => { counts[i.kind] = (counts[i.kind] || 0) + 1; });
    const all = state.items.length;
    chips.innerHTML = `
      <button class="chip ${!state.kind && !state.filter ? 'on' : ''}" data-chip="">全部 <span class="n">${all}</span></button>
      ${KIND_ORDER.map(k => `
        <button class="chip ${state.kind === k ? 'on' : ''}" data-chip="${k}">
          ${KIND_LABEL[k]} <span class="n">${counts[k] || 0}</span>
        </button>`).join('')}
      <span style="width:1px;background:var(--line);margin:0 4px"></span>
      <button class="chip ${state.filter === 'stale' ? 'on' : ''}" data-filter="stale">${icon('clock')} 久未复核</button>
      <button class="chip ${state.filter === 'expired' ? 'on' : ''}" data-filter="expired">${icon('alert')} 已过期</button>
    `;
    chips.querySelectorAll('[data-chip]').forEach(b => b.onclick = () => {
      state.kind = b.dataset.chip; state.filter = '';
      load();
    });
    chips.querySelectorAll('[data-filter]').forEach(b => b.onclick = () => {
      state.filter = state.filter === b.dataset.filter ? '' : b.dataset.filter;
      state.kind = '';
      load();
    });
  }

  function paintList() {
    if (!state.items.length) {
      listArea.innerHTML = emptyState({
        mark: '稿',
        title: state.q || state.kind || state.filter ? '没有符合条件的条目' : '上下文库还是空的',
        desc: state.q ? '换个关键词试试。' : '建议先存三条：你是谁、你的表达风格、当前项目的一条事实。',
        action: `<button class="btn btn-ink" data-new>${icon('plus')} 建第一条</button>`,
      });
      listArea.querySelector('[data-new]')?.addEventListener('click', () => openEditor(null));
      paintSel();
      return;
    }
    listArea.innerHTML = `<div class="cards">
      ${state.items.map(it => itemCard(it)).join('')}
    </div>`;
    listArea.querySelectorAll('[data-item]').forEach(card => {
      card.addEventListener('click', (e) => {
        const id = card.dataset.item;
        if (e.target.closest('[data-pick]')) {
          toggleSelect(id);
          return;
        }
        if (state.selectMode) { toggleSelect(id); return; }
        openItem(id);
      });
    });
    paintSel();
  }

  function itemCard(it) {
    const sel = state.selected.has(it.id);
    return `<article class="item-card ${sel ? 'sel' : ''}" data-item="${it.id}">
      <div class="ic-check">${sel ? icon('check') : ''}</div>
      <div class="ic-top">
        <span class="kind-tag kind-${it.kind}"><i></i></span>
        <span class="ic-kind">${KIND_LABEL[it.kind] || it.kind}</span>
        ${it.pinned ? `<span class="ic-pin">${icon('pin')}</span>` : ''}
      </div>
      <h3>${esc(it.title)}</h3>
      <div class="ic-excerpt">${esc(it.body || '').slice(0, 220)}</div>
      <div class="ic-foot">
        <span class="pill ${SENS_TONE[it.sensitivity] || 'pill'}" style="height:18px;font-size:10px">${SENS_LABEL[it.sensitivity] || it.sensitivity}</span>
        ${it.is_expired ? `<span class="pill pill-red" style="height:18px;font-size:10px">已过期</span>` : ''}
        <span class="spacer"></span>
        <span class="meta">${esc(fmtRel(it.updated_at))}</span>
      </div>
    </article>`;
  }

  function toggleSelect(id) {
    if (state.selected.has(id)) state.selected.delete(id);
    else state.selected.add(id);
    paintList();
  }

  function paintSel() {
    const area = view.querySelector('#selArea');
    if (!state.selected.size) { area.innerHTML = ''; return; }
    area.innerHTML = `<div class="selbar">
      <span class="sb-count">已选 ${state.selected.size} 条</span>
      <span class="sb-hint">可以合成一段开场白，或带进编译器</span>
      <span class="spacer"></span>
      <button class="btn btn-sm" id="selCopy">${icon('copy')} 复制为 Prompt</button>
      <button class="btn btn-sm" id="selCompile">${icon('wand')} 带去编译</button>
      <button class="btn btn-sm" id="selClear">${icon('x')}</button>
    </div>`;
    area.querySelector('#selClear').onclick = () => { state.selected.clear(); paintList(); };
    area.querySelector('#selCopy').onclick = async () => {
      const chosen = state.items.filter(i => state.selected.has(i.id));
      const txt = chosen.map(i => `【${KIND_LABEL[i.kind]}】${i.title}\n${i.body}`).join('\n\n');
      (await copyText(txt)) ? toast(`已复制 ${chosen.length} 条`, 'ok') : toast('复制失败', 'bad');
    };
    area.querySelector('#selCompile').onclick = () => {
      ctx.go('compiler?include=' + Array.from(state.selected).join(','));
    };
  }

  /* ---------------- 详情抽屉 ---------------- */
  async function openItem(id) {
    let it;
    try {
      it = await api.items.get(id);
    } catch (e) { toast(e.message, 'bad'); return; }
    const d = openDrawer({
      title: it.title,
      sub: `${KIND_LABEL[it.kind]} · ${SENS_LABEL[it.sensitivity]} · 更新于 ${fmtDate(it.updated_at, true)}`,
      width: '600px',
      body: renderDetail(it),
      foot: `
        <button class="btn" data-act="edit">${icon('edit')} 编辑</button>
        <button class="btn" data-act="more">${icon('more')} 更多</button>
        <span style="flex:1"></span>
        <button class="btn btn-ink" data-act="copy">${icon('copy')} 复制给 AI</button>`,
      onMount: (root) => {
        root.querySelector('[data-act="copy"]').onclick = async () => {
          const txt = `【${KIND_LABEL[it.kind]}】${it.title}\n${it.body}`;
          (await copyText(txt)) ? toast('已复制，粘给任何 AI 即可', 'ok') : toast('复制失败', 'bad');
          api.items.touch(it.id).catch(() => {});
        };
        root.querySelector('[data-act="edit"]').onclick = () => openEditor(it);
        root.querySelector('[data-act="more"]').onclick = () => openMore(it);
        root.querySelectorAll('[data-version]').forEach(el => {
          el.onclick = () => {
            const v = it.versions.find(x => String(x.version) === el.dataset.version);
            if (!v) return;
            openDrawer({
              title: `版本 v${v.version}`,
              sub: `${v.note || '修改'} · ${fmtDate(v.created_at, true)}`,
              body: `<div class="preview">${esc(v.body || '')}</div>`,
              foot: `<button class="btn" onclick="document.querySelector('.drawer-close').click()">关闭</button>`,
            });
          };
        });
      },
    });
    return d;
  }

  function renderDetail(it) {
    const meta = [
      ['类型', KIND_LABEL[it.kind]],
      ['范围', { personal: '个人', team: '团队', org: '组织' }[it.scope] || it.scope],
      ['敏感级', SENS_LABEL[it.sensitivity]],
      ['优先级', 'P' + it.priority],
      ['置信度', it.confidence + '%'],
      ['来源', it.source || '—'],
      ['有效期', it.valid_to || '长期'],
      ['使用', (it.use_count || 0) + ' 次'],
      ['体量', it.tokens + ' tokens / ' + (it.body || '').length + ' 字'],
    ];
    return `
      <div class="kv" style="margin-bottom:18px">
        ${meta.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}
      </div>
      ${it.tags ? `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:16px">
        ${String(it.tags).split(',').filter(Boolean).map(t => `<span class="pill">${esc(t.trim())}</span>`).join('')}
      </div>` : ''}
      <div class="preview" style="max-height:none">${esc(it.body)}</div>
      <div style="margin-top:22px">
        <div class="stat-label" style="margin-bottom:8px">版本历史（${it.versions.length}）</div>
        ${it.versions.map(v => `
          <div style="display:flex;align-items:center;gap:10px;padding:7px 0;border-bottom:1px dashed var(--line);font-size:12px;cursor:pointer" data-version="${v.version}">
            <span class="mono" style="color:var(--cinnabar)">v${v.version}</span>
            <span style="flex:1;color:var(--ink-2)">${esc(v.note || '修改')}</span>
            <span class="muted mono" style="font-size:10.5px">${esc(fmtDate(v.created_at, true))}</span>
          </div>`).join('')}
      </div>`;
  }

  function openMore(it) {
    openDrawer({
      title: '更多操作',
      sub: it.title,
      body: `<div style="display:flex;flex-direction:column;gap:8px">
        <button class="btn btn-block" data-m="dup">${icon('copy')} 复制为新条目（草稿）</button>
        <button class="btn btn-block" data-m="arch">${icon('archive')} ${it.status === 'archived' ? '恢复到生效' : '归档这条'}</button>
        <button class="btn btn-block" data-m="del" style="color:var(--cinnabar)">${icon('trash')} 删除</button>
      </div>`,
      onMount: (root) => {
        root.querySelector('[data-m="dup"]').onclick = async () => {
          await api.items.duplicate(it.id);
          toast('已复制为草稿', 'ok'); closeDrawer(); load();
        };
        root.querySelector('[data-m="arch"]').onclick = async () => {
          await api.items.archive(it.id);
          toast('状态已更新', 'ok'); closeDrawer(); load();
        };
        root.querySelector('[data-m="del"]').onclick = async () => {
          const yes = await confirmDialog({
            title: '确定删除这条？',
            message: '删除后版本历史也会一起消失。如果只是暂时不用，建议归档。',
            confirmText: '删除', danger: true,
          });
          if (!yes) return;
          await api.items.remove(it.id);
          toast('已删除', 'ok'); closeDrawer(); load();
        };
      },
    });
  }

  /* ---------------- 编辑器 ---------------- */
  function openEditor(it) {
    const isNew = !it;
    const kind = isNew ? (state.kind || 'fact') : it.kind;
    const tpl = TEMPLATES[kind] || { title: '', body: '' };
    const d = openDrawer({
      title: isNew ? '新建上下文条目' : '编辑条目',
      sub: '用「给 AI 看的口吻」写，越具体越有用',
      width: '620px',
      body: `
        <div class="row">
          <div class="field" style="flex:1.4">
            <label>标题 <span class="hint">一句话说清这是什么</span></label>
            <input class="input" id="fTitle" value="${esc(it ? it.title : tpl.title)}" placeholder="例如：青禾 · 加盟政策">
          </div>
          <div class="field" style="flex:.8">
            <label>类型</label>
            <select class="select" id="fKind">
              ${KIND_ORDER.map(k => `<option value="${k}" ${k === kind ? 'selected' : ''}>${KIND_LABEL[k]}</option>`).join('')}
            </select>
          </div>
        </div>
        <div class="field">
          <label>正文 <span class="hint" id="kindHint">${esc(KIND_HINT[kind])}</span></label>
          <textarea class="textarea" id="fBody" style="min-height:220px" placeholder="${esc(tpl.body)}">${esc(it ? it.body : tpl.body)}</textarea>
        </div>
        <div class="row">
          <div class="field"><label>标签 <span class="hint">逗号分隔</span></label>
            <input class="input" id="fTags" value="${esc(it ? it.tags : '')}" placeholder="客户A,数字"></div>
          <div class="field"><label>来源</label>
            <input class="input" id="fSource" value="${esc(it ? it.source : '')}" placeholder="2026 Q3 报表"></div>
        </div>
        <div class="row">
          <div class="field"><label>范围</label>
            <select class="select" id="fScope">
              ${['personal', 'team', 'org'].map(s => `<option value="${s}" ${it && it.scope === s ? 'selected' : ''}>${{ personal: '个人', team: '团队', org: '组织' }[s]}</option>`).join('')}
            </select></div>
          <div class="field"><label>敏感级</label>
            <select class="select" id="fSens">
              ${Object.entries(SENS_LABEL).map(([k, v]) => `<option value="${k}" ${it && it.sensitivity === k ? 'selected' : (!it && k === 'internal' ? 'selected' : '')}>${v}</option>`).join('')}
            </select></div>
          <div class="field"><label>优先级</label>
            <select class="select" id="fPri">
              ${[1, 2, 3, 4, 5].map(p => `<option value="${p}" ${it && it.priority === p ? 'selected' : (!it && p === 3 ? 'selected' : '')}>P${p}</option>`).join('')}
            </select></div>
        </div>
        <div class="row">
          <div class="field"><label>置信度 <span class="hint">0-100</span></label>
            <input class="input" id="fConf" type="number" min="0" max="100" value="${it ? it.confidence : 80}"></div>
          <div class="field"><label>有效期至 <span class="hint">可留空</span></label>
            <input class="input" id="fValid" type="date" value="${it && it.valid_to ? it.valid_to : ''}"></div>
          <div class="field" style="flex:.6;justify-content:flex-end">
            <label class="check" style="margin-bottom:9px"><input type="checkbox" id="fPin" ${it && it.pinned ? 'checked' : ''}> 置顶</label>
          </div>
        </div>
      `,
      foot: `<button class="btn" data-cancel>取消</button>
             <button class="btn btn-ink" data-save>${isNew ? '创建' : '保存'}</button>`,
      onMount: (root) => {
        const kindSel = root.querySelector('#fKind');
        kindSel.onchange = () => {
          const t = TEMPLATES[kindSel.value];
          root.querySelector('#kindHint').textContent = KIND_HINT[kindSel.value] || '';
          const bodyEl = root.querySelector('#fBody');
          if (isNew && t && !bodyEl.value.trim()) {
            bodyEl.value = t.body;
            root.querySelector('#fTitle').value = t.title;
          }
        };
        root.querySelector('[data-cancel]').onclick = () => closeDrawer();
        root.querySelector('[data-save]').onclick = async () => {
          const payload = {
            title: root.querySelector('#fTitle').value.trim(),
            kind: root.querySelector('#fKind').value,
            body: root.querySelector('#fBody').value,
            tags: root.querySelector('#fTags').value,
            source: root.querySelector('#fSource').value,
            scope: root.querySelector('#fScope').value,
            sensitivity: root.querySelector('#fSens').value,
            priority: Number(root.querySelector('#fPri').value),
            confidence: Number(root.querySelector('#fConf').value || 80),
            valid_to: root.querySelector('#fValid').value || null,
            pinned: root.querySelector('#fPin').checked ? 1 : 0,
            note: isNew ? '创建' : '手动编辑',
          };
          if (!payload.title) { toast('标题不能为空', 'bad'); return; }
          try {
            if (isNew) await api.items.create(payload);
            else await api.items.update(it.id, payload);
            toast(isNew ? '已创建' : '已保存', 'ok');
            closeDrawer();
            load();
          } catch (e) { toast(e.message, 'bad'); }
        };
      },
    });
    return d;
  }

  /* ---------------- 导入 md ---------------- */
  function importMd() {
    const d = openDrawer({
      title: '从 Markdown 导入',
      sub: '一行标题 + 正文，用「## 」分隔多条；也可整篇作为一条',
      width: '620px',
      body: `
        <div class="field">
          <label>把内容粘进来</label>
          <textarea class="textarea textarea-code" id="mdIn" style="min-height:320px" placeholder="## 青禾 · 加盟政策&#10;单店加盟 18.8 万元…&#10;&#10;## 山野 · 门店数据&#10;12 家店，日均 180 杯…"></textarea>
        </div>
        <div class="field"><label>统一类型</label>
          <select class="select" id="mdKind">${KIND_ORDER.map(k => `<option value="${k}">${KIND_LABEL[k]}</option>`).join('')}</select>
        </div>`,
      foot: `<button class="btn" data-cancel>取消</button><button class="btn btn-ink" data-ok>导入</button>`,
      onMount: (root) => {
        root.querySelector('[data-cancel]').onclick = () => closeDrawer();
        root.querySelector('[data-ok]').onclick = async () => {
          const text = root.querySelector('#mdIn').value.trim();
          const kind = root.querySelector('#mdKind').value;
          if (!text) { toast('没有内容', 'bad'); return; }
          const blocks = text.split(/\n(?=##\s+)/).filter(Boolean);
          let n = 0;
          for (const b of blocks) {
            const m = b.match(/^##\s+(.+)\n?([\s\S]*)$/);
            const title = m ? m[1].trim() : b.split('\n')[0].slice(0, 40);
            const body = m ? m[2].trim() : b;
            if (!body.trim()) continue;
            await api.items.create({ title, kind, body, source: 'Markdown 导入' });
            n++;
          }
          toast(`已导入 ${n} 条`, 'ok');
          closeDrawer();
          load();
        };
      },
    });
  }

  /* ---------------- 绑定 ---------------- */
  view.querySelector('#itemSearch').addEventListener('input', debounce((e) => {
    state.q = e.target.value.trim();
    load();
  }, 240));
  view.querySelector('#btnNew').onclick = () => openEditor(null);
  view.querySelector('#btnImport').onclick = importMd;
  view.querySelector('#selToggle').onclick = (e) => {
    state.selectMode = !state.selectMode;
    e.currentTarget.classList.toggle('btn-ink', state.selectMode);
    if (!state.selectMode) state.selected.clear();
    paintList();
  };

  await load();
  if (params.new) openEditor(null);
}
