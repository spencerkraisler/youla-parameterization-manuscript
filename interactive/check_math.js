// Render every formula of the book with KaTeX and report the ones that fail.
// Usage: node check_math.js formulas.json   (written by build.py)
const katex = require('katex');
const fs = require('fs');
const { formulas, macros } = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
let bad = 0;
for (const [tex, display] of formulas) {
  try {
    katex.renderToString(tex, { displayMode: display, macros: { ...macros }, throwOnError: true, strict: 'ignore' });
  } catch (e) {
    bad++;
    console.log('---\n' + e.message + '\n' + tex.slice(0, 300));
  }
}
console.log(`KaTeX: ${formulas.length - bad} of ${formulas.length} formulas render`);
process.exit(bad ? 1 : 0);
