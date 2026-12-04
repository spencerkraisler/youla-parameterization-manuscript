// Check the applets' numerical core against the book and code/*.py.
// Usage: node interactive/test_applets.js
const YN = require('./applets.js');
let fails = 0;
const check = (name, got, want, rtol) => {
  const ok = Math.abs(got - want) <= rtol * Math.abs(want);
  if (!ok) fails++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}: ${got.toPrecision(6)} (book/code ${want})`);
};

// Example 10.1 table, Theta = 0
const table = { 1: [401.2, 18.9, 17.9, 0.921, 1.056], 10: [1233.5, 34.0, 33.0, 0.914, 1.030], 100: [15173.9, 149.8, 148.8, 0.938, 1.007] };
for (const q of [1, 10, 100]) {
  const D = YN.doyle(q), lp = YN.doyleLoop(D, 0, 1), [km, kp] = lp.margins(), t = table[q];
  check(`q=${q} J*`, D.Jstar, t[0], 5e-4);
  check(`q=${q} ||Y||inf`, lp.peakY(), t[1], 5e-3);
  check(`q=${q} ||Ti||inf`, lp.peakTi(), t[2], 5e-3);
  check(`q=${q} k-`, km, t[3], 1e-3);
  check(`q=${q} k+`, kp, t[4], 1e-3);
  check(`q=${q} J* by Lyapunov`, YN.doyleCostLyap(D, 0, 1), D.Jstar, 1e-9);
}
// Theorem 9.x along Theta = g/(s+a): J = J* + g^2/(2a)
const D = YN.doyle(100);
for (const [g, a] of [[50, 1], [-300, 7], [1000, 0.3]]) {
  check(`J(g=${g},a=${a}) Lyapunov vs identity`, YN.doyleCostLyap(D, g, a), D.Jstar + g * g / (2 * a), 1e-8);
}
// Separation: closed-loop poles are eig(A_F), eig(A_L), and -a
const poles = YN.doyleLoop(D, 123, 2.5).poles().map((p) => p[0]).sort((x, y) => x - y);
console.log('closed-loop poles (real parts):', poles.map((x) => x.toFixed(4)).join(', '), ' f =', D.f.toFixed(4));
// S_i = M Y_Theta equals 1/(1 + K P)
{
  const lp = YN.doyleLoop(D, 123, 2.5), w = 0.7, s = [0, w];
  const K = YN.rval(lp.numK, lp.denK, s), P = YN.rval([1], [1, -2, 1], s);
  const KP = [K[0] * P[0] - K[1] * P[1], K[0] * P[1] + K[1] * P[0]];
  const d = (1 + KP[0]) ** 2 + KP[1] ** 2, Si = [(1 + KP[0]) / d, -KP[1] / d];
  check('S_i from factors vs 1/(1+KP)', YN.cabs(lp.at(w).Si), YN.cabs(Si), 1e-9);
}
// Example 7.x: z = 2, Theta_opt = 1/(3(s+1)), minimum 4/9
const pr = YN.projection(2, 1 / 3, 1);
check('H2 minimum ||[Gamma]_-||^2', pr.total, 4 / 9, 1e-12);
check('H2 minimum by direct integral', pr.direct, 4 / 9, 1e-6);
const pr2 = YN.projection(2, 0.8, 3.1);
check('Pythagoras at Theta = 0.8/(s+3.1)', pr2.direct, pr2.total, 1e-6);
// Example 3.1: exact cancellation
const hd = YN.hidden(1, 1);
console.log('hidden: ', Object.entries(hd.maps).map(([k, v]) => `${k}: ${v.stable ? 'stable' : 'unstable'} [${v.poles.map((p) => p[0].toFixed(3)).join(',')}]`).join('; '));
if (!hd.maps['T(s)'].stable || hd.maps['P(s)S(s)'].stable) { fails++; console.log('FAIL hidden-instability classification'); }
const sim = YN.hiddenSim(1, 1, 0, 0.01);
// y = 0.01(-1/2 + (2/3)e^t - (1/6)e^{-2t}) from the partial fractions of P(s)S(s)/s
check('hidden: y(6) for a 0.01 step in d', sim.y[sim.y.length - 1], 0.01 * (-0.5 + 2 / 3 * Math.exp(6) - Math.exp(-12) / 6), 1e-6);
console.log(fails ? `${fails} FAILED` : 'all checks passed');
process.exit(fails ? 1 : 0);
