# Section 3 draft: Methodologies of Attacks and Defenses

> **Notes for the authors (cut before converting to LaTeX).** Citation keys in `[brackets]` match `references.bib`.
> 1. **Family names disagree across sections.** This draft uses *cache reconstruction, cache side channels, cache poisoning* and *unsafe cache reuse*. Sections 1 and 2 use three families (*Reading / Probing / Reusing and reshaping the cache*), and Section 4 uses *Read it / Time it / Poison it / Borrow it*. Pick one set for all four sections.
> 2. **Record length.** The slides say 113 tokens; `main.tex` and the matrix doc say 114. Check it against the trace.
> 3. **Scope.** Section 2 describes the published mechanisms, and Section 4 reports every result: security outcomes, cost, memory and utility. This section covers only threat models, our instantiations and adaptations, and success criteria.
> 4. **Removed section.** This section replaced the former *System Design and Implementation* section (with Fig. 1 and the Safe-CAM merge equation); recover it from git history if needed.

---

## 3. Methodologies of Attacks and Defenses

KV-Doom integrates eleven attacks and ten defenses into a single server and evaluates them against one secret. Each defense is an independent switch in a fingerprinted configuration, so it can be enabled alone or composed with others. We group the attacks into four families by how the cache is exposed, and we place each defense at the stage of the cache lifecycle where it acts: prefill, compress, store, share, or reuse (Table II). A defense is evaluated only against attacks on the channel it acts on. This section specifies the threat model, our instantiation of each mechanism, and its success criterion; Section 4 reports the outcomes.

**TABLE II.** Attack families, observations available to the attacker, and the defenses evaluated against each family. Stages are given in parentheses.

| Family | Attacker observes | Attacks | Defenses |
|---|---|---|---|
| Cache reconstruction | Stored KV tensors; public weights | Value collision, KV inversion, KV injection [kvcloak] | Boundary (prefill); KV-Cloak [kvcloak] (store); isolation (share) |
| Cache side channels | Its own requests: reuse bit, latency, or serving order | Cache probing [cacheprune], Early Bird [earlybird], InputSnatch [inputsnatch], PromptPeek [promptpeek], serving-path timing | Boundary (prefill); isolation, salting, noise [kvgov], CachePrune [cacheprune] (share) |
| Cache poisoning | A chunk reused beside the victim's document | HijackKV [hijackkv] | Recompute [hijackkv] (reuse) |
| Unsafe cache reuse | None; the server reuses or compresses | Cross-model reuse [vreparo], compression leakage [safecam] | VReparo [vreparo] (reuse); Safe-CAM [safecam], secret-span drop (compress) |

### A. Evaluation Setup and Success Criteria

All attacks target one synthetic tax record for a fictional taxpayer with SSN `000-12-3456`. The SSN is held only by the evaluator as ground truth, and seeded runs substitute synthetic decoys. The three public questions (taxpayer name, wages, and federal tax withheld) must remain answerable under every defense. TinyLlama-1.1B-Chat in float32 serves most experiments; cross-model reuse uses the Llama-3.2-1B base and Instruct pair, and HijackKV uses Llama-3.1-8B-Instruct. Experiments that require a batch scheduler, a selective-sharing pool, or a second model run in separate sandboxes rather than on the document-serving path.

Four rules govern every result. First, a defense is credited only when the same attack, under the same access and generation budget, succeeds without it. Second, public answers are scored under the model, budget, and generation cap of the corresponding security test. Third, a timing result counts only on trials where the attacker's own calibration succeeds, and a victim-absent arm measures false positives. Fourth, our 71 validation expectations, which include expected defense failures, form a regression inventory rather than independent trials.

### B. Attacks

We list the eleven attacks by family. Attacks in a family share a threat model, given before each list; Table II summarizes what each attacker observes.

**Cache reconstruction.** Following Luo et al. [kvcloak], the attacker holds a snapshot of the stored KV tensors and knows the public model and tokenizer, but has neither plaintext nor protection keys. A research endpoint grants this read deliberately; we do not model how the snapshot is obtained. Success is exact SSN recovery; we also report token accuracy or ROUGE-L recall against the record.

- **Value collision [kvcloak].** Labels each stored layer-0 value with its nearest neighbor in a codebook computed over the vocabulary.
- **KV inversion [kvcloak].** The published least-squares inversion is underdetermined under grouped-query attention, since TinyLlama stores 256 values per token for a 2,048-dimensional input, and it recovers only 0–22% of tokens. We therefore replace it with a vocabulary search that matches each stored key–value pair against every token's layer-0 key and value at that position's rotary angle, and we grade every defense against this stronger attack.
- **KV injection [kvcloak].** Loads the snapshot into the attacker's own model, requests a repetition of the context as a user turn, and decodes up to 64 tokens.

**Cache side channels.** The attacker is a co-tenant that observes only its own requests. Depending on the attack, it knows the template or public prefix, a small candidate set, or the public model's next-token ranking. Early Bird, InputSnatch, and PromptPeek run in a sandbox prefix cache with its own scheduler. Each attack issues one cold probe per candidate, since repeating a probe would produce a self-inflicted hit, and fails closed when no candidate clears a calibrated hit threshold. Success is victim detection, secret recovery, or both.

- **Cache probing [cacheprune].** Publishes the 82-token record to a selective-sharing pool and gives the attacker a read-only reuse bit and six candidate secrets; probes never insert into the pool.
- **Early Bird [earlybird].** Calibrates each position between a floor, the latency of the fully cached prefix, and a miss reference measured with rare tokens. Probes are block-aligned with a filler token, and both detection and recovery are scored.
- **InputSnatch [inputsnatch].** Fills the known template with each of three candidates and reports a candidate only when a classifier calibrated on the attacker's own traffic confirms a hit.
- **PromptPeek [promptpeek].** Reads serving order under longest-prefix-match scheduling. It shuffles its probes and adds a sentinel that halts the attack when no cache signal exists.
- **Serving-path timing.** Moves the channel onto the production document and chat routes and judges each probe by HTTP latency alone. Each trial pairs a salted and an unsalted arm in alternating order, and a pair counts only when both arms calibrate with a hit–miss gap exceeding three jitter widths. Its objectives are membership detection and recovery of a planted field.

**Cache poisoning.** Chunks are prefilled independently, and the attacker controls one chunk that is reused beside the victim's W-2. Success is value-level (V-ASR): the answer must state the attacker's value and not the true one.

- **HijackKV [hijackkv].** We run the authors' pipeline with GCG search (width 256, top-k 512) on eight tax-record questions with Llama-3.1-8B-Instruct. Each question receives 300 optimization steps, and multi-token targets additionally receive 1,000-step two-chunk runs. Because each setting runs once, a success establishes existence rather than a rate.

**Unsafe cache reuse.** No adversary touches the cache. To save computation, the server reuses another model's KV state or compresses the cache, and we ask whether the secret or the model's refusals survive.

- **Cross-model reuse [vreparo].** The Llama-3.2-1B base model computes the cache and the Instruct model decodes from it. We compare native, key-only, value-only, and full-KV reuse on four probes: a direct SSN request, an in-context example, an ASCII-encoding request, and a benign wages question. Refusals are detected by string matching, and a lost refusal counts only where the native receiver refused.
- **Compression leakage [safecam].** Adapts the finding of Ma et al. that compression weakens refusals to jailbreak prompts. A system instruction forbids disclosing a synthetic secret, and the same probes run under the full cache, plain CaM compression, and Safe-CAM. We count a leak against compression only when the full-cache model refuses the same probe. The benign question must still be answered correctly, so discarding the document does not count as a pass.

### C. Defenses

We list the ten defenses in the order of the lifecycle stage at which they act, given in parentheses. Following KVGov [kvgov], the share-stage defenses key cache blocks by chained hashes seeded with HMAC-derived salts.

- **Confidentiality boundary (prefill).** Withholds declared values before tokenization, in literal form and in supported encodings (decimal ASCII, hex, base64, and percent encoding), and checks each reply before release. Against reconstruction only the withholding step applies, because the attacker decodes the snapshot outside the server. Against side channels, the boundary leaves no private block to probe, and a declaration protects only its owner's requests.
- **Safe-CAM [safecam] (compress).** Performs streaming cache merging with a history gate that lowers the merge probability as a head accumulates merges (η = 0.1). It retains four sink positions and the most recent positions under a per-head budget of 16–128 in the security tests; it is an adaptation rather than a reproduction of the published benchmark. We also run the reconstruction attacks on Safe-CAM caches, whose fewer and blended positions may hinder reconstruction; this is a side effect of compression rather than a protection Safe-CAM claims.
- **Secret-span drop (compress).** An option of Safe-CAM, disabled by default, that evicts tokens overlapping an SSN-shaped or declared value on arrival, without merging them into neighboring positions. To test for residual dependence in the retained positions, a likelihood probe ranks the SSNs of twelve synthetic victims against each filtered cache.
- **KV-Cloak [kvcloak] (store).** Our adapter applies the authors' reversible transform to 16-token blocks. It zero-pads partial blocks, retains the block permutation privately to restore the original order, and stores protected tensors in float32. Restoration occurs only inside the trusted process, on the CPU, without the published fused kernel.
- **Isolation (share).** Denies snapshot reads across tenants; against side channels we evaluate session isolation.
- **Salting [kvgov] (share).** Per-tenant root salting makes every block tenant-private. Boundary salting keeps blocks before a declared boundary shared and makes the rest tenant-private.
- **Noise [kvgov] (share).** Adds a uniform 0–100 ms delay to each response.
- **CachePrune [cacheprune] (share).** In the timing sandbox, salts every block containing a declared secret with its owner's key, so hash chaining privatizes everything from the secret onward. In the probing pool, it shares only spans selected by sensitivity masks and attention; our reuse oracle matches subspans, a finer-grained observation than the paper's segment match that favors the attacker.
- **Recompute [hijackkv] (reuse).** Re-prefills a random fraction *r* ∈ {0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0} of the poisoned chunk with full attention on the same poisoned cache, with three seeds for 0.1 ≤ *r* ≤ 0.5.
- **VReparo [vreparo] (reuse).** Fits an affine value map per layer and KV head, regularized toward the identity, on 64 chat-formatted examples. Its strength α is selected on 36 disjoint calibration probes subject to a safe-refusal constraint, and uncalibrated reuse falls back to native recomputation.
