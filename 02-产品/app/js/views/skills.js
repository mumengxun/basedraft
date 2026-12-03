// 技能库
import { api, downloadUrl } from '../api.js';
import {
  esc, icon, toast, openDrawer, closeDrawer, confirmDialog, copyText,
  fmtDate, fmtRel, emptyState, mdLite, debounce, drawerRoot,
} from '../ui.js';

const TOOL_NAMES = { claude: 'Claude', chatgpt: 'ChatGPT', doubao: '豆包', workbuddy: 'WorkBuddy', generic: '通用' };

export async function render(view, params, ctx) {
  const state = { q: params.q || '', status: '', skills: [] };

  view.innerHTML = `
    <div class="toolbar">
      <div class="search-inline">
        ${icon('search')}
        <input id="skSearch" placeholder="搜技能名、适用场景、步骤…" value="${esc(state.q)}">
      </div>
      <div class="chips" id="skChips">
        <button class="chip on" data-st="">全部</button>
        <button class="chip" data-st="active">生效中</button>
        <button class="chip" data-st="draft">草稿</button>
      </div>
      <div class="spacer"></div>
      <button class="btn btn-accent btn-sm" id="skNew">${icon('plus')} 新建技能</button>
    </div>
    <div id="skList"></div>
  `;

  const list = view.querySelector('#skList');

  async function load() {
    const r = await api.skills.list({ q: state.q, status: state.status });
    state.skills = r.skills;
    paint();
  }

  function paint() {
    if (!state.skills.length) {
      list.innerHTML = emptyState({
        mark: '技',
        title: state.q ? '没有匹配的技能' : '还没有技能卡',
        desc: '把一条你反复用的方法写下来：什么时候用、怎么做、举个例子。下次直接调。',
        action: `<button class="btn btn-ink" data-new>${icon('plus')} 建第一张</button>`,
      });
      list.querySelector('[data-new]')?.addEventListener('click', () => openEditor(null));
      return;
    }
    list.innerHTML = `<div class="cards">
      ${state.skills.map(s => `
        <article class="skill-card" data-skill="${s.id}">
          <span class="ver">v${s.version}</span>
          <h3>${esc(s.name)}</h3>
          <div class="sc-when">${esc(s.when_to_use || '（还没写适用场景）')}</div>
          <div class="sc-foot">
            <span class="stars">${'★'.repeat(s.rating || 0)}${'☆'.repeat(5 - (s.rating || 0))}</span>
            <span>用过 ${s.uses} 次</span>
            <span class="spacer" style="flex:1"></span>
            <span class="pill pill-ghost" style="height:18px;font-size:10px">${s.status === 'active' ? '生效中' : '草稿'}</span>
          </div>
        </article>`).join('')}
    </div>`;
    list.querySelectorAll('[data-skill]').forEach(c => c.onclick = () => openSkill(c.dataset.skill));
  }

  async function openSkill(id) {
    let s;
    try { s = await api.skills.get(id); } catch (e) { toast(e.message, 'bad'); return; }
    openDrawer({
      title: s.name,
      sub: `v${s.version} · 用过 ${s.uses} 次 · 累计省 ${Math.round(s.roi_minutes / 60 * 10) / 10} 小时`,
      width: '660px',
      body: `
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:16px">
          ${s.tags ? String(s.tags).split(',').filter(Boolean).map(t => `<span class="pill">${esc(t.trim())}</span>`).join('') : ''}
          ${(s.tools || []).map(t => `<span class="pill pill-blue">${esc(TOOL_NAMES[t] || t)}</span>`).join('')}
        </div>
        <div class="stat-label" style="margin-bottom:6px">什么时候用</div>
        <p style="font-size:12.5px;color:var(--ink-2);margin-bottom:18px">${esc(s.when_to_use || '—')}</p>
        <div class="stat-label" style="margin-bottom:8px">怎么做</div>
        <div class="md-doc" style="border:1px solid var(--line);padding:18px 20px;max-height:340px;border-radius:3px">${mdLite(s.body)}</div>
        ${s.examples && s.examples.length ? `
        <div class="stat-label" style="margin:20px 0 8px">示例</div>
        ${s.examples.map(ex => `
          <div style="border:1px solid var(--line);border-radius:3px;margin-bottom:8px;overflow:hidden">
            <div style="padding:8px 12px;background:var(--paper);font-size:11px;color:var(--ink-3)">输入</div>
            <div style="padding:10px 12px;font-size:12px">${esc(ex.input)}</div>
            <div style="padding:8px 12px;background:var(--paper);font-size:11px;color:var(--ink-3);border-top:1px solid var(--line)">输出</div>
            <div style="padding:10px 12px;font-size:12px">${esc(ex.output)}</div>
          </div>`).join('')}` : ''}
        <div class="stat-label" style="margin:20px 0 8px">版本历史</div>
        ${s.versions.map(v => `<div style="display:flex;gap:10px;font-size:11.5px;padding:6px 0;border-bottom:1px dashed var(--line)">
          <span class="mono" style="color:var(--cinnabar)">v${v.version}</span>
          <span style="flex:1">${esc(v.note || '修改')}</span>
          <span class="muted mono" style="font-size:10px">${esc(fmtDate(v.created_at, true))}</span>
        </div>`).join('')}
      `,
      foot: `
        <button class="btn" data-s="use">${icon('bolt')} 用一次</button>
        <button class="btn" data-s="edit">${icon('edit')} 编辑</button>
        <button class="btn" data-s="more">${icon('more')}</button>
        <span style="flex:1"></span>
        <button class="btn btn-ink" data-s="copy">${icon('copy')} 复制提示词</button>`,
      onMount: (root) => {
        root.querySelector('[data-s="copy"]').onclick = async () => {
          const r = await fetch(`/api/skills/${s.id}/export?format=prompt`);
          const txt = await r.text();
          (await copyText(txt)) ? toast('已复制', 'ok') : toast('复制失败', 'bad');
        };
        root.querySelector('[data-s="use"]').onclick = async () => {
          await api.skills.use(s.id);
          toast(`已记一次使用，累计省 ${Math.round((s.roi_minutes + s.minutes_saved) / 6) / 10} 小时`, 'ok');
          closeDrawer();
          load();
        };
        root.querySelector('[data-s="edit"]').onclick = () => openEditor(s);
        root.querySelector('[data-s="more"]').onclick = () => openMore(s);
      },
    });
  }

  function openMore(s) {
    openDrawer({
      title: '导出与更多',
      sub: s.name,
      body: `
        <div class="stat-label" style="margin-bottom:10px">导出为标准格式</div>
        <div style="display:flex;flex-direction:column;gap:8px">
          <button class="btn btn-block" data-e="agent-skills">${icon('download')} Agent Skills 标准 · SKILL.md</button>
          <button class="btn btn-block" data-e="prompt">${icon('file')} 通用提示词 · .txt</button>
          <button class="btn btn-block" data-e="json">${icon('database')} JSON · 给自动化用</button>
        </div>
        <div class="evidence" style="margin-top:14px">
          SKILL.md 可直接放进 <code>.claude/skills/技能名/</code>，Claude Code、Cursor、Codex 都能识别。
        </div>
        <div style="border-top:1px dashed var(--line);margin-top:16px;padding-top:14px">
          <button class="btn btn-block" data-m="rate">${icon('star')} 打个分</button>
          <button class="btn btn-block" data-m="del" style="color:var(--cinnabar);margin-top:8px">${icon('trash')} 删除技能</button>
        </div>`,
      onMount: (root) => {
        root.querySelectorAll('[data-e]').forEach(b => {
          b.onclick = () => downloadUrl(`/api/skills/${s.id}/export?format=${b.dataset.e}`);
        });
        root.querySelector('[data-m="rate"]').onclick = () => {
          const body = drawerRoot().querySelector('.drawer-body');
          body.innerHTML = `<div class="stat-label" style="margin-bottom:12px">这张卡有多好用？</div>
            <div style="display:flex;gap:8px;font-size:30px;color:var(--amber);cursor:pointer" id="rateRow">
              ${[1, 2, 3, 4, 5].map(n => `<span data-r="${n}">${n <= (s.rating || 0) ? '★' : '☆'}</span>`).join('')}
            </div>`;
          body.querySelectorAll('[data-r]').forEach(el => {
            el.onclick = async () => {
              await api.skills.update(s.id, { rating: Number(el.dataset.r) });
              toast('已记录评分', 'ok');
              closeDrawer();
              load();
            };
          });
        };
        root.querySelector('[data-m="del"]').onclick = async () => {
          const yes = await confirmDialog({ title: '删除这张技能卡？', message: '版本历史会一起删除。', confirmText: '删除', danger: true });
          if (!yes) return;
          await api.skills.remove(s.id);
          toast('已删除', 'ok');
          closeDrawer();
          load();
        };
      },
    });
  }

  function openEditor(s) {
    const isNew = !s;
    let examples = isNew ? [] : JSON.parse(JSON.stringify(s.examples || []));
    const d = openDrawer({
      title: isNew ? '新建技能卡' : '编辑技能',
      sub: '「什么时候用」写得好，AI 才知道何时该调它',
      width: '660px',
      body: `
        <div class="field"><label>名称</label>
          <input class="input" id="sName" value="${esc(s ? s.name : '')}" placeholder="例如：招商文案五段式"></div>
        <div class="field"><label>什么时候用 <span class="hint">写给 AI 看的触发条件</span></label>
          <textarea class="textarea" id="sWhen" style="min-height:70px" placeholder="需要写面向加盟商的招商文案时使用。目标读者是 40 岁以上、有校区但焦虑转型的教培校长。">${esc(s ? s.when_to_use : '')}</textarea></div>
        <div class="field"><label>怎么做 <span class="hint">支持 Markdown</span></label>
          <textarea class="textarea textarea-code" id="sBody" style="min-height:220px" placeholder="## 五段结构&#10;1. 一句处境&#10;2. 一个反常识判断…">${esc(s ? s.body : '')}</textarea></div>
        <div class="row">
          <div class="field"><label>标签 <span class="hint">逗号分隔</span></label>
            <input class="input" id="sTags" value="${esc(s ? s.tags : '')}" placeholder="招商,文案"></div>
          <div class="field"><label>单次节省（分钟）</label>
            <input class="input" id="sMin" type="number" value="${s ? s.minutes_saved : 20}"></div>
        </div>
        <div class="field"><label>适合哪些工具</label>
          <div style="display:flex;gap:12px;flex-wrap:wrap">
            ${Object.entries(TOOL_NAMES).map(([k, v]) => `<label class="check"><input type="checkbox" data-tool="${k}" ${s && (s.tools || []).includes(k) ? 'checked' : ''}> ${v}</label>`).join('')}
          </div>
        </div>
        <div class="field">
          <label>示例 <span class="hint">一个输入，一个输出</span></label>
          <div id="exWrap"></div>
          <button class="btn btn-sm" id="exAdd" style="align-self:flex-start;margin-top:6px">${icon('plus')} 加一个示例</button>
        </div>`,
      foot: `<button class="btn" data-cancel>取消</button><button class="btn btn-ink" data-save>${isNew ? '创建' : '保存并升版本'}</button>`,
      onMount: (root) => {
        const wrap = root.querySelector('#exWrap');
        const paintEx = () => {
          wrap.innerHTML = examples.map((ex, i) => `
            <div style="border:1px solid var(--line);border-radius:3px;padding:10px;margin-bottom:8px">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
                <span class="stat-label">示例 ${i + 1}</span>
                <button class="btn btn-ghost btn-sm" data-del="${i}">${icon('x')}</button>
              </div>
              <input class="input" data-ex="in" data-i="${i}" placeholder="输入" value="${esc(ex.input || '')}" style="margin-bottom:6px">
              <input class="input" data-ex="out" data-i="${i}" placeholder="输出" value="${esc(ex.output || '')}">
            </div>`).join('');
          wrap.querySelectorAll('[data-del]').forEach(b => b.onclick = () => {
            examples.splice(Number(b.dataset.del), 1); paintEx();
          });
          wrap.querySelectorAll('[data-ex]').forEach(inp => {
            inp.oninput = () => {
              const i = Number(inp.dataset.i);
              examples[i] = examples[i] || {};
              examples[i][inp.dataset.ex === 'in' ? 'input' : 'output'] = inp.value;
            };
          });
        };
        paintEx();
        root.querySelector('#exAdd').onclick = () => { examples.push({ input: '', output: '' }); paintEx(); };
        root.querySelector('[data-cancel]').onclick = () => closeDrawer();
        root.querySelector('[data-save]').onclick = async () => {
          const name = root.querySelector('#sName').value.trim();
          if (!name) { toast('名称不能为空', 'bad'); return; }
          const payload = {
            name,
            when_to_use: root.querySelector('#sWhen').value,
            body: root.querySelector('#sBody').value,
            tags: root.querySelector('#sTags').value,
            minutes_saved: Number(root.querySelector('#sMin').value || 20),
            tools: Array.from(root.querySelectorAll('[data-tool]:checked')).map(x => x.dataset.tool),
            examples: examples.filter(e => e.input || e.output),
            note: isNew ? '创建' : '编辑',
            status: 'active',
          };
          try {
            if (isNew) await api.skills.create(payload);
            else await api.skills.update(s.id, payload);
            toast(isNew ? '已创建' : '已保存', 'ok');
            closeDrawer();
            load();
          } catch (e) { toast(e.message, 'bad'); }
        };
      },
    });
  }

  view.querySelector('#skSearch').addEventListener('input', debounce((e) => {
    state.q = e.target.value.trim();
    load();
  }, 240));
  view.querySelectorAll('#skChips .chip').forEach(c => {
    c.onclick = () => {
      view.querySelectorAll('#skChips .chip').forEach(x => x.classList.toggle('on', x === c));
      state.status = c.dataset.st;
      load();
    };
  });
  view.querySelector('#skNew').onclick = () => openEditor(null);

  await load();
  if (params.new) openEditor(null);
}
