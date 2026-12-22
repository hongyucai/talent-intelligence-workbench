/* Talent Intelligence Workbench — reads only official snapshot + consent-first playbook. */
const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = (n, d = 0) => Number.isFinite(Number(n)) ? Number(n).toLocaleString('zh-CN', {maximumFractionDigits:d}) : '—';
const clamp = (n, a, b) => Math.max(a, Math.min(b, n));
const pct = (v) => `${Math.round(Number(v) * 100)}%`;

const state = {
  view: 'overview', overview: null, clusters: null, agents: null, evidence: null, files: null,
  demo: null, optimization: null, allJobs: null, jobsData: null,
  filters: {category: '', city: '', q: '', cluster_id: ''},
  matchResult: null, outcomeResult: null,
  loadSeq: 0,
};

function toast(text, isError = false) {
  const el = $('#toast');
  if (!el) return;
  el.textContent = text;
  el.className = 'toast show' + (isError ? ' error' : '');
  clearTimeout(el._t);
  el._t = setTimeout(() => el.className = 'toast', 3200);
}

async function api(path, options = {}) {
  const opts = {...options};
  opts.headers = {'Content-Type':'application/json', ...(options.headers || {})};
  const res = await fetch(path, opts);
  const text = await res.text();
  let body = {};
  try { body = text ? JSON.parse(text) : {}; } catch { body = {message: text}; }
  if (!res.ok) {
    const err = new Error(body.detail || body.message || `HTTP ${res.status}`);
    err.status = res.status; err.body = body; throw err;
  }
  return body;
}

function pills(items, cls = '') {
  return `<div class="chip-line">${(items || []).map(x => `<span class="mini-chip ${cls}">${esc(x)}</span>`).join('')}</div>`;
}
function priorityTone(p) { return p === '核心' ? 'chip-teal' : p === '特殊计划' ? 'chip-amber' : 'chip-blue'; }
function fileByName(name) { return (state.files?.items || []).find(f => f.name === name); }
function fileLink(name, label, cls = 'btn') {
  const f = fileByName(name);
  return f ? `<a class="${cls}" href="${esc(f.url)}" target="_blank" rel="noopener">${esc(label || f.title)} ↗</a>` : '';
}

async function loadAll(showLoading = true) {
  const root = $('#view-root');
  if (showLoading) root.innerHTML = `<div class="loading"><span class="loader"></span>正在读取官方快照与 Playbook…</div>`;
  try {
    const [overview, clusters, agents, evidence, files, demo, optimization] = await Promise.all([
      api('/talent/api/overview'), api('/talent/api/clusters'), api('/talent/api/agents'),
      api('/talent/api/evidence'), api('/talent/api/files'), api('/talent/api/matches/demo'),
      api('/talent/api/optimization'),
    ]);
    Object.assign(state, {overview, clusters, agents, evidence, files, demo, optimization});
    if (!state.allJobs) state.allJobs = (await api('/talent/api/jobs')).items;
    renderView(state.view);
  } catch (err) {
    root.innerHTML = `<div class="lab-card"><h2>加载失败</h2><p class="sub">${esc(err.message || err)}</p><div class="hero-actions"><button class="btn btn-primary" id="retry">重试</button></div></div>`;
    $('#retry')?.addEventListener('click', () => loadAll());
  }
}

function setView(name) {
  state.view = ['overview','demand','sourcing','lab','evidence','optimization'].includes(name) ? name : 'overview';
  if (location.hash !== '#' + state.view) history.replaceState(null, '', '#' + state.view);
  renderView(state.view);
}

function renderView(name) {
  state.view = name;
  $$('.nav-link').forEach(b => {
    const on = b.dataset.view === name;
    b.classList.toggle('is-active', on);
    b.setAttribute('aria-current', on ? 'page' : 'false');
  });
  const root = $('#view-root');
  if (name === 'overview') { root.innerHTML = overviewHtml(); bindOverview(); }
  else if (name === 'demand') { root.innerHTML = demandHtml(); bindDemand(); }
  else if (name === 'sourcing') { root.innerHTML = sourcingHtml(); bindSourcing(); }
  else if (name === 'lab') { root.innerHTML = labHtml(); bindLab(); renderMatch(); renderOutcome(); }
  else if (name === 'evidence') { root.innerHTML = evidenceHtml(); bindEvidence(); }
  else { root.innerHTML = optimizationHtml(); }
  window.scrollTo({top:0, behavior:'instant'});
}

function barRow(name, n, max, tone = '') {
  return `<div class="bar-row"><span>${esc(name)}</span><span class="bar-track"><i class="bar-fill" style="width:${clamp((n / max) * 100, 4, 100)}%;${tone ? 'background:' + tone : ''}"></i></span><span class="bar-value">${fmt(n)}</span></div>`;
}
function bars(rows, max) {
  return `<div class="bars">${rows.map(r => barRow(r.name || r.category || r.city, r.n, max)).join('')}</div>`;
}

function overviewHtml() {
  const o = state.overview;
  const d = o.direction_card;
  const cats = o.categories.map(x => ({name: x.category, n: x.n}));
  const cities = o.cities.map(x => ({name: x.city, n: x.n}));
  const catMax = Math.max(...cats.map(x => x.n));
  const cityMax = Math.max(...cities.map(x => x.n));
  const sources = o.sources || [];
  const f3 = fileLink('大疆人才寻源作战包-3页.pdf', '下载 3 页寻源作战包');
  const f4 = fileLink('大疆招聘需求案例-4页.pdf', '原 4 页需求洞察');
  return `
  <section class="hero">
    <div>
      <div class="eyebrow">DJI 2027 CAMPUS HIRING · PUBLIC-EVIDENCE WORKBENCH</div>
      <h1>大疆在找的人，<br><em>不是普通程序员。</em></h1>
      <p class="lede">从 <b>15 条官方热招岗位</b>，到 <b>5 条人才画像、8 个智能体</b> —— 一套把“看需求”推进到“搜人、触达、验证、学习”的 <b>consent-first 寻源系统</b>。</p>
      <div class="hero-actions">
        <button class="btn btn-primary" data-go="demand">先看岗位图谱 →</button>
        ${f3 || `<button class="btn" data-go="evidence">查看寻源作战包</button>`}
        ${f4}
        <button class="btn btn-quiet" data-go="lab">进入试算台</button>
      </div>
      <p class="hero-note">案例模拟 · 非大疆官方发布 · 来源 careers.dji.com 公开页，采集 2026-12-22 · 15 条热招岗位 ≠ 全部校招/社招岗位</p>
    </div>
    <aside class="verdict">
      <div class="verdict-top"><span class="verdict-label">COMMANDER / DIRECTION CARD</span><span class="verdict-verdict">条件走 · 建议先验证</span></div>
      <h2>主押三组交叉能力：<b>空间智能 / 世界模型 · 端侧 AI / OS · 数据闭环 / Agent</b>；深圳为主，上海、北京补强。</h2>
      <div class="verdict-options"><span>空间智能 / 世界模型</span><span>端侧 AI / OS / 推理部署</span><span>数据闭环 / Agent</span></div>
      <div class="verdict-foot"><span>页面证据 A</span><span>全量校招 待验证</span><span>薪资 不判断</span><span>headcount 未知</span></div>
    </aside>
  </section>

  <div class="kpi-grid">
    <div class="kpi-card"><div class="kpi-value">15</div><div class="kpi-label">官方热招岗位</div><div class="kpi-hint">2027 拓疆者校招 · 来源 D01</div></div>
    <div class="kpi-card teal"><div class="kpi-value">11 <small>/ 15</small></div><div class="kpi-label">岗位标题命中 AI 信号</div><div class="kpi-hint">AI / 算法 / 模型 / 智能 / 数据闭环</div></div>
    <div class="kpi-card amber"><div class="kpi-value">5</div><div class="kpi-label">人才画像 · 3 个核心簇</div><div class="kpi-hint">覆盖全部 15 个热招岗位</div></div>
    <div class="kpi-card"><div class="kpi-value">8</div><div class="kpi-label">智能体岗位角色</div><div class="kpi-hint">从画像 → 匹配 → 面试 → Outcome</div></div>
  </div>

  <div class="two-col">
    <section class="panel">
      <div class="panel-head"><div><div class="panel-title">招聘信号 · 官方热招岗位结构</div><div class="panel-desc">官方类别原样保留；城市标签可多选。来源：D01 15 条岗位（2026-12-22）。</div></div><span class="chip chip-teal">READ-ONLY SNAPSHOT</span></div>
      <div class="grid-2">
        <div><div class="panel-desc" style="margin-bottom:4px">岗位类别</div>${bars(cats, catMax)}</div>
        <div><div class="panel-desc" style="margin-bottom:4px">城市覆盖（可多选）</div>${bars(cities, cityMax)}</div>
      </div>
      <div class="bar-note">官方 15 条热招岗位里，算法 6、软件 5、嵌入式 3、数字化 1；<b>11/15 的标题直接命中 AI/算法/模型/智能/数据闭环</b>。这只是本页描述统计，不是全部校招岗位的占比。</div>
      <div class="flow" style="margin-top:12px"><span>官方热招页</span><i>→</i><span>15 条岗位</span><i>→</i><span>4 类 / 3 城</span><i>→</i><span>5 条画像</span><i>→</i><span>8 智能体</span><i>→</i><span>consent-first 寻源</span></div>
    </section>
    <section class="panel">
      <div class="panel-head"><div><div class="panel-title">系统这一轮做了什么</div><div class="panel-desc">从“看懂需求”到“知道下一步怎么找”。</div></div><span class="chip chip-blue">LIVE WORKBENCH</span></div>
      <div class="freebox" style="margin-bottom:7px"><h3>① 需求 → 证据</h3><p>4 个官方页 · 15 条岗位原文 · 采集日 2026-12-22 · SHA-256 留档；缺薪资、headcount、学历经验 → 明确标未知。</p></div>
      <div class="freebox" style="margin-bottom:7px"><h3>② 证据 → 画像</h3><p>空间智能 / 世界模型、端侧 AI/OS、数据闭环/Agent 三个核心 + AI 软件平台 + 数字管理构建者；带布尔搜索与渠道地图。</p></div>
      <div class="freebox"><h3>③ 画像 → 行动</h3><p>候选人主动同意 → 可解释匹配 → 面试 rubric → Outcome → v2 提案。没有真实数据，<b>不宣称已经变准</b>。</p></div>
      <div class="warn-note" style="margin-top:10px">不抓私域简历、不买卖简历、不自动群发；不做敏感属性筛人。当前没有真实候选人数据，也没有真实招聘 Outcome。</div>
      <div style="margin-top:10px"><button class="btn btn-sm" data-go="optimization">看 SIM-lite 优化回路 →</button></div>
    </section>
  </div>

  <div class="section-head"><h2>从这里进入</h2><span class="link">一个系统，五段路</span></div>
  <div class="grid-3">
    <button class="job-card" data-go="demand" style="text-align:left"><div class="job-top"><span class="chip chip-blue">01 / DEMAND</span></div><h3>岗位图谱</h3><p class="job-desc">看 15 条官方岗位：类别、城市、能力主题，以及每条 JD 的原文。</p><div class="job-meta"><span>15 jobs · 4 categories</span><span class="arrow">→</span></div></button>
    <button class="job-card" data-go="sourcing" style="text-align:left"><div class="job-top"><span class="chip chip-teal">02 / SOURCING</span></div><h3>画像与渠道</h3><p class="job-desc">5 条人才画像、布尔搜索串、公开渠道地图与 8 个智能体的边界。</p><div class="job-meta"><span>5 personas · 8 agents</span><span class="arrow">→</span></div></button>
    <button class="job-card" data-go="lab" style="text-align:left"><div class="job-top"><span class="chip chip-amber">03 / LAB</span></div><h3>试算台</h3><p class="job-desc">输入合成画像看匹配；用 consent 的聚合 Outcome 预览 v2 提案。</p><div class="job-meta"><span>no PII · no write →</span><span class="arrow">→</span></div></button>
  </div>
  `;
}

function bindOverview() {}

function demandHtml() {
  const o = state.overview;
  const catMax = Math.max(...o.categories.map(x => x.n));
  const cityMax = Math.max(...o.cities.map(x => x.n));
  const themeMax = Math.max(...o.themes.map(x => x.n));
  const beta = o.ai_title.beta;
  const cats = o.categories.map(x => ({name: x.category, n: x.n}));
  const cities = o.cities.map(x => ({name: x.city, n: x.n}));
  return `
  <div class="view-head"><div class="eyebrow">02 / DEMAND GRAPH</div><h1>15 条官方岗位，长成一张能力图谱。</h1><p class="lede">官方类别 ≠ 人才画像。保留 D01 的 4 个岗位类别，再用标题+简介的关键词共现看 9 个能力主题；一岗可命中多个主题。</p></div>
  <div class="grid-2">
    <section class="panel"><div class="panel-head"><div><div class="panel-title">岗位类别</div><div class="panel-desc">D01 官方类别 · 15 条</div></div></div>${bars(cats, catMax)}<div class="bar-note">算法 6 · 软件 5 · 嵌入式 3 · 数字化 1。软硬件不是“附属”：嵌入式 3 岗分别连着空间智能 OS、空间智能应用、端侧 AI 系统。</div></section>
    <section class="panel"><div class="panel-head"><div><div class="panel-title">城市覆盖</div><div class="panel-desc">岗位可多选 · 11/15 可选多个城市</div></div></div>${bars(cities, cityMax)}<div class="bar-note">深圳 14 / 上海 10 / 北京 8 次提及。深圳是绝对主场，上海、北京是重要卫星节点。</div></section>
  </div>
  <section class="panel" style="margin-top:12px"><div class="panel-head"><div><div class="panel-title">能力主题 · 关键词共现</div><div class="panel-desc">标题 + 官方简介原文关键词；角色可命中多个主题，不是互斥分类。</div></div><span class="chip chip-teal">DESCRIPTIVE ONLY</span></div>${bars(o.themes, themeMax)}<div class="bar-note"><b>空间智能/3D 4 · 端侧/嵌入式 5 · 软件/平台 6 · 大模型 3 · 推理部署/编译 3 · 机器学习/多模态 2 · Agent / 世界模型 / 数据闭环各 1。</b> 这些是内容信号，不是官方 headcount。</div></section>
  <div class="teal-note" style="margin:12px 0 0"><b>贝叶斯注脚（只在本页）：</b>“标题命中 AI 相关”=${o.ai_title.n}/${o.ai_title.denominator}；Jeffreys Beta(.5,.5) → 后验均值 <b>${pct(beta.posterior_mean)}</b>，95% 可信区间 <b>${pct(beta.ci95[0])}–${pct(beta.ci95[1])}</b>。不是总体占比，也不是预测。</div>

  <div class="section-head"><h2>官方岗位清单</h2><span class="mono muted" id="job-count">…</span></div>
  <div class="toolbar">
    <div class="filter-row" id="cat-filters">
      <button class="filter-chip ${!state.filters.category ? 'is-active' : ''}" data-cat="">全部 <b>15</b></button>
      ${o.categories.map(c => `<button class="filter-chip ${state.filters.category === c.category ? 'is-active' : ''}" data-cat="${esc(c.category)}">${esc(c.category)} <b>${c.n}</b></button>`).join('')}
    </div>
    <div class="search-box">
      <input id="job-search" type="search" placeholder="搜岗位、技能、城市…" value="${esc(state.filters.q)}" aria-label="搜索岗位">
      <select id="cluster-filter" class="select" aria-label="按画像筛选">
        <option value="">全部画像</option>
        ${o.clusters.map(c => `<option value="${esc(c.id)}" ${state.filters.cluster_id === c.id ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}
      </select>
      <select id="city-filter" class="select" aria-label="按城市筛选">
        <option value="">全部城市</option>
        ${o.cities.map(c => `<option value="${esc(c.city)}" ${state.filters.city === c.city ? 'selected' : ''}>${esc(c.city)}</option>`).join('')}
      </select>
      <button class="btn btn-sm" id="reset-filters">清空筛选</button>
      <span class="mono muted" id="job-note" style="font-size:8px">点开岗位看原文与画像</span>
    </div>
  </div>
  <div id="job-grid" class="job-grid"></div>
  `;
}

function jobCardHtml(j) {
  const tone = j.priority === '核心' ? 'chip-teal' : j.priority === '特殊计划' ? 'chip-amber' : 'chip-blue';
  return `<button class="job-card" data-job="${esc(j.job_id)}">
    <div class="job-top"><span class="chip ${tone}">${esc(j.category)}</span><span class="mini-chip">${esc(j.cluster_name)}</span></div>
    <h3>${esc(j.title)}</h3>
    <p class="job-desc">${esc(j.description)}</p>
    <div class="job-meta"><span>${esc(j.cities.join(' / '))}</span><span class="arrow">看 JD →</span></div>
  </button>`;
}

async function refreshJobs() {
  const grid = $('#job-grid');
  if (!grid) return;
  const p = new URLSearchParams();
  if (state.filters.category) p.set('category', state.filters.category);
  if (state.filters.city) p.set('city', state.filters.city);
  if (state.filters.q.trim()) p.set('q', state.filters.q.trim());
  if (state.filters.cluster_id) p.set('cluster_id', state.filters.cluster_id);
  try {
    const data = await api('/talent/api/jobs' + (p.toString() ? '?' + p.toString() : ''));
    state.jobsData = data;
    $('#job-count').textContent = `${data.total} / ${data.all_total} 个岗位`;
    grid.innerHTML = data.items.length ? data.items.map(jobCardHtml).join('') : `<div class="empty" style="grid-column:1/-1">没有匹配的岗位。试试清空筛选。</div>`;
  } catch (err) {
    grid.innerHTML = `<div class="empty" style="grid-column:1/-1">读取失败：${esc(err.message)}</div>`;
  }
}

let searchTimer = null;
function bindDemand() {
  $$('#cat-filters [data-cat]').forEach(btn => btn.addEventListener('click', () => {
    state.filters.category = btn.dataset.cat;
    $$('#cat-filters [data-cat]').forEach(b => b.classList.toggle('is-active', b === btn));
    refreshJobs();
  }));
  $('#cluster-filter')?.addEventListener('change', (e) => { state.filters.cluster_id = e.target.value; refreshJobs(); });
  $('#city-filter')?.addEventListener('change', (e) => { state.filters.city = e.target.value; refreshJobs(); });
  $('#job-search')?.addEventListener('input', (e) => {
    state.filters.q = e.target.value;
    clearTimeout(searchTimer); searchTimer = setTimeout(refreshJobs, 230);
  });
  $('#reset-filters')?.addEventListener('click', () => {
    state.filters = {category:'', city:'', q:'', cluster_id:''};
    renderView('demand');
  });
  refreshJobs();
}

function sourcingHtml() {
  const cs = state.clusters.items;
  const agents = state.agents.items;
  return `
  <div class="view-head"><div class="eyebrow">03 / SOURCING MAP</div><h1>5 条人才画像 · 去哪里找。</h1><p class="lede">不是“直接交一串简历”：先把官方岗位簇翻译成能力信号、公开渠道和布尔搜索串，再用 consent-first 入口收人。</p></div>
  <div class="amber-note">画像是由 15 条官方热招岗位（D01）按能力主题推演，<b>不是大疆官方招聘标准</b>；搜索词是找公开人才信号的起点，不是用来抓取私人联系方式。主题可重叠；人数是我们建议的寻源重点，不是 headcount。</div>
  <div class="cluster-grid">${cs.map(clusterHtml).join('')}</div>

  <div class="section-head"><h2>8 个智能体 · 做什么、不做什么</h2><span class="link">docs/39</span></div>
  <div class="agent-grid">${agents.map(a => `<article class="agent"><div class="aid">${esc(a.id)}</div><b>${esc(a.name)}</b><p>${esc(a.owns)}</p><span class="not">${esc(a.not)}</span></article>`).join('')}</div>

  <div class="section-head"><h2>边界与入口</h2><span class="link">consent-first</span></div>
  <div class="blocks">
    <div class="block"><h4>✅ 现在就能做</h4><p>公开人才地图、5 条画像、布尔搜索、渠道日历、自荐/内推入口契约、可解释匹配、面试 rubric、Outcome 试算。</p></div>
    <div class="block"><h4>⚠ 需要授权 / 前提</h4><p>候选人明示同意或被授权数据、ATS/CRM、由授权招聘方对外联系、headcount 与面试流程由人给、隐私条款需审。</p></div>
    <div class="block"><h4>✕ 不会做 / 不能承诺</h4><p>不抓私域简历/通讯录/私人群组；不买卖简历、不自动群发；不编造薪资/headcount；不按敏感属性筛人；不保证录用。</p></div>
  </div>
  `;
}

function clusterHtml(c) {
  return `<article class="cluster-card ${c.priority === '核心' ? 'core' : ''}">
    <div class="cluster-top"><span class="chip ${priorityTone(c.priority)}">${esc(c.priority)}</span><span class="mini-chip">${esc(c.job_ids.length)} 个热招岗位</span><span class="num">${esc(c.id)}</span></div>
    <h3 class="cluster-title">${esc(c.name)}</h3>
    <p class="cluster-summary">${esc(c.summary)}</p>
    <div class="cluster-signals"><div class="chip-line">${c.signals.map(s => `<span class="signal">${esc(s)}</span>`).join('')}</div></div>
    <div class="cluster-col">
      <div><h4>去哪找 · 公开线索</h4><ul>${c.channels.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>
      <div><h4>布尔搜索起点</h4><div class="query-box"><code class="query-code">${esc(c.query)}</code><button class="copy-btn" data-copy-cluster="${esc(c.id)}" title="复制搜索词">copy</button></div></div>
    </div>
    <div class="cluster-extra"><p><b>看什么证据</b>${esc(c.proof.join(' · '))}</p><p><b>面试追问</b>${esc(c.interview.join(' · '))}</p></div>
    <div class="freebox" style="margin-top:8px;padding:8px 9px"><div class="chip-line">${c.jobs.map(j => `<button class="mini-chip" data-job="${esc(j.job_id)}" style="cursor:pointer">${esc(j.title)}</button>`).join('')}</div></div>
  </article>`;
}

function bindSourcing() {}

function labHtml() {
  const demos = state.demo?.items || [];
  return `
  <div class="view-head"><div class="eyebrow">04 / SANDBOX · NO PII · NO WRITE</div><h1>试算台：画像匹配 + Outcome 预览。</h1><p class="lede">这里只做两个“数学试算”：给一段合成画像看它更像哪个岗位簇；给一组 consent 聚合数字看 v2 提案会长什么样。<b>不保存输入，不写回 Playbook。</b></p></div>
  <div class="warn-note">不要粘贴真实简历、姓名、电话、邮箱或其他个人信息。匹配只是 demo；v1 是 draft，真实晋升需 n≥5、consent 审计和人工复核。</div>
  <div class="lab-grid">
    <section class="lab-card">
      <div class="row-between"><h2>画像匹配</h2><span class="chip chip-teal">SYNTHETIC DEMO</span></div>
      <p class="sub">按“信号词命中 65% + 语义相似 35%”的可解释分数看 Top 画像。分数低不是你不优秀，是这段文字的信号不足。</p>
      <div class="lab-form">
        <label for="match-text">合成画像 / 公开项目描述</label>
        <textarea id="match-text" spellcheck="false">${esc(state.demo?.items?.[0]?.profile_text || '')}</textarea>
        <div class="sample-buttons" id="samples">${demos.map((d, i) => `<button data-sample="${i}">${esc(d.label.replace('合成画像 · ', ''))}</button>`).join('')}</div>
        <div class="row"><button class="btn btn-primary" id="btn-match">运行匹配试算 →</button><span class="mono muted" style="font-size:8px">不保存输入</span></div>
      </div>
      <div class="lab-result" id="match-result"></div>
    </section>
    <section class="lab-card">
      <div class="row-between"><h2>Outcome → v2 提案</h2><span class="chip chip-amber">PREVIEW ONLY</span></div>
      <p class="sub">只收聚合数字：contacted / replies。试点真实值从招聘系统或活动后台来，不手填猜测。</p>
      <div class="lab-form">
        <div class="form-grid">
          <div class="full"><label for="out-cluster">画像簇</label><select id="out-cluster">${state.clusters.items.map(c => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}</select></div>
          <div class="full"><label for="out-channel">渠道</label><input id="out-channel" placeholder="RoboMaster" value="RoboMaster"></div>
          <div><label for="out-contacted">contacted（联系数）</label><input id="out-contacted" type="number" min="0" value="" inputmode="numeric" placeholder="例如 20"></div>
          <div><label for="out-replies">replies（回应数）</label><input id="out-replies" type="number" min="0" value="" inputmode="numeric" placeholder="例如 6"></div>
        </div>
        <label class="check"><input type="checkbox" id="out-consent"><span>这是<b>已获同意</b>的聚合、去标识化数据（不包含姓名/邮箱/电话）。</span></label>
        <div class="row"><button class="btn btn-quiet btn-sm" id="sample-outcome">载入合成示例</button><button class="btn btn-primary" id="btn-outcome">预览 v2 提案 →</button><span class="mono muted" style="font-size:8px">仅预览 · 不写盘</span></div>
      </div>
      <div class="lab-result" id="outcome-result"></div>
    </section>
  </div>
  <div class="section-head"><h2>这份试算只改了哪里</h2><span class="link">Beta-Binomial · proposal</span></div>
  <div class="blocks">
    <div class="block"><h4>会由人审才改</h4><p>渠道笔记、触达变体、优先级建议——都由 apply_outcomes 生成 proposal，人工复核后进入 v2。</p></div>
    <div class="block"><h4>永远不自动改</h4><p>consent 契约、隐私 / AEL 门槛、反歧视规则、官方证据。没有真实 Outcome 就不升级。</p></div>
    <div class="block"><h4>现在的真相</h4><p>v1 · draft_for_human_review · outcomes=[]。还没有真实候选人数据、没有真实招聘 Outcome。</p></div>
  </div>`;
}

function renderMatch() {
  const box = $('#match-result');
  if (!box) return;
  const r = state.matchResult;
  if (!r) {
    box.innerHTML = `<div class="result-empty">还没有试算。点上面的“运行匹配试算”，或先选择一条合成画像。</div>`;
    return;
  }
  const top = r.top_cluster;
  const rows = r.all_scores.map(s => `<div class="res-line"><span>${esc(s.cluster_name)}</span><span class="res-track"><i style="width:${clamp(s.score * 100, 3, 100)}%"></i></span><span class="res-value">${s.score.toFixed(2)}</span></div>`).join('');
  box.innerHTML = `<div class="result-title">Top 画像：<b>${esc(top.cluster_name)}</b></div>${rows}
    <div class="result-key">matched_terms: ${esc(top.matched_terms.join(', ') || '无')} · vector_similarity=${top.vector_similarity.toFixed(3)} · stored=false</div>
    <div class="teal-note" style="margin-top:9px">${esc(r.warning || '仅 demo，非真人，不用于招聘决定。')}</div>`;
}

function renderOutcome() {
  const box = $('#outcome-result');
  if (!box) return;
  const r = state.outcomeResult;
  if (!r) {
    box.innerHTML = `<div class="result-empty">填一组数字、勾选 consent，再点“预览 v2 提案”。未勾选 consent → 422 拒绝。</div>`;
    return;
  }
  const row = r.proposal.outcome_learning[0];
  const p = row.reply_rate_posterior;
  box.innerHTML = `<div class="result-title">提案：<b>v${r.proposal.version}</b> · ${esc(r.proposal.status)} · 仅预览</div>
    <div class="outcome-stats">
      <div class="outcome-stat"><b>${fmt(row.contacted)}</b><span>contacted</span></div>
      <div class="outcome-stat"><b>${fmt(row.replies)}</b><span>replies</span></div>
      <div class="outcome-stat"><b>${pct(p.posterior_mean)}</b><span>reply rate 后验均值<br>95% CrI ${pct(p.ci95[0])}–${pct(p.ci95[1])}</span></div>
    </div>
    <div class="result-key">cluster=${esc(row.cluster_id)} · channel=${esc(row.channel)} · ${esc(row.note || '')}<br>${esc(r.note || '')}</div>`;
}

function bindLab() {
  $('#samples')?.addEventListener('click', (e) => {
    const b = e.target.closest('[data-sample]'); if (!b) return;
    const d = state.demo.items[Number(b.dataset.sample)];
    const t = $('#match-text'); if (t && d) { t.value = d.profile_text; t.focus(); }
  });
  $('#btn-match')?.addEventListener('click', async () => {
    const text = $('#match-text').value.trim();
    if (text.length < 12) { toast('至少输入 12 个字符的描述', true); return; }
    const btn = $('#btn-match'); btn.disabled = true; btn.textContent = '试算中…';
    try {
      state.matchResult = await api('/talent/api/match', {method:'POST', body: JSON.stringify({profile_text: text})});
      renderMatch();
    } catch (err) {
      $('#match-result').innerHTML = `<div class="error-line">${esc(err.message)}</div>`;
    } finally { btn.disabled = false; btn.textContent = '运行匹配试算 →'; }
  });
  $('#sample-outcome')?.addEventListener('click', () => {
    $('#out-cluster').value = 'spatial_world';
    $('#out-channel').value = 'RoboMaster';
    $('#out-contacted').value = '20';
    $('#out-replies').value = '6';
    $('#out-consent').checked = true;
    toast('已载入合成示例（不是实际结果）；点“预览 v2 提案”查看试算。');
  });
  $('#btn-outcome')?.addEventListener('click', async () => {
    const contacted = Number($('#out-contacted').value || 0);
    const replies = Number($('#out-replies').value || 0);
    const payload = {rows:[{
      outcome_id: 'preview-1', cluster_id: $('#out-cluster').value, channel: ($('#out-channel').value.trim() || 'unknown'),
      contacted, replies, screens:0, interviews:0, offers:0, accepts:0,
      consent_verified: $('#out-consent').checked, observed_at: '2026-12-22'
    }]};
    const btn = $('#btn-outcome'); btn.disabled = true; btn.textContent = '试算中…';
    try {
      state.outcomeResult = await api('/talent/api/outcomes/preview', {method:'POST', body: JSON.stringify(payload)});
      renderOutcome();
    } catch (err) {
      state.outcomeResult = null;
      $('#outcome-result').innerHTML = `<div class="error-line">试算被拒绝：${esc(err.message)}</div>`;
    } finally { btn.disabled = false; btn.textContent = '预览 v2 提案 →'; }
  });
}

function evidenceHtml() {
  const ev = state.evidence.items;
  const s = state.overview;
  const coreFiles = ['大疆招聘需求案例-4页.pdf','大疆招聘需求案例-一页速览.png','大疆人才寻源作战包-3页.pdf','大疆人才寻源作战包-一页速览.png','大疆校招-人才寻源Playbook.json','大疆校招-数据摘要.json'];
  const items = (state.files.items || []);
  const ordered = coreFiles.map(n => items.find(f => f.name === n)).filter(Boolean)
    .concat(items.filter(f => !coreFiles.includes(f.name)));
  return `
  <div class="view-head"><div class="eyebrow">05 / EVIDENCE &amp; DELIVERABLES</div><h1>每一个结论，都有一张可回源的牌。</h1><p class="lede">只用 careers.dji.com 的 4 个公开页面（采集 2026-12-22）；原文引语、采集日、SHA-256 留档。官方页没写的（薪资/headcount/学历经验）保持未知。</p></div>
  <div class="two-col even">
    <section class="panel"><div class="panel-head"><div><div class="panel-title">这份系统的数字骨架</div><div class="panel-desc">可由 API 重新计算；页面内 Beta 不是总体推断。</div></div></div>
      <div class="check-grid">
        <div><b>15</b>官方热招岗位 · D01</div><div><b>4</b>官方来源 · D01–D04</div>
        <div><b>5 / 15</b>画像覆盖全部热招岗位</div><div><b>8</b>智能体岗位角色</div>
        <div><b>${esc(state.overview.counts.graph_nodes)} / ${esc(state.overview.counts.graph_edges)}</b>图谱节点 / 边</div>
        <div><b>${pct(s.ai_title.beta.posterior_mean)}</b>页面内 AI 标题占比后验</div>
        <div><b>36 → 107</b>岗位→画像/城市/主题关系</div><div><b>0</b>真实候选人 PII</div>
      </div>
      <div class="teal-note" style="margin-top:12px"><b>证据强度：</b>官方一手页面 A（页面内完整枚举）；全量校招覆盖待验证；薪资、headcount、学历经验门槛：不判断。</div>
    </section>
    <section class="panel"><div class="panel-head"><div><div class="panel-title">不能从这 15 条推出</div><div class="panel-desc">边界写在前面，而不是脚注里。</div></div></div>
      <div class="warn-note">总体招聘规模 · 薪酬 · 录取难度 · 学历门槛 · 各部门优先级 · 内推效果 · 候选人的真实能力。这些需要用户授权的 ATS 漏斗与真实 Outcome。</div>
      <div class="freebox" style="margin-top:9px"><h3>引用的官方原话</h3><p>“将模糊的业务直觉和隐藏在经验中的判断规则，转化为清晰、可验证、可运行的代码与算法。” — D04 数字管理构建者计划</p></div>
      <div class="freebox" style="margin-top:7px"><h3>采集与留档</h3><p>官方页面 4 个 · 原文 HTML 快照 · 每条 source 的 SHA-256；本页所有数字都可以从 API 重算。</p></div>
    </section>
  </div>

  <div class="section-head"><h2>官方证据包 · 4 个来源</h2><span class="link">D01–D04</span></div>
  <div class="evidence-grid">${ev.map(e => `<article class="ev-card">
      <div class="src-top"><span class="src-id">${esc(e.source_id)} · 官方一手</span><span class="chip chip-teal">${esc(e.source_type || '公开页')}</span></div>
      <h3>${esc(e.title)}</h3>
      <div class="ev-quote">${esc(e.quote)}</div>
      <div class="ev-note">${esc(e.notes)}</div>
      <div class="ev-meta"><a href="${esc(e.url)}" target="_blank" rel="noopener noreferrer">打开官方页面 ↗</a><span>${esc(e.retrieved_at)}</span><span class="hash" title="sha256">sha256 ${esc((e.sha256||'').slice(0,20))}…</span></div>
    </article>`).join('')}</div>

  <div class="section-head"><h2>带走这些 · 分享包</h2><span class="link">${state.files.items.length} 个交付文件</span></div>
  <div class="file-grid">${ordered.map(f => `<a class="file-card" href="${esc(f.url)}" target="_blank" rel="noopener"><span class="file-kind">${esc(f.kind)} · ${fmt(f.bytes/1024, 0)} KB</span><b>${esc(f.title)}</b><span>打开 / 下载 ↗</span></a>`).join('')}</div>
  <div class="divider" style="margin-top:14px"></div>
  <div class="blocks" style="margin-top:12px">
    <div class="block"><h4>01 · 这轮前端</h4><p>这个工作台：Overview / Demand / Sourcing / Lab / Evidence 五段式，含筛选、JD 弹层、画像搜索词、匹配试算、Outcome 预览与文件下载。</p></div>
    <div class="block"><h4>02 · 这轮后端</h4><p>/talent/api：overview、jobs、clusters、agents、playbook、evidence、match、outcomes/preview、files；全部只读官方快照，不接收 PII。</p></div>
    <div class="block"><h4>03 · 下一步</h4><p>真实落地需要：授权 headcount / 面试流程、候选人明示同意的自荐入口、30 天聚合 Outcomes。到时候才把 v1 提案升级为 v2。</p></div>
  </div>`;
}

function bindEvidence() {}

function optimizationHtml() {
  const opt = state.optimization || {};
  const r = opt.report || {};
  const mem = opt.memory || {};
  const p = (mem.problems || [])[0] || {};
  const a = (p.attempts || [])[0] || {};
  const b = r.baseline || {};
  const c = r.candidate || {};
  const loo = r.loo_validation || {};
  const syn = r.synthetic_probe || {};
  const gates = (r.gates || []).map(g => `<div class="sim-gate"><span class="chip ${g.ok ? 'chip-teal' : 'chip-amber'}">${g.ok ? 'PASS' : 'OPEN'}</span><b>${esc(g.id)}</b><span>${esc(g.note)}</span></div>`).join('');
  const arms = (r.next_protocol?.arms || []).map((x, i) => `<div class="sim-arm"><span>0${i + 1}</span><b>${esc(x)}</b></div>`).join('');
  const memoryExcerpt = {
    memory_id: mem.memory_id, carried_from: mem.carried_from,
    problem: p.id ? {id: p.id, name: p.name, opened_round: p.opened_round} : null,
    attempt: a.round ? {
      round: a.round, edit: a.edit, predicted: a.predicted, observed: a.observed,
      context: a.context, accepted: a.accepted, decision: a.decision, backfilled: a.backfilled,
    } : null,
  };
  const unverified = (r.not_verified || []).map(x => `<span class="mini-chip">${esc(x)}</span>`).join('');
  return `
  <div class="view-head"><div class="eyebrow">06 / OPTIMIZATION LOOP · SIM-LITE</div><h1>把“优化器的记忆”，<br>接到我们的 Playbook 进化层。</h1>
  <p class="lede">借鉴 <a href="https://arxiv.org/abs/2611.18856" target="_blank" rel="noopener">arXiv:2611.18856</a> 的 <b>SIM</b>：先定义可测任务，再按“根因 → 编辑 → 预测 → 观察 → 上下文”保存尝试。不是把 prompt 交给 LLM 自己改，而是在当前 <b>AEL / BEWM / consent-first</b> 架构上加一个可回滚的优化记忆。</p></div>
  <div class="warn-note"><b>SIM-lite pilot，不是完整 CRSI 复现。</b> 15 个 official tasks 的 gold 来自我们自己的画像映射，不是官方标签；n=15，没有统计显著性，也没有跨企业/跨模型四臂迁移。候选 harness 仍为 <b>candidate_for_human_review</b>，不自动生效。</div>
  <div class="kpi-grid">
    <div class="kpi-card"><div class="kpi-value">${fmt(b.correct)} → ${fmt(c.correct)}</div><div class="kpi-label">official tasks 命中</div><div class="kpi-hint">v1 keyword .65 → candidate .55 · n=${fmt(c.total)}</div></div>
    <div class="kpi-card teal"><div class="kpi-value">${fmt(loo.heldout_correct)} / ${fmt(loo.heldout_total)}</div><div class="kpi-label">leave-one-out 验证</div><div class="kpi-hint">每折用 14 条选权重，测第 15 条</div></div>
    <div class="kpi-card amber"><div class="kpi-value">${fmt(syn.candidate?.correct)} / ${fmt(syn.candidate?.total)}</div><div class="kpi-label">synthetic probe</div><div class="kpi-hint">人工改写探针 · baseline ${fmt(syn.baseline?.correct)}/${fmt(syn.baseline?.total)} · 不退化</div></div>
    <div class="kpi-card"><div class="kpi-value">${fmt((mem.problems || []).length)}</div><div class="kpi-label">根因 problem</div><div class="kpi-hint">${fmt(p.attempts?.length)} attempt · 0 auto-promotion</div></div>
  </div>

  <div class="two-col">
    <section class="panel"><div class="panel-head"><div><div class="panel-title">受控对照：先看基线，再看候选</div><div class="panel-desc">同一个打分器、同一任务集；唯一改动是 keyword_weight。完整 LOO 折数与逐任务结果在 API 里。</div></div><span class="chip chip-amber">INTERNAL PILOT</span></div>
      <div class="bars">${barRow('v1 · .65', Math.round(b.accuracy * 100), 100)}${barRow('candidate .55', Math.round(c.accuracy * 100), 100)}</div>
      <div class="bar-note">baseline ${fmt(b.correct)}/${fmt(b.total)} = ${pct(b.accuracy)} · candidate ${fmt(c.correct)}/${fmt(c.total)} = ${pct(c.accuracy)} · LOO <b>${fmt(loo.heldout_correct)}/${fmt(loo.heldout_total)}</b>（${esc(JSON.stringify(loo.picked_weight_counts || {}))}）<br>${esc(r.change?.edit || '')} · 修复 <b>${esc((r.delta?.fixed || []).join(', ') || '—')}</b> · 回退 <b>${esc((r.delta?.regressed || []).join(', ') || '无')}</b></div>
      <div class="sim-caution">⚠ 这不是独立外部 held-out。gold 是内部画像映射；n=15；标题-only 仍 11/15（candidate 11/15），属于未解决 open problem。</div>
    </section>
    <section class="panel"><div class="panel-head"><div><div class="panel-title">问题 → 编辑 → 预测 → 实测</div><div class="panel-desc">SIM 的“先 predicted，后 observed”不是脚注，而是记录的一部分。</div></div><span class="chip chip-teal">SIM-LITE</span></div>
      <div class="sim-problem"><div class="sim-pid">${esc(p.id || 'P1')} · ${esc(p.name || '')}</div>
        <dl class="sim-kv"><dt>编辑</dt><dd>${esc(a.edit?.what || '')}</dd>
          <dt>预测</dt><dd>${esc((a.predicted?.fixed_tasks || []).join(', '))} 会修复；其余不退化</dd>
          <dt>实测</dt><dd>official ${fmt(a.observed?.official?.passed)}/${fmt(a.observed?.official?.total)}；fixed=${esc((a.observed?.official?.fixed || []).join(', '))}；regressed=${esc((a.observed?.official?.regressed || []).join(', ') || '无')}</dd>
          <dt>上下文</dt><dd>${esc(a.context?.domain || '')} · ${esc(a.context?.split || '')} · ${esc(a.context?.policy || '')}</dd>
          <dt>决策</dt><dd>${esc(a.decision || '')} · accepted=${esc(String(a.accepted))} · promotion held</dd>
        </dl>
      </div>
    </section>
  </div>

  <div class="section-head"><h2>SIM-lite 记录：problem → attempts → context</h2><span class="link">machine-readable / human-reviewable</span></div>
  <details class="sim-memory"><summary>展开 memory excerpt（完整 JSON 在 /talent/api/optimization）</summary><pre class="sim-code">${esc(JSON.stringify(memoryExcerpt, null, 2))}</pre></details>

  <div class="grid-2" style="margin-top:12px">
    <section class="panel"><div class="panel-head"><div><div class="panel-title">下一步：缺的四臂迁移实验</div><div class="panel-desc">在第二 domain 上比较同一 evolved harness 的不同记忆。</div></div><span class="chip chip-amber">NOT EXECUTED</span></div>
      <div class="sim-arms">${arms}</div>
      <div class="bar-note">${esc((r.next_protocol?.requirements || []).join(' · '))}</div>
      <div class="sim-caution">不需要先把 LLM 接进 loop：可以先固定任务与评分，由人提出 candidate edit，再逐步自动化 proposer/selector。仍然遵守 AEL——候选只产 proposal，人工复核后才生效。</div>
    </section>
    <section class="panel"><div class="panel-head"><div><div class="panel-title">Gate 与未验证项</div><div class="panel-desc">差距就留在这里，不藏到脚注。</div></div><span class="chip chip-blue">HOLD</span></div>
      <div class="sim-gates">${gates}</div>
      <div class="chip-line" style="margin-top:8px">${unverified}</div>
      <div class="bar-note">下一步不自动改 consent / AEL / 反歧视门；没有 y 的真实 Outcome 前，不下“招聘效果变好”的结论。</div>
    </section>
  </div>
  <div class="footnote" style="margin-top:12px"><span><b>来源：</b>arXiv:2611.18856v2 §3.2 SIM / §3.3 CRSI / §4.2–4.4 results / Appendix D.3 record format</span><span><b>当前：</b>SIM-lite pilot · candidate not active</span></div>`;
}


/* ---------- modal + global events ---------- */
function openJob(jobId) {
  const j = state.allJobs?.find(x => x.job_id === jobId);
  if (!j) return;
  const c = state.clusters.items.find(x => x.id === j.cluster_id);
  $('#modal-body').innerHTML = `
    <div class="modal-eyebrow">DJI 2027 CAMPUS · OFFICIAL HOT JOB · D01</div>
    <h2 id="modal-title">${esc(j.title)}</h2>
    <div class="chip-line"><span class="chip ${j.priority === '核心' ? 'chip-teal' : 'chip-blue'}">${esc(j.category)}</span><span class="chip chip-blue">${esc(j.cluster_name)}</span>${j.cities.map(x => `<span class="chip">${esc(x)}</span>`).join('')}</div>
    <div class="modal-section"><h3>官方简介原文</h3><p>${esc(j.description)}</p></div>
    <div class="modal-section"><h3>本系统的画像归因（推演，不是官方分类）</h3><p>${esc(c?.summary || '')}</p><p class="muted" style="font-size:9.5px;margin-top:5px">信号：${esc((c?.signals || []).join(' · '))}</p></div>
    <div class="modal-links"><a class="btn btn-primary btn-sm" href="${esc(j.url)}" target="_blank" rel="noopener noreferrer">打开官方岗位 ↗</a><button class="btn btn-sm" data-close-modal>关闭</button><span class="chip chip-amber">画像/类别仅用于分析，不是官方 headcount</span></div>`;
  const modal = $('#job-modal'); modal.hidden = false; document.body.classList.add('modal-open');
  $('.modal-panel').focus();
}
function closeModal() { $('#job-modal').hidden = true; document.body.classList.remove('modal-open'); }

function bindGlobal() {
  $$('.nav-link').forEach(b => b.addEventListener('click', () => setView(b.dataset.view)));
  $('#refresh')?.addEventListener('click', async () => { state.allJobs = null; state.matchResult = null; state.outcomeResult = null; await loadAll(); toast('已重新读取官方快照'); });
  document.addEventListener('click', async (e) => {
    const go = e.target.closest('[data-go]'); if (go) { setView(go.dataset.go); return; }
    const job = e.target.closest('[data-job]'); if (job) { openJob(job.dataset.job); return; }
    const cp = e.target.closest('[data-copy-cluster]');
    if (cp) {
      const c = state.clusters.items.find(x => x.id === cp.dataset.copyCluster);
      if (!c) return;
      try { await navigator.clipboard.writeText(c.query); toast('已复制：' + c.name + ' 的布尔搜索串'); }
      catch { toast('复制失败，请手动选择搜索词', true); }
      return;
    }
    if (e.target.closest('[data-close-modal]')) closeModal();
  });
  $('#job-modal')?.addEventListener('click', (e) => { if (e.target.closest('[data-close-modal]')) closeModal(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeModal(); });
  window.addEventListener('hashchange', () => {
    const v = (location.hash || '#overview').replace(/^#\/?/, '');
    if (['overview','demand','sourcing','lab','evidence','optimization'].includes(v) && v !== state.view) renderView(v);
  });
}

async function init() {
  state.view = (location.hash || '#overview').replace(/^#\/?/, '') || 'overview';
  if (!['overview','demand','sourcing','lab','evidence','optimization'].includes(state.view)) state.view = 'overview';
  bindGlobal();
  await loadAll();
  // deep link to job? #demand only; leave job modal simple.
}

init();
