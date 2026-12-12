# KV-Doom STALA full-paper draft

The manuscript is **“KV-Doom: Evaluating Security, Utility, and Performance Trade-Offs in LLM KV Caches.”** It analyzes saved repository evidence through 10 December 2026, including the Modal clinical runs and matched 75%-retention LongBench pool comparison. No model experiments were rerun to write it.

- `report.pdf`: locally compiled anonymous draft, main text within eight pages, followed by references and appendices. This generated file is ignored by Git; use Overleaf’s compiled PDF or run `make` for the current version.
- `main.tex`, `evaluation-settings.tex`, `calibration-results.tex`, `security-results.tex`, `security-details.tex`, `appendix.tex`, `references.bib`: editable manuscript, consolidated security evidence, reproducibility appendix, and primary-source references.
- `supplement/`: prepared anonymous offline analysis evidence and scripts; `kvdoom-analysis-supplement.zip` packages these for supplemental submission. It is not a hosted artifact or a full GPU reproduction environment.
- `build_evidence.py`: extracts saved numerical evidence and plots; does not load models.
- `generated/profiles.csv`: raw-derived L4/T4 profile summaries and paired cost changes.
- `generated/validation-checks.csv`: the 71 individual validation expectations.
- `evidence-manifest.json`: SHA-256 inventory of measurement and implementation sources, including underlying raw artifacts and derived files. Entries are not independent experiments.

The manuscript reports security outcomes and the primary 3B clinical and LongBench serving/utility evaluations. TinyLlama remains identified for its security experiments; secondary tax-record serving results and auxiliary serving-model comparisons are not presented. The main paper contains all result tables, model/cache configurations, and answer-audit findings. The sole appendix retains reproduction settings and provenance. The former additional-measurements appendix has been removed from the manuscript; its saved measurements and supporting figures remain in the repository and offline supplement.

The framing is an empirical testbed and defense evaluation, including negative results. Published attacks and defense algorithms are attributed; the paper does not claim to have invented them. It distinguishes the implemented Safe-CAM adapter from the published benchmark and the optional secret-span filter from compression.

## GitHub and Overleaf synchronization

This private paper repository is [VayunGupta/kvshield-paper](https://github.com/VayunGupta/kvshield-paper). The [course repository](https://github.com/networks-for-ai-coms6998-hw/project-KV-Shield) tracks it as the `report/` submodule.

In Overleaf, use **New Project → Import from GitHub → VayunGupta/kvshield-paper**. Set the main document to `main.tex` and the compiler to pdfLaTeX. Overleaf must be linked to the GitHub account with access to this private repository. If an existing Overleaf project was created from a ZIP, import a new GitHub-backed project: Overleaf cannot attach an existing project to an existing repository.

After editing, use **Integrations → GitHub → Push Overleaf changes to GitHub**. The course repository’s **Sync paper submodule** Action checks this repository every five minutes and commits any newer `main` reference. GitHub schedules can run late. To update immediately, open that Action in the course repository and click **Run workflow**. This synchronization fetches commits only; it does not compile or execute paper code. It uses a read-only deploy key for this repository and the course workflow’s built-in token to update the course reference.

Monitor or trigger updates on the [course paper-sync Actions page](https://github.com/networks-for-ai-coms6998-hw/project-KV-Shield/actions/workflows/sync-paper.yml). Only commits pushed to this repository's `main` are tracked; draft Overleaf edits become visible to the updater after you push them through Overleaf's GitHub integration.

To update your local course checkout after the Action runs:

```sh
git pull --ff-only
git submodule update --init report
```

When editing locally inside `report/`, first switch to `main`, pull with `--ff-only`, commit, and push in this repository. Only then update and commit the submodule reference in the course repository, or let the Action do it. `git submodule update` usually checks out a detached commit.

## Build

From this paper repository:

```sh
make
```

The system overview diagram is editable TikZ in `figures/system-overview.tex`, included directly by `main.tex`. `make` also builds a standalone vector copy at `figures/system-overview.pdf` using `figures/system-overview-standalone.tex`.

The two main-text clinical figures and the archived calibration plot are regenerated with `python3 build_clinical_figures.py` from the saved supplement CSV, calibration records, and paired held-out answer scores.

Archived supporting latency and memory figures are editable through `build_serving_figures.py`; the latency figure uses baseline multipliers on log-scaled axes. These figures remain in the repository and offline supplement but are not included in the manuscript. To regenerate them from committed measurements, run:

```sh
python3 build_serving_figures.py
```

Matplotlib is required. To refresh the 33 saved arm/repetition records from the course checkout, add `--results-root ..`. The generated CSV and source-hash JSON are committed, so figure reproduction does not require the course repository or model execution.

The committed figures and CSVs make the paper compile independently of the experiments. To refresh evidence, point the extractor at a checkout of the course repository:

```sh
python build_evidence.py --results-root /path/to/project-KV-Shield
```

When this repository is checked out as the course repository’s `report/` submodule, the extractor finds its parent automatically.

To refresh the anonymous analysis supplement from the course checkout:

```sh
python3 build_supplement.py --results-root ..
python3 supplement/analyze.py
python3 build_supplement.py --results-root ..
```

The builder scans the packaged files for local identity markers and omits verbose diagnostics, local paths, and selected internal identifiers. The archive retains dataset attribution and source/package hashes. No external publication is performed. Review `supplement/README.md` for remaining provenance gaps.

The extractor needs Python with Matplotlib. The manuscript needs pdfLaTeX, BibTeX, and standard TeX packages (Times, AMS, booktabs, TikZ, cite, hyperref). Generated measurements are committed as readable CSVs; the existing plot PDF permits a LaTeX-only rebuild. The build directory is ignored.

For Overleaf, upload `main.tex`, `evaluation-settings.tex`, `calibration-results.tex`, `security-results.tex`, `security-details.tex`, `appendix.tex`, `references.bib`, `IEEEtran.cls`, and the `figures/` directory, and select `main.tex` as the main document. The Python script and model dependencies are not required to compile.

## Format and source provenance

The [official STALA 2027 CFP](https://www.ndss-symposium.org/ndss2027/submissions/cfp-stala/) specifies full papers of up to eight pages excluding references and appendices, anonymous review, and the NDSS format. Its listed deadline is **11 December 2026, 23:59 AoE** (12 December, 06:59 EST).

`IEEEtran.cls` was downloaded from the [official NDSS 2027 template page](https://www.ndss-symposium.org/ndss2027/submissions/templates/) using its `IEEEtran-4.cls` link. `ndss2027-template.tex` preserves the original template, including its license and contribution notices; it is not the paper entry point. The actual manuscript uses that class with Times at 10 pt, letter paper, and its standard two-column dimensions. The first-page block is explicitly a review draft notice: it does not invent a publication DOI or copy the main symposium's ISBN as if it belonged to STALA. Reconcile the final notice with any workshop-specific instructions supplied by the chairs.

The compiled PDF has anonymous author text and PDF author metadata, and no repository URL or local account path. Anonymity of the broader project name and any released artifact still needs author review. Do not submit the local preparation notes or the unmodified sample template as part of the paper.

Three focused main-text security tables retain full trial and timing-calibration counts, replacing the duplicated summary/detail tables. The small Safe-CAM calibration table replaces the two-metric plot, preserving exact values without repeating the same evidence.

Table II is a question-led evaluation roadmap; Table III gives model and cache settings in the main paper. Figure captions state the practical takeaway, with plotting conventions and measurement details in the evaluation text.
