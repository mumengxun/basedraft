// 底稿 · 共用常量
export const KIND_LABEL = {
  identity: '身份', company: '组织', project: '项目', style: '风格',
  fact: '事实', decision: '决策', glossary: '术语', person: '人物',
};
export const KIND_ORDER = ['identity', 'company', 'project', 'fact', 'decision', 'style', 'glossary', 'person'];
export const KIND_HINT = {
  identity: '我是谁、我的背景、我的原则',
  company: '我所在的组织、团队、对外口径',
  project: '当前在做的项目、目标、客户',
  fact: '不能写错的数字、政策、结论',
  decision: '已经定下的事，以及为什么',
  style: '我的表达习惯、结构偏好、禁用写法',
  glossary: '正确写法 => 错误写法1,错误写法2',
  person: '关键人物的偏好与沟通方式',
};
export const SENS_LABEL = { public: '公开', internal: '内部', confidential: '机密', secret: '绝密' };
export const SENS_TONE = { public: 'pill-green', internal: 'pill', confidential: 'pill-amber', secret: 'pill-red' };
export const DTYPE_LABEL = { doc: '文档', ppt: '演示文稿', sheet: '表格', email: '邮件', copy: '文案', script: '口播稿', other: '稿件' };
export const VERDICT = {
  pass: { label: '可交付', seal: '可交付', tone: 'green', cls: 'pass', desc: '没有阻断项，可以发。' },
  review: { label: '需复核', seal: '待复核', tone: 'amber', cls: 'review', desc: '没有硬伤，但有几处需要你亲自看一眼。' },
  block: { label: '不可交付', seal: '退回', tone: 'red', cls: 'block', desc: '有硬伤，现在发出去会出事。' },
};
export const TOOLS = [
  { id: 'claude', name: 'Claude' },
  { id: 'chatgpt', name: 'ChatGPT' },
  { id: 'doubao', name: '豆包' },
  { id: 'workbuddy', name: 'WorkBuddy' },
  { id: 'kimi', name: 'Kimi' },
  { id: 'wps', name: 'WPS' },
  { id: 'manual', name: '手动整理' },
  { id: 'other', name: '其他' },
];
export const TOOL_NAME = Object.fromEntries(TOOLS.map(t => [t.id, t.name]));
export const PURPOSES = {
  proposal: '写方案', copy: '写文案', analysis: '做分析',
  meeting: '开会/沟通', email: '回邮件', general: '通用',
};
export const TARGETS = {
  generic: '通用（任何 AI）', claude: 'Claude / CLAUDE.md', chatgpt: 'ChatGPT 自定义指令',
  doubao: '豆包', workbuddy: 'WorkBuddy',
};
