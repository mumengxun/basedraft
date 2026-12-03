// 交接包
import { api, downloadUrl } from '../api.js';
import {
  esc, icon, toast, copyText, openDrawer, closeDrawer, confirmDialog,
  fmtDate, emptyState, mdLite,
} from '../ui.js';
import { KIND_LABEL, KIND_ORDER, DTYPE_LABEL } from '../consts.js';

export async function render(view, params, ctx) {
  let items = (await api.items.list({ status: 'active' })).items;
  let dels = (await api.deliverables.list()).deliverables;
  let list = (await api.handoffs.list()).handoffs;
  let current = null;

  const projects = items.filter(i => i.kind === 'project');
  let projectId = projects[0] ? projects[0].id : '';
  const tagsOf = (i) => String(i.tags || '').split(',').map(s => s.trim()).filter(Boolean);

  function pickSet(pid) {
    const p = items.find(i => i.id === pid);
    const pt = p ? tagsOf(p) : [];
    const s = new Set();
    items.forEach(i => {
      if (i.id === pid) { s.add(i.id); return; }
      if (['identity', 'company'].includes(i.kind)) { s.add(i.id); return; }
      if (pt.length && tagsOf(i).some(t => pt.includes(t))) s.add(i.id);
    });
    return s;
  }
  let smartSet = pickSet(projectId);

  view.innerHTML = `
    <div class="handoff-layout">
      <div class="card">
        <div class="card-head"><div class="card-title">要交接什么</div></div>
        <div class="card-pad">
          <div class="field"><label>事项</label>
            <input class="input" id="hTitle" placeholder="例如：青禾教育招商项目"></div>
          <div class="field"><label>交接给</label>
            <input class="input" id="hTo" placeholder="同事名字或下一个 AI"></div>
          <div class="field"><label>围绕哪个项目 <span class="hint">决定带哪些背景</span></label>
            <select class="select" id="hProject">
              ${projects.map(p => `<option value="${p.id}" ${p.id === projectId ? 'selected' : ''}>${esc(p.title)}</option>`).join('') || '<option value="">（没有项目条目）</option>'}
            </select></div>
          <div class="field"><label>一句话现状 <span class="hint">对方先看这一句</span></label>
            <textarea class="textarea" id="hSummary" style="min-height:64px" placeholder="内容策略已完成，进入拍摄阶段。"></textarea></div>

          <div class="field">
            <label>带上哪些上下文 <button class="btn btn-ghost btn-sm" id="hSmart" style="margin-left:auto">智能勾选</button></label>
            <div class="picker" id="hItems">
              ${items.map(i => `<label class="picker-row">
                <input type="checkbox" data-item="${i.id}" ${smartSet.has(i.id) ? 'checked' : ''}>
                <span class="pr-t">${esc(i.title)}</span>
                <span class="pr-k">${KIND_LABEL[i.kind]}</span>
              </label>`).join('') || '<div class="muted" style="padding:14px;font-size:12px">还没有上下文条目</div>'}
            </div>
          </div>

          <div class="field">
            <label>带上哪些产出</label>
            <div class="picker" style="max-height:180px" id="hDels">
              ${dels.map(d => `<label class="picker-row">
                <input type="checkbox" data-del="${d.id}">
                <span class="pr-t">${esc(d.title)}</span>
                <span class="pr-k">${d.last_score ?? '—'} 分</span>
              </label>`).join('') || '<div class="muted" style="padding:14px;font-size:12px">还没有交付物</div>'}
            </div>
          </div>

          <div class="field"><label>已做的决策 <span class="hint">一行一条，写上理由</span></label>
            <textarea class="textarea" id="hDec" style="min-height:80px" placeholder="不用数字人，全部真人出镜（理由：目标加盟商不信精致内容）
招商政策数字以 V3 为准"></textarea></div>
          <div class="field"><label>待办 <span class="hint">一行一条</span></label>
            <textarea class="textarea" id="hTodo" style="min-height:70px" placeholder="确认王校长三天档期
脚本 3/6 待终审"></textarea></div>

          <button class="btn btn-accent btn-block" id="hGen">${icon('swap')} 生成交接包</button>
        </div>
      </div>

      <div>
        <div class="card" style="min-height:420px">
          <div class="card-head">
            <div class="card-title">交接文档</div>
            <div id="hActions" style="display:flex;gap:6px"></div>
          </div>
          <div class="card-pad" id="hPreview">
            ${emptyState({ mark: '换', title: '左边填完，这里出文档', desc: '固定的八段结构：现状、背景、关键事实、决策与理由、产出、待办、禁区、第一个动作。' })}
          </div>
        </div>

        <div class="card" style="margin-top:16px">
          <div class="card-head"><div class="card-title">历史交接包</div></div>
          <div class="card-pad" style="padding-top:6px" id="hList">
            ${list.length ? list.map(h => `<div style="display:flex;align-items:center;gap:10px;padding:9px 0;border-bottom:1px dashed var(--line);cursor:pointer" data-h="${h.id}">
              <span style="flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12.5px">${esc(h.title)}</span>
              <span class="muted" style="font-size:10.5px">给 ${esc(h.to_whom || '—')}</span>
              <span class="muted mono" style="font-size:10px">${esc(fmtDate(h.created_at))}</span>
            </div>`).join('') : '<div class="muted" style="padding:10px 0;font-size:12px">还没有生成过。</div>'}
          </div>
        </div>
      </div>
    </div>`;

  const preview = view.querySelector('#hPreview');
  const actions = view.querySelector('#hActions');

  const applyPick = (msg) => {
    view.querySelectorAll('[data-item]').forEach(c => { c.checked = smartSet.has(c.dataset.item); });
    if (msg) toast(msg);
  };
  view.querySelector('#hSmart').onclick = () => applyPick('已按项目专属条目 + 身份/组织/术语重新勾选');
  const projSel = view.querySelector('#hProject');
  if (projSel) projSel.onchange = () => {
    projectId = projSel.value;
    smartSet = pickSet(projectId);
    applyPick('已换项目，并重选背景');
  };

  async function generate() {
    const title = view.querySelector('#hTitle').value.trim();
    if (!title) { toast('先写交接事项', 'bad'); return; }
    const item_ids = Array.from(view.querySelectorAll('[data-item]:checked')).map(c => c.dataset.item);
    const deliverable_ids = Array.from(view.querySelectorAll('[data-del]:checked')).map(c => c.dataset.del);
    const decisions = view.querySelector('#hDec').value.split('\n').map(s => s.trim()).filter(Boolean);
    const todos = view.querySelector('#hTodo').value.split('\n').map(s => s.trim()).filter(Boolean);
    try {
      const r = await api.handoffs.create({
        title,
        to_whom: view.querySelector('#hTo').value,
        summary: view.querySelector('#hSummary').value,
        item_ids, deliverable_ids, decisions, todos,
      });
      current = r;
      paintPreview(r.markdown);
      list = (await api.handoffs.list()).handoffs;
      toast('交接包已生成', 'ok');
    } catch (e) { toast(e.message, 'bad'); }
  }

  function paintPreview(md) {
    preview.innerHTML = `<div class="md-doc" style="border:0;padding:0;max-height:640px">${mdLite(md)}</div>`;
    actions.innerHTML = `
      <button class="btn btn-sm" id="hCopy">${icon('copy')} 复制</button>
      <button class="btn btn-sm btn-ink" id="hDl">${icon('download')} 下载 .md</button>`;
    actions.querySelector('#hCopy').onclick = async () => {
      (await copyText(md)) ? toast('已复制', 'ok') : toast('复制失败', 'bad');
    };
    actions.querySelector('#hDl').onclick = () => {
      if (!current) return;
      downloadUrl(`/api/handoffs/${current.id}/export`);
    };
  }

  view.querySelector('#hGen').onclick = generate;

  view.querySelectorAll('[data-h]').forEach(row => {
    row.onclick = async () => {
      const h = await api.handoffs.get(row.dataset.h);
      current = h;
      paintPreview(h.markdown);
      view.querySelector('#hTitle').value = h.title;
      view.querySelector('#hTo').value = h.to_whom || '';
      view.querySelector('#hSummary').value = h.summary || '';
    };
  });

  if (params.new) view.querySelector('#hTitle').focus();
}
