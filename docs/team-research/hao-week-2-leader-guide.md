# Hao’s Week 2 meeting guide

**Purpose:** prepare Hao to explain the research, lead the team discussion, and leave with a realistic pilot plan. Suggested meeting: 23 November 2026. Core-work target: 25 November. Presentation: 9 December. These are planning targets, not evidence that the pilot is already working.

Use the answers below as examples of sound reasoning, not as results to memorize. Ask each teammate what they actually read, built, or measured. The current agreed assignments are: **Hao** leads methodology and integration; **Thiện** leads research and owns reranking, with BM25 research a small part; **Quân** owns dense retrieval; **Tai** owns media processing. **Xuân Ngân’s** benchmark/evaluation role remains a proposal to confirm. BM25 implementation ownership is also open.

## 1. What Hao can say to open

“Our goal is to find out how well a shared search pipeline retrieves evidence from messages, PDF text, and audio and video transcripts. Today we need to agree on the data, comparisons, metrics, handoffs, and remaining owners. We will separate what a paper reports, what we propose to test, and what our own pilot has actually shown. We aim to freeze core work on November 25 so we have time to prepare for December 9.”

## 2. Hao’s anchor paper: RDQA

**Paper:** Gao et al., [Can Your Agent Read the Source Faithfully? Benchmarking MLLM Agents on Source-Grounded Multimodal Retrieval](https://aclanthology.org/2026.emnlp-main.1855.pdf), EMNLP 2026.

**Research question.** Can agents find and access the right raw document, audio, or video source, process it, and answer using evidence from that source? The concern is that an answer may be correct because the model already knew it or saw a summary, without actually reading the required file.

**Design.** RDQA has 1,350 question–answer pairs across documents, audio and video, 20 task scenarios, and nine capability families. The authors evaluated 12 agent configurations: six model backbones across two agent scaffolds. The setting involves locating raw files and using tools, rather than only ranking chunks from a fixed local corpus. See the paper’s benchmark and experiment sections, pages 3–6.

**Main finding.** The authors report 24.0% adjusted accuracy for their best generic agent and 41.1% for the specialized RDQA-Skill baseline. These numbers belong to that paper’s models, benchmark, and evaluation, not ours. The key practical lesson is to inspect source access and evidence, not only whether the final answer is correct.



**How PLR works.** Parametric Leakage Rate (PLR) is the fraction of correct answers whose execution trace does not meet the paper’s source-access check. Its check looks for the matching source file by hash or gold URL and a parsing-tool call; adjusted accuracy is raw accuracy multiplied by (1 − PLR). A trace that passes this check does not by itself prove that every answer claim follows from the retrieved content. The authors acknowledge that acceptable alternate sources can be counted as leakage, so the metric can overestimate shortcuts. They also ran each configuration once without variance estimates; small score differences should not be treated as reliable rankings. See pages 5–6 and limitations on page 9.

**How to apply it.** Keep source IDs and original pages/timestamps attached to every chunk and inspect whether retrieved evidence supports the answer. Record both the retrieval outcome and the eventual answer separately. Accept legitimate alternate evidence in our annotation rules. Our first experiment is a fixed, text-index retrieval pilot including messages; RDQA studies a broader web-agent task and does not directly establish the quality or novelty of our approach. We should not report PLR unless we implement and validate a suitable trace-based protocol.

**Expected discussion answer:** “The paper warns that correct answers alone can be misleading. Our retrieval score should check source-linked evidence, and a separate answer review should check whether claims follow from it.”

## 3. Supporting paper: BEIR

Thakur et al., [BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/65b9eea6e1cc6bb9f0cd2a47751a186f-Paper-round2.pdf), NeurIPS 2021, compares retrieval approaches across 18 text retrieval datasets and 10 systems. The authors report BM25 as a robust baseline, while reranking and late-interaction approaches perform strongly on average at higher computational cost. These are results across their datasets; they do not predict the winner on our corpus.

**What Hao should explain:** “Heterogeneous” in BEIR refers to diverse text tasks and domains; it is not an evaluation of our four raw media sources. Its lesson for us is to retain a lexical baseline, use the same evaluation conditions, report results by category, and show the quality–latency trade-off. BM25 implementation still needs an owner.

## 4. Foundations Hao must be able to explain

**What is the pipeline?** Messages and files → extract or transcribe text → retain source ID and location → divide into shared chunks → retrieve candidates using BM25 or dense embeddings → optionally rerank dense candidates → evaluate ranked evidence → optionally generate and assess an answer. Tai supplies processing output; Quân supplies dense results; Thiện supplies reranking. The owner of BM25 implementation needs confirmation.

**What is BM25?** A lexical ranking method based on term matching and statistics. It is useful as a baseline for names, dates, identifiers, and exact wording; its quality on our data must be measured.

**What is dense retrieval?** An encoder represents queries and chunks as vectors; a similarity function ranks candidate chunks. BGE-M3 supports dense, sparse, and multi-vector retrieval; the proposed primary condition uses its dense output. The [BGE-M3 paper](https://aclanthology.org/2024.findings-acl.137/) supports its model design and evaluation, not a claim that it will win on our pilot.

**What is reranking?** A second model scores a query and each candidate together, then changes their order. It cannot recover evidence missing from the candidate set. For H2, Quân supplies the same dense top 50 to Thiện; compare dense top 10 with reranked top 10 and report both quality and time.

**What is a chunk?** A searchable piece of extracted text. Each result should retain a stable chunk ID, source ID, and original message/page/time location. Choose and record chunk rules before scoring. Keep method comparisons on the same chunks.

**What is an evidence group?** A necessary fact for answering a particular question. If a question requires a requirement from a PDF and a rationale from an audio transcript, it has two groups. Each group can have more than one acceptable passage. A result is complete only if all groups are represented.

**What can the pilot prove?** A 20–30-question set can expose broken interfaces, annotation problems, and examples of success or failure. It cannot establish broad superiority across methods and modalities. Report the number of queries, independent evidence cases, and subgroup counts. Do not present hypotheses as findings.

## 5. Hypotheses and expected explanations

### H1: dense versus BM25

**Proposed hypothesis:** Dense retrieval outperforms BM25 on semantically phrased questions, while BM25 remains competitive for exact identifiers.

**Run:** Use the same corpus, chunks, questions, labels, and top 10; compare BM25 and Quân’s dense condition separately on semantic and exact-identifier questions. Report nDCG@10 and Recall@10, query counts, and per-query differences. Agree in advance what “competitive” means; absent a defensible margin, discuss that clause descriptively.

**Against the hypothesis:** dense shows no benefit on the semantic subset, or BM25 fails the pre-agreed competitive criterion on exact identifiers. A tiny subset cannot support a strong general claim either way.

### H2: adding a reranker

**Proposed hypothesis:** Adding a reranker improves ranked relevance but increases retrieval latency.

**Run:** Quân provides dense top-50 candidates. Compare their first 10 with Thiện’s reranked top 10 from the same list. Use nDCG@10 for ranking quality; record candidate evidence coverage@50, reranker time, and total latency under the same hardware, warm-up, and timing rules.

**Against the hypothesis:** ranked relevance does not improve, or latency does not increase. Report both parts even if only one holds. If gold evidence never enters top 50, identify that as candidate retrieval failure rather than reranker failure.

### H3: transcript errors

**Proposed hypothesis:** Transcript errors reduce retrieval effectiveness, with larger effects when errors alter important evidence terms.

**Run:** Tai prepares corrected and ASR transcripts of the same recordings, with aligned time windows. Put only one transcript version in the index per run. Keep queries, other sources, retrieval settings, labels, and segmentation consistent. Measure WER using an agreed normalization rule, then compare retrieval Recall@10 and Complete Evidence@10 on matched cases. Predefine critical terms such as names, numbers, identifiers, negation, or key relations.

**Against the hypothesis:** the ASR condition does not reduce retrieval quality, or the predefined critical-term subgroup does not show a larger loss. With very few recordings, describe examples and uncertainty. If matched recordings cannot be prepared, mark H3 untested rather than comparing unrelated audio.

### H4: cross-source evidence

**Proposed hypothesis:** Cross-source questions are harder to retrieve completely than single-source questions.

**Run:** Use one unified corpus without giving the retriever the gold source type. Compare Complete Evidence@10 for answerable single-source and cross-source questions. Record required group count, query type, and sample sizes; match question intent where possible.

**Against the hypothesis:** cross-source completeness is not lower in this pilot. Cross-source questions need more evidence groups by definition, so a difference does not isolate a causal effect of media type.

## 6. Metrics in plain language

| Measure | What it tells us | Question Hao should ask |
|---|---|---|
| nDCG@10 | Whether relevant items are ranked high in the first 10 | “What relevance grades and labels are we using?” |
| Recall@10 | The fraction of annotated relevant items found in the first 10 | “How are duplicate or alternative passages counted?” |
| Complete Evidence@10 | Whether top 10 covers every required evidence group | “What are the required groups, and what alternatives count?” |
| Candidate coverage@50 | Whether the candidate pool contains evidence for every required group | “Could the reranker have seen all necessary evidence?” |
| WER | Word substitutions, deletions, and insertions divided by reference words | “How did we normalize and tokenize the language?” |
| p50/p95 latency | Median and slower-tail query time | “What timing boundary, hardware, warm-up, and number of runs?” |
| Processing coverage | Whether required source evidence became searchable text | “Was this a processing miss or a retrieval miss?” |

Score unanswerable questions separately; the denominator for evidence recall is not defined when no relevant evidence exists. The team should document how alternatives are scored and manually check examples before trusting an automated table.

## 7. What to ask each teammate

### Thiện — research and reranking

Ask: “What did the paper compare, and what is the strongest conclusion we can carry into our study? What does the reranker consume and return? What happens if Quân’s candidate list misses the evidence? How will you measure its added time?”

A useful answer includes the paper’s conditions and limits, a query plus candidate-list input, ranked chunk IDs with locations as output, a model/configuration note, and a before/after example or a clearly identified blocker. BM25 research is a small part of Thiện’s broader research role; do not assume this automatically assigns the BM25 implementation.

### Quân — dense retrieval

Ask: “How do BGE-M3 embeddings rank chunks? Which model revision, normalization and similarity will you use? Can you hand Thiện the exact same top-50 candidates used for the dense comparison? Do results preserve source locations?”

A useful answer includes a model explanation, fixed configuration, shared chunks, ranked candidate example and a dated handoff. Ask how semantic and exact-term queries will be compared. Quân owns dense retrieval; Thiện owns the reranker.

### Tai — media processing

Ask: “Show one available message, PDF page, audio transcript, and video transcript with a source location. Which extraction or transcription failures occurred? Do corrected and ASR text come from the same recording and aligned windows? How is WER calculated?”

A useful answer shows actual examples or a specific blocker, the processing settings, and a handoff to Quân and the benchmark owner. A scanned PDF or visual-only video information should be listed as a limitation if not processed.

### Xuân Ngân — benchmark and evaluation, if confirmed

Ask: “Show one single-source and one cross-source labelled question. What are the required evidence groups and acceptable alternatives? Who reviews labels? How are each metric’s numerator and denominator defined?”

A useful answer includes an annotation sheet, source locations, query counts, reviewer/adjudication plan, and a small hand-scored example. Confirm her role rather than treating the earlier proposed allocation as established fact.

## 8. Suggested meeting flow

| Time | Hao’s action | Capture |
|---|---|---|
| 0–5 | State the goal, target date, and decisions required | Meeting target and timekeeper |
| 5–15 | Confirm source scope and sample readiness | Available sources and limitations |
| 15–35 | Ask Thiện, Quân, Tai, and Xuân Ngân to show decision-relevant paper evidence or artifacts | Handoffs and blockers |
| 35–50 | Agree on methods, common data, chunking, and cutoffs | Comparison matrix and missing BM25 owner |
| 50–65 | Walk through H1–H4 and possible contrary outcomes | Hypothesis/metric decisions |
| 65–75 | Check labels, transcript pairs, source locations, runtime rules | Go/no-go for each condition |
| 75–85 | Assign work through November 25 | Owner, deliverable, acceptance check, due date |
| 85–90 | Read back decisions and confirm next check-in | Decision log and scope cuts |

## 9. Chair’s close and fallback

Read every action aloud: “Who owns it, what will they deliver, when, and how will we check it?” Confirm Quân → Thiện’s candidate handoff, a BM25 implementation owner, benchmark ownership, and whether matched ASR data exists. Record any unresolved point with an owner and a date.

By November 25, aim to save the frozen protocol, pilot labels, run configurations, preliminary results or explicit untested conditions, and limitations. If a critical method or data pair is unavailable, narrow the experiment and report the missing condition; do not invent results. November 26–December 8 is the planned presentation buffer, with the presentation on December 9.

**Notes:** Decision: ____________________  Owner: ____________________  Due: ____________________

**Next check-in:** ____________________  **Biggest blocker:** ____________________
