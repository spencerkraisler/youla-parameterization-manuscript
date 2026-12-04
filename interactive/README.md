# Interactive edition

`dist/index.html` is the whole book as one web page: every chapter, with the same theorem, equation and figure numbers as the PDF, four applets, and a tutor that answers questions from the LaTeX source. It is generated from `chapters/*.tex`. Never edit it by hand.

## How it is built

`build.py` reads the chapters and the `.aux` files of the LaTeX build. All numbers come from the `.aux` files.

1. Math, theorem environments, figures, headings and references are replaced by tokens.
2. Pandoc converts the remaining prose to HTML.
3. The tokens are expanded. Math stays as TeX and is rendered by KaTeX in the browser, with the macros of `main.tex`.
4. Every formula is checked with KaTeX (`check_math.js`). The build fails on any error or undefined reference.
5. Plots in `figs/*.pdf` become compressed PNGs. TikZ diagrams are compiled on their own and converted to SVG. Both are cached in `interactive/figs/` by content hash.
6. The tutor gets the chapter source with every `\cref`, `\eqref` and `\cite` resolved to its printed form, split by section.

```
latexmk -pdf main.tex
(cd interactive && npm ci)
node interactive/test_applets.js     # applet numerics against the book and code/*.py
python3 interactive/build.py         # writes interactive/dist/index.html
```

CI runs the same steps on every push to `main`, commits `dist/index.html` together with `youla.pdf`, and attaches it to the release as `youla-interactive.html`.

## Files

- `template.html`: page layout and styles.
- `app.js`: reader (contents, navigation, math rendering) and tutor.
- `applets.js`: the applets. The numerical core `YN` also runs in Node for the tests.
- `test_applets.js`: checks the applets against Example 10.1's table, the cost identity of Theorem 9.2 by a direct Lyapunov computation, Example 7.3, and Example 3.1.
- `data/doyle_pareto.json`: the optimal trade-off of Figure 10.2, exported by `export_data.py` from `code/doyle_pareto.py`.

## Applets

Each sits under the figure or example it extends.

- Figure 3.1, hidden instability: move the controller zero and gain, and see which blocks of H(s) are unstable.
- Example 7.3, the H2 projection: move Θ(s) and the plant zero; the Pythagoras split is checked against a direct integral.
- Figure 9.2, the cost parabola: the cost identity against a closed-loop Lyapunov computation, for any q and any pole.
- Figure 10.1, Doyle's example: buy back gain margin with Θ(s) at a known cost, and compare with the optimal curve of Figure 10.2.

## The tutor

The tutor runs only where the page is opened inside Claude (the claude.ai artifact). It asks Claude with three tools that read the book source: `read_section`, `get_result` and `search_book`. It is told to cite printed numbers only from text it has read, and to mark anything beyond the book. Answers are rendered without HTML from the model: Markdown and TeX are turned into DOM nodes and KaTeX output.

## The copy on claude.ai

The tutor needs the page to be opened in Claude, so a copy is published as a claude.ai artifact: https://claude.ai/artifact/SrWsdZSnyAtz2PEFc9ecZ1 (it declares the `sample` capability). The copy is never edited. After CI commits a new `dist/index.html`, republish that file. The page's contents drawer names the commit it was built from.
