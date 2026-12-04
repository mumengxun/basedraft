// 驾驶舱
import { api } from '../api.js';
import { esc, icon, fmtMinutes, fmtRel } from '../ui.js';
import { KIND_ORDER, KIND_LABEL } from '../consts.js';

export async function render(view, params, ctx) {
  const d = await api.overview();
  const c = d.counts;
  const hour = new Date().getHours();
  const hello = hour < 6 ? '夜里好' : hour < 11 ? '早上好' : hour < 14 ? '中午好' : hour < 19 ? '下午好' : '晚上好';
  const totalKind = Math.max(1, ...KIND_ORDER.map(k => c.by_kind[k] || 0));

  view.innerHTML = `
    <section class="hero">
      <div>
        <div class="hero-kicker">${esc(hello)} · AI 办公上下文与交付治理</div>
        <h2>你的 AI 记得你，<br><em>你的稿子才敢发。</em></h2>
        <p>底稿把「我是谁、我们公司是什么、这个项目有哪些事实、哪些话不能说」放在一个地方。
        编译一次，粘给任何 AI；稿子回来，再按你的标准过一遍。</p>
        <div class="hero-actions">
          <button class="btn btn-accent" data-go="compiler">${icon('wand')}编译上下文</button>
          <button class="btn btn-ink" data-go="review?new=1">${icon('checkSquare')}质检一份稿</button>
          <button class="btn" data-go="vault?new=1">${icon('plus')}新建条目</button>
        </div>
      </div>
      <div class="hero-side">
        <div class="hs-row"><span class="hs-label">上下文条目</span><span class="hs-value">${c.active_items}<small> 条生效</small></span></div>
        <div class="hs-row"><span class="hs-label">近 30 天质检通过率</span><span class="hs-value">${d.quality.reviewed_30d ? d.quality.pass_rate : '—'}<small>${d.quality.reviewed_30d ? '%' : ' 未质检'}</small></span></div>
        <div class="hs-row"><span class="hs-label">本月已省</span><span class="hs-value">${fmtMinutes(d.time_saved.month_minutes)}</span></div>
        <div class="hs-row"><span class="hs-label">待签收交付物</span><span class="hs-value">${c.pending_deliverables}<small> 份</small></span></div>
      </div>
    </section>

    <div class="section-head">
      <div>
        <div class="section-title">今天先做这三件事</div>
        <div class="section-desc">不是 AI 编的建议，是根据你库里的状态算出来的</div>
      </div>
      <div class="section-line"></div>
    </div>
    <div class="grid${d.suggestions.length > 1 ? ' g2' : ''}">
      ${d.suggestions.map(s => `
        <div class="suggest ${esc(s.tone)}" data-suggest="${esc(s.action)}" data-filter="${esc(s.filter || '')}">
          <div class="s-ico">${icon(s.icon === 'spark' ? 'sparkles' : s.icon)}</div>
          <div>
            <h4>${esc(s.text)}</h4>
            <p>${esc(s.detail)}</p>
          </div>
        </div>`).join('')}
    </div>

    <div class="grid g4" style="margin-top:22px">
      ${statCard('生效上下文', c.active_items, '条', '覆盖 8 类背景资产', 'layers')}
      ${statCard('技能卡', c.skills, '张', '可导出为标准 SKILL.md', 'sparkles')}
      ${statCard('上下文包', c.packs, '个', '编译好、随时可复用', 'wand')}
      ${statCard('累计节省', Math.round(d.time_saved.total_minutes / 60), '小时', `本月 ${fmtMinutes(d.time_saved.month_minutes)}`, 'clock')}
    </div>

    <div class="grid g-main" style="margin-top:22px">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">上下文结构</div>
            <div class="card-sub">哪一类资产最厚，哪一类还空着</div>
          </div>
          <button class="btn btn-sm" data-go="vault">全部条目 ${icon('chevronRight')}</button>
        </div>
        <div class="card-pad">
          <div class="kindbars">
            ${KIND_ORDER.map(k => `
              <div class="kindbar">
                <span class="kb-label">${KIND_LABEL[k]}</span>
                <span class="kb-track"><i style="width:${Math.round((c.by_kind[k] || 0) / totalKind * 100)}%;background:${kindColor(k)}"></i></span>
                <span class="kb-num">${c.by_kind[k] || 0}</span>
              </div>`).join('')}
          </div>
          <div style="margin-top:18px;padding-top:16px;border-top:1px dashed var(--line);display:flex;gap:24px;flex-wrap:wrap">
            <div class="vm"><b>${d.quality.reviewed_30d}</b>近 30 天质检次数</div>
            <div class="vm"><b class="${d.quality.pass_rate >= 70 ? '' : 'red'}">${d.quality.reviewed_30d ? d.quality.pass_rate + '%' : '—'}</b>一次通过率</div>
            <div class="vm"><b>${c.handoffs}</b>已生成交接包</div>
          </div>
          ${d.quality.top_blockers.length ? `
          <div style="margin-top:18px">
            <div class="stat-label" style="margin-bottom:8px">最常被拦下的问题</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              ${d.quality.top_blockers.map(([n, v]) => `<span class="pill pill-red">${esc(n)} · ${v}</span>`).join('')}
            </div>
          </div>` : ''}
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <div class="card-title">最近动作</div>
          <span class="pill pill-ghost">本地留痕</span>
        </div>
        <div class="card-pad" style="padding-top:8px;padding-bottom:10px">
          <div class="feed">
            ${d.activity.length ? d.activity.slice(0, 9).map(a => `
              <div class="feed-item" data-kind="${esc(a.kind)}">
                <span class="f-time">${esc(fmtRel(a.ts))}</span>
                <span class="f-dot"></span>
                <span>${esc(a.message)}</span>
              </div>`).join('') : `<div class="muted" style="padding:20px 0">还没有记录。跑一次质检就会出现在这里。</div>`}
          </div>
        </div>
      </div>
    </div>

    <div class="section-head">
      <div>
        <div class="section-title">三个立刻能用的动作</div>
        <div class="section-desc">第一次用，建议按这个顺序走一遍</div>
      </div>
      <div class="section-line"></div>
    </div>
    <div class="grid g3">
      ${flowCard('01', '存一条背景', '先让 AI 知道你是谁、在做什么。一条就够。', '去上下文库', 'vault?new=1')}
      ${flowCard('02', '编译一次', '选目的和预算，生成一段能粘到任何 AI 的开场白。', '去编译', 'compiler')}
      ${flowCard('03', '验一份稿', '把 AI 交回来的稿子过一遍，看看有没有硬伤。', '去质检', 'review?new=1')}
    </div>
  `;

  view.querySelectorAll('[data-go]').forEach(el => {
    el.addEventListener('click', () => ctx.go(el.dataset.go));
  });
  view.querySelectorAll('[data-suggest]').forEach(el => {
    el.addEventListener('click', () => {
      const a = el.dataset.suggest;
      const f = el.dataset.filter;
      ctx.go(a === 'vault' ? `vault${f ? '?filter=' + f : ''}` : a);
    });
  });
}

function statCard(label, value, unit, foot, ico) {
  return `<div class="card stat">
    <div class="stat-label">${icon(ico)} ${esc(label)}</div>
    <div class="stat-value">${value}<small>${esc(unit)}</small></div>
    <div class="stat-foot">${esc(foot)}</div>
  </div>`;
}

function flowCard(no, title, desc, action, path) {
  return `<div class="card card-pad" style="position:relative;overflow:hidden">
    <div style="font-family:var(--serif);font-size:36px;color:var(--line-2);line-height:1">${no}</div>
    <h4 style="font-family:var(--serif);font-size:16px;margin:8px 0 6px">${esc(title)}</h4>
    <p class="muted" style="font-size:12px;min-height:38px">${esc(desc)}</p>
    <button class="btn btn-sm" data-go="${esc(path)}">${esc(action)} ${icon('chevronRight')}</button>
  </div>`;
}

function kindColor(k) {
  return ({
    identity: '#8E6A9B', company: '#4C6B8A', project: '#B23A2E', style: '#A2701C',
    fact: '#3C6B4E', decision: '#2E4A6B', glossary: '#7A6A55', person: '#9B5F58',
  })[k] || '#8A8276';
}
