# Week 1 meeting pack: hypotheses, pilot benchmark, and decisions

**Meeting chair:** Hao
**Purpose:** Leave the meeting with a pilot protocol the team can implement and reproduce. This pack operationalizes the proposal's H1–H4 without changing their meaning. It is a working plan: confirm feasibility, write down agreed values, and mark anything unresolved with an owner and due date.

## 1. The study we are preparing

The project asks how well one retrieval pipeline can find relevant information across text messages, PDFs, audio transcripts, and video transcripts, and how retrieval method and source conditions affect quality, latency, and answer faithfulness. The first experiment should test **retrieval**, with processing quality measured separately. Answer generation and faithfulness remain a secondary experiment.

The agreed pipeline converts the four source categories into searchable text, divides text into source-linked chunks, and searches a unified index. For this pilot, a “unified” search must not receive the gold source type as a query-time hint. The evaluator may group outcomes by source type after the run.

The first pilot is a feasibility and diagnostic study. The proposal's 20–30 manually labelled questions are enough to uncover integration and annotation problems and produce descriptive results. They are not enough to claim broad or statistically conclusive superiority across four source types and multiple question strata. If time and annotation capacity permit, expand the set before making stronger comparisons; otherwise label results preliminary and report counts for every subgroup.

## 2. Read and report papers before debating model choices

Each researcher should read one assigned paper closely and bring a one-page evidence note. Explain the study in your own words: research question, method, data, experimental conditions, metrics, main findings, limitations, and one implication for our pilot. Bring the paper's tables or figures that support the explanation. Separate what the paper measured from your interpretation and from our hypotheses.

| Member | Paper focus for the meeting | What to explain |
|---|---|---|
| Hao | [RDQA: source-grounded retrieval from raw documents, video, and audio](https://aclanthology.org/2026.emnlp-main.1855/) | How the benchmark requires source access, its capability categories and process-aware leakage measure, and how its agent task differs from our text-index retrieval pilot |
| Thiện | [Whisper: Robust Speech Recognition via Large-Scale Weak Supervision](https://arxiv.org/abs/2212.04356) | Training/evaluation scope, limits of transferring published ASR results to our recordings, and how to build a paired clean-versus-ASR comparison |
| Quân | [BGE-M3 Embedding](https://arxiv.org/abs/2402.03216) | Dense retrieval setup and relevant model properties; distinguish its dense representation from the separate BM25 baseline |
| Tai | [BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of IR Models](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html) | Benchmark comparability, baseline choice, ranking measures, and quality-versus-compute trade-offs; connect to our fixed corpus comparison |
| Xuân Ngân | RDQA benchmark construction and evaluation sections (same paper as Hao, with a different focus) | Question/evidence annotation, capability stratification, source-grounding checks, and which pieces can or cannot be adapted to our pilot |

RDQA is the closest single anchor for source-grounded questions over documents, video, and audio, but it does not include our message source and evaluates broader agent behaviour. BEIR is a useful retrieval-method and evaluation reference, but its “heterogeneity” is across text datasets and tasks, not raw media types. Neither replaces our own controlled benchmark. These limits should be stated in the meeting.

## 3. Operationalize the four proposal hypotheses

Keep the proposal wording in the presentation. Before any run, add the operational details below to a dated protocol so the team cannot adjust the definition after seeing scores.

| Hypothesis | Comparison and analysis unit | Primary outcome | Conditions to hold constant | What would count against it |
|---|---|---|---|---|
| **H1. Dense retrieval outperforms BM25 on semantically phrased questions, while BM25 remains competitive for exact identifiers.** | Paired query/evidence cases labelled semantic-paraphrase or exact-identifier; compare BM25 and BGE-M3 dense on each same query and same corpus | nDCG@10 and Recall@10, reported separately by query wording category; show paired per-query differences | Same canonical chunks, corpus, question text, qrels, top-k, and index eligibility. No source-type filter or gold answer is given to either method. Freeze each method's text preprocessing, dense model revision, embedding normalization, and score function. | Dense has no positive quality difference on the semantic subset, or BM25 is not competitive on the exact-identifier subset. Before the scored run, define “competitive” with a justified non-inferiority margin for the primary metric; if no defensible margin can be set, report this part as descriptive rather than pass/fail. Treat the pilot result as uncertain if the subset is tiny. |
| **H2. Adding a reranker improves ranked relevance but increases retrieval latency.** | Compare BGE-M3 dense top 10 against the same dense candidate pool reranked from top 50 to top 10, per query | nDCG@10 for ranked relevance; p50/p95 total retrieval latency and separate reranker latency for cost | Same BGE candidate list, candidate cutoff (50), final cutoff (10), hardware, batch/concurrency, warm-up, and timing boundary. Do not compare reranked results with a different first-stage run. | nDCG@10 does not improve, or latency does not increase. Report the two parts independently as well as whether the combined claim is supported. |
| **H3. Transcript errors reduce retrieval effectiveness, with larger effects when errors alter important evidence terms.** | Matched clean-reference and ASR transcript variants from the same recording, searched with the same query and retrieval method. Before analysis, define evidence-critical terms (for example names, numbers, technical identifiers, negation, or the key relation) and annotate errors against that list. Analyze the subgroup only if labels are reliable. | WER is the ASR manipulation check; Recall@10 and Complete Evidence@10 are retrieval outcomes | Same recording, query, source set, retrieval configuration, transcript segment/time boundaries, chunking rules, and labels. Put either clean or ASR version in an index for a run, never both as duplicates. | Retrieval outcomes do not fall on ASR variants, or the pilot shows no larger loss in the pre-defined important-term error subgroup. With few recordings, describe rather than generalize. |
| **H4. Cross-source questions are harder to retrieve completely than single-source questions.** | Compare answerable single-source and cross-source questions on the same unified corpus; match or stratify by question intent and difficulty where possible. Record number of required evidence groups per question. | Complete Evidence@10 (all required groups represented in top 10), with group coverage and Recall@10 as diagnostics | Same corpus, retrieval method, query budget, relevance rules, cutoff, and annotation review. Do not give the correct source type to retrieval. | Cross-source Complete Evidence@10 is not lower in the pilot. Because cross-source items require multiple evidence groups by definition, do not interpret this alone as a causal “source-type effect.” |

**Interpretation rule:** a hypothesis is not supported merely because one aggregate score rises. Show the denominator, paired differences, subgroup counts, and uncertainty. A null or contrary result is a valid result. Do not invent the H1–H4 results before running the benchmark.

## 4. Experimental conditions and variables to settle

The matrix below is a meeting worksheet. Enter exact values in the blank cells or assign someone to propose them by a date. “Recorded” factors are logged for interpretation; they are not silently changed between retrieval methods.

| Factor | Pilot role | Values/options to decide | Measurement or control |
|---|---|---|---|
| Source composition | Stratify / record | Messages, PDFs, audio transcripts, video transcripts; number of sources and chunks per category | Corpus inventory; report query counts and results by evidence source |
| Processing condition | Compare where paired; otherwise record | PDF text extraction; ASR transcript; video audio-track extraction; language and normalization | Processing success/coverage, extraction exceptions, WER on audio; retain original source IDs |
| Transcript quality | Varied for H3 | Human-corrected reference vs Whisper output from the same recording | WER normalization rule; paired query results; same time windows and chunk boundaries |
| Chunking | Fixed | Unit, target size, overlap, boundary rule for messages/pages/time windows, treatment of short chunks | Same canonical chunk IDs/text for every retrieval method; page/time provenance retained |
| Retrieval strategy | Varied for primary comparison | BM25; BGE-M3 dense; BGE-M3 dense + BGE reranker | Same corpus and qrels; version/configuration logged; no optional hybrid until these run end-to-end |
| Candidate and final cutoffs | Fixed | Candidate top-50; final top-10, unless hardware forces a documented change before evaluation | Candidate evidence coverage@50; ranking metrics@10; same cutoffs in all compared runs where applicable |
| Query wording and task type | Stratify | Exact identifier, semantic paraphrase, single-source, cross-source, answerable/unanswerable | Final wording frozen before runs; identical evidence labels for paired wording variants |
| Evidence labels | Fixed protocol | Binary or graded relevance; required evidence groups; acceptable alternative passages; answerability | Annotation guide; double-review/adjudication rule; annotators label before viewing system rankings |
| Corpus/query split | Fixed | Pilot query set and any development examples; keep near-duplicate questions and paraphrases together | No tuning on final pilot questions; freeze versioned corpus, queries, and qrels before scored runs |
| Runtime | Recorded and controlled | Machine/CPU/GPU/RAM, software/model revision, batch size, concurrency, warm or cold | Warm-up rule; repeated runs; p50/p95 for retrieval, reranking, and end-to-end separately |
| Answer generation | Out of primary retrieval comparison | Fixed generator, prompt, decoding, evidence context only, or omit for first pilot | Only run after retrieval protocol; score claim support and citation/source attribution separately |

### Critical design choice: separate processing failures from retrieval failures

For each gold evidence item, track whether it was successfully extracted, retained with a valid source location, included in the searchable chunks, retrieved in the candidate set, and ranked in the final top 10. This creates a failure chain instead of one opaque “accuracy” number.

Report at least two views:

1. **Processing coverage:** proportion of expected gold evidence that the ingestion/extraction pipeline makes available as correctly located searchable text.
2. **Retrieval quality conditional on searchable gold evidence:** ranking results when the necessary evidence made it into the index.

Also show the end-to-end result where an extraction omission counts as unavailable evidence. Do not silently remove processing failures from the user-facing pipeline result, and do not blame a retriever for evidence that was never indexed. For PDFs, note scanned/image-only pages and OCR separately; visual chart/figure understanding is outside the current text-based pilot unless the team explicitly adds it. For video, the current proposal covers transcripts; frame retrieval is not part of the first pilot.

## 5. Build the pilot benchmark

### Corpus and queries

- Use synthetic or explicitly consented material. Keep private message exports and personal recordings out of shared evaluation data unless authorization and storage rules are clear.
- Include all four source categories in one corpus. Record file/source ID, conversation/message ID where applicable, page number, or start/end timestamp on every chunk.
- Use the proposal's 20–30 manually annotated questions as a **pilot target**, not a final benchmark. Make source categories and cross-source items visible in the annotation sheet; report actual counts, even where uneven.
- A practical 24-query pilot, if the available material permits: create 12 evidence cases and write an exact-identifier and a semantic-paraphrase version for each case, preserving identical gold evidence. Make six cases single-source and six cross-source; distribute single-source cases across all four source categories and spread cross-source pairs across categories. This is 24 query strings but only 12 underlying evidence cases; it gives six cases per scope type and a small per-modality sample, so treat all subgroup results as descriptive. If 24 matched cases cannot be built without contrived questions, use the authentic cases available and report the imbalance instead.
- Cover exact identifiers and semantic paraphrases, single-source and cross-source questions, and answerable and unanswerable cases if the implementation supports abstention. Do not fabricate balanced strata from too few examples; state the imbalance.
- Write query wording from the intended information need, not by copying one transcript variant or system result. For paired exact/semantic formulations, keep the underlying answer and gold evidence identical; do not put extra source names or evidence hints into only one wording.
- For H3, choose audio/video recordings for which the same recording has both a corrected reference and ASR transcript. Ensure each paired query has the same gold evidence target in both conditions.
- Within the pilot, target at least four evidence cases from audio/video for paired corrected-versus-ASR indexing if feasible; record the actual number of recordings (the independent units), not only the number of query strings. A few questions from one recording do not count as many independent recordings.
- For H4, define questions needing at least two separately identified evidence groups from distinct sources. Record the number of required groups. Match single-source comparison questions by intent/difficulty where feasible.

### Gold evidence annotation

Each query record should contain:

| Field | Annotation rule |
|---|---|
| `question_id` and `question` | Stable ID and exact frozen query text |
| `answerable` | Whether the authorized corpus contains enough evidence to answer |
| `query_type` | Exact identifier, semantic paraphrase, or other pre-defined type |
| `required_evidence_groups` | One group for each independently necessary fact/source contribution |
| `acceptable_evidence` | All chunks or source spans that legitimately support each group; include acceptable alternatives |
| `source_location` | Message/source ID and page or time interval; location must resolve back to the original |
| `evidence_source_category` | Used by evaluator for post-run analysis only, not query-time filtering |
| `review_status` | Annotator, second reviewer, disagreement, adjudication, and protocol version |

Annotators should establish labels before seeing retrieval rankings to limit confirmation bias. At minimum, have a second person review all cross-source labels and a pre-agreed sample of the rest; adjudicate disagreements and keep the decision log. If the team reports inter-annotator agreement, state exactly which labels and statistic were used. Do not make agreement scores a substitute for clear evidence rules.

### Run procedure

1. Freeze and version the corpus, processing outputs, chunking configuration, query text, answerability, evidence labels, and scoring script.
2. Build the same eligible unified corpus for each retrieval condition. Do not include both clean and ASR copies in the same H3 index.
3. Run BM25, BGE-M3 dense, and dense top-50 followed by BGE reranker top-10. Save every ranked chunk ID, score, source ID/location, model/config revision, failure, and timing record.
4. For H3, rebuild only the transcript variant (corrected or ASR); keep other sources and all retrieval settings unchanged. Run each matched query against each version.
5. Randomize or interleave method execution order where practical. Record machine load and whether latency is cold-start or warmed. Use the same warm-up and repetition rule for all methods.
6. Run the evaluator only against frozen qrels. Treat changed labels, queries, chunking, or configs as a new protocol version and do not mix versions in one table.
7. Review failures by stage: extraction, source-location mapping, candidate generation, ranking, evidence-group completion, and (only in the secondary experiment) answer generation/citation.

## 6. Metrics: preselect the primary outcomes

Avoid a long list of metrics where every result could be presented as the main finding. Select the following primary outcome for each hypothesis before the scored run; show other metrics as diagnostics.

| Metric | Definition/use in this pilot |
|---|---|
| **nDCG@10** | Ranking quality among the top 10, using pre-defined relevance grades. Use as a primary ranking measure for H1/H2. Keep the grade scale fixed. |
| **Recall@10** | Relevant evidence retrieved in the top 10 divided by all annotated relevant evidence for that query. State how alternative acceptable passages and evidence groups are counted. |
| **Complete Evidence@10** | For an answerable question, 1 only if top 10 contains acceptable evidence for every required evidence group; otherwise 0. Report the mean and denominator by query class. |
| **Evidence-group coverage@10/@50** | Fraction of required groups represented in top k. Helps show partial cross-source retrieval and whether H2 candidates contain the evidence before reranking. |
| **MRR@10** | Reciprocal rank of the first relevant item, averaged across queries. Diagnostic for how soon a useful result appears; does not measure completeness. |
| **Candidate Evidence Coverage@50** | Whether the first-stage top 50 includes at least one acceptable chunk for every required group. Shows whether the reranker had the needed evidence available. |
| **Processing coverage / valid-location rate** | Gold evidence retained in searchable text and the fraction of produced chunks whose source/page/time location resolves correctly. Report before retrieval metrics. |
| **WER** | `(substitutions + deletions + insertions) / reference words`, using a documented, language-appropriate normalization and tokenization rule. Report overall and by recording/language; consider a character-level measure as a supplement where word segmentation is ambiguous. It is the H3 processing check, not a retrieval score. |
| **p50/p95 latency** | Report query embedding, first-stage retrieval, reranking, and total retrieval separately, on the same hardware and timing boundary. Report repeated-run policy and sample count. |
| **Source attribution accuracy** | Of retrieved results/citations claimed as supporting evidence, fraction whose source ID and location actually point to the annotated supporting span. Define numerator and denominator before use. |

For unanswerable questions, report false retrieval/abstention separately; do not fold them into Recall@10 or Complete Evidence@10 with an undefined denominator. Answer faithfulness is secondary: use one fixed generator, prompt, and decoding setup; assess whether each material answer claim is supported by the retrieved evidence and whether its citation resolves correctly. Do not use generated-answer scores to hide retrieval failures.

## 7. Analysis and claims

- Use paired per-query comparisons for methods and transcript variants; they share the same query/evidence labels. Show the per-query deltas and aggregate mean/median, not only rounded averages.
- Break results down by the pre-declared query/source categories and include each subgroup's `n`. Do not present an aggregate as proof of uniform performance across media.
- If the pilot set remains 20–30 questions, treat estimates and any confidence intervals as exploratory. Prefer a query-level bootstrap interval for paired differences if implemented carefully; do not use a small-p pilot as evidence of statistical significance or broad generalization. Questions sharing the same recording or evidence source are clustered; resample at the independent source/question-family level where possible.
- Do not tune model settings, BM25 parameters, chunking, prompts, or query wording on the final pilot set and then report it as held out. Any tuning must use a separate development subset or be labelled exploratory.
- Report method/version/config, corpus/query/qrels version, hardware, missing results, processing failures, and changed conditions alongside each table.
- Phrase conclusions as pilot observations: e.g. “On this pilot's semantic paraphrase subset, dense retrieval had higher/lower nDCG@10 than BM25 in X of N paired cases.” Avoid “dense retrieval is better” from a small, narrow sample.

## 8. Meeting agenda and chair checklist

Keep the current 90-minute structure. The reading note and protocol worksheet should be prepared beforehand so meeting time is used to resolve choices rather than discover what the papers say.

| Time | Chair action | Meeting output |
|---|---|---|
| 0–5 | State the gap, primary research question, and the decisions required today. Park novelty questions unless they change a pilot choice. | Shared target and timekeeper |
| 5–12 | Confirm source scope: messages, PDFs, audio transcripts, video transcripts; text-first pipeline; no frame retrieval in this pilot unless scope is explicitly changed. | Scope and exclusions written down |
| 12–42 | Five reports, six minutes each (four-minute paper explanation, two minutes of questions). Ask for method, conditions, metrics, result, limitation, and one implication. | Paper evidence notes and open questions |
| 42–57 | Walk through H1–H4 one by one. Ask “what is the paired unit, primary metric, fixed condition, and result that would count against it?” | Hypothesis-to-measure map, including falsifiers |
| 57–77 | Fill the conditions matrix. Resolve shared chunks, candidate/final cutoffs, query strata, transcript pairing, held-out protocol, and latency boundary. | Versionable pilot protocol or named owners/dates for blanks |
| 77–84 | Review query/evidence annotation template and processing-vs-retrieval failure chain. Confirm the pilot size is exploratory. | Annotation rules, reviewer, and dataset plan |
| 84–90 | Read back decisions, actions, acceptance checks, blockers, and due dates. Each owner repeats their commitment. | Dated action log and next review time |

### Questions to ask each member

- **Hao:** Does each hypothesis map to a measurable comparison? Which protocol choices must be common across the four workstreams? What can the four-week evidence honestly support?
- **Thiện:** Which recording pairs are available? How will clean and ASR versions share time boundaries? What is the WER normalization rule? How will extraction omissions be distinguished from retrieval misses?
- **Quân:** What exact BGE-M3 dense configuration, revision, normalization, and similarity function will be frozen? Can every result be joined to the same canonical chunk and source location?
- **Tai:** Is BM25 an independent lexical baseline? Can dense-alone and dense-plus-reranker use identical top-50 candidates? What exact time intervals are measured for retrieval and reranking?
- **Xuân Ngân:** What counts as one relevant chunk and one required evidence group? How are alternatives and unanswerable questions labelled? Who reviews cross-source labels, and how will disagreement be resolved?

### Close the meeting only when these are written

- [ ] Exact H1–H4 proposal text and operational outcome for each.
- [ ] A pre-run definition or explicit descriptive-only treatment of “BM25 remains competitive” in H1.
- [ ] Corpus/source inventory, privacy/consent status, and processing scope.
- [ ] Query/evidence schema, annotation reviewer, and pilot question target.
- [ ] Shared chunking and source-location rules.
- [ ] BM25, BGE-M3 dense, and dense→reranker configs, including top-50/top-10 or documented constraints.
- [ ] Clean-versus-ASR paired sample and WER normalization.
- [ ] Metric definitions and primary metric per hypothesis.
- [ ] Runtime measurement setup and run/version logging.
- [ ] Named owner, due date, and acceptance check for every open item.
- [ ] Next review date and any blocker requiring Hao's decision.

## 9. Four-week execution gates

| Week | Gate to pass before moving on |
|---|---|
| **1 — Protocol** | Team can explain assigned papers; H1–H4 have operational measures/falsifiers; shared schema, conditions, annotation guide, and pilot decision log exist. |
| **2 — Components** | Each processor/retriever produces canonical source-linked chunks or rankings; configurations and failure logs are captured; one sample per source can be inspected end-to-end. |
| **3 — Pilot** | Frozen pilot corpus and qrels; paired retrieval runs for three primary methods; paired clean/ASR subset; evaluator output reviewed against hand-calculated examples. |
| **4 — Presentation** | Tables include `n`, split/config, metric definitions, latency boundaries, processing and retrieval failures, uncertainty/limitations, and a reproducible demo. No unsupported novelty or performance claim. |

## References to read

- Gao et al. (2026), [RDQA / source-grounded multimodal retrieval](https://aclanthology.org/2026.emnlp-main.1855/).
- Thakur et al. (2021), [BEIR](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html).
- Radford et al. (2022), [Whisper](https://arxiv.org/abs/2212.04356).
- Chen et al. (2024), [BGE-M3](https://arxiv.org/abs/2402.03216).
- Official BEIR evaluator supports nDCG, MAP, Recall, Precision, and MRR; see the [BEIR project and evaluation examples](https://github.com/beir-cellar/beir). The project-specific Complete Evidence@10 and processing/location measures above require the team's own scorer and annotation rules.
