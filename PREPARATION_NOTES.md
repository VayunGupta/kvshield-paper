# Author preparation notes

This is a complete evidence-grounded draft, not a claim that submission or scientific review is complete. Its strongest STALA contribution is showing how different cache boundaries, utility failures, and test validity conditions change the meaning of a defense result.

## Evidence decisions already incorporated

1. **71 PASS is a regression outcome count.** It includes expected attacks and documented defense failures. It is not 71 independent successful defenses, nor a complete Cartesian attack–defense evaluation.
2. **Stock Safe-CAM at budget 64 leaks to value collision.** The final validation JSON explicitly expects this failure. A broader statement in `docs/deck-claims.md` says the attacks are stopped at budget 48/64; the manuscript follows the raw configuration-specific result.
3. **Utility and secrecy must share a configuration.** TinyLlama budget 64 yields 0/3 public answers. The useful budget-320 setting uses the separate `drop_pii` extension; it must not inherit the compression-only security explanation or full-stack attack result.
4. **Answer caps change scores.** The 16-token baseline scores 2/3 because one answer is truncated. The 24–32-token runs reach 3/3. The paper never compares these as a defense-induced improvement.
5. **Serving timing success is calibration-conditional.** The main table reports 4/8, 7/8, 9/12, and 11/12 usable pairs rather than implying success on every attempted trial.
6. **Early Bird detection can persist.** Selective sharing and withholding prevent the tested private-token recovery while a shared public head remains detectable.
7. **Performance includes the final T4 measurements.** Repository cost documentation still uses the L4 files only. New paper CSVs recompute paired changes directly, without modifying the existing result summaries.
8. **Medians and ratios differ.** Relative overhead is the median of within-repetition ratios. It need not equal the ratio of the two separately reported medians.
9. **KV-Cloak is an unfused CPU adapter here.** These measurements do not refute the published fused system's performance. Protected tensors use float32; the 3B float16 shared pool doubles.
10. **Cross-model repair is narrow.** V-only correction restores selected refusals; full-KV correction does not restore the direct refusal, and the native receiver already leaks under the ASCII request.
11. **HijackKV succeeds on one of eight questions.** Recompute is a defense contrast on that one successful case. The A100 cache-reuse latency sweep is not an 8B application serving profile.
12. **Recent obfuscation literature matters.** The references include [When Shuffling Fails](https://arxiv.org/abs/2611.24276). The draft does not assert that its attack transfers to this adapter without evaluating secret lifetime and calibration assumptions.

## Required author checks before submission

- Read and approve the full text, inspect the exact cited measurements, and confirm all coauthors and authorship responsibilities. This draft contains no invented experiments or author identities.
- Confirm the framing and novelty against the cited systems. The contribution is integration, evidence accounting, and measured trade-offs rather than novel versions of all component algorithms.
- Resolve project naming. Earlier KV-cache obfuscation literature already uses **KV-Shield**; a publication title should clearly disambiguate this testbed or choose another name. The current title preserves the repository name as requested, without claiming it is a new obfuscation primitive. The earlier work is Yang et al., arXiv:2409.04040 (on-device permutation defense); the draft now cites it in a first-use footnote. Renaming remains an author decision.
- Verify the ethics account against the people who ran the experiments. The manuscript describes the synthetic artifacts visible in the repository and does not invent an IRB exemption, institutional approval, or disclosure history.
- Review the generative AI disclosure. It accurately identifies initial assistance across all draft sections, tables, scripts, and assembly; update it to match the final authored version and the applicable policy.
- Confirm anonymity of the project name, figures, any supplementary artifact, and any public repository association. No private repository URL is included in the PDF. If releasing code during review, prepare an anonymized copy before linking it.
- Confirm the workshop's current formatting/notice instructions and submission category. The current PDF has eight main-text pages, then references and appendices. The notice block now follows the NDSS 2027 template layout with the template's `xxxx` DOI placeholder and a guessed `stala` event identifier; no ISBN is given. Confirm both with the chairs.
- Verify bibliography metadata and exact versions for the final submission. Primary URLs were checked during drafting; several 2026 works are cited as arXiv versions rather than assigning an unverified proceedings record.

## Evidence gaps to prioritize if time permits

1. Evaluate every applicable attack and its positive/negative controls against the **same usable stack**, budget 320 with `drop_pii`, retaining the public-answer check. The existing budget-64 attack profile and budget-320 cost profile cannot establish this claim together.
2. Test HijackKV against the applicable combined-defense path and broaden the successful-case set. Existing results establish one question only.
3. Add stronger post-filter leakage probes, partial-secret scoring, and unsupported encodings; evaluate adaptive attacks on the actual obfuscation secret lifetime.
4. Measure concurrent serving, batching, external transport jitter, larger tenant pools, and more document families. Current “throughput” is a sequential workload rate.
5. Run the missing 8B application serving profile before making any 8B cost claim.

The draft states these gaps rather than leaving numerical placeholders. They limit the claims; they do not require inventing data or delaying completion of the written draft.

## Venue details checked on 7 December 2026

The [official STALA CFP](https://www.ndss-symposium.org/ndss2027/submissions/cfp-stala/) lists an eight-page full-paper limit excluding references and appendices; anonymous review; a submission deadline of 11 December 2026 at 23:59 AoE; and the workshop on 22 March 2027. The deadline corresponds to 12 December at 06:59 EST. It requires applicable [NDSS 2027 policies](https://www.ndss-symposium.org/ndss2027/submissions/call-for-papers/), including ethics and generative AI disclosure. The [official templates page](https://www.ndss-symposium.org/ndss2027/submissions/templates/) supplied the class and sample included here.
