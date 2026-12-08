# Unslop review

Signs list: Unslop by Damir Sokolovsky, CC BY 4.0, commit 620163e. Screens looked at as images: desktop home, tablet at 200% text, phone at 250% text (3 of the 14 QA screenshots).

## Audit, first build

- Surfaces and color: no gradients, glows or blobs. One accent (eosin #b0306a) on the statistics-plus-GIN row, the histogram bars, the selected case and the focus ring. No finding.
- Type: headings at 400, sentence-case labels, tabular figures in Menlo. No finding.
- Icons: none used, no emoji. No finding.
- Spacing: the saved example on the first screen squeezed its seed grid into 3 of 5 columns and stacked the five degree-bin fractions one per line, so rows in the same strip had different heights. Fixed: the first-screen strip stacks histogram and seed grid in one column, the fractions sit on one line, and the "0 of 5" totals no longer wrap.
- Copy: the strip heading broke into "PROTEINS graph 14" and a stray line starting with a comma. Fixed: the second line now reads "Class 0, the GIN arm helped" in the muted color. The bench hint printed 1113 without a thousands separator next to 1,113 elsewhere. Fixed with one number format.
- Components: one chart, two series in neutral grey, the accent only on the dataset being inspected. No stat cards or badges. No finding.
- Landing and hero: asymmetric split with the question and the paper's result on the left and one real graph on the right, one action. No finding.
- Motion: one user-started step-through, hidden under reduced motion. No load animation. No finding.
- Template look: the off-white slide surface and eosin stain come from the protein dataset's world, not a default palette. No finding.

## Enlarged text

- Tablet at 200%: every section reads in one column; the seed grid keeps 5 columns inside its own scroll region.
- Phone at 250%: the first QA run found long heading words pushing the page sideways; headings now hyphenate and shrink one step on narrow screens. The page is long at this size (one column) but no text is clipped or squeezed, and QA passes both enlarged-text checks.

## After fixes

QA rerun: 40 of 40 checks passed. Earlier reports are in qa/history.
