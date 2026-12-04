// 上下文编译
import { api } from '../api.js';
import {
  esc, icon, toast, copyText, downloadText, openDrawer, closeDrawer, debounce, emptyState,
} from '../ui.js';
import { KIND_LABEL, KIND_ORDER, PURPOSES, TARGETS, SENS_LABEL } from '../consts.js';

export async function render(view, params, ctx) {
  const state = {
    purpose: 'proposal',
    target: 'claude',
    budget: 3000,
    scope: 'personal',
    project: params.project || '',
    allowConfidential: true,
    auto: true,
    include: new Set((params.include || '').split(',').filter(Boolean)),
    exclude: new Set(),
    result: null,
    items: [],
    edited: null,
    dirty: false,
  };

  view.innerHTML = `
    <div class="compile-grid">
      <div class="panel">
        <div class="panel-head">编译设置</div>
        <div class="panel-body">
          <div class="field">
            <label>这次要做什么</label>
            <select class="select" id="cPurpose">
              ${Object.entries(PURPOSES).map(([k, v]) => `<option value="${k}" ${k === state.purpose ? 'selected' : ''}>${v}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>粘给哪个 AI</label>
            <select class="select" id="cTarget">
              ${Object.entries(TARGETS).map(([k, v]) => `<option value="${k}" ${k === state.target ? 'selected' : ''}>${v}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>token 预算 <span class="hint">超了会自动降级为摘要</span></label>
            <select class="select" id="cBudget">
              ${[1000, 2000, 3000, 4000, 6000, 8000, 12000].map(b => `<option value="${b}" ${b === state.budget ? 'selected' : ''}>${b} tokens</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>可用范围</label>
            <select class="select" id="cScope">
              <option value="personal" ${state.scope === 'personal' ? 'selected' : ''}>只用个人条目</option>
              <option value="team">含团队条目</option>
              <option value="org">含组织条目</option>
            </select>
          </div>
          <div class="field">
            <label>围绕哪个项目 <span class="hint">自动排除别的客户</span></label>
            <select class="select" id="cProject">
              <option value="">不限定（按相关度取全部）</option>
            </select>
          </div>
          <label class="check" style="margin-bottom:14px">
            <input type="checkbox" id="cConf" ${state.allowConfidential ? 'checked' : ''}> 允许装入「机密」级内容
          </label>
          <div class="field">
            <label>挑选方式</label>
            <div class="seg" id="cMode" style="width:100%">
              <button data-mode="auto" class="${state.auto ? 'on' : ''}" style="flex:1">按相关度自动挑</button>
              <button data-mode="manual" class="${!state.auto ? 'on' : ''}" style="flex:1">我来挑</button>
            </div>
          </div>
          <div style="border-top:1px dashed var(--line);padding-top:14px;margin-top:4px">
            <div class="stat-label" style="margin-bottom:8px">条目（点击可强制加入/排除）</div>
            <div class="sel-list" id="cList"></div>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-head">
          <span>编译结果</span>
          <span id="cStats" class="muted" style="font-size:11px"></span>
        </div>
        <div class="panel-body">
          <div class="budget">
            <span>预算占用</span>
            <span><b id="cUsed">0</b> / ${state.budget} tokens</span>
          </div>
          <div class="meter" style="margin-bottom:18px"><i id="cMeter" style="width:0%;background:var(--cinnabar)"></i></div>
          <div id="cPreview"></div>
          <div style="display:flex;gap:8px;margin-top:18px;flex-wrap:wrap">
            <button class="btn btn-ink" id="cCopy">${icon('copy')} 复制全文</button>
            <button class="btn" id="cDownload">${icon('download')} 下载 .md</button>
            <button class="btn" id="cEdit">${icon('edit')} 手动润色</button>
            <button class="btn" id="cSave">${icon('archive')} 存为上下文包</button>
            <span style="flex:1"></span>
            <button class="btn btn-ghost" id="cRecompile">${icon('refresh')} 重新编译</button>
          </div>
          <div id="cDropped" style="margin-top:16px"></div>
        </div>
      </div>
    </div>
  `;

  const listEl = view.querySelector('#cList');
  const previewEl = view.querySelector('#cPreview');

  async function loadItems() {
    const r = await api.items.list({ status: 'active' });
    state.items = r.items;
    const projSel = view.querySelector('#cProject');
    const projects = state.items.filter(i => i.kind === 'project');
    projSel.innerHTML = `<option value="">不限定（按相关度取全部）</option>` +
      projects.map(p => `<option value="${p.id}" ${p.id === state.project ? 'selected' : ''}>${esc(p.title)}</option>`).join('');
    projSel.onchange = (e) => { state.project = e.target.value; compile(); };
    paintList();
  }

  function paintList() {
    const selectedSet = new Set(state.result ? state.result.selected_ids : []);
    listEl.innerHTML = state.items.map(it => {
      const forced = state.include.has(it.id);
      const banned = state.exclude.has(it.id);
      const on = forced || (!banned && selectedSet.has(it.id));
      return `<label class="sel-row" title="${esc(it.title)}">
        <input type="checkbox" ${on ? 'checked' : ''} data-id="${it.id}" ${state.auto && !forced && !banned ? '' : ''}>
        <span class="kind-tag kind-${it.kind}"><i></i></span>
        <span class="sr-title">${esc(it.title)}</span>
        ${it.sensitivity === 'confidential' ? `<span class="pill pill-amber" style="height:16px;font-size:9.5px;padding:0 4px">密</span>` : ''}
        <span class="sr-tok">${it.tokens}</span>
      </label>`;
    }).join('');
    listEl.querySelectorAll('input[data-id]').forEach(cb => {
      cb.onchange = () => {
        const id = cb.dataset.id;
        if (state.auto) {
          // 从自动切到手动，继承当前结果
          state.auto = false;
          state.include = new Set(state.result ? state.result.selected_ids : []);
          view.querySelectorAll('#cMode button').forEach(b => b.classList.toggle('on', b.dataset.mode === 'manual'));
        }
        if (cb.checked) { state.include.add(id); state.exclude.delete(id); }
        else { state.include.delete(id); state.exclude.add(id); }
        schedule();
      };
    });
  }

  let timer = null;
  function schedule() {
    clearTimeout(timer);
    timer = setTimeout(compile, 180);
  }

  async function compile() {
    const payload = {
      purpose: state.purpose,
      target: state.target,
      token_budget: state.budget,
      scope: state.scope,
      allow_confidential: state.allowConfidential,
      project_id: state.project || undefined,
      include_ids: state.auto ? [] : Array.from(state.include),
      exclude_ids: state.auto ? [] : Array.from(state.exclude),
    };
    try {
      const r = await api.packs.compile(payload);
      state.result = r;
      state.edited = null;
      paintResult();
      paintList();
    } catch (e) {
      toast(e.message, 'bad');
    }
  }

  function paintResult() {
    const r = state.result;
    if (!r) return;
    view.querySelector('#cUsed').textContent = r.tokens_used;
    view.querySelector('#cMeter').style.width = Math.min(100, r.tokens_used / r.token_budget * 100) + '%';
    view.querySelector('#cStats').textContent =
      `${r.stats.selected} 条入选 · ${r.stats.full} 全文 / ${r.stats.summary} 摘要`;
    const text = state.edited ?? r.text;
    if (state.dirty) {
      previewEl.innerHTML = `<textarea class="textarea preview-edit" style="max-height:560px;min-height:420px">${esc(text)}</textarea>`;
      previewEl.querySelector('textarea').oninput = (e) => { state.edited = e.target.value; };
    } else {
      previewEl.innerHTML = `<div class="preview">${esc(text)}</div>`;
    }
    const dropped = r.dropped || [];
    view.querySelector('#cDropped').innerHTML = dropped.length ? `
      <details>
        <summary style="cursor:pointer;font-size:11.5px;color:var(--ink-3)">${dropped.length} 条没有装入，看原因</summary>
        <div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:6px">
          ${dropped.slice(0, 12).map(x => `<span class="pill pill-ghost" title="${esc(x.reason)}">${esc(x.title)} · ${esc(x.reason)}</span>`).join('')}
        </div>
      </details>` : '';
  }

  function currentText() {
    return state.edited ?? (state.result ? state.result.text : '');
  }

  /* ---------------- 绑定 ---------------- */
  view.querySelector('#cPurpose').onchange = (e) => { state.purpose = e.target.value; compile(); };
  view.querySelector('#cTarget').onchange = (e) => { state.target = e.target.value; compile(); };
  view.querySelector('#cBudget').onchange = (e) => {
    state.budget = Number(e.target.value);
    view.querySelector('.budget span:last-child').innerHTML = `<b id="cUsed">${state.result ? state.result.tokens_used : 0}</b> / ${state.budget} tokens`;
    compile();
  };
  view.querySelector('#cScope').onchange = (e) => { state.scope = e.target.value; compile(); };
  view.querySelector('#cConf').onchange = (e) => { state.allowConfidential = e.target.checked; compile(); };
  view.querySelectorAll('#cMode button').forEach(b => {
    b.onclick = () => {
      state.auto = b.dataset.mode === 'auto';
      view.querySelectorAll('#cMode button').forEach(x => x.classList.toggle('on', x === b));
      if (!state.auto && state.result) state.include = new Set(state.result.selected_ids);
      if (state.auto) { state.include.clear(); state.exclude.clear(); }
      compile();
    };
  });
  view.querySelector('#cCopy').onclick = async () => {
    const ok = await copyText(currentText());
    ok ? toast('已复制，粘到 AI 对话框就行', 'ok') : toast('复制失败', 'bad');
  };
  view.querySelector('#cDownload').onclick = () => {
    const name = state.target === 'claude' ? 'CLAUDE.md' : `底稿-${PURPOSES[state.purpose]}-${state.target}.md`;
    downloadText(name, currentText(), 'text/markdown;charset=utf-8');
    toast('已下载', 'ok');
  };
  view.querySelector('#cRecompile').onclick = () => { state.edited = null; state.dirty = false; compile(); toast('已重新编译'); };
  view.querySelector('#cEdit').onclick = () => {
    state.dirty = !state.dirty;
    view.querySelector('#cEdit').classList.toggle('btn-ink', state.dirty);
    paintResult();
  };
  view.querySelector('#cSave').onclick = () => {
    openDrawer({
      title: '存为上下文包',
      sub: '下次可以直接调用，不用重新编译',
      body: `
        <div class="field"><label>名字</label>
          <input class="input" id="pName" value="${esc((PURPOSES[state.purpose] || '') + ' · ' + (TARGETS[state.target] || ''))}"></div>
        <div class="field"><label>备注 <span class="hint">什么时候用这个包</span></label>
          <textarea class="textarea" id="pNote" style="min-height:80px"></textarea></div>
        <div class="evidence">将保存 ${state.result ? state.result.tokens_used : 0} tokens，包含 ${state.result ? state.result.stats.selected : 0} 条上下文。</div>`,
      foot: `<button class="btn" data-cancel>取消</button><button class="btn btn-ink" data-ok>保存</button>`,
      onMount: (root) => {
        root.querySelector('[data-cancel]').onclick = () => closeDrawer();
        root.querySelector('[data-ok]').onclick = async () => {
          const name = root.querySelector('#pName').value.trim();
          if (!name) { toast('起个名字', 'bad'); return; }
          await api.packs.save({
            name, notes: root.querySelector('#pNote').value,
            purpose: state.purpose, target: state.target,
            token_budget: state.budget, compiled: currentText(),
            item_ids: state.result ? state.result.selected_ids : [],
          });
          toast('已保存上下文包', 'ok');
          closeDrawer();
        };
      },
    });
  };

  await loadItems();
  await compile();
}
