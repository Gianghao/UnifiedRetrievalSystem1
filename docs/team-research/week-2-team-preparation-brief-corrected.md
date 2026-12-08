# Week 2 team preparation brief with corrected roles

**Project:** Unified retrieval across heterogeneous information sources  
**Prepared for:** Hao, Thiện, Quân, Tai, and Xuân Ngân  
**Presentation:** 9 December 2026  
**Working target:** finish core pilot work by 25 November; use the following two weeks for presentation preparation.

This document tells each person what to understand and bring to the second meeting. The suggested meeting is 23 November, with preparation shared by 20 November; confirm these dates together. The team has already reported its progress, so bring the evidence and decisions needed to move forward. A paper summary or example can be a draft; identify missing work and blockers honestly.

## Our shared goal

We want to find out how well one search pipeline retrieves evidence from text messages, PDF text, audio transcripts, and video transcripts. The initial study compares lexical search, dense search, and reranking, and checks how transcription errors and questions requiring multiple sources affect retrieval. Answers and citations are a later, secondary evaluation. The initial 20–30 question set is a feasibility pilot: its results should be described as preliminary.

**Working ownership:** Hao coordinates methodology and integration; Thiện leads research synthesis and owns reranking, with BM25 research as a small part; Quân owns dense retrieval and embeddings; Tai owns media processing. Xuân Ngân is provisionally listed for benchmark and evaluation based on the existing plan; confirm this with the team. The owner of the BM25 implementation is not confirmed: Hao should resolve this before the meeting or record it as a blocker.

## What everyone should bring

- A short explanation of a relevant paper or primary technical source: the question, method, data and conditions, evaluation, finding, limitation, and relevance to our pilot. Show the source or a specific table/section and distinguish the authors' results from your proposal.
- One concrete artifact relevant to your task, even if unfinished: a paper note, diagram, labelled question, processing sample, configuration, or result example.
- One decision needed from the team, one blocker if any, and the next deliverable with a realistic date.

## Hao — project lead and experiment integration

**Why this matters:** The pieces must answer the same research question under comparable conditions. A clear protocol prevents a change in data or settings from being mistaken for an improvement in a method.

**Prepare**

1. Write the shared pipeline in one line: source material → extracted text and source locations → common chunks → retrieval → optional reranking → ranked evidence and evaluation.
2. Bring a one-page comparison matrix for BM25, BGE-M3 dense, and dense plus BGE reranker. Propose the same corpus, eligible chunks, queries, labels, final top 10, and evaluation for each. Dense plus reranker should consume the same dense top-50 candidate list, subject to a documented feasibility decision.
3. Bring the H1–H4 mapping below and ask the team to agree on the comparison, measure, and a result that would count against each hypothesis. Define “competitive” for H1 before judging it, or treat that part descriptively.
4. Confirm handoffs between Quân’s dense retrieval and Thiện’s reranker, and confirm the owners for BM25 implementation, benchmark labels, and final scoring. Record the corpus, model versions, hardware, settings, and run outputs needed to reproduce a comparison.
5. Identify what can realistically be completed by 25 November and what should become a limitation if blocked. Prepare a decision log with owner, date, and acceptance check.

**Questions to answer:** What are we comparing? What changes and what must stay fixed? Can each returned result be traced to its original message, PDF page, or media time? How will we distinguish extraction failures from search failures? What can the small pilot support claiming?

**Bring to the meeting:** one-page experiment matrix; H1–H4 notes; open decisions and missing owners; a draft schedule through the freeze. **Expected result:** the team can choose a feasible shared protocol and identify a named owner for every critical path item.

**Read:** BEIR for comparing retrieval methods across text tasks (https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html); RDQA for source-grounded questions over documents, audio, and video (https://aclanthology.org/2026.emnlp-main.1855/). RDQA evaluates agent behaviour and does not directly reproduce our chat retrieval setup.

## Thiện — research lead and reranking

**Why this matters:** The group needs to explain why each method and measurement was chosen and what prior evidence actually supports. Research also reveals assumptions and limitations that can shape a fair pilot.

**Prepare**

1. Synthesize the research relevant to heterogeneous source processing and retrieval. For each selected paper, record its question, input sources, method, baseline, data, metrics, main finding, and limitation. Include at least one comparison-oriented retrieval paper and one source-grounding or media-processing paper.
2. Explain the roles of lexical retrieval, dense embeddings, reranking, and transcription in the overall pipeline. BM25 is one small baseline subsection within the full research synthesis.
3. Explain what BEIR's text-task heterogeneity does and does not say about a corpus containing messages, PDF text, and transcripts. Identify what RDQA covers and how its agent evaluation differs from this pilot.
4. Recommend practical comparison conditions, metrics, and likely failure cases grounded in the reading. Mark proposed choices separately from findings established by a paper.
5. Summarize why the team needs a shared corpus, evidence labels, traceable source locations, and a small pilot limitation statement.

**Questions to answer:** What exactly did each paper compare? Which data and metrics did it use? Which evidence applies to our project, and where does the analogy break? Why keep BM25 even if we use neural models? Which research decision needs the team's agreement?

**Reranking work:** Explain how a cross-encoder scores a query and candidate chunk, and propose or demonstrate BGE-reranker-v2-m3. Receive Quân’s dense top-50 candidates; return ranked chunk IDs, scores, and source locations. Record model version, hardware, precision, batch size, truncation, and separate reranking time. Show one before-and-after example or pseudocode, and explain that a reranker cannot recover evidence absent from the candidate pool. Compare the reranked top 10 against the dense top 10 from that same pool using nDCG@10, candidate evidence coverage@50, and latency.

**Bring to the meeting:** a concise research synthesis or 2–3 slides with linked sources, a method comparison, one useful paper figure or table, plus a reranker flow/configuration, example or pseudocode, and dependency on Quân’s candidates. **Expected result:** the team can justify the study and agree on a feasible reranking comparison without claiming a paper proves our hypothesis.

**Read:** BEIR (link above); BGE-M3 paper (https://aclanthology.org/2024.findings-acl.137/); RDQA (link above). For reranker usage, see the official FlagEmbedding examples (https://github.com/FlagOpen/FlagEmbedding/blob/master/examples/inference/reranker/README.md).

## Quân — dense retrieval and embeddings

**Why this matters:** Dense retrieval finds candidate evidence by comparing representations of the question and text. Its candidate list is both a primary experimental result and the input to Thiện’s reranker.

**Prepare**

1. Explain embeddings, similarity, and why dense search may retrieve semantically related passages with different wording. Explain that this is a hypothesis to measure, not a guaranteed result.
2. Study BGE-M3 and propose a dense-only configuration. Record the model revision, input limits and truncation, embedding normalization, similarity measure, hardware, and indexing/query settings. Its learned sparse mode is not the BM25 baseline.
3. Use the shared corpus and canonical chunks from Tai’s processing output. Preserve chunk ID, source ID, source type, and message, page, or timestamp location in each result.
4. Produce a ranked dense top-50 candidate list for each query if feasible, and supply the identical list to Thiện. Dense top 10 is the comparison against Thiện’s reranked top 10; keep candidate and final cutoffs fixed before scoring.
5. Prepare exact-identifier and semantic-paraphrase examples and discuss H1 with Hao and Xuân Ngân. Record query latency and indexing limitations. Use the same corpus and labels as the BM25 comparison.

**Questions to answer:** How are questions and chunks embedded? Which similarity and normalization settings are used? Can all four source categories be searched together? What exact candidate format will Thiện receive? What happens when the correct evidence is absent from the top 50?

**Bring to the meeting:** a short BGE-M3 paper explanation, dense retrieval flow and settings, one ranked example or prototype, candidate output format, source-location example, and a dated handoff to Thiện. **Expected result:** the team can evaluate dense retrieval fairly and feed the same top-50 candidates into the reranker, or has a clearly named blocker.

**Read:** BGE-M3 paper (https://aclanthology.org/2024.findings-acl.137/) and official model documentation (https://bge-model.com/bge/bge_m3).

## Tai — media processing

**Why this matters:** Search cannot recover evidence that was never extracted, and a result is difficult to verify if its page number or timestamp is lost. Processing failures must be visible separately from retrieval failures.

**Prepare**

1. Explain how messages, PDF pages, audio, and video speech become searchable text. Show source ID and original location for each available example: message ID, PDF page, or media start/end time.
2. For PDFs, describe text extraction and identify image-only pages, tables, or extraction failures. For video, describe audio extraction and speech transcription; frame understanding is outside the current pilot unless agreed otherwise.
3. Explain the selected ASR model, language settings, hardware, versions, normalization, and timestamp handling. Review Whisper's method and limitations rather than assuming published performance applies to our recordings.
4. If feasible, prepare human-corrected and ASR transcripts of the same recording with aligned time windows. Explain WER = (substitutions + deletions + insertions) / reference words; agree on language-appropriate tokenization and normalization.
5. List processing coverage, missing evidence, and location failures. Give Quân and the eventual BM25 implementation owner the agreed chunk or source schema, and give Xuân Ngân the source references needed for labels.

**Questions to answer:** Which files were processed successfully? Where can we inspect the original evidence? Are the clean and ASR transcripts from the same recording? Which errors affect names, numbers, negation, or technical terms? What is unsupported?

**Bring to the meeting:** one sample per available source type, source/location fields, one paired transcript sample if available, model/settings note, and a failure list. **Expected result:** the team can decide which sources are ready and whether H3 is feasible. If no matched transcript pairs exist, record H3 as not testable in this pilot.

**Read:** Whisper paper (https://arxiv.org/abs/2212.04356); FFmpeg documentation (https://ffmpeg.org/ffmpeg.html); documentation for the PDF extractor actually selected by the team.

## Xuân Ngân — benchmark and evaluation, subject to confirmation

**Why this matters:** A benchmark specifies what counts as relevant evidence, allowing the same results to be scored fairly. Clear labels also let the team see whether a multi-source answer has all necessary evidence.

**Prepare**

1. Build a draft sheet with question ID, exact question, source category, answerability, required evidence group(s), acceptable alternative passages, and message/page/time location. Keep source category for analysis; do not give the correct source type to retrieval as a hint.
2. Include single-source and cross-source questions, plus exact identifier and semantic wording where natural. Aim for 20–30 queries only if material and annotation time allow; report both query count and independent evidence cases.
3. Write an annotation rule: each required fact is an evidence group; alternatives within one group can satisfy the same fact. Arrange a second reviewer for cross-source labels and a sample of others; record disagreements and decisions before inspecting final rankings.
4. Define nDCG@10 (ranking quality), Recall@10 (fraction of annotated relevant items found), Complete Evidence@10 (all required evidence groups found), candidate evidence coverage@50, and p50/p95 latency. Specify how alternatives and unanswerable questions enter each denominator.
5. Agree on a result format with chunk ID, rank, source ID/location, score, method, configuration, and failure status. Prepare a small hand-worked scoring example to check the evaluator.

**Questions to answer:** What evidence is necessary? Can alternative passages establish the same fact? What if only one of two required sources is retrieved? Who reviews a label? What does the pilot's sample size prevent us from claiming?

**Bring to the meeting:** draft question/evidence sheet, two labelled examples including one cross-source case, metric definitions, review plan, query counts, and expected result schema. **Expected result:** the team can freeze a feasible benchmark and score each method using the same labels.

**Read:** BEIR paper and evaluator examples (https://github.com/beir-cellar/beir); RDQA paper (https://aclanthology.org/2026.emnlp-main.1855/) for source-grounding evaluation. Complete Evidence@10 is this project's proposed group metric and needs its own documented scoring rule.

## H1–H4 discussion card

| Hypothesis from the proposal | Pilot comparison | What to look at |
|---|---|---|
| H1: Dense helps semantic questions; BM25 remains competitive for exact identifiers | Same questions, corpus, chunks, and labels; compare BM25 and dense by wording category | nDCG@10 and Recall@10; define “competitive” in advance or report that clause descriptively |
| H2: Reranking improves relevance and increases latency | Dense top 10 versus reranked top 10 from the same dense top 50 | nDCG@10, candidate evidence coverage@50, reranking and total latency |
| H3: ASR errors reduce retrieval quality, especially when important terms change | Corrected and ASR text from the same recordings and questions, in separate indexes | WER, Recall@10, Complete Evidence@10, critical-term examples |
| H4: Cross-source questions are harder to retrieve completely | Single-source versus cross-source questions under the same retrieval setup | Complete Evidence@10 and group coverage; report number of evidence groups and sample sizes |

For each hypothesis, agree in advance what outcome would count against it. H4 is descriptive: cross-source items require more evidence groups, so a lower completeness score alone does not isolate a causal source effect. An incomplete pilot or a contrary result is still useful evidence.

## Meeting and deadlines

- **20 November — suggested pre-read:** each person shares their short note and artifact, or states what is missing.
- **23 November — suggested Week 2 meeting:** agree on source scope, evidence labels, methods, H1–H4 measures, ownership, run settings, and blockers.
- **24 November — target integration:** process available material and run the agreed comparisons on a frozen pilot if ready.
- **25 November — target core freeze:** save the preliminary results or clearly state what could not be tested; record sample sizes, configuration, processing failures, and limitations.
- **26 November–8 December:** prepare slides, rehearse, and check the demonstration. **9 December:** present.

These dates are proposed planning targets, not confirmation that any artifact or experiment is already complete. If pre-work or ownership is unresolved, Hao should narrow the pilot and record the impact rather than assume an unrun comparison succeeded.

## What Hao should confirm before closing

- [ ] Every person can explain their method or paper and has shown an artifact or named a blocker.
- [ ] The team has agreed what to compare and what stays fixed, including shared data, chunks, labels, and cutoffs.
- [ ] Quân’s dense retrieval to Thiện’s reranker handoff has a date and agreed format; BM25 implementation has a named owner and date.
- [ ] Each available source has traceable evidence locations; processing limitations are recorded.
- [ ] The benchmark reviewer, score definitions, and matched ASR feasibility are agreed.
- [ ] Each remaining task has an owner, deliverable, acceptance check, and due date.
- [ ] The team knows which results will be preliminary and what happens if the 25 November freeze is at risk.
