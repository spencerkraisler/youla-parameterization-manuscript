// Applets for the interactive edition. Each applet is placed after the figure it extends.
// The numerical core (YN) runs in the browser and in Node, where test_applets.js checks it
// against the numbers printed in the book and the Python scripts in code/.

const YN = (() => {
  // ---------------------------------------------------------------- complex numbers [re, im]
  const cadd = (a, b) => [a[0] + b[0], a[1] + b[1]];
  const csub = (a, b) => [a[0] - b[0], a[1] - b[1]];
  const cmul = (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]];
  const cdiv = (a, b) => { const d = b[0] * b[0] + b[1] * b[1]; return [(a[0] * b[0] + a[1] * b[1]) / d, (a[1] * b[0] - a[0] * b[1]) / d]; };
  const cabs = (a) => Math.hypot(a[0], a[1]);

  // ---------------------------------------------------------------- real polynomials, highest power first
  const trim = (p) => { let i = 0; while (i < p.length - 1 && Math.abs(p[i]) < 1e-300) i++; return p.slice(i); };
  const padd = (p, q) => {
    const n = Math.max(p.length, q.length), r = new Array(n).fill(0);
    p.forEach((c, i) => { r[n - p.length + i] += c; }); q.forEach((c, i) => { r[n - q.length + i] += c; });
    return trim(r);
  };
  const pscale = (p, k) => p.map((c) => c * k);
  const pmul = (p, q) => { const r = new Array(p.length + q.length - 1).fill(0); p.forEach((a, i) => q.forEach((b, j) => { r[i + j] += a * b; })); return r; };
  const pval = (p, s) => p.reduce((acc, c) => cadd(cmul(acc, s), [c, 0]), [0, 0]);
  const rval = (num, den, s) => cdiv(pval(num, s), pval(den, s));

  // Roots by the Aberth–Ehrlich iteration. Degree is at most about 8 here.
  function roots(p) {
    p = trim(p);
    const n = p.length - 1;
    if (n < 1) return [];
    const a = p.map((c) => c / p[0]);
    const dp = a.slice(0, n).map((c, i) => c * (n - i));
    const R = 1 + Math.max(...a.slice(1).map(Math.abs));
    let z = Array.from({ length: n }, (_, k) => [R * Math.cos(2 * Math.PI * k / n + 0.4), R * Math.sin(2 * Math.PI * k / n + 0.4)]);
    for (let it = 0; it < 500; it++) {
      let moved = 0;
      z = z.map((zk, k) => {
        const ratio = cdiv(pval(a, zk), pval(dp, zk));
        let sum = [0, 0];
        z.forEach((zj, j) => { if (j !== k) sum = cadd(sum, cdiv([1, 0], csub(zk, zj))); });
        const w = cdiv(ratio, csub([1, 0], cmul(ratio, sum)));
        moved = Math.max(moved, cabs(w) / (1 + cabs(zk)));
        return csub(zk, w);
      });
      if (moved < 1e-15) break;
    }
    return z;
  }
  const maxRe = (p) => Math.max(...roots(p).map((r) => r[0]));

  // Remove common roots of num and den (tolerance tol). Returns the reduced denominator roots.
  function reducedPoles(num, den, tol = 1e-6) {
    const zs = roots(num), ps = roots(den), used = new Array(zs.length).fill(false);
    return ps.filter((p) => {
      for (let i = 0; i < zs.length; i++) {
        if (!used[i] && cabs(csub(zs[i], p)) < tol * (1 + cabs(p))) { used[i] = true; return false; }
      }
      return true;
    });
  }

  // C adj(sI - A) B + D det(sI - A) for a 2x2 A. Returns { num, den }.
  function ss2tf2(A, B, C, D) {
    const den = [1, -(A[0][0] + A[1][1]), A[0][0] * A[1][1] - A[0][1] * A[1][0]];
    const s1 = C[0] * B[0] + C[1] * B[1];
    const s0 = -A[1][1] * C[0] * B[0] + A[0][1] * C[0] * B[1] + A[1][0] * C[1] * B[0] - A[0][0] * C[1] * B[1];
    return { num: padd([s1, s0], pscale(den, D)), den };
  }

  const logspace = (a, b, n) => Array.from({ length: n }, (_, i) => Math.pow(10, a + (b - a) * i / (n - 1)));

  // Peak of |G(jw)| over w > 0: a log grid, then golden-section refinement around the best point.
  function hinf(G, lo = -4, hi = 4, n = 800) {
    const w = logspace(lo, hi, n);
    let best = 0, bi = 0;
    w.forEach((x, i) => { const v = cabs(G(x)); if (v > best) { best = v; bi = i; } });
    let a = Math.log10(w[Math.max(bi - 1, 0)]), b = Math.log10(w[Math.min(bi + 1, n - 1)]);
    const g = (Math.sqrt(5) - 1) / 2, f = (t) => cabs(G(Math.pow(10, t)));
    for (let it = 0; it < 60; it++) {
      const c = b - g * (b - a), d = a + g * (b - a);
      if (f(c) > f(d)) b = d; else a = c;
    }
    return Math.max(best, f((a + b) / 2));
  }

  // ---------------------------------------------------------------- small dense linear algebra
  function solve(Am, b) { // Gaussian elimination with partial pivoting
    const n = b.length, M = Am.map((r, i) => [...r, b[i]]);
    for (let c = 0; c < n; c++) {
      let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      [M[c], M[p]] = [M[p], M[c]];
      for (let r = c + 1; r < n; r++) { const f = M[r][c] / M[c][c]; for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k]; }
    }
    const x = new Array(n).fill(0);
    for (let r = n - 1; r >= 0; r--) { let s = M[r][n]; for (let k = r + 1; k < n; k++) s -= M[r][k] * x[k]; x[r] = s / M[r][r]; }
    return x;
  }
  // Solve A X + X A^T + Q = 0 by vectorization. Small n only.
  function lyap(A, Q) {
    const n = A.length, N = n * n, K = Array.from({ length: N }, () => new Array(N).fill(0));
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const row = i * n + j;
      for (let k = 0; k < n; k++) { K[row][k * n + j] += A[i][k]; K[row][i * n + k] += A[j][k]; }
    }
    const x = solve(K, Q.flat().map((v) => -v));
    return Array.from({ length: n }, (_, i) => x.slice(i * n, i * n + n));
  }
  const matmul = (A, B) => A.map((r) => B[0].map((_, j) => r.reduce((s, v, k) => s + v * B[k][j], 0)));
  const transpose = (A) => A[0].map((_, j) => A.map((r) => r[j]));
  const trace = (A) => A.reduce((s, r, i) => s + r[i], 0);

  // ---------------------------------------------------------------- Doyle's example (Example 10.1)
  // A = [1 1; 0 1], B = [0; 1], C = [1 0], Q = W = q 11^T, R = V = 1.
  // Pi = f[2 1; 1 1], Sigma = f[1 1; 1 2], F = f[1 1], L = f[1; 1], f = 2 + sqrt(4 + q).
  function doyle(q) {
    const f = 2 + Math.sqrt(4 + q);
    const A = [[1, 1], [0, 1]], B = [0, 1], C = [1, 0], F = [f, f], L = [f, f];
    const AF = [[1, 1], [-f, 1 - f]], AL = [[1 - f, 1], [-f, 1]];
    const trQS = 5 * q * f, trPLL = 5 * f * f * f;
    // Factors of Theorem 5.x (state-space double Bezout).
    const N = ss2tf2(AF, B, C, 0), Mf = ss2tf2(AF, B, F.map((v) => -v), 1);
    const X = ss2tf2(AL, L, F, 0), Y = ss2tf2(AL, B, F, 1);
    const Nt = ss2tf2(AL, B, C, 0), Mt = ss2tf2(AL, L, C.map((v) => -v), 1);
    return { q, f, A, B, C, F, L, AF, AL, trQS, trPLL, Jstar: trQS + trPLL, N, M: Mf, X, Y, Nt, Mt, P: { num: [1], den: [1, -2, 1] } };
  }

  // Theta(s) = g/(s + a). The controller K_Theta = (X + Theta Mt)/(Y - Theta Nt); dL cancels.
  function doyleLoop(D, g, a) {
    const sa = [1, a];
    const numK = padd(pmul(D.X.num, sa), pscale(D.Mt.num, g));
    const denK = padd(pmul(D.Y.num, sa), pscale(D.Nt.num, -g));
    const charPoly = (k) => padd(pmul(denK, D.P.den), pscale(pmul(numK, D.P.num), k));
    const Theta = (s) => (g === 0 ? [0, 0] : cdiv([g, 0], cadd(s, [a, 0])));
    const at = (w) => {
      const s = [0, w];
      const M = rval(D.M.num, D.M.den, s), Y = rval(D.Y.num, D.Y.den, s), Nt = rval(D.Nt.num, D.Nt.den, s);
      const Yth = csub(Y, cmul(Theta(s), Nt));
      const Si = cmul(M, Yth);
      return { M, Y: Yth, Si, Ti: csub([1, 0], Si) };
    };
    const stable = (k) => maxRe(charPoly(k)) < -1e-9;
    function margins() {
      let lo = 0, hi = 1;
      for (let i = 0; i < 50; i++) { const m = (lo + hi) / 2; if (stable(m)) hi = m; else lo = m; }
      const kmin = hi;
      lo = 1; hi = 1e4;
      if (stable(hi)) return [kmin, Infinity];
      for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if (stable(m)) lo = m; else hi = m; }
      return [kmin, lo];
    }
    return { numK, denK, charPoly, at, stable, margins, peakTi: () => hinf((w) => at(w).Ti), peakY: () => hinf((w) => at(w).Y), poles: () => roots(charPoly(1)) };
  }

  // Direct closed-loop LQG cost by a Lyapunov equation, for Theta(s) = g/(s + a).
  // States (x, xhat, xtheta); u = -F xhat - g xtheta; the innovation is y + n - C xhat.
  function doyleCostLyap(D, g, a) {
    const { A, B, C, F, L, q } = D, f = D.f;
    const n = 5, Acl = Array.from({ length: n }, () => new Array(n).fill(0));
    for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) {
      Acl[i][j] = A[i][j];
      Acl[i][2 + j] = -B[i] * F[j];
      Acl[2 + i][j] = L[i] * C[j];
      Acl[2 + i][2 + j] = A[i][j] - B[i] * F[j] - L[i] * C[j];
    }
    for (let i = 0; i < 2; i++) { Acl[i][4] = -B[i] * g; Acl[2 + i][4] = -B[i] * g; Acl[4][i] = C[i]; Acl[4][2 + i] = -C[i]; }
    Acl[4][4] = -a;
    const ws = Math.sqrt(q / 2);
    const Bw = [[ws, ws, 0], [ws, ws, 0], [0, 0, L[0]], [0, 0, L[1]], [0, 0, 1]];
    const Cz = [[ws, ws, 0, 0, 0], [ws, ws, 0, 0, 0], [0, 0, -F[0], -F[1], -g]];
    const Pg = lyap(Acl, matmul(Bw, transpose(Bw)));
    return trace(matmul(matmul(Cz, Pg), transpose(Cz)));
  }

  // ---------------------------------------------------------------- Example 7.x: H2 model matching
  // P(s) = (z - s)/(z + s), T_d(s) = 1/(s + 1), Theta(s) = c/(s + b).
  // Gamma = (z+s)/((z-s)(s+1)) = ((z-1)/(z+1))/(s+1) + (2z/(z+1))/(z-s).
  function projection(z, c, b) {
    const gp = (z - 1) / (z + 1);
    const minus2 = 2 * z / ((z + 1) * (z + 1));           // ||[Gamma]_-||^2
    const dist2 = gp * gp / 2 - 2 * gp * c / (1 + b) + c * c / (2 * b); // ||[Gamma]_+ - Theta||^2
    const E = (w) => {
      const s = [0, w];
      const P = cdiv([z - 0, -w], [z, w]);
      return csub(cdiv([1, 0], cadd(s, [1, 0])), cmul(P, cdiv([c, 0], cadd(s, [b, 0]))));
    };
    // (1/pi) int_0^inf |E(jw)|^2 dw with w = tan(t), Simpson's rule
    const n = 4000, h = (Math.PI / 2) / n;
    let sum = 0;
    for (let i = 0; i <= n; i++) {
      const t = i * h, wt = i === 0 || i === n ? 1 : i % 2 ? 4 : 2;
      // at w = infinity, |E|^2 (1 + w^2) tends to (1 + c)^2, since P(infinity) = -1
      if (i === n) { sum += wt * (1 + c) * (1 + c); continue; }
      const w = Math.tan(t), e = cabs(E(w));
      sum += wt * e * e * (1 + w * w);
    }
    const direct = sum * h / 3 / Math.PI;
    return { gp, minus2, dist2, total: minus2 + dist2, direct, E };
  }

  // ---------------------------------------------------------------- Example 3.1: hidden instability
  // P(s) = 1/(s - 1), K(s) = k (s - zc)/(s + 1).
  function hidden(k, zc) {
    const nP = [1], dP = [1, -1], nK = [k, -k * zc], dK = [1, 1];
    const den = padd(pmul(dP, dK), pmul(nP, nK));            // the characteristic polynomial
    const maps = {
      'S(s)': [pmul(dP, dK), den], 'T(s)': [pmul(nP, nK), den],
      'K(s)S(s)': [pmul(nK, dP), den], 'P(s)S(s)': [pmul(nP, dK), den],
    };
    const out = {};
    for (const key in maps) {
      const [nu, de] = maps[key];
      const poles = reducedPoles(nu, de, 1e-7);
      out[key] = { num: nu, den: de, poles, stable: poles.every((p) => p[0] < -1e-9) };
    }
    return { maps: out, charPoly: den, loopPoles: roots(den) };
  }
  // Simulate y(t) for a step r (size r0) and a step d (size d0), by RK4 on the loop state.
  function hiddenSim(k, zc, r0, d0, T = 6, n = 600) {
    const h = T / n;
    const rhs = ([x, xk]) => {
      const e = r0 - x;
      const u = k * e + k * (-1 - zc) * xk;
      return [x + u + d0, -xk + e];
    };
    let st = [0, 0];
    const t = [0], y = [0];
    for (let i = 0; i < n; i++) {
      const k1 = rhs(st), k2 = rhs(st.map((v, j) => v + h / 2 * k1[j])), k3 = rhs(st.map((v, j) => v + h / 2 * k2[j])), k4 = rhs(st.map((v, j) => v + h * k3[j]));
      st = st.map((v, j) => v + h / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]));
      t.push((i + 1) * h); y.push(st[0]);
    }
    return { t, y };
  }

  return { cabs, roots, maxRe, reducedPoles, ss2tf2, hinf, lyap, logspace, rval, doyle, doyleLoop, doyleCostLyap, projection, hidden, hiddenSim, padd, pmul };
})();

if (typeof module !== 'undefined') module.exports = YN;

// ====================================================================== browser part
if (typeof window !== 'undefined') (() => {
  const C0 = '#1f77b4', C1 = '#ff7f0e', C2 = '#2ca02c', C3 = '#d62728', K = 'currentColor';
  const el = (tag, attrs = {}, kids = []) => {
    const e = document.createElement(tag);
    for (const k in attrs) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    kids.forEach((c) => e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c));
    return e;
  };
  const tex = (s, display = false) => {
    const span = el('span');
    if (window.katex) window.katex.render(s, span, { displayMode: display, throwOnError: false, macros: { ...window.BOOK_MACROS } });
    else span.textContent = s;
    return span;
  };
  const R = (key) => (window.BOOK_LABELS || {})[key] || '?';   // printed numbers, from the LaTeX build
  const fmt = (x, d = 3) => (Math.abs(x) >= 1e4 || (Math.abs(x) < 1e-3 && x !== 0) ? x.toExponential(2) : x.toFixed(d));

  // ---------------------------------------------------------------- SVG plot with the grid on
  const SVGNS = 'http://www.w3.org/2000/svg';
  const sv = (tag, attrs) => { const e = document.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
  function niceTicks(lo, hi, n = 5) {
    const step0 = (hi - lo) / n, mag = Math.pow(10, Math.floor(Math.log10(step0))), r = step0 / mag;
    const step = (r < 1.5 ? 1 : r < 3 ? 2 : r < 7 ? 5 : 10) * mag, t = [];
    for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9 * step; v += step) t.push(+v.toPrecision(12));
    return t;
  }
  // Plots are drawn at their real pixel width and redrawn when the width changes.
  const plotObserver = typeof ResizeObserver !== 'undefined' ? new ResizeObserver((entries) => {
    entries.forEach((e) => { const h = e.target; if (h._plot && Math.abs(h.clientWidth - h._plotW) > 4) plot(h, h._plot); });
  }) : null;
  const SUP = { '-': '⁻', 0: '⁰', 1: '¹', 2: '²', 3: '³', 4: '⁴', 5: '⁵', 6: '⁶', 7: '⁷', 8: '⁸', 9: '⁹' };
  function plot(host, o) {
    if (!host._plot && plotObserver) plotObserver.observe(host);
    host._plot = o; host._plotW = host.clientWidth;
    const W = Math.max(280, host.clientWidth || 640), narrow = W < 420;
    const H = Math.round(Math.min(o.height || 260, Math.max(200, W * 0.62))), m = { l: narrow ? 44 : 54, r: 10, t: 12, b: 38 };
    const fx = o.xlog ? Math.log10 : (v) => v, fy = o.ylog ? Math.log10 : (v) => v;
    let [x0, x1] = o.xlim, [y0, y1] = o.ylim;
    const X = (v) => m.l + (fx(v) - fx(x0)) / (fx(x1) - fx(x0)) * (W - m.l - m.r);
    const Y = (v) => H - m.b - (fy(v) - fy(y0)) / (fy(y1) - fy(y0)) * (H - m.t - m.b);
    const svg = sv('svg', { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: 'plot-svg', role: 'img' });
    const grid = sv('g', { class: 'grid' }), axes = sv('g', { class: 'axes' });
    const ticks = (log, a, b) => {
      if (!log) return { major: niceTicks(a, b), minor: [] };
      const major = [], minor = [];
      for (let e = Math.floor(Math.log10(a)); e <= Math.ceil(Math.log10(b)); e++) {
        if (Math.pow(10, e) >= a * 0.999 && Math.pow(10, e) <= b * 1.001) major.push(Math.pow(10, e));
        for (let k = 2; k < 10; k++) { const v = k * Math.pow(10, e); if (v > a && v < b) minor.push(v); }
      }
      return { major, minor };
    };
    const lab = (v, log) => (log ? (Math.abs(Math.log10(v)) < 3 ? String(+v.toPrecision(3)) : '10' + String(Math.round(Math.log10(v))).split('').map((c) => SUP[c]).join('')) : String(+v.toPrecision(4)));
    const tx = ticks(o.xlog, x0, x1), ty = ticks(o.ylog, y0, y1);
    tx.minor.forEach((v) => grid.appendChild(sv('line', { x1: X(v), x2: X(v), y1: m.t, y2: H - m.b, class: 'minor' })));
    ty.minor.forEach((v) => grid.appendChild(sv('line', { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), class: 'minor' })));
    tx.major.forEach((v, i) => {
      grid.appendChild(sv('line', { x1: X(v), x2: X(v), y1: m.t, y2: H - m.b }));
      if (narrow && tx.major.length > 6 && i % 2) return;
      const t = sv('text', { x: X(v), y: H - m.b + 16, 'text-anchor': 'middle' }); t.textContent = lab(v, o.xlog); axes.appendChild(t);
    });
    ty.major.forEach((v) => {
      grid.appendChild(sv('line', { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }));
      const t = sv('text', { x: m.l - 6, y: Y(v) + 4, 'text-anchor': 'end' }); t.textContent = lab(v, o.ylog); axes.appendChild(t);
    });
    axes.appendChild(sv('rect', { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, class: 'frame' }));
    if (o.xlabel) { const t = sv('text', { x: (W + m.l) / 2, y: H - 6, 'text-anchor': 'middle', class: 'axlabel' }); t.textContent = o.xlabel; axes.appendChild(t); }
    if (o.ylabel) { const t = sv('text', { x: 14, y: (H - m.b + m.t) / 2, 'text-anchor': 'middle', transform: `rotate(-90 14 ${(H - m.b + m.t) / 2})`, class: 'axlabel' }); t.textContent = o.ylabel; axes.appendChild(t); }
    svg.appendChild(grid);
    const clip = sv('clipPath', { id: 'c' + Math.random().toString(36).slice(2) });
    clip.appendChild(sv('rect', { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b }));
    svg.appendChild(clip);
    const body = sv('g', { 'clip-path': `url(#${clip.id})` });
    (o.hlines || []).forEach((h) => body.appendChild(sv('line', { x1: m.l, x2: W - m.r, y1: Y(h.y), y2: Y(h.y), stroke: h.color || K, 'stroke-dasharray': h.dash || '', 'stroke-width': 1 })));
    (o.vlines || []).forEach((h) => body.appendChild(sv('line', { y1: m.t, y2: H - m.b, x1: X(h.x), x2: X(h.x), stroke: h.color || K, 'stroke-dasharray': h.dash || '', 'stroke-width': 1 })));
    (o.series || []).forEach((s) => {
      if (s.points) {
        s.x.forEach((xv, i) => { if (isFinite(s.y[i])) body.appendChild(sv('circle', { cx: X(xv), cy: Y(s.y[i]), r: s.r || 3.5, fill: s.color })); });
        return;
      }
      let d = '', pen = false;
      s.x.forEach((xv, i) => {
        const yv = s.y[i], ok = isFinite(yv) && (!o.ylog || yv > 0);
        if (!ok) { pen = false; return; }
        const yy = Math.max(-1e4, Math.min(1e4, Y(yv)));
        d += (pen ? 'L' : 'M') + X(xv).toFixed(1) + ' ' + yy.toFixed(1); pen = true;
      });
      body.appendChild(sv('path', { d, fill: 'none', stroke: s.color, 'stroke-width': s.width || 1.8, 'stroke-dasharray': s.dash || '' }));
    });
    svg.appendChild(body); svg.appendChild(axes);
    host.replaceChildren(svg);
    if (o.legendOff) return;
    const leg = (o.series || []).filter((s) => s.label);
    if (leg.length) {
      const L = el('div', { class: 'legend' });
      leg.forEach((s) => L.appendChild(el('span', {}, [el('i', { style: `background:${s.color}` }), s.labelNode || s.label])));
      host.appendChild(L);
    }
  }

  // ---------------------------------------------------------------- controls
  function slider(label, { min, max, step, value, log = false, digits = 2 }, onInput) {
    const toS = (v) => (log ? Math.log10(v) : v), fromS = (s) => (log ? Math.pow(10, s) : s);
    const inp = el('input', { type: 'range', min: toS(min), max: toS(max), step: log ? (toS(max) - toS(min)) / 400 : step, value: toS(value) });
    const out = el('output');
    const wrap = el('label', { class: 'ctl' }, [el('span', { class: 'ctl-name' }, [typeof label === 'string' ? label : label]), inp, out]);
    // log sliders snap to two significant digits, and hold an exact value set from code until moved
    let exact = value;
    const get = () => {
      if (exact !== null) return exact;
      let v = fromS(+inp.value);
      v = log ? +v.toPrecision(2) : Math.round(v / step) * step;
      return +v.toFixed(10);
    };
    const show = () => { out.textContent = fmt(get(), digits); };
    inp.addEventListener('input', () => { exact = null; show(); onInput(); });
    show();
    return { node: wrap, get, set: (v) => { exact = v; inp.value = toS(v); show(); } };
  }
  const readout = () => el('div', { class: 'readout' });
  const row = (k, v, cls = '') => el('div', { class: 'ro-row ' + cls }, [el('span', { class: 'ro-k' }, [k]), el('span', { class: 'ro-v' }, [v])]);
  const shell = (host, title, intro) => {
    host.replaceChildren();
    host.appendChild(el('div', { class: 'applet-head' }, [el('span', { class: 'applet-tag', text: 'Try it' }), el('span', { class: 'applet-title' }, [title])]));
    if (intro) host.appendChild(el('p', { class: 'applet-intro' }, intro));
    const ctls = el('div', { class: 'ctls' }); host.appendChild(ctls);
    return ctls;
  };

  // ---------------------------------------------------------------- Example 3.1: hidden instability
  function hiddenApplet(host) {
    const ctls = shell(host, 'Cancel the unstable pole', [
      'The plant is ', tex('P(s)=1/(s-1)'), '. The controller is ', tex('K(s)=k\\,(s-z_c)/(s+1)'),
      '. Example ' + R('ex:cancel') + ' is ', tex('k=1'), ', ', tex('z_c=1'), '. Move ', tex('z_c'), ' off 1, or find a pair that stabilizes. Each map below is reduced to lowest terms before its poles are listed.']);
    const kS = slider(tex('k'), { min: 0.1, max: 6, step: 0.05, value: 1 }, upd);
    const zS = slider(tex('z_c'), { min: -3, max: 3, step: 0.01, value: 1 }, upd);
    ctls.append(kS.node, zS.node);
    const verdict = el('div', { class: 'verdict' }), table = el('div', { class: 'gang' });
    const p1 = el('div', { class: 'plot' }), p2 = el('div', { class: 'plot' });
    host.append(verdict, table, el('div', { class: 'plots2' }, [p1, p2]));
    function upd() {
      const k = kS.get(), zc = zS.get(), H = YN.hidden(k, zc);
      table.replaceChildren();
      for (const name in H.maps) {
        const m = H.maps[name];
        const poles = m.poles.map((p) => (Math.abs(p[1]) < 1e-9 ? fmt(p[0], 3) : fmt(p[0], 3) + (p[1] > 0 ? ' + ' : ' − ') + fmt(Math.abs(p[1]), 3) + 'j'));
        table.appendChild(el('div', { class: 'gang-cell ' + (m.stable ? 'ok' : 'bad') }, [
          el('div', { class: 'gang-name' }, [tex(name)]), el('div', { class: 'gang-poles', text: 'poles: ' + (poles.join(', ') || 'none') }),
          el('div', { class: 'badge', text: m.stable ? 'stable' : 'unstable' })]));
      }
      const all = Object.values(H.maps).every((m) => m.stable), Tst = H.maps['T(s)'].stable;
      verdict.className = 'verdict ' + (all ? 'ok' : 'bad');
      verdict.textContent = all ? 'Internally stable: every block of H(s) is stable.'
        : Tst ? 'Not internally stable, although T(s) looks fine. The unstable mode is hidden from the reference.'
          : 'Not internally stable. Here the instability shows up in T(s) as well.';
      const a = YN.hiddenSim(k, zc, 1, 0), b = YN.hiddenSim(k, zc, 0, 0.01);
      const lim = (y) => { const M = Math.max(...y.map(Math.abs)); return M > 3 ? [-3, 3] : [Math.min(0, ...y) - 0.05, Math.max(...y) * 1.1 + 0.05]; };
      plot(p1, { xlim: [0, 6], ylim: lim(a.y), xlabel: 't (s)', ylabel: '𝐲(t)', height: 220, series: [{ x: a.t, y: a.y, color: C0, label: 1, labelNode: el('span', {}, ['unit step in ', tex('\\vb r')]) }] });
      plot(p2, { xlim: [0, 6], ylim: lim(b.y), xlabel: 't (s)', ylabel: '𝐲(t)', height: 220, series: [{ x: b.t, y: b.y, color: C3, label: 1, labelNode: el('span', {}, ['step of size 0.01 in ', tex('\\vb d')]) }] });
    }
    upd();
  }

  // ---------------------------------------------------------------- Example 7.x: the H2 projection
  function projectionApplet(host) {
    const ctls = shell(host, 'Project onto the stable part', [
      'Example ' + R('ex:h2-nmp') + ' with a movable zero: ', tex('P(s)=(z-s)/(z+s)'), ', ', tex('T_d(s)=1/(s+1)'), ', and the parameter ',
      tex('\\Theta(s)=c/(s+b)'), '. The error splits as ', tex('\\norm{T_d-P\\Theta}_2^2=\\norm{[\\Gamma]_-}_2^2+\\norm{[\\Gamma]_+-\\Theta}_2^2'),
      '. The right triangle is drawn to scale.']);
    const zS = slider(tex('z'), { min: 1.1, max: 20, value: 2, log: true }, upd);
    const cS = slider(tex('c'), { min: -1, max: 2, step: 0.01, value: 0.6 }, upd);
    const bS = slider(tex('b'), { min: 0.05, max: 20, value: 3, log: true }, upd);
    const btn = el('button', { class: 'btn', text: 'Set Θ = [Γ]₊' });
    btn.addEventListener('click', () => { const z = zS.get(); cS.set((z - 1) / (z + 1)); bS.set(1); upd(); });
    ctls.append(zS.node, cS.node, bS.node, btn);
    const ro = readout(), tri = el('div', { class: 'tri' }), fp = el('div', { class: 'plot' });
    host.append(el('div', { class: 'plots2' }, [tri, ro]), fp);
    function upd() {
      const z = zS.get(), c = cS.get(), b = bS.get(), r = YN.projection(z, c, b);
      ro.replaceChildren(
        row(tex('[\\Gamma]_+(s)'), tex(`\\tfrac{${fmt(r.gp, 4)}}{s+1}`)),
        row(tex('\\norm{[\\Gamma]_-}_2^2'), fmt(r.minus2, 5)),
        row(tex('\\norm{[\\Gamma]_+-\\Theta}_2^2'), fmt(r.dist2, 5)),
        row('sum of the two', fmt(r.total, 5), 'strong'),
        row(tex('\\norm{T_d-P\\Theta}_2^2') , fmt(r.direct, 5) + ' (direct integral)', 'strong'),
        row(tex('\\norm{T_d}_2^2'), fmt(0.5, 5)));
      // triangle to scale: legs ||[Gamma]_-|| (vertical) and ||[Gamma]_+ - Theta|| (horizontal)
      const a = Math.sqrt(r.minus2), d = Math.sqrt(Math.max(r.dist2, 0)), W = 300, H = 200, sc = Math.min(150 / Math.max(a, 1e-6), 220 / Math.max(d + 0.05, a));
      const svg = sv('svg', { viewBox: `0 0 ${W} ${H}`, class: 'tri-svg' });
      const ox = 260, oy = 175;
      const P = [ox, oy], G = [ox, oy - a * sc], T = [ox - d * sc, oy];
      svg.appendChild(sv('line', { x1: 10, x2: 295, y1: oy, y2: oy, stroke: K, 'stroke-opacity': 0.5 }));
      svg.appendChild(sv('line', { x1: P[0], x2: G[0], y1: P[1], y2: G[1], stroke: K, 'stroke-dasharray': '5 4' }));
      svg.appendChild(sv('line', { x1: T[0], x2: G[0], y1: T[1], y2: G[1], stroke: C3, 'stroke-width': 2 }));
      svg.appendChild(sv('line', { x1: T[0], x2: P[0], y1: T[1], y2: P[1], stroke: C0, 'stroke-width': 3 }));
      [[P, '[Γ]₊', 4, 16], [G, 'Γ', 6, -4], [T, 'Θ', -4, 16]].forEach(([p, s, dx, dy]) => {
        svg.appendChild(sv('circle', { cx: p[0], cy: p[1], r: 3.5, fill: K }));
        const t = sv('text', { x: p[0] + dx, y: p[1] + dy, 'font-size': 14 }); t.textContent = s; svg.appendChild(t);
      });
      const t1 = sv('text', { x: 14, y: oy - 6, 'font-size': 12, fill: K }); t1.textContent = 'RH₂'; svg.appendChild(t1);
      tri.replaceChildren(svg);
      const w = YN.logspace(-2, 2, 300);
      const Td = w.map((x) => 1 / Math.hypot(1, x)), Th = w.map((x) => Math.abs(c) / Math.hypot(b, x)), E = w.map((x) => YN.cabs(r.E(x)));
      plot(fp, { xlog: true, ylog: true, xlim: [1e-2, 1e2], ylim: [1e-3, 3], xlabel: 'ω (rad/s)', height: 230,
        series: [{ x: w, y: Td, color: K, dash: '5 4', label: 1, labelNode: tex('|T_d(j\\omega)|') }, { x: w, y: Th, color: C0, label: 1, labelNode: tex('|P(j\\omega)\\Theta(j\\omega)|=|\\Theta(j\\omega)|') }, { x: w, y: E, color: C3, label: 1, labelNode: tex('|T_d(j\\omega)-P(j\\omega)\\Theta(j\\omega)|') }] });
    }
    upd();
  }

  // ---------------------------------------------------------------- Theorem 9.x: the cost parabola
  function parabolaApplet(host) {
    const ctls = shell(host, 'Move along a line of parameters', [
      'Doyle\u2019s example with ', tex('\\Theta(s)=\\epsilon\\,\\Theta_1(s)'), ' and ', tex('\\Theta_1(s)=c/(s+a)'), ', where ', tex('c'),
      ' is set so that ', tex('\\norm{\\Theta_1}_2^2=J_\\star/2'), '. The direct cost comes from a closed-loop Lyapunov equation, with no use of the identity.']);
    const qS = slider(tex('q'), { min: 0.1, max: 1000, value: 100, log: true, digits: 1 }, upd);
    const eS = slider(tex('\\epsilon'), { min: -1, max: 1, step: 0.01, value: 0.5 }, upd);
    const aS = slider(tex('a'), { min: 0.01, max: 100, value: 1, log: true }, upd);
    ctls.append(qS.node, eS.node, aS.node);
    const fp = el('div', { class: 'plot' }), bars = el('div', { class: 'bars' }), ro = readout();
    host.append(fp, el('div', { class: 'plots2' }, [bars, ro]));
    function upd() {
      const D = YN.doyle(qS.get()), eps = eS.get(), a = aS.get(), c = Math.sqrt(a * D.Jstar);
      const ef = Array.from({ length: 201 }, (_, i) => -1 + i / 100), ep = Array.from({ length: 9 }, (_, i) => -1 + i / 4);
      const Jd = ep.map((e) => YN.doyleCostLyap(D, e * c, a) / D.Jstar), J = YN.doyleCostLyap(D, eps * c, a);
      plot(fp, { xlim: [-1, 1], ylim: [0, 1.6], xlabel: 'ε', ylabel: 'J / J⋆', height: 230,
        hlines: [{ y: 1, dash: '6 4' }, { y: D.trQS / D.Jstar, dash: '2 3' }],
        series: [{ x: ef, y: ef.map((e) => 1 + e * e / 2), color: C0, label: 1, labelNode: tex('(J_\\star+\\epsilon^2\\norm{\\Theta_1}_2^2)/J_\\star') },
          { x: ep, y: Jd, color: C3, points: true, label: 'Lyapunov computation' },
          { x: [eps], y: [J / D.Jstar], color: K, points: true, r: 6, label: 1, labelNode: el('span', {}, ['current ', tex('\\epsilon')]) }] });
      const parts = [[D.trQS, [tex('\\tr(Q\\Sigma)'), ' estimation'], '#9ab'], [D.trPLL, [tex('\\tr(\\Pi LVL\\T)'), ' control of the estimate'], C0], [eps * eps * D.Jstar / 2, [tex('\\norm{\\Theta}_2^2'), ' deviation'], C3]];
      const tot = parts.reduce((s, p) => s + p[0], 0);
      bars.replaceChildren(el('div', { class: 'stack' }, parts.map(([v, , col]) => el('div', { style: `width:${(100 * v / tot).toFixed(2)}%;background:${col}` }))),
        ...parts.map(([v, l, col]) => el('div', { class: 'stack-key' }, [el('i', { style: `background:${col}` }), ...l, ` = ${fmt(v, 1)}`])));
      ro.replaceChildren(row(tex('J_\\star'), fmt(D.Jstar, 1)), row(el('span', {}, ['identity ', tex('J_\\star+\\norm{\\Theta}_2^2')]), fmt(D.Jstar + eps * eps * D.Jstar / 2, 3), 'strong'),
        row('direct Lyapunov computation', fmt(J, 3), 'strong'), row('relative difference', fmt(Math.abs(J / (D.Jstar + eps * eps * D.Jstar / 2) - 1), 2)));
    }
    upd();
  }

  // ---------------------------------------------------------------- Chapter 10: margins from Theta
  function doyleApplet(host, data) {
    const ctls = shell(host, 'Buy back the margin', [
      'Doyle\u2019s example with ', tex('\\Theta(s)=g/(s+a)'), ' and ', tex('g=\\pm\\sqrt{2a\\rho}'), ', so that the extra cost is exactly ',
      tex('J-J_\\star=\\norm{\\Theta}_2^2=\\rho'), '. The factor ', tex('M(s)'), ' does not move. The parameter reshapes ', tex('Y_\\Theta(s)=Y(s)-\\Theta(s)\\Nt(s)'), '.']);
    const qS = slider(tex('q'), { min: 0.1, max: 1000, value: 100, log: true, digits: 1 }, upd);
    const rS = slider(tex('\\rho/J_\\star'), { min: 0, max: 3, step: 0.005, value: 0, digits: 3 }, upd);
    const aS = slider(tex('a'), { min: 0.01, max: 100, value: 1, log: true }, upd);
    const sign = el('select', { class: 'sel' }, [el('option', { value: '1', text: 'g > 0' }), el('option', { value: '-1', text: 'g < 0' })]);
    sign.value = '-1'; sign.addEventListener('change', upd);
    const best = el('button', { class: 'btn', text: 'Best first-order Θ for this ρ' });
    best.addEventListener('click', () => {
      const D = YN.doyle(qS.get()), rho = rS.get() * D.Jstar;
      let top = [Infinity, 1, 1];
      for (const sg of [1, -1]) for (const a of YN.logspace(-2, 2, 81)) {
        const p = YN.doyleLoop(D, sg * Math.sqrt(2 * a * rho), a).peakTi();
        if (p < top[0]) top = [p, a, sg];
      }
      aS.set(top[1]); sign.value = String(top[2]); upd();
    });
    ctls.append(qS.node, rS.node, aS.node, el('label', { class: 'ctl' }, [el('span', { class: 'ctl-name', text: 'sign' }), sign]), best);
    const fp = el('div', { class: 'plot' }), pp = el('div', { class: 'plot' }), ro = readout();
    host.append(fp, el('div', { class: 'plots2' }, [ro, pp]));
    function upd() {
      const D = YN.doyle(qS.get()), rho = rS.get() * D.Jstar, a = aS.get(), g = +sign.value * Math.sqrt(2 * a * rho);
      const lp = YN.doyleLoop(D, g, a), w = YN.logspace(-3, 3, 500), v = w.map(lp.at);
      plot(fp, { xlog: true, ylog: true, xlim: [1e-3, 1e3], ylim: [1e-2, 1e3], xlabel: 'ω (rad/s)', height: 250, hlines: [{ y: 1, color: K, dash: '1 3' }],
        series: [{ x: w, y: v.map((p) => YN.cabs(p.M)), color: C0, label: 1, labelNode: el('span', {}, [tex('|M(j\\omega)|'), ' LQR sensitivity']) },
          { x: w, y: v.map((p) => YN.cabs(p.Y)), color: C1, label: 1, labelNode: el('span', {}, [tex('|Y_\\Theta(j\\omega)|'), ' observer factor']) },
          { x: w, y: v.map((p) => YN.cabs(p.Si)), color: K, dash: '6 4', label: 1, labelNode: tex('|\\Si(j\\omega)|=|M(j\\omega)Y_\\Theta(j\\omega)|') },
          { x: w, y: v.map((p) => YN.cabs(p.Ti)), color: C3, label: 1, labelNode: tex('|\\Ti(j\\omega)|') }] });
      const pk = lp.peakTi(), [km, kp] = lp.margins();
      ro.replaceChildren(row(tex('f=2+\\sqrt{4+q}'), fmt(D.f, 3)), row(tex('J/J_\\star'), fmt(1 + rho / D.Jstar, 4), 'strong'), row(tex('\\norm{\\Ti}_\\infty'), fmt(pk, 2), 'strong'),
        row(el('span', {}, ['gain interval ', tex('[k_-,k_+]')]), `[${fmt(km, 3)}, ${kp === Infinity ? '∞' : fmt(kp, 3)}]`, 'strong'),
        row(el('span', {}, ['small-gain guarantee ', tex('1\\pm1/\\norm{\\Ti}_\\infty')]), `[${fmt(Math.max(0, 1 - 1 / pk), 3)}, ${fmt(1 + 1 / pk, 3)}]`), row('LQR alone', '[0.5, ∞)'));
      if (data && Math.abs(D.q - 100) < 0.5) {
        plot(pp, { xlim: [1, 4.05], ylim: [1, 300], ylog: true, xlabel: 'J / J⋆', ylabel: 'peak of |Tᵢ|', height: 230, hlines: [{ y: 1, dash: '2 3' }],
          series: [{ x: data.cost, y: data.peak, color: C0, label: 1, labelNode: el('span', {}, ['optimal 24-term ', tex('\\Theta(s)'), `, Figure ${R('fig:doyle-pareto')}`]) },
            { x: [1 + rho / D.Jstar], y: [pk], color: C3, points: true, r: 6, label: 1, labelNode: el('span', {}, ['this first-order ', tex('\\Theta(s)')]) }] });
      } else {
        pp.replaceChildren(el('p', { class: 'muted', text: `Set q = 100 to compare with the optimal trade-off curve of Figure ${R('fig:doyle-pareto')}.` }));
      }
    }
    upd();
  }

  window.mountApplet = (host, name, data) => {
    const f = { hidden: hiddenApplet, projection: projectionApplet, parabola: parabolaApplet, doyle: doyleApplet }[name];
    if (f) f(host, data);
  };
})();
