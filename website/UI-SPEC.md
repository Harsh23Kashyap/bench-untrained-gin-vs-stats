# UI spec: untrained graph baselines, a stained-slide log

## Audience and job

Readers who know graph neural networks and want to check, case by case, whether a frozen random GIN adds anything to a 7-number statistics vector. One job: pick a real graph from PROTEINS or IMDB-BINARY, see which probe arm got it right on each of 5 seeds, compare it with a second graph and export the case.

## Direction

- Product: an independent study page for arXiv 2509.01541v1 that shows the paper's question, our reimplementation and a graph-by-graph bench.
- Character: exact, patient, a little clinical.
- World: a histology bench. PROTEINS is a protein dataset, and eosin is the dye that stains protein pink on a slide. The page is the log sheet beside the microscope: off-white slide glass, graphite ink, one eosin accent.
- Accent: eosin #b0306a (dark scheme #e58ab0). Used only on the statistics-plus-GIN arm, the selected case and the focus ring.
- Signature: the stained degree strip. Each graph's statistics vector is drawn as a five-bar degree histogram (the five fractions the probe sees), with node count and mean degree beside it, next to a 3-row by 5-column seed grid where a filled cell means that arm classified the graph correctly on that seed.

## Type pairing

Superclarendon headings at 400 (falls back to Rockwell, then Georgia), Avenir Next text and controls (falls back to Helvetica Neue), Menlo for graph ids and figures with tabular numerals. System stacks only, no web fonts.

## Palette with contrast

Declared in palette.json and checked by `prt contrast`. Light: ink #2a2629 on slide #fbf8f6, muted #5e565b, accent #b0306a, rule #d9d0d3. Dark: ink #efe9ec on #1d1a1c, muted #b5aab0, accent #e58ab0. Every text pair is at least 4.5:1; line and UI pairs at least 3:1.

## Spacing

4px base with steps 8, 16, 24, 32, 48. Section gaps 48, card padding 16 or 24, list rows 44px minimum.

## Layout archetype

Slide-log split. First screen: the question and the paper's result on the left; on the right one saved graph's degree strip and seed grid with a single action that opens it on the bench. Then the paper half beside our half under headings that name their setting. Then the graph bench: dataset switch, case list, evidence panel, compare picker, step-through, export, around one interval chart of the paired differences against the 3.0-point tie margin. Then closed disclosures for methods, limits, evidence and sources.

## Control states

Buttons and radio rows: rest (hairline border), hover (surface step), focus (2px eosin outline with 2px offset), pressed or selected (eosin left rule and aria-pressed or checked), disabled (muted text, no pointer). Loading uses aria-busy on the status line; failure shows a plain explanation and a Retry button.

## Motion

One user-started step-through across the 5 seeds, 700 ms per seed, stops after seed 4, pauses on a hidden tab, and the Play button is hidden under reduced motion, where all seeds show at once. No load animations.

## Copy tone

Plain sentences, numbers with denominators, labels in sentence case without trailing periods. The IMDB-BINARY difference from the paper sits in the study section and is framed as a difference in setup.

## Numbers

Every number in the prose and the chart labels comes from claims.json display_values. Case-level values in the bench (graph index, node count, mean degree, histogram fractions, per-seed correctness) come from the validated run files and the dataset through build/project_data.py and are compared back by build/check_projection.py.

## References used

1. Unslop signs list (Damir Sokolovsky, CC BY 4.0): ruled out tracked uppercase labels, multi-shade accent charts and stat cards with sparklines; one accent, neutral chart marks.
2. The /ui skill type and spacing scale: 1.25 type ratio and the 8 to 48 spacing steps.
3. Histology slide labels: off-white glass surface and a single stain color decided the palette.
4. Table 2 of arXiv 2509.01541v1: the arm names and the per-dataset framing decided the chart rows.
5. The site starter's tested infrastructure: Retry, storage-safe preferences, finite playback and provenance export.
