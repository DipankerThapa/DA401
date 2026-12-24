# Final repository update and reproducibility audit

December 13, 2026. Work was performed locally on `Dipanker_First`, starting from a clean tracked working tree at `b7850f5`. No commits, history changes or remote updates were made. The supplied manuscript and reviewer response were read for reference and not modified or added to the public file set.

## Changes

The earlier repository contained the cohort, conditional scoring data, original ordinal scripts and early reports. The revised repository adds the supplied Python workflow, its unchanged reference outputs, regenerated results, current figures, requirements and reproducibility documentation. Historical analytical scripts, data, reports, models and figures remain in place. The root README and folder navigation now distinguish current analyses from dated reports.

Added files are under `code/final_analysis/` (analyze.py, diagnostics.py, validate.py), `data/final_analysis/` (references, hashes, generated tables, verification and tested versions), `figures/final/` (three current PNGs), `docs/` (this audit, analysis guide, data dictionary and reproduction guide), and `requirements.txt`. Modified files are README.md, .gitignore and the code, data and figures folder READMEs. No raw export, duplicate cohort, input ZIP, private correspondence, review sheet or virtual environment is included in the proposed public additions.

The supplied cohort matches the existing file byte-for-byte and matches the expected SHA-256. The supplied joint CSV has one extra trailing blank line; all rows and numerical fields match the existing archived table. The integrated script therefore uses the existing table without duplicating it. Path resolution was adapted to the project root; statistical calculations in the supplied scripts were retained. The separate validator does not alter estimates to satisfy expected targets.

## Verification

All nine requested outputs were generated in an isolated virtual environment. All six CSVs match supplied references at rtol=1e-5 and atol=1e-7, including missing entries. All three figures are pixel-identical to their reference PNGs. Supplied reference bytes remain unchanged. The original R PO and generalized workflows also executed in a separate local copy. Their refit outputs did not replace historical artifacts.

| Check | Target | Reproduced | Status |
| --- | --- | --- | --- |
| Cohort | 17,275 unique products | 17,275 | Pass |
| Category counts | 4,740 / 5,363 / 1,140 / 6,032 | Exact match | Pass |
| Expected-information global score | 2,281.04, 33 df | 2,281.035389, 33 df | Pass |
| Joint OR and interval refit | Archived estimates | Each maximum difference <1e-6; same missing entries | Pass |
| Yogurt Firth OR | Approximately 0.3163 | 0.3163106642 | Pass |
| Profile interval | Approximately 0.0025–2.22 | 0.0025006306–2.2192873573 | Pass |
| Joint HC3 Wald statistics | 90.76 / 42.66 / 19.83 / 28.81 / 48.45 | All match rounding | Pass |
| Conditional sugar differences | Eight stated differences | All match rounding | Pass |
| Bar D/E counts and denominators | Four stated groups | All exact | Pass |
| Either-tag D/E | 1,611/6,169 | Exact | Pass |
| Cluster sensitivity | 16 of 74 HC3 exclusions lost | 16 of 74 | Pass |
| Conditional grade agreement | 11,297/11,379 | Exact, 99.28% | Pass |
| Nine supplement outputs | Six tables, three figures | All regenerated and compared | Pass |
| Completed image-review reconstruction | Authenticated product-level records | Candidate sheets found; authority and reconciliation unresolved | Not verified |

[Machine-readable validation](../data/final_analysis/generated/validation.csv), [reference comparison](../data/final_analysis/generated/verification.json), and [R refit checks](../data/final_analysis/r_verification) retain the evidence. No benchmark runtime was measured. The score-test p-value underflows numerically in the saved CSV; its log10 p is about −460.64, and p<0.001 is the appropriate concise report.

The four-restriction covariance check agrees with direct cell-mean calculations to at most 3.6e-15 in variance units. W=4F for the same restrictions and covariance. The chi-square and finite-sample F p-values differ; [both are reported](../data/final_analysis/generated/wald_reference_comparison.csv). The supplement also uses normal-reference nutrient and cluster intervals, unlike the earlier local t-reference reports. These distinctions are documented rather than silently erased.

## Reproducibility concerns addressed

| Peer-review concern | Repository response | Remaining limitation |
| --- | --- | --- |
| Newer nutrient, brand, BH and flagged analyses absent | Integrated executable supplement and independent checks | Statistical assumptions and incomplete brand coverage remain |
| Too many competing analyses | Fully interacted nutrients identified as primary; additive comparisons supplementary | Follow-up choice remains exploratory |
| Singular joint model and separated yogurts | Original R refit, separate logits and Firth profile analysis included | E-only yogurt comparison remains unestimated; joint inference nonregular |
| Score-test terminology | Expected-information diagnostic distinguished from conventional Brant test | Rejection is not by itself a measure of substantive importance |
| Missing descriptive baselines | Grade counts and generated AB, DE, CE comparisons include both statuses | Products are not market-representative |
| Image-review transparency | Same-reviewer repeat, manuscript aggregates and private candidate sheets identified | No authenticated public record-level reconstruction or independent reliability |
| Sugar/grade overlap and nutrient units | Mechanical overlap discussed; sodium conversion documented | No formal decomposition of the score is claimed |
| Branch and execution instructions | Branch, requirements, commands and source/output mapping supplied | Raw-to-cleaning reconstruction needs local historical inputs |

## Statements to revisit in the manuscript and response

- Repository-publication statements should distinguish this locally implemented update from an eventual pushed revision. Nothing was pushed during this audit.
- Statements that individual review sheets are wholly unavailable should be reconsidered: candidate local spreadsheets were found. Their authority, coding interpretation and repeat linkage still need confirmation; this is not authorization to redistribute them.
- Preserve the same-reviewer description and keep the two counts of 47 distinct. Do not describe unreconciled repeat assessments as independent agreement.
- Identify the revised interaction statistics as asymptotic chi-square Wald statistics and the earlier statistics as W/4 with an F reference. Do not claim identical p-values.
- Retain approximate joint-model intervals and the special likelihood-limit handling of the ordinary yogurt D/E organic comparison. The binary CSV's n is the full category, not always the number used in a finite subfit.
- The supplement's normal-reference HC3 and clustered intervals are the reproduced revised results; earlier t-reference intervals are historical and should not be mixed without labeling.

## Submission assessment

The quantitative revised workflow is ready for instructor inspection: the nine reference outputs reproduce, the original R models rerun without overwriting archives, and the documented numerical targets pass. This is not complete raw-source or image-review reproducibility. Before publication, the author should review the changes and resolve the authority of the candidate review spreadsheets, or explicitly retain the public reconstruction limitation. The manuscript and private response have not been edited.

Use the exact commands in [REPRODUCIBILITY.md](REPRODUCIBILITY.md). No additional package, manuscript, figure or historical-output changes are implied by this assessment.
