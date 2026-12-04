// Reader and tutor for the interactive edition.
(() => {
  const BOOK = JSON.parse(document.getElementById('book').textContent);
  window.BOOK_LABELS = BOOK.labels;
  const $ = (id) => document.getElementById(id);
  const el = (tag, attrs = {}, kids = []) => {
    const e = document.createElement(tag);
    for (const k in attrs) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    kids.forEach((c) => e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c));
    return e;
  };
  const plain = (h) => { const d = document.createElement('div'); d.innerHTML = h; return d.textContent; };

  // ---------------------------------------------------------------- id -> chapter
  const chapters = [...BOOK.chapters, { key: 'bib', id: 'bibliography', number: '', title: 'Bibliography', part: '', sections: [], html: BOOK.bibliography }];
  const owner = {};
  chapters.forEach((ch, i) => {
    owner[ch.id] = i; owner[ch.key] = i;
    for (const m of ch.html.matchAll(/\sid="([^"]+)"/g)) owner[m[1].replace(/&quot;/g, '"')] = i;
  });
  // printed name -> label, for links in tutor answers ("Theorem 6.3", "(6.4)", "Section 9.2")
  const nameToKey = {};
  const TYPE = { theorem: 'Theorem', proposition: 'Proposition', lemma: 'Lemma', corollary: 'Corollary', definition: 'Definition',
    example: 'Example', remark: 'Remark', figure: 'Figure', table: 'Table', section: 'Section', chapter: 'Chapter', appendix: 'Appendix', equation: '' };
  for (const k in BOOK.labels) {
    const t = BOOK.types[k], n = BOOK.labels[k];
    if (t === 'equation') nameToKey['(' + n + ')'] = k; else if (TYPE[t]) nameToKey[TYPE[t] + ' ' + n] = k;
  }
  BOOK.chapters.forEach((ch) => {
    nameToKey['Chapter ' + ch.number] = nameToKey['Chapter ' + ch.number] || ch.id;
    ch.sections.forEach(([sid, num]) => { nameToKey['Section ' + num] = nameToKey['Section ' + num] || sid; });
  });

  // ---------------------------------------------------------------- math rendering
  const macros = () => ({ ...window.BOOK_MACROS });
  function renderMath(root) {
    if (!window.katex) return false;
    root.querySelectorAll('span.m:not([data-tex]), div.md:not([data-tex])').forEach((n) => {
      const t = n.textContent, display = n.tagName === 'DIV';
      n.setAttribute('data-tex', t);
      try { window.katex.render(t, n, { displayMode: display, macros: macros(), throwOnError: false, strict: 'ignore' }); } catch (e) { /* leave the TeX */ }
    });
    return true;
  }
  function whenKatex(f) { if (window.katex) f(); else setTimeout(() => whenKatex(f), 60); }

  // ---------------------------------------------------------------- table of contents
  let current = -1;
  function buildToc() {
    const toc = $('toc');
    toc.replaceChildren(el('h1', { text: 'The Youla Parameterization' }), el('div', { class: 'sub', text: 'A Frequency-Domain Introduction · Spencer Kraisler' }));
    chapters.forEach((ch, i) => {
      if (ch.part) toc.appendChild(el('div', { class: 'part', text: ch.part }));
      const a = el('a', { class: 'ch', href: '#' + ch.id });
      a.innerHTML = (ch.number ? ch.number + '. ' : '') + ch.title;
      if (ch.key === 'bib') toc.appendChild(el('div', { class: 'part', text: 'Back matter' }));
      toc.appendChild(a);
      ch.sections.forEach(([sid, num, t]) => {
        const s = el('a', { class: 'sec', href: '#' + sid });
        s.innerHTML = num + ' ' + t;
        toc.appendChild(s);
      });
    });
    toc.appendChild(el('div', { class: 'meta', text: 'Built from the LaTeX source on GitHub (spencerkraisler/youla-parameterization-manuscript' + (BOOK.commit ? ', commit ' + BOOK.commit : '') + ').' }));
    whenKatex(() => renderTocMath());
  }
  function renderTocMath() { renderMath($('toc')); }
  const openToc = (on) => { $('toc').classList.toggle('open', on); $('scrim').classList.toggle('on', on); };
  $('tocBtn').addEventListener('click', () => openToc(!$('toc').classList.contains('open')));
  $('scrim').addEventListener('click', () => openToc(false));

  // ---------------------------------------------------------------- show a chapter
  function show(i, target) {
    if (i !== current) {
      current = i;
      const ch = chapters[i], main = $('content');
      main.innerHTML = '';
      const head = el('div', { class: 'chap-head', id: ch.id });
      if (ch.number) head.appendChild(el('div', { class: 'num', text: (/^[A-Z]$/.test(ch.number) ? 'Appendix ' : 'Chapter ') + ch.number }));
      const h = el('h1'); h.innerHTML = ch.title; head.appendChild(h);
      main.appendChild(head);
      const body = el('div', { class: 'chap-body' }); body.innerHTML = ch.html; main.appendChild(body);
      const nav = el('div', { class: 'nav' });
      nav.appendChild(i > 0 ? navLink(i - 1, '← ') : el('span'));
      nav.appendChild(i < chapters.length - 1 ? navLink(i + 1, '', ' →') : el('span'));
      main.appendChild(nav);
      decorate(body);
      whenKatex(() => {
        renderMath(main);
        main.querySelectorAll('.applet[data-applet]').forEach((n) => {
          try { window.mountApplet(n, n.getAttribute('data-applet'), BOOK.appletData[n.getAttribute('data-applet')]); }
          catch (e) { n.textContent = 'This applet failed to load: ' + e.message; }
        });
        if (target) scrollToId(target);
      });
      $('where').innerHTML = '';
      $('where').appendChild(el('b', { text: ch.number ? ch.number + '. ' : '' }));
      const w = el('span'); w.innerHTML = ch.title; $('where').appendChild(w);
      whenKatex(() => renderMath($('where')));
      document.querySelectorAll('.toc a').forEach((a) => a.classList.toggle('current', owner[a.getAttribute('href').slice(1)] === i && a.classList.contains('ch')));
    } else if (target) scrollToId(target);
    if (!target) window.scrollTo(0, 0);
  }
  function navLink(i, pre = '', post = '') {
    const a = el('a', { href: '#' + chapters[i].id });
    a.innerHTML = pre + (chapters[i].number ? chapters[i].number + '. ' : '') + chapters[i].title + post;
    return a;
  }
  function scrollToId(id) {
    const n = document.getElementById(id);
    if (!n) return;
    const y = n.getBoundingClientRect().top + window.scrollY - 64;
    window.scrollTo({ top: y });
    n.classList.add('flash'); setTimeout(() => n.classList.remove('flash'), 1700);
  }
  // Only a plain #name survives in the artifact's URL, so the hash records the chapter (#ch6, #appA, #bib).
  // Links to a theorem or an equation are resolved here and never written to the URL.
  function go(id, record = true) {
    const i = owner[id];
    if (i === undefined) return false;
    openToc(false);
    show(i, id === chapters[i].id || id === chapters[i].key ? null : id);
    if (record && location.hash.slice(1) !== chapters[i].key) { try { location.hash = chapters[i].key; } catch (e) { /* framed */ } }
    return true;
  }
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (!a) return;
    const id = decodeURIComponent(a.getAttribute('href').slice(1));
    if (go(id)) e.preventDefault();
  });
  window.addEventListener('hashchange', () => {
    const id = decodeURIComponent(location.hash.slice(1));
    if (owner[id] !== undefined && owner[id] === current) return;
    if (!go(id, false)) show(0);
  });

  // "Ask about this" buttons on results, proofs and figures
  function decorate(body) {
    body.querySelectorAll('.thm, .proof, figure, .standing').forEach((n) => {
      let label = '';
      if (n.classList.contains('thm') && n.id) label = nameOf(n.id);
      else if (n.tagName === 'FIGURE' && n.id) label = nameOf(n.id);
      else if (n.classList.contains('proof')) { const prev = n.previousElementSibling; label = prev && prev.id ? 'the proof of ' + nameOf(prev.id) : 'this proof'; }
      else label = 'the standing assumption of Chapter ' + chapters[current].number;
      const b = el('button', { class: 'ask-here', text: 'Ask about this' });
      b.addEventListener('click', () => {
        const prompt = n.classList.contains('proof') ? `Walk me through ${label}. Give the key identity first, then each step.`
          : n.tagName === 'FIGURE' ? `What does ${label} show, and how does it connect to the Youla parameter?`
            : `Explain ${label} in plain terms. What does it say, why is it true, and where is it used later?`;
        openPanel(prompt);
      });
      n.appendChild(b);
    });
  }
  const nameOf = (key) => { const t = BOOK.types[key]; return (TYPE[t] ? TYPE[t] + ' ' : '') + BOOK.labels[key]; };

  // ---------------------------------------------------------------- selection -> tutor
  let selection = null;
  function selectionTeX() {
    const s = window.getSelection();
    if (!s || s.isCollapsed || !s.rangeCount) return null;
    const r = s.getRangeAt(0);
    if (!$('content').contains(r.commonAncestorContainer)) return null;
    const frag = r.cloneContents(), box = document.createElement('div');
    box.appendChild(frag);
    box.querySelectorAll('[data-tex]').forEach((n) => {
      const d = n.tagName === 'DIV';
      n.replaceWith(document.createTextNode(d ? '\n$$' + n.getAttribute('data-tex') + '$$\n' : '$' + n.getAttribute('data-tex') + '$'));
    });
    box.querySelectorAll('.katex').forEach((n) => n.remove()); // partial math with no source
    box.querySelectorAll('.ask-here').forEach((n) => n.remove());
    const t = box.textContent.replace(/\s+\n/g, '\n').trim();
    return t.length > 2 ? t.slice(0, 4000) : null;
  }
  document.addEventListener('selectionchange', () => {
    const t = selectionTeX();
    $('selChip').classList.toggle('on', !!t && !$('panel').classList.contains('open'));
  });
  $('selChip').addEventListener('mousedown', (e) => e.preventDefault());
  $('selChip').addEventListener('click', () => { selection = selectionTeX(); $('selChip').classList.remove('on'); openPanel(''); });

  // ---------------------------------------------------------------- the tutor
  let sample = null, sampleState = 'pending';
  if (window.claude && window.claude.use) {
    window.claude.use('sample').then((s) => { sample = s; sampleState = s ? 'ready' : 'absent'; renderEmpty(); }).catch(() => { sampleState = 'absent'; renderEmpty(); });
  } else sampleState = 'absent';

  const history_ = [];   // [{role, content}] as sent to the model
  let busy = false, aborter = null;

  function openPanel(prefill) {
    $('panel').classList.add('open'); document.body.classList.add('panel-open'); $('selChip').classList.remove('on');
    renderCtx();
    if (prefill) { $('q').value = prefill; autosize(); }
    if (!history_.length) renderEmpty();
    setTimeout(() => $('q').focus({ preventScroll: true }), 50);
  }
  $('askBtn').addEventListener('click', () => ($('panel').classList.contains('open') ? closePanel() : openPanel('')));
  const closePanel = () => { $('panel').classList.remove('open'); document.body.classList.remove('panel-open'); };
  $('closePanel').addEventListener('click', closePanel);
  $('newChat').addEventListener('click', () => { if (aborter) aborter.abort(); history_.length = 0; selection = null; $('chat').replaceChildren(); renderEmpty(); renderCtx(); });

  function renderEmpty() {
    if (history_.length) return;
    const chat = $('chat');
    const ch = chapters[current] || chapters[0];
    const box = el('div', { class: 'empty' });
    if (sampleState === 'absent') {
      box.append(el('p', {}, [el('b', { text: 'The tutor runs inside Claude. ' }), 'Open this page on claude.ai, signed in, to ask questions. The book and the applets work everywhere.']));
    } else {
      box.append(el('p', {}, [el('b', { text: 'Ask anything about the book. ' }), 'The tutor reads the LaTeX source, so it answers in the book’s notation and cites its theorem and equation numbers. Select text in the book to ask about it.']));
      const sug = el('div', { class: 'suggest' });
      const ideas = suggestions(ch);
      ideas.forEach((t) => { const b = el('button', { text: t }); b.addEventListener('click', () => ask(t)); sug.appendChild(b); });
      box.appendChild(sug);
    }
    chat.replaceChildren(box);
  }
  function suggestions(ch) {
    const base = {
      ch1: ['Why does the book write every transfer matrix with its argument, G(s)?'],
      ch3: ['Why is it enough to check the four blocks of H(s)?', 'What goes wrong in Example 3.1, in one sentence?'],
      ch5: ['Why do coprime factors exist for every real-rational plant?', 'What do the Bezout pairs (X, Y) mean physically?'],
      ch6: ['Give me the one-paragraph idea behind the proof of the Youla parameterization.', 'Why is the closed loop affine in Θ(s) but the controller is not?'],
      ch7: ['Why is the H2 problem a projection?', 'Which closed-loop values can no choice of Θ(s) change?'],
      ch9: ['Why are the three terms of the LQG cost orthogonal?', 'How does the separation principle follow from the cost identity?'],
      ch10: ['Where exactly do LQG margins get lost?', 'Why is the cost–robustness trade-off convex?'],
      appA: ['What changes when RH∞ is replaced by a general ring?'],
    }[ch.key] || [];
    return [...base, `Summarize Chapter ${ch.number || '1'} in five sentences.`].slice(0, 3);
  }
  function renderCtx() {
    const c = $('ctx'); c.replaceChildren();
    const ch = chapters[current] || chapters[0];
    c.appendChild(el('span', { text: 'Reading: ' + (ch.number ? 'Chapter ' + ch.number : ch.title) }));
    if (selection) {
      const chip = el('span', { class: 'chip', title: selection }, ['Selection: ' + selection.replace(/\s+/g, ' ').slice(0, 60) + (selection.length > 60 ? '…' : '')]);
      const x = el('button', { text: '✕', 'aria-label': 'Remove selection' });
      x.addEventListener('click', () => { selection = null; renderCtx(); });
      chip.appendChild(x); c.appendChild(chip);
    }
  }
  function autosize() { const t = $('q'); t.style.height = 'auto'; t.style.height = Math.min(t.scrollHeight, 160) + 'px'; }
  $('q').addEventListener('input', autosize);
  $('q').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && window.innerWidth > 700) { e.preventDefault(); $('askForm').requestSubmit(); } });
  $('askForm').addEventListener('submit', (e) => { e.preventDefault(); const t = $('q').value.trim(); if (t) ask(t); });

  // ---- grounding: the book's LaTeX, resolved, by section
  const sections = BOOK.tutor;
  const tocText = () => BOOK.chapters.map((ch) => `${/^[A-Z]$/.test(ch.number) ? 'Appendix' : 'Chapter'} ${ch.number}. ${plain(ch.title)}\n` +
    ch.sections.map(([, n, t]) => `  ${n} ${plain(t)}`).join('\n')).join('\n');
  const resultsText = () => BOOK.index.filter((r) => r.title).map((r) => `${r.name}: ${r.title}`).join('\n');
  function readSection(id) {
    id = String(id).trim().replace(/^(Section|Chapter|Appendix)\s+/i, '');
    const hits = /\./.test(id) ? sections.filter((s) => s.section === id || s.id === id) : sections.filter((s) => s.chapter === id || s.id === id);
    if (!hits.length) return `No section "${id}". Use the numbers in the table of contents, such as "6.2", or a chapter number such as "6".`;
    const out = hits.map((s) => `% ===== ${s.section === s.chapter ? 'Chapter ' + s.chapter + ' (opening)' : 'Section ' + s.section} ${s.title}\n${s.tex}`).join('\n\n');
    return out.length > 60000 ? out.slice(0, 60000) + '\n% [truncated]' : out;
  }
  function getResult(name) {
    name = String(name).trim();
    let key = nameToKey[name] || (BOOK.labels[name] ? name : null);
    if (!key) { const m = name.match(/^\(?([A-Z]?\d+(?:\.\d+)*)\)?$/); if (m) key = nameToKey['(' + m[1] + ')']; }
    if (!key) return `No numbered result called "${name}". Write it as printed, for example "Theorem 6.3", "Lemma 6.4" or "(6.4)".`;
    const t = BOOK.types[key], n = BOOK.labels[key];
    for (const s of sections) {
      let i = -1, text = s.tex;
      if (t === 'equation') i = text.indexOf('\\tag{' + n + '}');
      else if (t === 'figure' || t === 'table') i = text.indexOf('[' + TYPE[t] + ' ' + n + ']');
      else i = text.search(new RegExp('\\\\begin\\{' + t + '\\}\\s*' + TYPE[t] + ' ' + n.replace('.', '\\.') + '(?![0-9])'));
      if (i < 0) continue;
      if (t === 'equation' || t === 'figure' || t === 'table') return `From Section ${s.section}:\n` + text.slice(Math.max(0, i - 1800), i + 600);
      let end = text.indexOf('\\end{' + t + '}', i);
      end = end < 0 ? text.length : end + t.length + 6;
      const rest = text.slice(end), pm = rest.match(/^\s*\\begin\{proof\}/);
      if (pm) { const pe = rest.indexOf('\\end{proof}'); end += pe + 11; }
      return `From Section ${s.section}:\n` + text.slice(i, end);
    }
    return `Found the label for ${name} but not its text.`;
  }
  function searchBook(query) {
    const words = String(query).toLowerCase().split(/[^a-z0-9\\]+/).filter((w) => w.length > 2);
    if (!words.length) return 'Empty query.';
    const scored = [];
    sections.forEach((s) => {
      s.tex.split(/\n\s*\n/).forEach((par) => {
        const p = par.toLowerCase();
        let sc = 0; words.forEach((w) => { const c = p.split(w).length - 1; if (c) sc += 1 + Math.log(c); });
        if (sc > 0) scored.push({ sc, s, par });
      });
    });
    scored.sort((a, b) => b.sc - a.sc);
    return scored.slice(0, 8).map((x) => `--- Section ${x.s.section} (${x.s.title})\n${x.par.slice(0, 900)}`).join('\n\n') || 'No matches.';
  }
  const tools = [
    { name: 'read_section', description: 'Return the LaTeX source of one section of the book, with every cross-reference resolved to its printed number. Pass a section number such as "6.2", or a chapter number such as "9" for the whole chapter.',
      inputSchema: { type: 'object', properties: { id: { type: 'string' } }, required: ['id'] }, execute: ({ id }) => { note('Reading ' + (/\./.test(id) ? 'Section ' : 'Chapter ') + id); return readSection(id); } },
    { name: 'get_result', description: 'Return the statement and proof of a numbered result, or the context of a numbered equation or figure. Pass the printed name, e.g. "Theorem 6.3", "Corollary 9.3", "(9.4)", "Figure 10.2".',
      inputSchema: { type: 'object', properties: { name: { type: 'string' } }, required: ['name'] }, execute: ({ name }) => { note('Reading ' + name); return getResult(name); } },
    { name: 'search_book', description: 'Keyword search over the book source. Returns the best-matching paragraphs with their section numbers.',
      inputSchema: { type: 'object', properties: { query: { type: 'string' } }, required: ['query'] }, execute: ({ query }) => { note('Searching “' + query + '”'); return searchBook(query); } },
  ];

  function preamble() {
    const ch = chapters[current] || chapters[0];
    const bib = BOOK.bibText.map((b) => `[${b.n}] ${b.key}: ${b.text}`).join('\n');
    return `You are the tutor for the textbook "The Youla Parameterization: A Frequency-Domain Introduction" by Spencer Kraisler. The reader is a PhD student. The book's LaTeX source is the ground truth. You can read it with the tools read_section, get_result and search_book.

How to answer:
- Before you state what the book says, read it with a tool. Do not rely on memory of the book.
- Cite the book by its printed numbers: "Theorem 6.3", "(9.4)", "Section 7.2", "Figure 10.1". Use only numbers that appear in text you have read. Never invent one.
- If the book does not cover something, say so in one sentence. Then you may answer from general knowledge, marked clearly as "Beyond the book:". Cite Zhou–Doyle–Glover (1996) or Vidyasagar (2011) theorem numbers only when they appear in the book's text.
- Use the book's notation and conventions. Plant P(s) with m inputs, p outputs, McMillan degree n. Proper controller K(s). Negative feedback: e = r − (y+n), u = K(s)e, y = P(s)(u+d). Internal stability means H(s) = [I P; −K I]^{-1} ∈ RH∞. Factors P = NM^{-1} = M̃^{-1}Ñ, Bezout pairs (X, Y) and (X̃, Ỹ), double Bezout [Y X; −Ñ M̃][M −X̃; N Ỹ] = I. Youla parameter Θ(s): K_Θ = (Y − ΘÑ)^{-1}(X + ΘM̃). Observer form u = −F x̂ − Θ ε. A_F = A − BF, A_L = A − LC. F = R^{-1}BᵀΠ, L = ΣCᵀV^{-1}. Q, R are LQR weights; W, V are noise intensities. Continuous time only.
- Write transfer matrices with their argument, G(s); constant matrices get none; signals are bold lowercase (\\mathbf{u}).
- Style: plain, direct English in short declarative sentences. Define every symbol before you use it. In a proof, lead with the one key identity. Be concise and answer exactly what was asked.
- Math: LaTeX between $...$ inline and $$...$$ for displays. You may use the book's macros: \\Mt \\Nt \\Xt \\Yt \\RHinf \\RHtwo \\RLtwo \\Cpe \\T \\vb{} \\bs{} \\norm{} \\abs{} \\tr \\So \\Si \\To \\Ti \\Hcl \\para{} \\stab. Do not use \\label, \\eqref, \\cref or \\tag.
- Use light Markdown only: paragraphs, short lists, **bold**. No tables, no headings above level 3.

Table of contents:
${tocText()}

Named results:
${resultsText()}

Bibliography (numbers as printed):
${bib}

The reader currently has ${ch.number ? (/^[A-Z]$/.test(ch.number) ? 'Appendix ' : 'Chapter ') + ch.number + ' (' + plain(ch.title) + ')' : 'the ' + ch.title} open.`;
  }

  function note(text) {
    const box = $('chat').querySelector('.msg.bot.live .tools');
    if (box) box.appendChild(el('span', { text }));
  }

  async function ask(question) {
    if (busy) return;
    if (!sample) { renderEmpty(); return; }
    busy = true; $('send').disabled = true;
    if (!history_.length) $('chat').replaceChildren();
    const sel = selection; selection = null; renderCtx();
    const ch = chapters[current] || chapters[0];
    let content = (history_.length ? '' : preamble() + '\n\n') +
      (history_.length ? `(The reader now has ${ch.number ? 'Chapter ' + ch.number : ch.title} open.)\n` : '') +
      (sel ? 'The reader selected this passage of the book:\n"""\n' + sel + '\n"""\n\n' : '') + 'Question: ' + question;
    history_.push({ role: 'user', content });
    const um = el('div', { class: 'msg user' });
    if (sel) um.appendChild(el('span', { class: 'quote', text: sel.length > 300 ? sel.slice(0, 300) + '…' : sel }));
    um.appendChild(document.createTextNode(question));
    $('chat').appendChild(um);
    const bm = el('div', { class: 'msg bot live' }, [el('div', { class: 'tools' }), el('div', { class: 'answer', text: 'Thinking…' })]);
    $('chat').appendChild(bm);
    $('q').value = ''; autosize();
    scrollChat();
    aborter = new AbortController();
    let last = 0, latest = '';
    const paint = (force) => {
      const now = Date.now();
      if (!force && now - last < 160) return;
      last = now; renderAnswer(bm.querySelector('.answer'), latest);
    };
    try {
      const res = await sample(history_, {
        modelTier: 'complex', cache: false, signal: aborter.signal, tools,
        onText: ({ text }) => { latest = text; paint(false); },
      });
      latest = res.text || latest; paint(true);
      history_.push({ role: 'assistant', content: latest });
    } catch (e) {
      history_.pop();
      const msg = e && e.code === 'rate_limited' ? 'The tutor is rate-limited. Wait a minute and try again.'
        : e && e.code === 'not_granted' ? 'The tutor needs permission to ask Claude. Allow it when prompted, then ask again.'
          : e && e.name === 'AbortError' ? 'Stopped.' : 'The tutor could not answer: ' + ((e && e.message) || e);
      if (e && e.text) renderAnswer(bm.querySelector('.answer'), e.text);
      bm.appendChild(el('div', { class: 'err', text: msg }));
    } finally {
      bm.classList.remove('live'); busy = false; $('send').disabled = false; aborter = null;
    }
  }
  function scrollChat() { const c = $('chat'); c.scrollTop = c.scrollHeight; }

  // ---------------------------------------------------------------- a small, safe Markdown + TeX renderer
  // Answers are never inserted as HTML: every node is built with textContent or by KaTeX.
  function renderAnswer(host, md) {
    const frag = document.createDocumentFragment();
    const lines = md.replace(/\r/g, '').split('\n');
    let i = 0, para = [];
    const flush = () => { if (para.length) { const p = el('p'); inline(p, para.join(' ')); frag.appendChild(p); para = []; } };
    while (i < lines.length) {
      const L = lines[i];
      if (/^\s*(\$\$|\\\[)/.test(L)) {               // display math
        flush();
        const open = L.trim().startsWith('$$') ? '$$' : '\\[', close = open === '$$' ? '$$' : '\\]';
        let buf = L.trim().slice(2);
        let j = i;
        while (!buf.includes(close) && j + 1 < lines.length) { j++; buf += '\n' + lines[j]; }
        const k = buf.indexOf(close);
        const texs = k >= 0 ? buf.slice(0, k) : buf, after = k >= 0 ? buf.slice(k + 2).trim() : '';
        frag.appendChild(mathNode(texs, true));
        if (after) para.push(after);
        i = j + 1; continue;
      }
      if (/^```/.test(L)) {
        flush(); let j = i + 1, buf = [];
        while (j < lines.length && !/^```/.test(lines[j])) buf.push(lines[j++]);
        frag.appendChild(el('pre', {}, [el('code', { text: buf.join('\n') })])); i = j + 1; continue;
      }
      const h = L.match(/^(#{1,4})\s+(.*)/);
      if (h) { flush(); const e = el(h[1].length <= 2 ? 'h3' : 'h4'); inline(e, h[2]); frag.appendChild(e); i++; continue; }
      const li = L.match(/^\s*([-*•]|\d+[.)])\s+(.*)/);
      if (li) {
        flush();
        const ordered = /\d/.test(li[1]), list = el(ordered ? 'ol' : 'ul');
        while (i < lines.length) {
          const m = lines[i].match(/^\s*([-*•]|\d+[.)])\s+(.*)/);
          if (m) { const item = el('li'); inline(item, m[2]); list.appendChild(item); i++; }
          else if (/^\s{2,}\S/.test(lines[i]) && list.lastChild) { inline(list.lastChild, ' ' + lines[i].trim()); i++; }
          else break;
        }
        frag.appendChild(list); continue;
      }
      if (!L.trim()) { flush(); i++; continue; }
      para.push(L); i++;
    }
    flush();
    host.replaceChildren(frag);
    scrollChatIfNear();
  }
  function scrollChatIfNear() { const c = $('chat'); if (c.scrollHeight - c.scrollTop - c.clientHeight < 160) c.scrollTop = c.scrollHeight; }
  function mathNode(t, display) {
    const n = el(display ? 'div' : 'span');
    if (window.katex) { try { window.katex.render(t, n, { displayMode: display, macros: macros(), throwOnError: false, strict: 'ignore', trust: false }); } catch (e) { n.textContent = t; } }
    else n.textContent = t;
    return n;
  }
  // inline: $...$, \(...\), **bold**, *italic*, `code`, and links to numbered results
  function inline(parent, s) {
    const re = /(\$\$[^$]+\$\$|\$[^$\n]+?\$|\\\([^]*?\\\)|\*\*[^*]+\*\*|`[^`]+`|(?<![\w*])\*[^*\s][^*]*?\*(?!\w))/g;
    let pos = 0, m;
    while ((m = re.exec(s))) {
      if (m.index > pos) linkify(parent, s.slice(pos, m.index));
      const t = m[0];
      if (t.startsWith('$$')) parent.appendChild(mathNode(t.slice(2, -2), false));
      else if (t.startsWith('$')) parent.appendChild(mathNode(t.slice(1, -1), false));
      else if (t.startsWith('\\(')) parent.appendChild(mathNode(t.slice(2, -2), false));
      else if (t.startsWith('**')) { const b = el('strong'); inline(b, t.slice(2, -2)); parent.appendChild(b); }
      else if (t.startsWith('`')) parent.appendChild(el('code', { text: t.slice(1, -1) }));
      else { const e = el('em'); inline(e, t.slice(1, -1)); parent.appendChild(e); }
      pos = m.index + t.length;
    }
    if (pos < s.length) linkify(parent, s.slice(pos));
  }
  const refRe = /\b(Theorem|Lemma|Corollary|Proposition|Definition|Example|Remark|Figure|Table|Section|Chapter|Appendix)\s+([A-Z]?\d*(?:\.\d+)*)|\(([A-Z]?\d+\.\d+)\)/g;
  function linkify(parent, text) {
    let pos = 0, m;
    refRe.lastIndex = 0;
    while ((m = refRe.exec(text))) {
      const name = m[3] ? '(' + m[3] + ')' : m[1] + ' ' + m[2], key = nameToKey[name];
      if (!key) continue;
      if (m.index > pos) parent.appendChild(document.createTextNode(text.slice(pos, m.index)));
      parent.appendChild(el('a', { href: '#' + key, text: m[0] }));
      pos = m.index + m[0].length;
    }
    if (pos < text.length) parent.appendChild(document.createTextNode(text.slice(pos)));
  }
  // links inside answers close the panel on small screens, so the reader sees the target
  $('chat').addEventListener('click', (e) => { if (e.target.closest('a[href^="#"]') && window.innerWidth <= 1000) closePanel(); });

  // ---------------------------------------------------------------- start
  buildToc();
  const start = decodeURIComponent(location.hash.slice(1));
  if (!start || !go(start, false)) show(0);
})();
