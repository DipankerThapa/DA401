# Research figures

| Current figure | File | Interpretation |
| --- | --- | --- |
| 1 | [Grade distributions](final/fig1.png) | Within-category distributions by recorded cue status |
| 2 | [Generalized ordinal associations](final/fig2.png) | Approximate intervals, with three yogurt comparisons not estimable |
| 3 | [Conditional sugar comparisons](final/fig3.png) | Primary fully interacted nutrient model; 95% HC3 intervals |

All three existing figures are embedded with captions in the [project README](../README.md). Full-size files can be opened for detailed inspection. Their original calculations and pixels are preserved.

The revised Python workflow regenerates figures in a fresh `results/` directory. Figure 2 uses archived joint R estimates. Refit those separately using the legacy runner. Earlier figures remain under `data/early_inference/figures` and `data/partial_po/figures`; their historical numbering differs. The earlier common-odds-ratio figure represents a model whose proportional-odds restriction failed and is not a primary result.

These research figures contain information from [Open Food Facts](https://world.openfoodfacts.org/data), made available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The underlying derived datasets are available in this repository’s `data/` directory.
