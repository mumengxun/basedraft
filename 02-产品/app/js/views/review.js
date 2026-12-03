// 交付质检
import { api } from '../api.js';
import {
  esc, icon, toast, copyText, fmtRel, fmtDate, openDrawer, closeDrawer,
  confirmDialog, scoreRing, animateRing, sevBadge, emptyState,
} from '../ui.js';
import { DTYPE_LABEL, TOOLS, TOOL_NAME, VERDICT } from '../consts.js';

const SAMPLE = `在当今教育行业快速转型的时代，青禾教育凭借行业第一的课程体系，为加盟商提供一站式解决方案。

我们深知，每一位校长都高度重视校区的发展。青禾教育将持续优化扶持体系，全面提升加盟校区的运营能力。

加盟青禾，你将获得：
- 单店加盟仅需 16.8 万元，行业最低价
- 总部保证 90 天回本
- 全国 31 家直营校区成功经验背书
- 专属顾问一对一服务，电话 13812345678

据行业报告显示，素质教育加盟市场前景广阔，预计未来三年将保持高速增长。

我们承诺：零风险加盟，不赚钱全额退款。

（备注：[待补充] 具体扶持政策以合同为准）`;

export async function render(view, params, ctx) {
  const state = {
    title: '',
    dtype: 'copy',
    tool: 'claude',
    content: '',
    result: null,
    lastDeliverable: null,
  };

  function paintInput() {
    view.innerHTML = `
      <div class="review-grid">
        <div>
          <div class="card">
            <div class="card-head">
              <div>
                <div class="card-title">把 AI 交回来的稿子放进来</div>
                <div class="card-sub">本地跑 30+ 条规则，不联网、不上传</div>
              </div>
              <button class="btn btn-sm" id="rSample">${icon('sparkles')} 用示例试试</button>
            </div>
            <div class="card-pad">
              <div class="row">
                <div class="field" style="flex:1.6">
                  <label>标题</label>
                  <input class="input" id="rTitle" placeholder="例如：青禾招商长图文案 V3" value="${esc(state.title)}">
                </div>
                <div class="field"><label>类型</label>
                  <select class="select" id="rType">
                    ${Object.entries(DTYPE_LABEL).map(([k, v]) => `<option value="${k}" ${k === state.dtype ? 'selected' : ''}>${v}</option>`).join('')}
                  </select>
                </div>
                <div class="field"><label>哪个 AI 写的</label>
                  <select class="select" id="rTool">
                    ${TOOLS.map(t => `<option value="${t.id}" ${t.id === state.tool ? 'selected' : ''}>${t.name}</option>`).join('')}
                  </select>
                </div>
              </div>
              <div class="field">
                <label>正文 <span class="hint"><span id="rCount">0</span> 字 · 支持直接拖 .md / .txt 进来</span></label>
                <textarea class="textarea" id="rContent" style="min-height:340px;font-size:13px" placeholder="把稿子粘在这里…">${esc(state.content)}</textarea>
              </div>
              <div class="dropzone" id="rDrop">${icon('upload')} 把文件拖到这里，或点击选择</div>
              <input type="file" id="rFile" accept=".txt,.md,.markdown,text/plain" style="display:none">
              <div style="display:flex;align-items:center;gap:10px;margin-top:18px">
                <button class="btn btn-accent" id="rRun">${icon('checkSquare')} 开始质检</button>
                <span class="muted" style="font-size:11.5px">快捷键 Ctrl / ⌘ + Enter</span>
                <span style="flex:1"></span>
                <button class="btn btn-ghost btn-sm" id="rClear">清空</button>
              </div>
            </div>
          </div>
        </div>

        <div>
          <div class="card">
            <div class="card-head"><div class="card-title">最近质检过的稿子</div></div>
            <div class="card-pad" style="padding-top:8px" id="rRecent">
              <div class="muted">加载中…</div>
            </div>
          </div>
          <div class="card" style="margin-top:16px">
            <div class="card-head"><div class="card-title">它会替你查什么</div></div>
            <div class="card-pad" style="font-size:12px;color:var(--ink-2);line-height:1.9">
              <div style="display:flex;gap:8px;margin-bottom:6px">${icon('shield')}<span><b>发出去会出事的</b>：绝对化用语、隐私泄漏、占位符残留</span></div>
              <div style="display:flex;gap:8px;margin-bottom:6px">${icon('database')}<span><b>和事实打架的</b>：数字与事实库不一致、断言没有来源</span></div>
              <div style="display:flex;gap:8px;margin-bottom:6px">${icon('sparkles')}<span><b>一眼像 AI 的</b>：黑话密度、套路句式、空话套话</span></div>
              <div style="display:flex;gap:8px">${icon('file')}<span><b>读起来累的</b>：超长段、无小标题、标点混乱</span></div>
            </div>
          </div>
        </div>
      </div>`;

    const ta = view.querySelector('#rContent');
    const count = view.querySelector('#rCount');
    const sync = () => { count.textContent = ta.value.length; state.content = ta.value; };
    sync();
    ta.oninput = sync;
    view.querySelector('#rTitle').oninput = (e) => { state.title = e.target.value; };
    view.querySelector('#rType').onchange = (e) => { state.dtype = e.target.value; };
    view.querySelector('#rTool').onchange = (e) => { state.tool = e.target.value; };
    view.querySelector('#rClear').onclick = () => { ta.value = ''; sync(); ta.focus(); };
    view.querySelector('#rSample').onclick = () => {
      ta.value = SAMPLE; sync();
      view.querySelector('#rTitle').value = '青禾教育 · 招商长图文案 V3';
      state.title = '青禾教育 · 招商长图文案 V3';
      state.dtype = 'copy';
      view.querySelector('#rType').value = 'copy';
      ta.focus();
    };
    view.querySelector('#rRun').onclick = run;

    const drop = view.querySelector('#rDrop');
    const file = view.querySelector('#rFile');
    drop.onclick = () => file.click();
    file.onchange = () => readFile(file.files[0]);
    ['dragenter', 'dragover'].forEach(ev => drop.addEventListener(ev, (e) => {
      e.preventDefault(); drop.classList.add('over');
    }));
    ['dragleave', 'drop'].forEach(ev => drop.addEventListener(ev, (e) => {
      e.preventDefault(); drop.classList.remove('over');
    }));
    drop.addEventListener('drop', (e) => {
      const f = e.dataTransfer.files[0];
      if (f) readFile(f);
    });

    function readFile(f) {
      if (!f) return;
      if (f.size > 2 * 1024 * 1024) { toast('文件太大，建议分段', 'bad'); return; }
      const reader = new FileReader();
      reader.onload = () => {
        ta.value = String(reader.result || '');
        sync();
        if (!view.querySelector('#rTitle').value) {
          const name = f.name.replace(/\.(txt|md|markdown)$/i, '');
          view.querySelector('#rTitle').value = name;
          state.title = name;
        }
        toast('已读入 ' + f.name, 'ok');
      };
      reader.readAsText(f, 'utf-8');
    }

    loadRecent();
  }

  async function loadRecent() {
    const el = view.querySelector('#rRecent');
    if (!el) return;
    try {
      const r = await api.deliverables.list();
      if (!r.deliverables.length) {
        el.innerHTML = `<div class="muted" style="padding:12px 0;font-size:12px">还没有质检记录。</div>`;
        return;
      }
      el.innerHTML = r.deliverables.slice(0, 6).map(d => `
        <div style="display:flex;align-items:center;gap:9px;padding:9px 0;border-bottom:1px dashed var(--line);cursor:pointer" data-open="${d.id}">
          <span class="pill ${d.verdict === 'pass' ? 'pill-green' : d.verdict === 'block' ? 'pill-red' : 'pill-amber'}" style="height:18px;font-size:10px;min-width:46px;justify-content:center">
            ${d.last_score ?? '—'} 分
          </span>
          <span style="flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12.5px">${esc(d.title)}</span>
          <span class="muted" style="font-size:10.5px;white-space:nowrap">${esc(fmtRel(d.created_at))}</span>
        </div>`).join('');
      el.querySelectorAll('[data-open]').forEach(row => {
        row.onclick = () => openDeliverable(row.dataset.open);
      });
    } catch (e) {
      el.innerHTML = `<div class="muted">${esc(e.message)}</div>`;
    }
  }

  async function openDeliverable(id) {
    try {
      const d = await api.deliverables.get(id);
      const rv = d.reviews[0];
      if (!rv) { toast('这份还没有质检记录'); return; }
      state.result = {
        ...rv,
        deliverable_id: d.id,
        semantic_prompt: rv.semantic_prompt || '',
        summary: rv.summary || (rv.verdict === 'pass' ? '这份稿子可以交付。' : rv.verdict === 'block' ? '这份稿子现在不能发。' : '建议再核一遍。'),
        content: d.content,
      };
      state.title = d.title;
      state.dtype = d.dtype;
      paintResult();
    } catch (e) { toast(e.message, 'bad'); }
  }

  async function run() {
    if (!state.content.trim()) { toast('先把稿子粘进来', 'bad'); return; }
    const btn = view.querySelector('#rRun');
    btn.disabled = true;
    btn.innerHTML = `${icon('refresh')} 正在检查…`;
    try {
      const r = await api.review({
        title: state.title || undefined,
        dtype: state.dtype,
        source_tool: state.tool,
        content: state.content,
        save: true,
      });
      state.result = r;
      paintResult();
    } catch (e) {
      toast(e.message, 'bad');
      btn.disabled = false;
      btn.innerHTML = `${icon('checkSquare')} 开始质检`;
    }
  }

  function paintResult() {
    const r = state.result;
    const v = VERDICT[r.verdict] || VERDICT.review;
    const st = r.stats || {};
    const fs = r.findings || [];
    const bySev = { blocker: 0, major: 0, minor: 0, info: 0 };
    fs.forEach(f => { bySev[f.severity] = (bySev[f.severity] || 0) + 1; });

    view.innerHTML = `
      <div class="card verdict-card ${v.cls}">
        ${scoreRing(r.score, v.tone)}
        <div class="verdict-main">
          <div class="verdict-kicker">质检结论</div>
          <div class="verdict-line">${esc(r.summary || v.desc)}</div>
          <div class="verdict-sub">${esc(st.chars || 0)} 字 · ${esc(st.paragraphs || 0)} 段 · 约 ${esc(st.read_minutes || 0)} 分钟读完 · AI 味指数 ${esc(st.ai_tone_index || 0)}/100</div>
          <div class="verdict-meta">
            <div class="vm"><b class="red">${bySev.blocker}</b>阻断</div>
            <div class="vm"><b class="amber">${bySev.major}</b>主要</div>
            <div class="vm"><b>${bySev.minor}</b>次要</div>
            <div class="vm"><b>${bySev.info}</b>提示</div>
            <div class="vm"><b>${st.rules_checked || 0}</b>条规则</div>
          </div>
        </div>
        <div class="seal ${v.tone === 'green' ? 'seal-green' : v.tone === 'amber' ? 'seal-amber' : ''}">${v.seal}</div>
      </div>

      <div class="review-grid" style="margin-top:18px">
        <div>
          <div class="card">
            <div class="card-head">
              <div>
                <div class="card-title">问题清单</div>
                <div class="card-sub">按严重程度排序，点击看原文和改法</div>
              </div>
              <div class="chips" id="fFilter">
                <button class="chip on" data-sev="">全部 ${fs.length}</button>
                <button class="chip" data-sev="blocker">阻断 ${bySev.blocker}</button>
                <button class="chip" data-sev="major">主要 ${bySev.major}</button>
                <button class="chip" data-sev="minor">次要 ${bySev.minor}</button>
              </div>
            </div>
            <div class="card-pad" id="fList" style="padding-top:14px">
              ${fs.length ? fs.map((f, i) => findingHtml(f, i)).join('') : emptyState({
                mark: '净', title: '没有发现问题', desc: '这份稿子通过了全部规则检查。可以签收了。',
              })}
            </div>
          </div>
        </div>

        <div>
          <div class="card">
            <div class="card-head"><div class="card-title">签收</div></div>
            <div class="card-pad">
              <div style="display:flex;flex-direction:column;gap:8px">
                ${r.verdict === 'pass'
                  ? `<button class="btn btn-ink btn-block" id="rShip">${icon('check')} 盖章签收</button>`
                  : `<button class="btn btn-block" id="rShip" disabled style="opacity:.5">${icon('alert')} 先改完再签收</button>`}
                <button class="btn btn-block" id="rCopyFix">${icon('copy')} 复制全部修改建议</button>
                <button class="btn btn-block" id="rExport">${icon('download')} 导出质检报告</button>
                <button class="btn btn-block" id="rAgain">${icon('refresh')} 改完了，再检一次</button>
                <button class="btn btn-ghost btn-block" id="rBack">质检另一份</button>
              </div>
            </div>
          </div>

          <div class="card" style="margin-top:16px">
            <div class="card-head"><div class="card-title">交给 AI 再复核一遍</div></div>
            <div class="card-pad">
              <p class="muted" style="font-size:11.5px;margin-bottom:10px">
                本地只做确定性检查。语义层面的判断，这段提示词交给你的 AI 做最合适。
              </p>
              <div class="prompt-box" id="rPrompt" style="max-height:240px">${esc(r.semantic_prompt || '（这份历史记录没有保存复核提示词）')}</div>
              <button class="btn btn-block btn-sm" id="rCopyPrompt" style="margin-top:10px">${icon('copy')} 复制复核提示词</button>
            </div>
          </div>

          ${r.verdict !== 'pass' ? `
          <div class="card" style="margin-top:16px">
            <div class="card-pad" style="font-size:11.5px;color:var(--ink-2);line-height:1.8">
              <b>为什么不全自动改？</b><br>
              改稿涉及判断，改错了比不改更危险。底稿只负责把问题定位到句、说清原因、给出改法，最后那一下由你按。
            </div>
          </div>` : ''}
        </div>
      </div>`;

    animateRing(view);
    bindResult();
  }

  function findingHtml(f, i) {
    const ev = esc(f.evidence || '');
    return `<div class="finding" data-f="${i}">
      <div class="finding-head" data-toggle>
        ${sevBadge(f.severity)}
        <div class="f-body">
          <div class="f-title">${esc(f.rule_name)}</div>
          <div class="f-msg">${esc(f.message)}</div>
        </div>
        <div class="f-loc">第 ${f.line} 行${f.count > 1 ? ` <span class="f-count">×${f.count}</span>` : ''}</div>
      </div>
      <div class="finding-detail">
        ${f.evidence ? `<div class="evidence">${ev}</div>` : ''}
        <div class="fix"><b>怎么改：</b>${esc(f.suggestion || '按团队规范处理')}</div>
      </div>
    </div>`;
  }

  function bindResult() {
    const r = state.result;
    view.querySelectorAll('[data-toggle]').forEach(h => {
      h.onclick = () => h.parentElement.classList.toggle('open');
    });
    view.querySelectorAll('#fFilter .chip').forEach(c => {
      c.onclick = () => {
        view.querySelectorAll('#fFilter .chip').forEach(x => x.classList.toggle('on', x === c));
        const sev = c.dataset.sev;
        view.querySelectorAll('.finding').forEach(el => {
          const f = r.findings[+el.dataset.f];
          el.style.display = (!sev || f.severity === sev) ? '' : 'none';
        });
      };
    });
    const ship = view.querySelector('#rShip');
    if (ship && !ship.disabled) {
      ship.onclick = async () => {
        if (!r.deliverable_id) { toast('这份没有保存为交付物'); return; }
        await api.deliverables.ship(r.deliverable_id);
        toast('已签收，记一笔台账？', 'ok');
        openLedgerPrompt(r);
      };
    }
    view.querySelector('#rCopyFix').onclick = async () => {
      const txt = (r.findings || []).map((f, i) =>
        `${i + 1}. [${f.severity}] ${f.rule_name}（第 ${f.line} 行${f.count > 1 ? `，本行 ${f.count} 处` : ''}）\n原文：${f.evidence}\n问题：${f.message}\n建议：${f.suggestion}`).join('\n\n');
      const ok = await copyText(txt);
      ok ? toast('已复制修改建议', 'ok') : toast('复制失败', 'bad');
    };
    view.querySelector('#rExport').onclick = () => {
      const txt = reportText(r);
      const blob = new Blob([txt], { type: 'text/markdown;charset=utf-8' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `质检报告-${(state.title || '未命名').slice(0, 20)}.md`;
      a.click();
    };
    view.querySelector('#rCopyPrompt').onclick = async () => {
      const ok = await copyText(r.semantic_prompt || '');
      ok ? toast('已复制，粘给任意 AI', 'ok') : toast('复制失败', 'bad');
    };
    view.querySelector('#rAgain').onclick = () => {
      state.content = r.content || state.content;
      paintInput();
      toast('内容还在，改完直接再跑一次');
    };
    view.querySelector('#rBack').onclick = () => {
      state.result = null;
      state.content = '';
      state.title = '';
      paintInput();
    };
  }

  function reportText(r) {
    const fs = (r.findings || []).map((f, i) =>
      `${i + 1}. **[${f.severity}] ${f.rule_name}**（第 ${f.line} 行）\n   - 原文：${f.evidence}\n   - 问题：${f.message}\n   - 建议：${f.suggestion}`).join('\n');
    return `# 质检报告：${state.title || '未命名'}\n\n- 结论：${(VERDICT[r.verdict] || {}).label || r.verdict}\n- 分数：${r.score}/100\n- 时间：${fmtDate(new Date().toISOString())}\n\n## 问题清单\n\n${fs || '未发现问题。'}\n\n## 语义复核提示词\n\n\`\`\`\n${r.semantic_prompt || ''}\n\`\`\`\n`;
  }

  function openLedgerPrompt(r) {
    openDrawer({
      title: '记一笔',
      sub: '让"省了多少时间"这件事有账可查',
      body: `
        <div class="field"><label>这次任务</label>
          <input class="input" id="lTask" value="${esc(state.title || '未命名任务')}"></div>
        <div class="row">
          <div class="field"><label>节省时间（分钟）</label>
            <input class="input" id="lMin" type="number" value="30" min="0"></div>
          <div class="field"><label>结果</label>
            <select class="select" id="lOut">
              <option value="success">一次过</option>
              <option value="rework">返工过</option>
              <option value="fail">没成</option>
            </select></div>
        </div>
        <div class="field"><label>备注</label>
          <input class="input" id="lNote" placeholder="例如：质检拦下 3 个绝对化用语"></div>`,
      foot: `<button class="btn" data-skip>先不记</button><button class="btn btn-ink" data-ok>记下</button>`,
      onMount: (root) => {
        root.querySelector('[data-skip]').onclick = () => closeDrawer();
        root.querySelector('[data-ok]').onclick = async () => {
          await api.ledger.add({
            task: root.querySelector('#lTask').value,
            tool: state.tool,
            deliverable_id: r.deliverable_id,
            minutes_saved: Number(root.querySelector('#lMin').value || 0),
            outcome: root.querySelector('#lOut').value,
            note: root.querySelector('#lNote').value,
          });
          toast('已记账', 'ok');
          closeDrawer();
        };
      },
    });
  }

  paintInput();
}
