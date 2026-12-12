(function () {
  'use strict';

  const MODES = [
    { code: 'auto', label: '智能', tip: '多字段加权 + 中文分词，默认或语义（OR）' },
    { code: 'phrase', label: '短语', tip: '查询词必须相邻出现，精度高、召回低' },
    { code: 'boolean', label: '布尔', tip: '支持 AND / OR / NOT / +/- 与 title: 字段限定' },
    { code: 'substring', label: '子串/通配', tip: '基于二元切分的连续子串匹配，不依赖分词词典，可用 * 通配' },
    { code: 'fuzzy', label: '模糊', tip: '编辑距离容错，适合错别字与近形词' }
  ];

  // 示例词由服务端按当前语料生成（/api/examples）；这里只是取不到时的兜底
  const FALLBACK_EXAMPLES = ['中文检索', '搜索引擎', '网页抓取'];
  const PAGE_SIZE = 10;

  const state = { q: '', mode: 'auto', page: 1, and: false };

  const $ = (id) => document.getElementById(id);
  const hero = $('hero');
  const topbar = $('topbar');
  const results = $('results');
  const resultBody = $('resultBody');
  const resultStats = $('resultStats');

  // ------------------------------------------------------------ 初始化状态

  function readUrl() {
    const p = new URLSearchParams(location.search);
    state.q = (p.get('q') || '').trim();
    state.mode = p.get('mode') || 'auto';
    state.page = Math.max(1, parseInt(p.get('page') || '1', 10) || 1);
    state.and = p.get('and') !== '0';
    if (!MODES.some((m) => m.code === state.mode)) state.mode = 'auto';
  }

  function writeUrl() {
    const p = new URLSearchParams();
    if (state.q) p.set('q', state.q);
    if (state.mode !== 'auto') p.set('mode', state.mode);
    if (state.page > 1) p.set('page', String(state.page));
    if (!state.and) p.set('and', '0');
    const qs = p.toString();
    history.replaceState(null, '', qs ? '?' + qs : location.pathname);
  }

  // -------------------------------------------------------------- 模式选择

  function renderModeChips(container) {
    container.querySelectorAll('.chip').forEach((c) => c.remove());
    MODES.forEach((m) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'chip' + (state.mode === m.code ? ' active' : '');
      btn.title = m.tip;
      btn.innerHTML = '<span class="dot"></span>' + m.label;
      btn.addEventListener('click', () => {
        state.mode = m.code;
        state.page = 1;
        renderAllModes();
        if (state.q) doSearch();
        $('qTop').focus();
      });
      container.appendChild(btn);
    });
  }

  function renderAllModes() {
    renderModeChips($('modesHero'));
    renderModeChips($('modesResult'));
    $('andSwitch').checked = state.and;
    // 「同时包含全部词」只对智能/模糊模式生效，其余模式本身已隐含该语义
    $('andSwitch').parentElement.style.display =
      state.mode === 'auto' || state.mode === 'fuzzy' ? '' : 'none';
  }

  function renderExamples(words) {
    const list = (words && words.length) ? words : FALLBACK_EXAMPLES;
    // 重复调用（先兜底、再拿到真实示例）时替换，而不是叠加
    const old = document.getElementById('exampleChips');
    if (old) old.remove();

    const wrap = document.createElement('div');
    wrap.id = 'exampleChips';
    wrap.className = 'hero-meta';
    wrap.style.marginTop = '10px';
    const label = document.createElement('span');
    label.textContent = '试试：';
    wrap.appendChild(label);
    list.forEach((e) => {
      const a = document.createElement('a');
      a.href = 'javascript:void 0';
      a.textContent = e;
      a.style.color = '#64748b';
      a.addEventListener('click', () => {
        $('qHero').value = e;
        submitQuery(e);
      });
      wrap.appendChild(a);
    });
    $('heroMeta').parentNode.insertBefore(wrap, $('heroMeta'));
  }

  /** 示例词跟着语料走：技术语料给技术词，日常语料给生活词。 */
  function loadExamples() {
    fetch('/api/examples')
      .then((r) => r.json())
      .then((d) => {
        if (d && Array.isArray(d.words) && d.words.length) renderExamples(d.words);
      })
      .catch(() => {});
  }

  // ------------------------------------------------------------------ 检索

  function submitQuery(q) {
    state.q = (q || '').trim();
    state.page = 1;
    if (!state.q) {
      showHome();
      return;
    }
    doSearch();
  }

  function doSearch() {
    if (!state.q) {
      showHome();
      return;
    }
    $('qHero').value = state.q;
    $('qTop').value = state.q;
    hero.classList.add('hidden');
    topbar.classList.remove('hidden');
    results.classList.remove('hidden');
    writeUrl();
    showLoading();

    const params = new URLSearchParams({
      q: state.q,
      mode: state.mode,
      page: String(state.page),
      size: String(PAGE_SIZE)
    });
    if (state.and) params.set('and', '1');

    const started = performance.now();
    fetch('/api/search?' + params.toString())
      .then((r) => r.json())
      .then((data) => {
        data.clientMs = Math.round(performance.now() - started);
        renderResult(data);
      })
      .catch((err) => {
        resultBody.innerHTML = '<div class="error-box">检索请求失败：' + escapeHtml(String(err)) + '</div>';
        resultStats.innerHTML = '';
      });
  }

  function showLoading() {
    resultStats.innerHTML = '<div class="left">正在检索「<b>' + escapeHtml(state.q) + '</b>」…</div>';
    resultBody.innerHTML =
      '<div class="skeleton">' +
      '<div class="line w60"></div><div class="line w95"></div><div class="line w88"></div>' +
      '<div style="height:16px"></div>' +
      '<div class="line w60"></div><div class="line w95"></div><div class="line w88"></div>' +
      '</div>';
  }

  function renderResult(data) {
    const modeMeta = MODES.find((m) => m.code === data.mode) || MODES[0];

    if (data.error) {
      resultStats.innerHTML = '<div class="left">查询出错</div>';
      resultBody.innerHTML = '<div class="error-box">' + escapeHtml(data.error) + '</div>';
      return;
    }

    const total = data.total;
    resultStats.innerHTML =
      '<div class="left">' +
      '找到约 <b>' + total + '</b> 条结果（用时 <em>' + data.tookMs + ' ms</em>，' +
      modeMeta.label + '模式' + (data.fallback ? ' · <span style="color:#b45309">已降级为子串匹配</span>' : '') + '）' +
      (data.luceneQuery ? ' <span style="color:#cbd5e1">|</span> <a href="javascript:void 0" id="showQuery" style="font-size:12.4px;color:#94a3b8">查看 Lucene 查询</a>' : '') +
      '</div>' +
      '<div class="right"><a href="javascript:void 0" id="openPanel">索引统计</a></div>';

    const sq = $('showQuery');
    if (sq) {
      sq.addEventListener('click', () => {
        sq.outerHTML = '<code style="font-size:11.6px;color:#64748b;background:#f1f5f9;padding:2px 6px;border-radius:4px;word-break:break-all">' +
          escapeHtml(data.luceneQuery) + '</code>';
      });
    }
    const op = $('openPanel');
    if (op) op.addEventListener('click', () => toggleDrawer(true));

    if (total === 0) {
      resultBody.innerHTML =
        '<div class="placeholder">' +
        '<div class="icon">⌕</div>' +
        '<h3>没有找到与「' + escapeHtml(state.q) + '」相关的网页</h3>' +
        '<p>可以试试：换个查询模式、减少关键词，或用模糊模式容错。</p>' +
        '<div class="tips">' +
        MODES.filter((m) => m.code !== state.mode)
          .map((m) => '<button class="chip" data-mode="' + m.code + '">改用' + m.label + '模式</button>')
          .join('') +
        '</div></div>';
      resultBody.querySelectorAll('[data-mode]').forEach((b) => {
        b.addEventListener('click', () => {
          state.mode = b.dataset.mode;
          state.page = 1;
          renderAllModes();
          doSearch();
        });
      });
      return;
    }

    const list = document.createElement('ol');
    list.className = 'result-list';
    const from = (data.page - 1) * data.size;
    data.hits.forEach((h, i) => {
      const li = document.createElement('li');
      li.className = 'result-item';
      const rank = from + i + 1;
      li.innerHTML =
        '<h3><a href="' + escapeAttr(h.url) + '" target="_blank" rel="noreferrer" title="' +
        escapeAttr(stripTags(h.title)) + '">' + h.title + '</a></h3>' +
        '<div class="result-url"><span class="host">' + escapeHtml(urlParts(h.url).host) + '</span>' +
        '<span class="sep">›</span><span class="path">' + escapeHtml(urlParts(h.url).path) + '</span></div>' +
        '<p class="result-snippet">' + (h.snippet || '<span style="color:#9aa4b2">（无摘要）</span>') + '</p>' +
        '<div class="result-foot">' +
        '<span>#' + rank + '</span>' +
        '<span class="tag">score ' + Number(h.score).toFixed(4) + '</span>' +
        '<span>' + (h.chars || 0) + ' 字</span>' +
        '<span>噪声 ' + Math.round((h.noise || 0) * 100) + '%</span>' +
        (h.depth > 0 ? '<span>抓取深度 ' + h.depth + '</span>' : '<span>种子页</span>') +
        '<a class="snap" href="' + escapeAttr(h.snapshot) + '" target="_blank" rel="noreferrer">⧉ 网页快照</a>' +
        '</div>';
      list.appendChild(li);
    });
    resultBody.innerHTML = '';
    resultBody.appendChild(list);

    if (data.totalPages > 1) {
      resultBody.appendChild(buildPager(data.page, data.totalPages));
    }
  }

  function buildPager(current, total) {
    const nav = document.createElement('div');
    nav.className = 'pager';

    const mk = (label, page, opts) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = label;
      if (opts && opts.current) b.className = 'current';
      if (opts && opts.disabled) b.disabled = true;
      if (!opts || !opts.disabled) {
        b.addEventListener('click', () => {
          state.page = page;
          doSearch();
          window.scrollTo({ top: 0, behavior: 'smooth' });
        });
      }
      return b;
    };

    nav.appendChild(mk('上一页', current - 1, { disabled: current <= 1 }));

    const pages = pageNumbers(current, total);
    let last = 0;
    pages.forEach((p) => {
      if (p - last > 1) {
        const gap = document.createElement('span');
        gap.className = 'gap';
        gap.textContent = '…';
        nav.appendChild(gap);
      }
      nav.appendChild(mk(String(p), p, { current: p === current }));
      last = p;
    });

    nav.appendChild(mk('下一页', current + 1, { disabled: current >= total }));
    return nav;
  }

  function pageNumbers(current, total) {
    const set = new Set([1, total, current]);
    for (let d = 1; d <= 2; d++) {
      if (current - d >= 1) set.add(current - d);
      if (current + d <= total) set.add(current + d);
    }
    return Array.from(set).sort((a, b) => a - b);
  }

  // ------------------------------------------------------------ 首页 / 状态

  function showHome() {
    state.q = '';
    state.page = 1;
    hero.classList.remove('hidden');
    topbar.classList.add('hidden');
    results.classList.add('hidden');
    history.replaceState(null, '', location.pathname);
    $('qHero').focus();
  }

  // ------------------------------------------------------------ 统计抽屉

  function toggleDrawer(force) {
    const drawer = $('drawer');
    const open = typeof force === 'boolean' ? force : !drawer.classList.contains('open');
    drawer.classList.toggle('open', open);
    if (open) loadStats();
  }

  function loadStats() {
    fetch('/api/stats')
      .then((r) => r.json())
      .then((s) => {
        $('metaDocs').textContent = s.docs;
        $('metaSize').textContent = s.indexHuman;
        $('footerInfo').textContent = '索引 ' + s.docs + ' 篇 · ' + s.indexHuman + ' · ' + s.similarity;

        const rows = [
          ['文档数', s.docs + ' 篇'],
          ['索引体积', s.indexHuman],
          ['已抓取页面', s.pages + ' 个'],
          ['分词器', s.analyzer],
          ['相似度模型', s.similarity],
          ['本次查询次数', s.queryCount + ' 次'],
          ['平均查询耗时', s.avgQueryMs + ' ms']
        ];
        $('statsBody').innerHTML = rows
          .map((r) => '<div class="kv"><span class="k">' + r[0] + '</span><span class="v">' + escapeHtml(r[1]) + '</span></div>')
          .join('');

        if (s.build) {
          $('prepBody').innerHTML =
            '<div class="kv"><span class="k">建索引耗时</span><span class="v">' + s.build.millis + ' ms</span></div>' +
            '<div class="kv"><span class="k">平均正文长度</span><span class="v">' + Math.round(s.build.avgTextChars) + ' 字</span></div>' +
            '<div class="kv"><span class="k">平均噪声占比</span><span class="v">' + (s.build.avgNoise * 100).toFixed(1) + '%</span></div>' +
            '<div class="kv"><span class="k">索引体积/文档</span><span class="v">' +
            (s.build.docs ? (s.build.indexBytes / 1024 / s.build.docs).toFixed(2) : '0') + ' KB</span></div>';
        } else {
          $('prepBody').innerHTML = '<div class="kv"><span class="k">暂无构建记录</span></div>';
        }
      })
      .catch(() => {});
  }

  function reindex() {
    const btn = $('reindexBtn');
    btn.disabled = true;
    btn.textContent = '正在重建索引…';
    fetch('/api/reindex', { method: 'POST' })
      .then((r) => r.json())
      .then((res) => {
        btn.disabled = false;
        btn.textContent = '重建索引';
        if (res.ok) {
          btn.textContent = '已重建 ' + res.docs + ' 篇';
          setTimeout(() => (btn.textContent = '重建索引'), 2200);
          loadStats();
          if (state.q) doSearch();
        } else {
          btn.textContent = '重建失败';
        }
      })
      .catch(() => {
        btn.disabled = false;
        btn.textContent = '重建索引';
      });
  }

  // ------------------------------------------------------------------ 工具

  function stripTags(s) {
    return String(s || '').replace(/<[^>]+>/g, '');
  }

  function urlParts(url) {
    try {
      const u = new URL(url);
      return { host: u.host, path: u.pathname + u.search };
    } catch (e) {
      return { host: '', path: String(url || '') };
    }
  }

  function escapeHtml(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function escapeAttr(s) {
    return escapeHtml(s);
  }

  // ------------------------------------------------------------------ 绑定

  $('formHero').addEventListener('submit', (e) => {
    e.preventDefault();
    submitQuery($('qHero').value);
  });
  $('formTop').addEventListener('submit', (e) => {
    e.preventDefault();
    submitQuery($('qTop').value);
  });
  $('brandTop').addEventListener('click', showHome);
  $('andSwitch').addEventListener('change', (e) => {
    state.and = e.target.checked;
    state.page = 1;
    if (state.q) doSearch();
  });
  $('panelToggle').addEventListener('click', () => toggleDrawer());
  $('drawerClose').addEventListener('click', () => toggleDrawer(false));
  $('reindexBtn').addEventListener('click', reindex);
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && document.activeElement.tagName !== 'INPUT') {
      e.preventDefault();
      (state.q ? $('qTop') : $('qHero')).focus();
    }
    if (e.key === 'Escape') toggleDrawer(false);
  });

  // ---------------------------------------------------------------- 启动

  readUrl();
  renderAllModes();
  renderExamples();
  loadExamples();
  loadStats();
  if (location.hash === '#stats') toggleDrawer(true);

  if (state.q) {
    $('qHero').value = state.q;
    $('qTop').value = state.q;
    doSearch();
  } else {
    $('qHero').focus();
  }
})();
