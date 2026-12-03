// 工作台账
import { api, downloadUrl } from '../api.js';
import { esc, icon, toast, openDrawer, closeDrawer, confirmDialog, fmtDate, fmtMinutes, emptyState } from '../ui.js';
import { TOOLS, TOOL_NAME } from '../consts.js';

export async function render(view, params, ctx) {
  let data = await api.ledger.list();
  let skills = (await api.skills.list()).skills;

  function paint() {
    const s = data.stats;
    const maxTool = Math.max(1, ...s.by_tool.map(t => t.minutes));
    const maxSkill = Math.max(1, ...s.by_skill.map(t => t.minutes));
    view.innerHTML = `
      <div class="ledger-hero">
        <div class="card stat">
          <div class="stat-label">${icon('clock')} 本月节省</div>
          <div class="stat-value">${fmtMinutes(s.month_minutes)}</div>
          <div class="stat-foot">共 ${s.month_count} 次协作</div>
        </div>
        <div class="card stat">
          <div class="stat-label">${icon('bolt')} 累计节省</div>
          <div class="stat-value">${s.total_hours}<small>小时</small></div>
          <div class="stat-foot">按 ¥${s.hourly_rate}/时，约 <b>¥${s.money.toLocaleString('zh-CN')}</b></div>
        </div>
        <div class="card stat">
          <div class="stat-label">${icon('refresh')} 返工率</div>
          <div class="stat-value ${s.rework_rate > 30 ? 'cinnabar' : ''}">${s.rework_rate}<small>%</small></div>
          <div class="stat-foot">返工越少，底稿越值钱</div>
        </div>
        <div class="card stat">
          <div class="stat-label">${icon('layers')} 记录条数</div>
          <div class="stat-value">${data.rows.length}<small>条</small></div>
          <div class="stat-foot">最近：${data.rows[0] ? esc(fmtDate(data.rows[0].created_at)) : '—'}</div>
        </div>
      </div>

      <div class="grid g2" style="margin-top:22px">
        <div class="card">
          <div class="card-head"><div class="card-title">时间花在哪</div><span class="card-sub">按工具累计节省分钟</span></div>
          <div class="card-pad">
            ${s.by_tool.length ? `<div class="bars">
              ${s.by_tool.map(t => `<div class="bar-row">
                <span>${esc(TOOL_NAME[t.name] || t.name || '未标注')}</span>
                <span class="bar-track"><i style="width:${Math.round(t.minutes / maxTool * 100)}%"></i></span>
                <span class="bar-val">${fmtMinutes(t.minutes)}</span>
              </div>`).join('')}
            </div>` : `<div class="muted" style="font-size:12px">还没有数据。</div>`}
          </div>
        </div>
        <div class="card">
          <div class="card-head"><div class="card-title">哪些方法最值钱</div><span class="card-sub">按技能累计节省分钟</span></div>
          <div class="card-pad">
            ${s.by_skill.length ? `<div class="bars">
              ${s.by_skill.map(t => `<div class="bar-row">
                <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${esc(t.name)}">${esc(t.name)}</span>
                <span class="bar-track"><i class="accent" style="width:${Math.round(t.minutes / maxSkill * 100)}%"></i></span>
                <span class="bar-val">${fmtMinutes(t.minutes)}</span>
              </div>`).join('')}
            </div>` : `<div class="muted" style="font-size:12px">记台账时关联技能，这里就会有排行。</div>`}
          </div>
        </div>
      </div>

      <div class="section-head">
        <div>
          <div class="section-title">明细</div>
          <div class="section-desc">每一笔都能追到具体任务</div>
        </div>
        <div class="section-line"></div>
        <button class="btn btn-sm" data-export>${icon('download')} 导出 CSV</button>
        <button class="btn btn-accent btn-sm" data-new>${icon('plus')} 记一笔</button>
      </div>

      ${data.rows.length ? `<div class="card" style="overflow:hidden">
        <table class="table">
          <thead><tr><th style="width:120px">时间</th><th>任务</th><th style="width:110px">工具</th><th style="width:90px">节省</th><th style="width:80px">结果</th><th>备注</th><th style="width:40px"></th></tr></thead>
          <tbody>
            ${data.rows.map(r => `<tr>
              <td class="mono" style="font-size:11px;color:var(--ink-3)">${esc(fmtDate(r.created_at))}</td>
              <td>${esc(r.task)}${r.skill_name ? `<span class="pill pill-blue" style="margin-left:6px;height:17px;font-size:9.5px">${esc(r.skill_name)}</span>` : ''}</td>
              <td>${esc(TOOL_NAME[r.tool] || r.tool || '—')}</td>
              <td class="num">${fmtMinutes(r.minutes_saved)}</td>
              <td><span class="pill ${r.outcome === 'success' ? 'pill-green' : r.outcome === 'rework' ? 'pill-amber' : 'pill-red'}" style="height:18px;font-size:10px">${{ success: '一次过', rework: '返工', fail: '没成' }[r.outcome] || r.outcome}</span></td>
              <td style="color:var(--ink-3);font-size:11.5px">${esc(r.note || '')}</td>
              <td><button class="btn btn-ghost btn-sm" data-del="${r.id}">${icon('trash')}</button></td>
            </tr>`).join('')}
          </tbody>
        </table>
      </div>` : emptyState({
        mark: '账', title: '还没有台账',
        desc: '每用一次 AI 干完一件活，记一笔。月底你就能拿出数字，而不是"感觉快了不少"。',
        action: `<button class="btn btn-ink" data-new>记第一笔</button>`,
      })}
    `;

    view.querySelectorAll('[data-new]').forEach(b => b.onclick = openAdd);
    view.querySelector('[data-export]').onclick = () => downloadUrl('/api/ledger/export');
    view.querySelectorAll('[data-del]').forEach(b => b.onclick = async () => {
      const yes = await confirmDialog({ title: '删除这条记录？', confirmText: '删除', danger: true });
      if (!yes) return;
      await api.ledger.remove(b.dataset.del);
      data = await api.ledger.list();
      paint();
      toast('已删除', 'ok');
    });
  }

  function openAdd() {
    openDrawer({
      title: '记一笔',
      sub: '把"感觉快了不少"变成可查的数字',
      body: `
        <div class="field"><label>这次干了什么</label>
          <input class="input" id="nTask" placeholder="例如：青禾招商长图文案 V3"></div>
        <div class="row">
          <div class="field"><label>用的哪个 AI</label>
            <select class="select" id="nTool">${TOOLS.map(t => `<option value="${t.id}">${t.name}</option>`).join('')}</select></div>
          <div class="field"><label>节省时间（分钟）</label>
            <input class="input" id="nMin" type="number" value="30" min="0"></div>
        </div>
        <div class="row">
          <div class="field"><label>用了哪张技能卡</label>
            <select class="select" id="nSkill"><option value="">（没用技能）</option>
              ${skills.map(s => `<option value="${s.id}">${esc(s.name)}</option>`).join('')}</select></div>
          <div class="field"><label>结果</label>
            <select class="select" id="nOut">
              <option value="success">一次过</option><option value="rework">返工过</option><option value="fail">没成</option>
            </select></div>
        </div>
        <div class="field"><label>备注</label>
          <input class="input" id="nNote" placeholder="例如：质检拦下 3 个绝对化用语"></div>`,
      foot: `<button class="btn" data-cancel>取消</button><button class="btn btn-ink" data-ok>记下</button>`,
      onMount: (root) => {
        root.querySelector('[data-cancel]').onclick = () => closeDrawer();
        root.querySelector('[data-ok]').onclick = async () => {
          const task = root.querySelector('#nTask').value.trim();
          if (!task) { toast('任务名不能为空', 'bad'); return; }
          await api.ledger.add({
            task, tool: root.querySelector('#nTool').value,
            minutes_saved: Number(root.querySelector('#nMin').value || 0),
            skill_id: root.querySelector('#nSkill').value || null,
            outcome: root.querySelector('#nOut').value,
            note: root.querySelector('#nNote').value,
          });
          toast('已记账', 'ok');
          closeDrawer();
          data = await api.ledger.list();
          paint();
        };
      },
    });
  }

  paint();
  if (params.new) openAdd();
}
