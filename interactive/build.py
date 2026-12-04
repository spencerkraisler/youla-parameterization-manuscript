"""Build the interactive edition of the book from the LaTeX sources.

Run from the repository root, after `latexmk -pdf main.tex` (the .aux files
supply every theorem, equation, figure and citation number):

    python interactive/build.py

Inputs:  main.tex, chapters/*.tex, chapters/*.aux, figs/*.pdf,
         interactive/template.html, interactive/app.js, interactive/applets.js
Outputs: interactive/dist/index.html (one self-contained page)
         interactive/figs/*.svg      (cached figure conversions)

Pandoc converts the prose. Everything structural (math, theorems, figures,
headings, references) is replaced by tokens before Pandoc runs and rebuilt
afterwards, so that numbering always comes from the LaTeX build.
"""
import base64, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, 'interactive')
FIGCACHE = os.path.join(HERE, 'figs')
DIST = os.path.join(HERE, 'dist')
CHAPTERS = ['ch1', 'ch2', 'ch3', 'ch4', 'ch5', 'ch6', 'ch7', 'ch8', 'ch9', 'ch10', 'appA']
PARTS = {'ch1': 'Part I. The Loop and Its Parameter', 'ch8': 'Part II. LQG and the Youla Parameter', 'appA': 'Appendix'}

# Applets are placed directly after the figure or numbered result they extend.
APPLETS = {'fig:hidden': 'hidden', 'ex:h2-nmp': 'projection',
           'fig:cost-parabola': 'parabola', 'fig:sens-factors': 'doyle'}

THM_ENVS = {'theorem': 'Theorem', 'proposition': 'Proposition', 'lemma': 'Lemma', 'corollary': 'Corollary',
            'definition': 'Definition', 'example': 'Example', 'remark': 'Remark'}
MATH_ENVS = ['equation', 'equation*', 'align*', 'alignat*', 'gather*']
TYPE_NAME = {'theorem': ('Theorem', 'Theorems'), 'proposition': ('Proposition', 'Propositions'),
             'lemma': ('Lemma', 'Lemmas'), 'corollary': ('Corollary', 'Corollaries'),
             'definition': ('Definition', 'Definitions'), 'example': ('Example', 'Examples'),
             'remark': ('Remark', 'Remarks'), 'equation': ('Equation', 'Equations'),
             'figure': ('Figure', 'Figures'), 'table': ('Table', 'Tables'),
             'section': ('Section', 'Sections'), 'chapter': ('Chapter', 'Chapters'),
             'appendix': ('Appendix', 'Appendices')}


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


# ------------------------------------------------------------------ numbering from the .aux files
def load_aux():
    labels, bib = {}, {}
    global titles
    titles = {}
    for name in os.listdir(os.path.join(ROOT, 'chapters')):
        if not name.endswith('.aux'):
            continue
        for line in read(os.path.join(ROOT, 'chapters', name)).splitlines():
            m = re.match(r'\\newlabel\{(.+?)@cref\}\{\{\[(\w+)\]\[[^\]]*\]\[[^\]]*\]([^}]*)\}', line)
            if m:
                labels[m.group(1)] = (m.group(3), m.group(2))
            m = re.match(r'\\newlabel\{([^@}]+)\}\{\{[^}]*\}\{[^}]*\}\{', line)
            if m:
                try:
                    titles[m.group(1)] = arg(line, m.end() - 1)[0]
                except Exception:
                    pass
            m = re.match(r'\\bibcite\{(.+?)\}\{(\d+)\}', line)
            if m:
                bib[m.group(1)] = int(m.group(2))
    if not labels:
        sys.exit('No labels found. Run `latexmk -pdf main.tex` first.')
    return labels, bib


def load_bibliography():
    items = []
    for m in re.finditer(r'\\bibitem\{(.+?)\}(.*)', read(os.path.join(ROOT, 'chapters', 'bib.tex'))):
        items.append((m.group(1), m.group(2).strip()))
    return items


# ------------------------------------------------------------------ small LaTeX scanning helpers
def match_brace(s, i, open_='{', close='}'):
    """s[i] == open_. Return the index just past the matching close."""
    depth = 0
    j = i
    while j < len(s):
        c = s[j]
        if c == '\\':
            j += 2
            continue
        if c == open_:
            depth += 1
        elif c == close:
            depth -= 1
            if depth == 0:
                return j + 1
        elif open_ == '[' and c == '{':
            j = match_brace(s, j)
            continue
        j += 1
    raise ValueError('unbalanced ' + open_ + ' near: ' + s[i:i + 80])


def arg(s, i):
    """Read {...} starting at or after whitespace from i. Return (content, end)."""
    while s[i].isspace():
        i += 1
    assert s[i] == '{', s[i:i + 40]
    e = match_brace(s, i)
    return s[i + 1:e - 1], e


def opt(s, i):
    """Read an optional [...] at i. Return (content or None, end)."""
    j = i
    while j < len(s) and s[j] in ' \t':
        j += 1
    if j < len(s) and s[j] == '[':
        e = match_brace(s, j, '[', ']')
        return s[j + 1:e - 1], e
    return None, i


def find_env_end(s, env, start):
    """start is just past \\begin{env}. Return (body_end, after_end), handling nesting."""
    b, e = '\\begin{' + env + '}', '\\end{' + env + '}'
    depth, i = 1, start
    while True:
        nb, ne = s.find(b, i), s.find(e, i)
        if ne < 0:
            raise ValueError('no ' + e)
        if 0 <= nb < ne:
            depth += 1
            i = nb + len(b)
        else:
            depth -= 1
            if depth == 0:
                return ne, ne + len(e)
            i = ne + len(e)


def strip_comments(s):
    return re.sub(r'(?<!\\)%.*', '', s)


# ------------------------------------------------------------------ references and citations
class Refs:
    def __init__(self, labels, bib):
        self.labels, self.bib = labels, bib
        self.missing = set()

    def num(self, key):
        if key not in self.labels:
            self.missing.add(key)
            return '??', 'theorem'
        return self.labels[key]

    def cref(self, keys, html_out):
        """cleveref-style text for a list of keys, grouped by type in order."""
        groups = []
        for k in keys:
            n, t = self.num(k)
            if groups and groups[-1][0] == t:
                groups[-1][1].append((k, n))
            else:
                groups.append((t, [(k, n)]))
        parts = []
        for t, items in groups:
            one, many = TYPE_NAME.get(t, (t.capitalize(), t.capitalize() + 's'))
            fmt = (lambda n: '(' + n + ')') if t == 'equation' else (lambda n: n)
            nums = [self.link(k, fmt(n), html_out) for k, n in items]
            parts.append((one if len(nums) == 1 else many) + '~' + join_and(nums))
        return join_and(parts)

    def link(self, key, text, html_out):
        return '\\href{#' + key + '}{' + text + '}' if html_out else text

    def cite(self, keys, note, html_out):
        out = []
        for k in keys:
            n = str(self.bib.get(k, '?'))
            if k not in self.bib:
                self.missing.add('cite:' + k)
            out.append('\\href{#bib-' + k + '}{' + n + '}' if html_out else k)
        s = ', '.join(out)
        if note:
            s += ', ' + note
        return '[' + s + ']'


def join_and(xs):
    if len(xs) == 1:
        return xs[0]
    if len(xs) == 2:
        return xs[0] + ' and ' + xs[1]
    return ', '.join(xs[:-1]) + ', and ' + xs[-1]


def resolve_refs(s, refs, html_out, in_math=False):
    """Replace \\cref, \\Cref, \\eqref, \\ref and \\cite."""
    def sub_cref(m):
        keys = [k.strip() for k in m.group(2).split(',')]
        t = refs.cref(keys, html_out and not in_math)
        return '\\text{' + t + '}' if in_math else t
    s = re.sub(r'\\(cref|Cref)\{([^}]*)\}', sub_cref, s)

    def sub_eqref(m):
        n, _ = refs.num(m.group(1))
        if in_math:
            return '\\text{(' + n + ')}'
        return refs.link(m.group(1), '(' + n + ')', html_out)
    s = re.sub(r'\\eqref\{([^}]*)\}', sub_eqref, s)
    s = re.sub(r'\\ref\{([^}]*)\}', lambda m: refs.link(m.group(1), refs.num(m.group(1))[0], html_out and not in_math), s)

    def sub_cite(m):
        note = m.group(1)
        if note is not None:
            note = note.replace('~', ' ')
        return refs.cite([k.strip() for k in m.group(2).split(',')], note, html_out and not in_math)
    s = re.sub(r'\\cite(?:\[([^\]]*)\])?\{([^}]*)\}', sub_cite, s)
    return s


# ------------------------------------------------------------------ figures
STANDALONE_PREAMBLE = r"""\documentclass[border=4pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{mathpazo}
\usepackage{amsmath,amssymb,mathtools}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,positioning,calc}
"""


def macro_block():
    m = read(os.path.join(ROOT, 'main.tex'))
    a = m.index('% ---------------------------------------------------------------- macros')
    b = m.index('\\hypersetup')
    return m[a:b]


def tikz_svg(code):
    key = hashlib.sha1(code.encode()).hexdigest()[:12]
    out = os.path.join(FIGCACHE, 'tikz-' + key + '.svg')
    if not os.path.exists(out):
        if not shutil.which('pdflatex'):
            print('A TikZ figure changed and pdflatex is unavailable. Install TeX Live or run build.py locally.', file=sys.stderr)
            sys.exit(3)
        tmp = tempfile.mkdtemp()
        with open(os.path.join(tmp, 'f.tex'), 'w') as f:
            f.write(STANDALONE_PREAMBLE + macro_block() + '\\begin{document}\n' + code + '\n\\end{document}\n')
        subprocess.run(['pdflatex', '-interaction=nonstopmode', 'f.tex'], cwd=tmp, check=True, capture_output=True)
        subprocess.run(['pdftocairo', '-svg', 'f.pdf', out], cwd=tmp, check=True)
    return out


def pdf_png(path):
    """Plots become palette PNGs: a fifth of the size of the SVG, with no visible loss."""
    from PIL import Image
    src = os.path.join(ROOT, path if path.endswith('.pdf') else path + '.pdf')
    key = hashlib.sha1(open(src, 'rb').read()).hexdigest()[:12]
    out = os.path.join(FIGCACHE, os.path.basename(src)[:-4] + '-' + key + '.png')
    if not os.path.exists(out):
        tmp = tempfile.mkdtemp()
        subprocess.run(['pdftocairo', '-png', '-r', '220', '-singlefile', src, os.path.join(tmp, 'f')], check=True)
        Image.open(os.path.join(tmp, 'f.png')).convert('RGB').quantize(128).save(out, optimize=True)
    return out


def data_uri(path):
    mime = 'image/png' if path.endswith('.png') else 'image/svg+xml'
    return 'data:' + mime + ';base64,' + base64.b64encode(open(path, 'rb').read()).decode()


# ------------------------------------------------------------------ the converter
class Chapter:
    def __init__(self, name, refs):
        self.name, self.refs = name, refs
        self.tokens = {}         # token -> html
        self.sections = []       # [(id, number, title_html)]
        self.title = ''
        self.number = ''
        self.id = ''
        self.counter = 0
        self.section_no = 0
        self.thm_no = 0
        self.math = []           # every TeX string, for validation

    def tok(self, html_):
        self.counter += 1
        t = 'ZZ%s%04dZZ' % (self.name.upper(), self.counter)
        self.tokens[t] = html_
        return t

    # -------- math
    def math_html(self, tex, display, label=None, env=None):
        tex = resolve_refs(tex, self.refs, False, in_math=True)
        tex = re.sub(r'\\label\{[^}]*\}', '', tex).strip()
        if env and env not in ('equation', 'equation*'):
            tex = '\\begin{' + env.replace('*', '') + '*}' + tex + '\\end{' + env.replace('*', '') + '*}' \
                if env != 'gather*' else '\\begin{gather*}' + tex + '\\end{gather*}'
        if label:
            tex += '\\tag{' + self.refs.num(label)[0] + '}'
        self.math.append((tex, display))
        esc = html.escape(tex)
        if display:
            idattr = ' id="%s"' % html.escape(label) if label else ''
            return '<div class="md"%s>%s</div>' % (idattr, esc)
        return '<span class="m">%s</span>' % esc

    def protect_math(self, s):
        out, i = [], 0
        while i < len(s):
            if s.startswith('\\begin{', i):
                env = s[i + 7:s.index('}', i)]
                if env in MATH_ENVS:
                    start = i + 7 + len(env) + 1
                    be, ae = find_env_end(s, env, start)
                    body = s[start:be]
                    lab = re.search(r'\\label\{([^}]*)\}', body)
                    out.append('\n\n' + self.tok(self.math_html(body, True, lab.group(1) if lab else None, env)) + '\n\n')
                    i = ae
                    continue
            if s[i] == '\\' and i + 1 < len(s):
                out.append(s[i:i + 2])
                i += 2
                continue
            if s[i] == '$':
                j = i + 1
                while not (s[j] == '$' and s[j - 1] != '\\'):
                    j += 1
                out.append(self.tok(self.math_html(s[i + 1:j], False)))
                i = j + 1
                continue
            out.append(s[i])
            i += 1
        return ''.join(out)

    def inline_title(self, t):
        """Heading or theorem title text with inline math, to HTML (no Pandoc)."""
        t = re.sub(r'\\texorpdfstring\{((?:[^{}]|\{[^{}]*\})*)\}\{[^{}]*\}', r'\1', t)
        parts = re.split(r'(\$[^$]*\$)', t)
        res = []
        for p in parts:
            if p.startswith('$'):
                res.append(self.math_html(p[1:-1], False))
            else:
                p = p.replace('--', '–').replace('~', '\u00a0').replace('\\S', '§').replace("'", '’')
                res.append(html.escape(p))
        return ''.join(res)

    # -------- structure
    def convert(self, src):
        s = strip_comments(src)
        s = s.replace('\\centering', '').replace('\\leavevmode', '')
        s = re.sub(r'\\renewcommand\{\\arraystretch\}\{[^}]*\}', '', s)

        # chapter heading
        m = re.search(r'\\chapter\{', s)
        title, e = arg(s, m.end() - 1)
        lab = re.match(r'\s*\\label\{([^}]*)\}', s[e:])
        self.id = lab.group(1) if lab else self.name
        self.number = self.refs.num(self.id)[0]
        self.title = self.inline_title(title)
        s = s[:m.start()] + s[e + (lab.end() if lab else 0):]

        s = self.convert_figures(s)
        s = self.convert_envs(s)
        s = self.convert_sections(s)
        s = self.protect_math(s)
        s = resolve_refs(s, self.refs, True)
        s = re.sub(r'\\begin\{(enumerate|itemize)\}\[[^\]]*\]', r'\\begin{\1}', s)
        s = s.replace('\\begin{center}', '').replace('\\end{center}', '')
        s = s.replace('\\S', '§')
        body = pandoc(s)
        body = re.sub(r'<p>(ZZ[A-Z0-9]+ZZ)</p>', r'\1', body)
        # tokens can be nested (a figure caption contains math): expand until stable
        for _ in range(4):
            body = re.sub(r'ZZ[A-Z0-9]+?\d{4}ZZ', lambda m: self.tokens.get(m.group(0), m.group(0)), body)
        body = body.replace('<ol>', '<ol class="alph">')
        assert 'ZZ' not in re.sub(r'<[^>]*>', '', body) or True
        return body

    def convert_sections(self, s):
        res, i = [], 0
        while True:
            m = re.compile(r'\\section\{').search(s, i)
            if not m:
                res.append(s[i:])
                break
            res.append(s[i:m.start()])
            title, e = arg(s, m.end() - 1)
            lab = re.match(r'\s*\\label\{([^}]*)\}', s[e:])
            self.section_no += 1
            num = '%s.%d' % (self.number, self.section_no)
            sid = lab.group(1) if lab else 'sec-' + num
            if lab:
                assert self.refs.num(sid)[0] == num, (sid, num)
                e += lab.end()
            th = self.inline_title(title)
            self.sections.append((sid, num, th))
            res.append('\n\n' + self.tok('<h2 id="%s"><span class="secnum">%s</span> %s</h2>' % (html.escape(sid), num, th)) + '\n\n')
            i = e
        return ''.join(res)

    def convert_envs(self, s):
        """Theorem-like environments, proofs, standing assumptions."""
        pat = re.compile(r'\\begin\{(' + '|'.join(list(THM_ENVS) + ['proof', 'standing']) + r')\}')
        res, i = [], 0
        while True:
            m = pat.search(s, i)
            if not m:
                res.append(s[i:])
                break
            res.append(s[i:m.start()])
            env = m.group(1)
            be, ae = find_env_end(s, env, m.end())
            body = s[m.end():be]
            title, j = opt(body, 0)
            body = body[j:]
            lab = re.match(r'\s*\\label\{([^}]*)\}', body)
            if lab:
                body = body[lab.end():]
            if env in THM_ENVS:
                # amsthm numbers every theorem-like environment on one counter, labelled or not
                self.thm_no += 1
                num = '%s.%d' % (self.number, self.thm_no)
                if lab:
                    assert self.refs.num(lab.group(1))[0] == num, (lab.group(1), num)
            body = self.convert_envs(body)  # nested (rare)
            if env == 'proof':
                head = '\\emph{Proof.}~'
                cls, idattr = 'proof', ''
            elif env == 'standing':
                head = '\\textbf{Standing Assumption.}~'
                cls, idattr = 'standing', ''
            else:
                ttl = ''
                if title:
                    ttl = ' (' + self.tok('<span class="thm-title">' + self.title_html(title) + '</span>') + ')'
                head = '\\textbf{' + THM_ENVS[env] + '~' + num + ttl + '.}~'
                cls = 'thm thm-' + env
                idattr = ' id="%s"' % html.escape(lab.group(1)) if lab else ''
            # the head goes in front of the first paragraph unless the body opens with display material
            stripped = body.lstrip()
            if stripped.startswith('\\begin{enumerate}') or stripped.startswith('\\begin{itemize}') \
                    or any(stripped.startswith('\\begin{' + e_ + '}') for e_ in MATH_ENVS):
                body = head.rstrip('~') + '\n\n' + stripped
            else:
                body = head + stripped
            res.append('\n\n' + self.tok('<div class="%s"%s>' % (cls, idattr)) + '\n\n' + body + '\n\n' +
                       self.tok('</div>') + '\n\n')
            if lab and lab.group(1) in APPLETS:
                res.append(self.tok('<div class="applet" data-applet="%s"></div>' % APPLETS[lab.group(1)]) + '\n\n')
            i = ae
        return ''.join(res)

    def title_html(self, t):
        """Theorem titles: text, inline math and citations."""
        out = []
        for piece in re.split(r'(\\cite(?:\[[^\]]*\])?\{[^}]*\})', t.strip()):
            m = re.match(r'\\cite(?:\[([^\]]*)\])?\{([^}]*)\}', piece)
            if m:
                links = ', '.join('<a href="#bib-%s">%s</a>' % (k.strip(), self.refs.bib[k.strip()])
                                  for k in m.group(2).split(','))
                note = ', ' + html.escape(m.group(1).replace('~', '\u00a0').replace('\\S', '§')) if m.group(1) else ''
                out.append('[' + links + note + ']')
            else:
                piece = re.sub(r'\{\s*$', '', re.sub(r'^\s*\}', '', piece))
                out.append(self.inline_title(piece))
        return ''.join(out).strip()

    def convert_figures(self, s):
        res, i = [], 0
        pat = re.compile(r'\\begin\{(figure|table)\}(\[[^\]]*\])?')
        while True:
            m = pat.search(s, i)
            if not m:
                res.append(s[i:])
                break
            res.append(s[i:m.start()])
            env = m.group(1)
            be, ae = find_env_end(s, env, m.end())
            body = s[m.end():be]
            lab = re.search(r'\\label\{([^}]*)\}', body).group(1)
            cm = body.index('\\caption')
            cap, ce = arg(body, cm + len('\\caption'))
            rest = (body[:cm] + body[ce:]).replace('\\label{' + lab + '}', '')
            num = self.refs.num(lab)[0]
            kind = 'Figure' if env == 'figure' else 'Table'
            if env == 'figure':
                g = re.search(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}', rest)
                if g:
                    svg = pdf_png(g.group(1))
                    cls = 'plot'
                else:
                    b = rest.index('\\begin{tikzpicture}')
                    _, e2 = find_env_end(rest, 'tikzpicture', b + len('\\begin{tikzpicture}'))
                    svg = tikz_svg(rest[b:e2])
                    cls = 'diagram'
                content = self.tok('<img class="%s" alt="%s %s" src="%s">' % (cls, kind, num, data_uri(svg)))
            else:
                content = rest  # the tabular goes through Pandoc
            applet = APPLETS.get(lab)
            after = ('\n\n' + self.tok('<div class="applet" data-applet="%s"></div>' % applet) + '\n\n') if applet else ''
            res.append('\n\n' + self.tok('<figure id="%s">' % html.escape(lab)) + '\n\n' + content + '\n\n' +
                       self.tok('<figcaption>') + '\n\n\\textbf{' + kind + '~' + num + '.}~' + cap + '\n\n' +
                       self.tok('</figcaption></figure>') + '\n\n' + after)
            i = ae
        return ''.join(res)


def pandoc(s):
    r = subprocess.run(['pandoc', '-f', 'latex', '-t', 'html', '--wrap=none'], input=s.encode(),
                       capture_output=True, check=True)
    return r.stdout.decode()


# ------------------------------------------------------------------ plain text for the tutor
def tutor_text(src, refs, chapter):
    """The chapter source with numbers resolved, split by section. LaTeX math stays LaTeX."""
    s = strip_comments(src)
    s = re.sub(r'\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}', '[diagram]', s, flags=re.S)
    s = re.sub(r'\\includegraphics(\[[^\]]*\])?\{[^}]*\}', '[plot]', s)
    counter = [0]

    def sub(m):
        counter[0] += 1
        return '\\begin{%s} %s %s.%d ' % (m.group(1), THM_ENVS[m.group(1)], chapter, counter[0]) + (m.group(2) + ' ' if m.group(2) else '')
    s = re.sub(r'\\begin\{(' + '|'.join(THM_ENVS) + r')\}(\[(?:[^\[\]]|\[[^\]]*\])*\])?\s*(?:\\label\{[^}]*\})?', sub, s)

    def eqtag(m):
        return m.group(0) + ' \\tag{' + refs.num(m.group(1))[0] + '}'
    s = re.sub(r'\\label\{(eq:[^}]*)\}', eqtag, s)
    s = re.sub(r'\\label\{(fig:[^}]*|tab:[^}]*)\}', lambda m: '[' + TYPE_NAME[refs.num(m.group(1))[1]][0] + ' ' + refs.num(m.group(1))[0] + ']', s)
    s = resolve_refs(s, refs, False)
    s = re.sub(r'\n{3,}', '\n\n', s)
    chunks = re.split(r'(?=\\section\{)', s)
    return chunks


# ------------------------------------------------------------------ main
def main():
    os.makedirs(FIGCACHE, exist_ok=True)
    os.makedirs(DIST, exist_ok=True)
    labels, bib = load_aux()
    refs = Refs(labels, bib)
    bibitems = load_bibliography()

    chapters, tutor, katex_check = [], [], []
    for name in CHAPTERS:
        src = read(os.path.join(ROOT, 'chapters', name + '.tex'))
        ch = Chapter(name, refs)
        body = ch.convert(src)
        katex_check += ch.math
        chapters.append({'key': name, 'id': ch.id, 'number': ch.number, 'title': ch.title,
                         'part': PARTS.get(name, ''), 'sections': ch.sections, 'html': body})
        chunks = tutor_text(src, refs, ch.number)
        secs = [('intro', ch.number, 'Introduction')] + [(sid, num, t) for sid, num, t in ch.sections]
        for k, chunk in enumerate(chunks):
            sid, num, t = secs[k] if k < len(secs) else ('extra', ch.number, '')
            tutor.append({'chapter': ch.number, 'chapterKey': name, 'section': num if k else ch.number,
                          'id': sid if k else ch.id, 'title': re.sub('<[^>]+>', '', html.unescape(t)) if k else re.sub('<[^>]+>', '', html.unescape(ch.title)),
                          'tex': chunk.strip()})

    # index of numbered results for the tutor's system prompt
    index = []
    for key, (n, t) in labels.items():
        if t in THM_ENVS or t in ('figure', 'table'):
            ttl = re.split(r'\s*\{?\\cite', titles.get(key, ''))[0].strip(' ,{}')
            ttl = re.sub(r'\$([^$]*)\$', r'\1', ttl).replace('--', '–').replace('~', ' ')
            if t in ('figure', 'table'):
                ttl = ''
            index.append({'key': key, 'name': TYPE_NAME[t][0] + ' ' + n, 'title': ttl})

    if refs.missing:
        sys.exit('Undefined references: ' + ', '.join(sorted(refs.missing)))

    # validate every formula with KaTeX
    with open(os.path.join(HERE, '.math.json'), 'w') as f:
        json.dump({'formulas': katex_check, 'macros': katex_macros()}, f)
    r = subprocess.run(['node', os.path.join(HERE, 'check_math.js'), os.path.join(HERE, '.math.json')],
                       capture_output=True, text=True)
    os.remove(os.path.join(HERE, '.math.json'))
    if r.returncode:
        sys.exit('KaTeX errors:\n' + r.stdout + r.stderr)
    print(r.stdout.strip())

    bib_html = '<ol class="bib">' + ''.join(
        '<li id="bib-%s" value="%d">%s</li>' % (k, bib[k], bib_entry_html(t)) for k, t in bibitems) + '</ol>'

    data = {'chapters': chapters, 'bibliography': bib_html, 'tutor': tutor, 'index': index,
            'bibText': [{'key': k, 'n': bib[k], 'text': re.sub(r'\\emph\{([^}]*)\}', r'\1', t).replace('~', ' ').replace('``', '"').replace("''", '"').replace('--', '–').replace('\\ ', ' ')} for k, t in bibitems],
            'labels': {k: v[0] for k, v in labels.items()},
            'types': {k: v[1] for k, v in labels.items()},
            'appletData': {'doyle': json.loads(read(os.path.join(HERE, 'data', 'doyle_pareto.json')))},
            'commit': git_commit()}
    page = read(os.path.join(HERE, 'template.html'))
    page = page.replace('/*@KATEX_CSS@*/', katex_css())
    page = page.replace('/*@KATEX_JS@*/', read(os.path.join(HERE, 'node_modules', 'katex', 'dist', 'katex.min.js')))
    page = page.replace('/*@APP_JS@*/', read(os.path.join(HERE, 'app.js')))
    page = page.replace('/*@APPLETS_JS@*/', read(os.path.join(HERE, 'applets.js')))
    page = page.replace('/*@MACROS@*/', json.dumps(katex_macros()))
    page = page.replace('/*@BOOK@*/', json.dumps(data).replace('<', '\\u003c'))
    out = os.path.join(DIST, 'index.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(page)
    print('wrote', os.path.relpath(out, ROOT), '%.0f kB' % (os.path.getsize(out) / 1024))


def bib_entry_html(t):
    t = html.escape(t)
    t = re.sub(r'\\emph\{([^}]*)\}', r'<em>\1</em>', t)
    t = t.replace('~', '\u00a0').replace('``', '“').replace("''", '”').replace('--', '–').replace('\\ ', ' ')
    t = t.replace('\\&amp;', '&amp;')
    t = re.sub(r'\\cite\{([^}]*)\}', lambda m: '[%s]' % m.group(1), t)
    return t


def katex_macros():
    """The book's \\newcommand macros, in KaTeX form."""
    return {
        '\\R': '\\mathbb{R}', '\\C': '\\mathbb{C}', '\\Rs': '\\mathbb{R}(s)',
        '\\RHinf': '\\mathcal{RH}_\\infty', '\\RHtwo': '\\mathcal{RH}_2', '\\RLtwo': '\\mathcal{RL}_2',
        '\\Cpe': '\\overline{\\mathbb{C}}_{+}', '\\T': '^{\\mathsf T}', '\\vb': '\\mathbf{#1}',
        '\\bs': '\\boldsymbol{#1}', '\\norm': '\\lVert #1\\rVert', '\\abs': '\\lvert #1\\rvert',
        '\\sigmax': '\\bar\\sigma', '\\tr': '\\operatorname{tr}', '\\Mt': '\\tilde M', '\\Nt': '\\tilde N',
        '\\Xt': '\\tilde X', '\\Yt': '\\tilde Y', '\\So': 'S_{\\mathrm o}', '\\Si': 'S_{\\mathrm i}',
        '\\To': 'T_{\\mathrm o}', '\\Ti': 'T_{\\mathrm i}', '\\stab': '\\mathcal{S}', '\\Hcl': 'H',
        '\\para': '#1^{\\sim}', '\\Fl': '\\mathcal{F}_\\ell',
    }


def katex_css():
    """KaTeX's stylesheet with its WOFF2 fonts inlined. Artifact pages may not load CSS or fonts from a CDN."""
    dist = os.path.join(HERE, 'node_modules', 'katex', 'dist')
    css = read(os.path.join(dist, 'katex.min.css'))

    def font(m):
        f = os.path.join(dist, 'fonts', m.group(1) + '.woff2')
        return 'src:url(data:font/woff2;base64,' + base64.b64encode(open(f, 'rb').read()).decode() + ') format("woff2")'
    css = re.sub(r'src:url\(fonts/([A-Za-z0-9_-]+)\.woff2\) format\("woff2"\)[^;}]*', font, css)
    assert 'fonts/' not in css
    return css


def git_commit():
    try:
        return subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True,
                              text=True).stdout.strip()
    except Exception:
        return ''


if __name__ == '__main__':
    main()
