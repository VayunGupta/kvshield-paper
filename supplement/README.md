# KV-Doom offline analysis supplement

Prepared for anonymous supplemental submission. No public artifact URL is asserted. This archive supports independent inspection and reanalysis of saved results; it does not include the complete serving engine or rerun GPU experiments. It contains no Git history, notebooks, credentials, local account paths, or raw KV tensors.

Run `python3 analyze.py` with Python 3.12 (standard library only). It verifies checksums and writes clinical performance, paired utility, and LongBench CSVs. `python3 analyze.py --plot` additionally draws clinical TTFT costs with Matplotlib. Original saved summary values are retained; paired F1 intervals are recomputed by resampling notes (4,000 draws, seed 1). Derived files are conveniences, not independent experiments.

The archived supporting latency plot reports **latency ratios on a logarithmic axis**, with a 1× baseline and min–max whiskers across three repetitions. A 2× ratio means a 100% increase; it does not mean a 200% increase. The CSV in `generated/tax-serving-figures.csv` preserves all 33 arm/repetition records from the four-user, reuse-0.5 TinyLlama cell, with source hash and units in its companion JSON. With Matplotlib installed, run `python3 build_serving_figures.py` to regenerate the vector latency and memory figures. Both use “Combined” for the four-component serving configuration.

KV-Doom will be released as open-source software with configurations and analysis scripts, and a repository link will be provided by publication. That planned release is distinct from this offline supplement; third-party components and datasets retain their own licensing conditions.

The three main-text clinical figures can be regenerated with `python3 build_clinical_figures.py` (Matplotlib required), after `analyze.py`. They use `clinical-performance.csv`, `data/select.json`, and `data/quality.json`; performance whiskers show min–max across three repetitions. The paired-F1 plot matches all 45 held-out answers by user and turn, marking downward and upward crossings of F1 0.5; no model experiments are rerun. `timing-controls.csv` preserves per-endpoint calibrated comparison summaries and source hashes. False-positive rates are zero in these comparisons; failed calibrations are excluded from usable pairs.

## Evidence and configuration

- `data/calibration.json`, `select.json`: 15 calibration notes, rule fixed before the experiment: F1 retention at least 0.90 and regression at most 0.10. No compressed setting passes. These are operational tolerances, not clinically validated safety thresholds.
- `data/quality.json`: 45 held-out notes, one pass, 28 baseline-qualified answers. All arms use the recorded 0.75 fallback and a 1,024-position cap.
- `data/perf.json`: eight tenants, reuse fractions 0/0.5/1, three repetitions, plus a public-document cell. Requests are sequential, in-process FastAPI TestClient operations.
- `data/longbench.json`: 256 MiB pool, recorded 2026-12-09. `data/longbench_bigpool.json`: matched 4 GiB rerun, recorded 2026-12-10T18:00:58Z. Both use nominal retention 0.75, seed 7, a 64-token generation limit, the same 15 questions over ten distinct document texts, and workload hash `1bf10ad1f70751bf4177944f182932ec5cec3924814b65d9b16207fbe8f6063b`. Only pool capacity differs in the recorded settings. Each configuration runs once; these are not repetitions. Compression budget is min(1024, ceil(retention * prompt tokens)). The earlier unmatched 4 GiB / 0.50 run is superseded and excluded from the current comparison.

  Safe-CAM and the combined arm retain mean F1 0.312089 / 0.569840 = 0.547679, with four regressions among nine baseline-qualified answers, in both pools. With 4 GiB, KV-Cloak has mean F1 retention 1.022981, zero regressions, token hit rate 0.704394 (matching baseline), TTFT +516.821%, and ingest +2150.136%. Stable aggregate F1 does not imply identical answer text across runs.
- `data/security.json`: nine scheduled tax-record mechanisms, one run per configuration; eight execute, four succeed without protection and are prevented. Cross-model reuse is unavailable; serving timing and HijackKV are outside this suite. The budget-64 security preset is distinct from the clinical serving combination.
- `data/validation.json`: 71 legacy validation expectations, including documented defense failures. PASS means an expected outcome was observed, not necessarily attack prevention.
- `data/review-sample-claude.csv`: 44 answer pairs, selected toward absolute F1 changes >=0.15 then filled with seeded random pairs. Sonnet 5.5 judged question/reference/answer pairs without source notes. Exact API identifier and prompt are unavailable; no human audit was performed. Counts cannot estimate overall accuracy.

Raw result keys retain `full` / `full_stack`. In serving files, `full` means KV-Cloak, tenant salting/isolation, Safe-CAM and declared-field confidentiality. The security preset additionally enables selective-sharing and cross-model correction/fallback switches in their applicable harnesses; its timing sandbox uses boundary salt, selective sharing and withholding. `full` is not all ten defenses through one common path. No-op arms retain the adapter path while disabling its operation.

The builder omits per-request context IDs, experiment IDs, upstream commit fields, verbose diagnostic details, and strings containing local paths. All numerical measurements, answers, and settings otherwise remain in their source structure. `manifest.json` records source-file and packaged-file SHA-256 hashes. This is sanitization for analysis, not a guarantee that the complete source repository has been anonymized.

## Recorded environment and provenance gaps

Modal image specification: Python 3.12; torch 2.10.0; transformers 5.17.0; accelerate 1.12.0; matplotlib 3.10.8. Model: unsloth/Llama-3.2-3B-Instruct, bfloat16, L4. The exact model revision, CUDA/driver versions, and a complete installed-package freeze were not archived. Dependency declarations describe the image, not a measured environment inventory.

Generation uses greedy decoding. Clinical output limit is 96 tokens, LongBench 64, security probes 32. Serving seed is 7; cell/repetition seeds are 7000+10*i+r. Subset sampling and identifier injection use seed 11. Before each arm the engine performs one unrelated prefill followed by CUDA synchronization and peak-allocation reset. Wall times use monotonic clocks around in-process requests; reported TTFT includes cache setup and the first decode step. Token hit rate sums matched tokens over all prompt tokens, including ingest and chat.

## Data attribution and licenses

`clinical_subset.json` is an adapted subset of **Asclepius Synthetic Clinical Notes**, https://huggingface.co/datasets/starmpcc/Asclepius-Synthetic-Clinical-Notes, by the authors of *Publicly Shareable Clinical Large Language Model Built on Synthetic Clinical Notes*, https://arxiv.org/abs/2309.00237. The upstream dataset is CC BY-NC-SA 4.0: https://creativecommons.org/licenses/by-nc-sa/4.0/. This adapted subset retains that license. Changes: select 60 ASCII question-answering records (notes 180–400 words, answers 10–80 words), inject synthetic identifiers in head/middle/tail locations and dash/space/dot formats, retain upstream QA pairs. The upstream dataset uses GPT-3.5-turbo-0314 and is derived from public case reports; it is not newly collected patient data.

`multifieldqa_en_subset.json` is adapted from **THUDM/LongBench**, https://github.com/THUDM/LongBench, by Yushi Bai and colleagues, https://aclanthology.org/2024.acl-long.172/. Upstream repository license: MIT. Changes: select 15 examples from contexts <=1,500 words with seed 11, normalize to ASCII, and use the serving-system prompt rather than the official benchmark template. These are short benchmark documents; no claim of long-context coverage is made. No new license is assigned to third-party source texts.

No full serving-code artifact, publicly hosted anonymous endpoint, or independently validated clinical judgment is claimed.
