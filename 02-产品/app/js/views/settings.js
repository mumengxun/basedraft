// 设置
import { api, downloadUrl } from '../api.js';
import {
  esc, icon, toast, openDrawer, closeDrawer, confirmDialog, copyText, downloadText, fmtDate,
} from '../ui.js';

const CAT_LABEL = {
  placeholder: '占位残留', claim: '绝对化与承诺', privacy: '隐私泄漏', number: '数字与事实',
  source: '来源与引用', term: '术语一致', aitd: 'AI 味', structure: '结构与排版',
  punct: '标点', duplication: '重复', empty: '空话',
};
const SEV_LABEL = { blocker: '阻断', major: '主要', minor: '次要', info: '提示' };

export async function render(view, params, ctx) {
  const health = await api.health();
  let rulesData = await api.rules.list();
  let settings = await api.settings.get();
  let tab = params.tab || 'rules';

  view.innerHTML = `
    <div class="settings-layout">
      <div class="card" style="padding:12px">
        <div class="settings-nav" id="setNav">
          <button data-tab="rules" class="${tab === 'rules' ? 'on' : ''}">质检规则</button>
          <button data-tab="data" class="${tab === 'data' ? 'on' : ''}">数据与备份</button>
          <button data-tab="mcp" class="${tab === 'mcp' ? 'on' : ''}">MCP 接入</button>
          <button data-tab="about" class="${tab === 'about' ? 'on' : ''}">关于</button>
        </div>
      </div>
      <div id="setBody"></div>
    </div>`;

  const body = view.querySelector('#setBody');

  view.querySelectorAll('#setNav button').forEach(b => {
    b.onclick = () => {
      tab = b.dataset.tab;
      view.querySelectorAll('#setNav button').forEach(x => x.classList.toggle('on', x === b));
      paint();
    };
  });

  function paint() {
    if (tab === 'rules') paintRules();
    else if (tab === 'data') paintData();
    else if (tab === 'mcp') paintMcp();
    else paintAbout();
  }

  /* ---------------- 规则 ---------------- */
  function paintRules() {
    const groups = rulesData.groups;
    const enabled = rulesData.rules.filter(r => r.enabled).length;
    body.innerHTML = `
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">质检规则</div>
            <div class="card-sub">${enabled} / ${rulesData.rules.length} 条启用 · 内置规则可以停用，自定义规则可以删除</div>
          </div>
          <button class="btn btn-sm btn-accent" id="ruleAdd">${icon('plus')} 自定义规则</button>
        </div>
        <div class="card-pad">
          ${Object.keys(CAT_LABEL).filter(c => groups[c]).map((c, gi) => `
            <details class="rule-group" ${gi === 0 ? 'open' : ''}>
              <summary>${CAT_LABEL[c]} <span class="muted">· ${groups[c].length} 条</span></summary>
              ${groups[c].map(r => `
                <div style="display:flex;align-items:flex-start;gap:12px;padding:10px 0;border-bottom:1px dashed var(--line)">
                  <button class="toggle ${r.enabled ? 'on' : ''}" data-toggle="${r.id}" title="${r.enabled ? '停用' : '启用'}"></button>
                  <div style="flex:1;min-width:0">
                    <div style="font-size:12.5px;font-weight:${r.enabled ? '500' : '400'};color:${r.enabled ? 'var(--ink)' : 'var(--ink-3)'}">
                      ${esc(r.name)}
                      <span class="sev-badge sev-${r.severity}" style="margin-left:6px">${SEV_LABEL[r.severity]}</span>
                      ${r.builtin ? '' : `<span class="pill pill-blue" style="height:16px;font-size:9px;margin-left:4px">自定义</span>`}
                    </div>
                    <div style="font-size:11px;color:var(--ink-3);margin-top:2px">${esc(r.message)}</div>
                  </div>
                  ${r.builtin ? '' : `<button class="btn btn-ghost btn-sm" data-delrule="${r.id}">${icon('trash')}</button>`}
                </div>`).join('')}
            </details>`).join('')}
        </div>
      </div>`;

    body.querySelectorAll('[data-toggle]').forEach(b => {
      b.onclick = async () => {
        const r = rulesData.rules.find(x => x.id === b.dataset.toggle);
        await api.rules.update(r.id, { enabled: !r.enabled });
        r.enabled = r.enabled ? 0 : 1;
        paintRules();
      };
    });
    body.querySelectorAll('[data-delrule]').forEach(b => {
      b.onclick = async () => {
        const yes = await confirmDialog({ title: '删除这条自定义规则？', confirmText: '删除', danger: true });
        if (!yes) return;
        await api.rules.remove(b.dataset.delrule);
        rulesData = await api.rules.list();
        paintRules();
        toast('已删除', 'ok');
      };
    });
    body.querySelector('#ruleAdd').onclick = () => {
      openDrawer({
        title: '自定义质检规则',
        sub: '关键词用逗号分隔；正则交给懂的人写',
        body: `
          <div class="field"><label>规则名</label><input class="input" id="ruName" placeholder="例如：禁用「遥遥领先」"></div>
          <div class="row">
            <div class="field"><label>类别</label><select class="select" id="ruCat">
              ${Object.entries(CAT_LABEL).map(([k, v]) => `<option value="${k}">${v}</option>`).join('')}</select></div>
            <div class="field"><label>严重级</label><select class="select" id="ruSev">
              ${Object.entries(SEV_LABEL).map(([k, v]) => `<option value="${k}" ${k === 'major' ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
          </div>
          <div class="field"><label>匹配方式</label><select class="select" id="ruKind">
            <option value="keyword">关键词（逗号分隔）</option>
            <option value="regex">正则表达式</option>
          </select></div>
          <div class="field"><label>匹配内容</label><input class="input" id="ruPattern" placeholder="遥遥领先,史诗级"></div>
          <div class="field"><label>提示语 <span class="hint">告诉用户为什么不行</span></label><input class="input" id="ruMsg" placeholder="出现内部禁用词"></div>
          <div class="field"><label>改法建议</label><input class="input" id="ruSug" placeholder="换成可举证的表述"></div>`,
        foot: `<button class="btn" data-cancel>取消</button><button class="btn btn-ink" data-ok>添加</button>`,
        onMount: (root) => {
          root.querySelector('[data-cancel]').onclick = () => closeDrawer();
          root.querySelector('[data-ok]').onclick = async () => {
            const name = root.querySelector('#ruName').value.trim();
            const pattern = root.querySelector('#ruPattern').value.trim();
            if (!name || !pattern) { toast('名字和匹配内容都要填', 'bad'); return; }
            await api.rules.create({
              name, pattern,
              category: root.querySelector('#ruCat').value,
              severity: root.querySelector('#ruSev').value,
              kind: root.querySelector('#ruKind').value,
              message: root.querySelector('#ruMsg').value || name,
              suggestion: root.querySelector('#ruSug').value || '',
            });
            rulesData = await api.rules.list();
            paintRules();
            closeDrawer();
            toast('已添加', 'ok');
          };
        },
      });
    };
  }

  /* ---------------- 数据 ---------------- */
  function paintData() {
    body.innerHTML = `
      <div class="card">
        <div class="card-head"><div class="card-title">数据都在你自己电脑上</div></div>
        <div class="card-pad">
          <dl class="kv" style="margin-bottom:18px">
            <dt>数据库</dt><dd class="mono">${esc(health.db_path)}</dd>
            <dt>体积</dt><dd>${(health.db_size / 1024).toFixed(0)} KB</dd>
            <dt>条目</dt><dd>${health.counts.items} 条上下文 · ${health.counts.skills} 张技能卡 · ${health.counts.deliverables} 份交付物</dd>
            <dt>服务时间</dt><dd>${esc(fmtDate(health.time, true))}</dd>
          </dl>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <button class="btn btn-ink" id="bkDl">${icon('download')} 导出全量备份（JSON）</button>
            <button class="btn" id="bkUp">${icon('upload')} 从备份恢复</button>
            <input type="file" id="bkFile" accept=".json,application/json" style="display:none">
          </div>
          <div class="evidence" style="margin-top:16px">
            备份包含：上下文条目与版本、技能卡与版本、质检规则、交付物与质检记录、台账、交接包。
            恢复会覆盖当前数据，操作前建议先导出一次。
          </div>
        </div>
      </div>
      <div class="card" style="margin-top:16px">
        <div class="card-head"><div class="card-title">关于时间成本</div></div>
        <div class="card-pad">
          <div class="field" style="max-width:260px">
            <label>你的时薪（元） <span class="hint">台账折算用，存在本地数据库</span></label>
            <input class="input" id="rate" type="number" value="${settings.hourly_rate}">
          </div>
          <button class="btn btn-sm" id="rateSave">保存</button>
        </div>
      </div>`;

    body.querySelector('#bkDl').onclick = async () => {
      const data = await api.backup();
      downloadText(`底稿备份-${new Date().toISOString().slice(0, 10)}.json`,
        JSON.stringify(data, null, 2), 'application/json;charset=utf-8');
      toast('已导出', 'ok');
    };
    body.querySelector('#bkUp').onclick = () => body.querySelector('#bkFile').click();
    body.querySelector('#bkFile').onchange = async (e) => {
      const f = e.target.files[0];
      if (!f) return;
      const text = await f.text();
      let payload;
      try { payload = JSON.parse(text); } catch (err) { toast('文件不是合法 JSON', 'bad'); return; }
      const yes = await confirmDialog({
        title: '确定用这个备份覆盖现在的数据？',
        message: `备份里有 ${(payload.tables?.items || []).length} 条上下文。当前数据会被清空。`,
        confirmText: '覆盖恢复', danger: true,
      });
      if (!yes) return;
      try {
        await api.restore(payload);
        toast('已恢复，正在刷新', 'ok');
        setTimeout(() => location.reload(), 700);
      } catch (err) { toast(err.message, 'bad'); }
    };
    body.querySelector('#rateSave').onclick = async () => {
      try {
        settings = await api.settings.save({ hourly_rate: body.querySelector('#rate').value });
        toast(`已保存：¥${settings.hourly_rate}/时`, 'ok');
      } catch (e) { toast(e.message, 'bad'); }
    };
  }

  /* ---------------- MCP ---------------- */
  function paintMcp() {
    const py = (health.python || 'python').replace(/\\/g, '\\\\');
    const cfg = `{
  "mcpServers": {
    "basedraft": {
      "command": "${py}",
      "args": ["${(health.mcp || '').replace(/\\/g, '\\\\')}"]
    }
  }
}`;
    body.innerHTML = `
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">让 AI 主动来读你的底稿</div>
            <div class="card-sub">通过 MCP，Claude Desktop / Claude Code / Cursor 可以直接查询你的上下文与技能</div>
          </div>
          <span class="pill pill-green">${health.mcp ? '可用' : '未找到'}</span>
        </div>
        <div class="card-pad">
          <p style="font-size:12.5px;color:var(--ink-2)">接入后，你在 Claude 里说「按我们公司的口径写」，它真的能读到「我们公司的口径」。</p>
          <div class="stat-label" style="margin:16px 0 8px">五步接入 Claude Desktop</div>
          <ol style="font-size:12.5px;color:var(--ink-2);padding-left:20px;line-height:2">
            <li>找到配置文件：Windows 在 <code class="mono">%APPDATA%\\Claude\\claude_desktop_config.json</code></li>
            <li>把下面这段合并到 <code class="mono">mcpServers</code> 里</li>
            <li>保存，完全退出 Claude（托盘也要退）</li>
            <li>重新打开 Claude，输入框旁边会出现工具图标</li>
            <li>问它：「用 basedraft 查一下青禾的加盟政策」</li>
          </ol>
          <div class="code-block" style="margin-top:12px">${esc(cfg)}</div>
          <button class="btn btn-sm" id="mcpCopy" style="margin-top:10px">${icon('copy')} 复制配置</button>
          <div class="stat-label" style="margin:22px 0 8px">它暴露了五个工具</div>
          <table class="table">
            <thead><tr><th>工具</th><th>作用</th></tr></thead>
            <tbody>
              <tr><td class="mono">search_context</td><td>按关键词搜索上下文条目</td></tr>
              <tr><td class="mono">get_context_pack</td><td>按目的取一个编译好的上下文包</td></tr>
              <tr><td class="mono">list_skills</td><td>列出技能卡</td></tr>
              <tr><td class="mono">get_skill</td><td>取某张技能卡的完整内容</td></tr>
              <tr><td class="mono">check_deliverable</td><td>把一段稿子丢进质检引擎，返回签收单</td></tr>
            </tbody>
          </table>
        </div>
      </div>`;
    body.querySelector('#mcpCopy').onclick = async () => {
      (await copyText(cfg)) ? toast('配置已复制', 'ok') : toast('复制失败', 'bad');
    };
  }

  /* ---------------- 关于 ---------------- */
  function paintAbout() {
    body.innerHTML = `
      <div class="card">
        <div class="card-head"><div class="card-title">底稿 BaseDraft</div><span class="pill">v${esc(health.version)}</span></div>
        <div class="card-pad">
          <p style="font-family:var(--serif);font-size:19px;line-height:1.6;margin-bottom:14px">
            你换十个 AI，它都记得你；<br>AI 交十份活，你都敢签字。
          </p>
          <p style="font-size:12.5px;color:var(--ink-2)">
            底稿不生成内容，也不操作别的软件。它只做两件事：
            把你脑子里的背景变成 AI 能吃的上下文；把 AI 交回来的稿子按你的标准验一遍。
          </p>
          <dl class="kv" style="margin-top:20px">
            <dt>版本</dt><dd>${esc(health.version)}（schema ${health.schema}）</dd>
            <dt>运行方式</dt><dd>本地 Python 标准库，无外部依赖，不联网</dd>
            <dt>数据位置</dt><dd class="mono">${esc(health.db_path)}</dd>
            <dt>启动时间</dt><dd>${esc(health.time)}</dd>
          </dl>
          <div style="display:flex;gap:10px;margin-top:20px;flex-wrap:wrap">
            <button class="btn" id="abHelp">${icon('book')} 打开使用手册</button>
            <button class="btn" id="abReset">${icon('refresh')} 重新加载界面</button>
          </div>
        </div>
      </div>
      <div class="card" style="margin-top:16px">
        <div class="card-head"><div class="card-title">设计原则</div></div>
        <div class="card-pad" style="font-size:12.5px;color:var(--ink-2);line-height:2">
          <div>① 不假装有智能：本地只做确定性检查，每条结论都能解释。</div>
          <div>② 不绑任何模型：通过 MCP 与 Markdown 与所有工具互通。</div>
          <div>③ 数据不出机器：所有内容只在这台电脑的一个文件里。</div>
          <div>④ 资产归用户：随时可导出、可备份、可迁移。</div>
        </div>
      </div>`;
    body.querySelector('#abHelp').onclick = () => ctx.help();
    body.querySelector('#abReset').onclick = () => location.reload();
  }

  paint();
}
