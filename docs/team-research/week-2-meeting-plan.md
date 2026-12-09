# Week 2 meeting plan

**Role correction:** Use the [corrected preparation brief](week-2-team-preparation-brief-corrected.md) for current assignments. Quân owns dense retrieval; Thiện leads research and owns reranking; Tai owns media processing. Earlier role assignments in this meeting plan are superseded where they differ.

**Presentation date:** Wednesday, December 9, 2026  
**Target for finishing core research and pilot results:** Wednesday, November 25, 2026  
**Suggested Week 2 meeting:** Monday, November 23, 2026  
**Chair:** Hao

## Purpose

The team has already divided the work and shared progress. Use this meeting to settle the remaining experiment decisions, check that the workstreams fit together, and assign the last tasks needed to freeze the pilot by November 25. Do not spend the meeting repeating status reports.

## What the meeting should conclude

By the end, the team should have:

1. A frozen pilot scope: messages, PDFs, audio transcripts, and video transcripts, with source locations preserved. Video-frame retrieval stays out unless the team explicitly changes scope.
2. A benchmark plan with the pilot questions, evidence labels, answerability rules, and a reviewer for disputed labels.
3. A fixed comparison matrix: BM25, BGE-M3 dense retrieval, and dense retrieval followed by reranking. The reranker should use the same dense top-50 candidates and return a top 10, unless the team records a technical reason to change those cutoffs before scored runs.
4. Agreed measures: nDCG@10, Recall@10, Complete Evidence@10, p50/p95 retrieval latency, and WER for the paired transcript subset. Keep processing coverage separate from retrieval quality.
5. A clear go/no-go decision for each input source and method, with one owner and a due date for every remaining blocker.
6. A short list of results, limitations, and figures that will go into the December 9 presentation.

Treat the 20–30 question set as a pilot. The meeting should agree how to describe the sample size and avoid claiming broad or statistically conclusive superiority from it.

## Pre-meeting work

To protect the November 25 finish, each owner should share the evidence below by **Friday, November 20**. Keep each note to one page or one short demo; flag missing items instead of polishing them.

| Owner | Bring to the meeting |
|---|---|
| **Hao — project lead and integration** | Current experiment matrix, unresolved decision list, one-page run record template, and confirmation of who owns the minimum BM25 implementation if it is not already available. |
| **Thiện — research synthesis; BM25 is a small part** | A concise synthesis of the research relevant to the agreed question: what methods the papers tested, their conditions and measures, what applies to our pilot, and key limitations. Include BM25 as a short baseline subsection, not as the main research focus. |
| **Quân — reranker algorithm** | A simple flow or pseudocode for candidate reranking, required inputs/outputs, chosen model/configuration, how it consumes the dense top-50, and how reranker time will be measured. Include one example ranked before and after reranking if available. |
| **Tai — media processing** | A small inspectable example for each available input type: extracted PDF text with page number, audio transcript with timestamps, video audio transcript with timestamps, and a message record. List failures, supported languages, model/settings, and any missing input type. |
| **Xuân Ngân — benchmark and evaluation** | Current question/evidence sheet, counts by source and question type, annotation guide, review status, metric definitions, and the evaluator's expected results format. |

Everyone should read their assigned paper closely enough to explain the research question, method, data/conditions, metrics, findings, limitations, and relevance in their own words. In the meeting, show the part that changes a pilot decision; do not give a general progress recap.

## Suggested 90-minute agenda

| Time | Discussion | Decision or output |
|---|---|---|
| 0–5 min | Hao states the target date and meeting decisions. Confirm that progress updates have already been shared. | Agreement on the purpose and timekeeper |
| 5–15 min | Confirm scope and freeze what the pilot will process. Review any privacy, consent, language, or hardware limits. | Source list and exclusions recorded |
| 15–35 min | Review only decision-critical evidence: Tai's processing samples, Quân's reranking flow, Xuân Ngân's benchmark sheet, and Thiện's research findings. | Interfaces and unresolved blockers identified |
| 35–50 min | Freeze the benchmark comparison and the conditions that must stay the same. | Methods, candidate/final cutoffs, corpus, chunks, queries, and labels agreed |
| 50–65 min | Walk through H1–H4. For each, say what is compared, which metric answers it, and what result would count against it. | Hypothesis-to-metric sheet completed |
| 65–75 min | Check benchmark readiness: question count, evidence labels, transcript pairs, source locations, and run logging. | Go/no-go for each source and method |
| 75–85 min | Assign the remaining work through November 25. | Owner, deliverable, acceptance check, and date for each task |
| 85–90 min | Read decisions aloud and confirm the post-freeze presentation work. | Decision log, next check-in, and freeze date confirmed |

## Decisions to settle in the meeting

Keep this list visible and mark each item **decided**, **assigned**, or **blocked**:

- [ ] Are the four source types present in the pilot corpus, and which processing limitations must be stated?
- [ ] Are source IDs and page/time locations retained from processing through ranked results?
- [ ] Are the same chunks, corpus, queries, evidence labels, and cutoff rules used for all retrieval methods?
- [ ] Is the reranker receiving the same dense top-50 candidate list as the dense-only condition?
- [ ] Who provides the minimum BM25 run if it is not already ready? This is separate from Thiện's small BM25 research subsection.
- [ ] Are there paired corrected/ASR transcripts from the same recordings? If not, record H3 as not testable in this pilot rather than comparing unrelated recordings.
- [ ] Are cross-source questions labelled with separate required evidence groups and acceptable alternatives?
- [ ] Are primary metrics, WER normalization, and the latency timing boundary written down before runs?
- [ ] Can every result be reproduced from a recorded corpus/version, model/configuration, and run file?
- [ ] What must be cut if a blocker threatens the November 25 freeze?

## Work and dates after the meeting

| Date | Milestone | Acceptance check |
|---|---|---|
| **Nov 20** | Pre-meeting artifacts shared | Each owner has provided the item listed above or named the missing dependency. |
| **Nov 23** | Week 2 meeting and protocol lock | Decision log names fixed settings, open questions, owners, and due dates. No result has been used to tune the frozen test questions. |
| **Nov 24** | Integrated pilot run | All available source types enter the shared format; the three primary retrieval conditions run on the same frozen query/evidence set; failures are logged. |
| **Nov 25** | Core work freeze, two weeks before presentation | Preliminary result table, processing-versus-retrieval failure summary, limitations, and presentation storyline are saved. New feature work stops unless it fixes a blocker to the core result. |
| **Nov 26–Dec 2** | Explain and polish results | Slides show method, sample sizes, metrics, latency, examples, and limitations. Validate every chart against the run files. |
| **Dec 3–6** | Rehearse | Each member presents their section; time the full talk and test the demo on the presentation setup. |
| **Dec 7–8** | Final check | Freeze slides, prepare screenshots or a demo fallback, and practise likely questions. Avoid adding new experiment conditions. |
| **Dec 9** | Presentation | Present observed pilot results as preliminary and distinguish them from hypotheses. |

### Important timing constraint

The November 25 target is achievable only if the data, labels, and component examples are ready before the November 23 meeting. The meeting should approve and connect prepared work, not start annotation or implementation. If that pre-work is not ready by November 20, Hao should narrow the pilot at the meeting and preserve the two-week presentation buffer.

## Short action log

| Owner | Deliverable by Nov 25 | Acceptance check | Due | Status/blocker |
|---|---|---|---|---|
| Hao | Frozen protocol and integrated run record | Another teammate can identify corpus, settings, results, and failures for each run | Nov 25 | |
| Thiện | Research synthesis for method justification | Claims trace to papers; BM25 remains a short baseline section | Nov 24 | |
| Quân | Reranker condition and result output | Same dense candidate pool; final ranking and latency are recorded | Nov 24 | |
| Tai | Source-processing outputs and limitations | Source IDs plus page/time locations are present; failures are listed | Nov 24 | |
| Xuân Ngân | Frozen pilot labels and score table | Question counts and evidence-group rules are visible; scores can be reproduced | Nov 25 | |

## How Hao should close the meeting

“We are freezing the pilot by November 25 so we have two weeks to prepare the December 9 presentation. We have agreed what will be compared, what will stay fixed, and who owns each remaining item. Please confirm your deliverable, acceptance check, and date. Anything that cannot meet the freeze goes into the limitation list or is explicitly cut from this pilot.”
