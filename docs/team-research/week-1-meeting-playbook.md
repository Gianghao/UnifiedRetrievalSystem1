# Week 1 research meeting: agenda and PM checklist

**Meeting type:** Week 1 progress review and methodology alignment  
**Facilitator:** Hao, project manager  
**Suggested length:** 90 minutes  
**Purpose:** Align the team on the agreed gap in heterogeneous media processing and retrieval, hear each member explain a relevant research paper, and decide which experiment conditions and variables must be fixed, varied, or recorded before Week 2 prototypes begin.

For the detailed operationalization of H1–H4, paired benchmark protocol, annotation rules, and metric definitions, use the [Week 1 experiment design pack](week-1-experiment-design-pack.md) during preparation and at the meeting.

## Meeting outcome

At the end of this meeting, the team should have:

- A shared explanation of the project's research gap: processing and retrieving evidence across heterogeneous media in one evaluation pipeline.
- A clear scope for messages, PDFs, audio transcripts, and video transcripts, including which source locations must survive processing.
- Five paper reports that show each member understands the method, study design, evidence, limitations, and relevance to our project.
- A map from H1–H4 to the proposed pilot and metrics, including what observations could contradict each hypothesis.
- An experiment-conditions matrix that labels each factor as varied, held constant, or recorded, with values/options, measurement, and an owner for unresolved decisions.
- Agreed source, chunk, and retrieval-result fields, plus a draft evaluation and annotation protocol for cross-source evidence.
- Week 2 deliverables with an owner, acceptance check, dependency, and due date, along with recorded risks and decisions.

## Ask each member to prepare

Bring one research paper that you have read closely and a five-minute explanation supported by a slide or short written note. Explain the paper's research question, method, data and experimental conditions, metrics, findings, and limitations in your own words. Then connect it to your workstream and state what the paper does not answer for our project. Bring any prototype or sample as supporting evidence, not as a substitute for the paper explanation. Keep published findings, your interpretation, and our untested hypotheses distinct.

Use the same report format:

1. **Paper:** Which paper did you study, and what question and method does it cover?
2. **Understanding:** What data, conditions, variables, metrics, results, and limitations matter to its conclusions?
3. **Project link:** Which part of heterogeneous media processing or retrieval does the paper inform, and what does it leave open?
4. **Decision or blocker:** Which experiment condition needs team agreement, and what could stop your next deliverable?
5. **Next handoff:** What will you deliver, to whom, by what date, and how will the team check it?

If a task is unfinished, report the remaining work and revised estimate. Do not report only a percentage complete.

## Proposed 90-minute agenda

| Time | Topic | Lead | Required output |
|---|---|---|---|
| 0–5 min | Open, confirm purpose, and set the meeting target | Hao | The team agrees to focus on media processing/retrieval and experiment readiness |
| 5–12 min | Restate the agreed research gap, four source categories, and four-week milestone | Hao | Scope and boundaries recorded; novelty debate deferred unless it changes the experiment |
| 12–42 min | Five paper reports: 4 minutes to explain the paper and 2 minutes for questions each | All; Hao keeps time | For each paper: method, study conditions, metrics, findings, limitations, and project relevance captured |
| 42–57 min | Connect H1–H4 to the pilot and proposed metrics | Hao with Xuân Ngân, Quân, and Tai | Hypothesis-to-metric map and disconfirming outcomes recorded |
| 57–77 min | Build the experiment-conditions matrix | All workstream owners | Each factor marked varied, held constant, or recorded; values/options, outcome measure, and owner captured |
| 77–84 min | Confirm processing and evidence interfaces across messages, PDFs, audio, and video | Thiện with Quân, Tai, and Xuân Ngân | Source IDs/locations, transcript variants, chunk fields, and evaluator inputs agreed or assigned |
| 84–88 min | Assign Week 2 work with acceptance checks and dates | Hao | Action log includes owners, dependencies, blockers, and due dates |
| 88–90 min | Read back decisions and confirm next check-in | Hao | Each owner confirms their next commitment |

Use the experiment-conditions matrix to separate what the team will compare from what it must keep consistent. Candidate factors to resolve include source mix, clean versus ASR transcripts, chunking, retrieval method, candidate and final top-k, query category, data split, annotation procedure, runtime hardware, and latency measurement. The team should choose values from the paper reports and pilot constraints rather than assume they are already settled. If discussion runs long, log the open decision with an owner and resolution date, then protect the final action review.

### Experiment conditions matrix

Use this table during the meeting. Add rows when the paper reports or pilot constraints identify another factor. “Recorded” means the team logs the value so results can be interpreted; it does not automatically become a comparison condition.

| Factor | Role: varied, fixed, or recorded | Options or setting to decide | Outcome or metric affected | Owner and decision date |
|---|---|---|---|---|
| Source category and source mix |  | Messages, PDFs, audio transcripts, video transcripts; single-source or cross-source | Per-source and cross-source retrieval quality |  |
| Transcript condition |  | Human-corrected or ASR; language and normalization | WER and retrieval metrics |  |
| Extraction and chunking |  | Page/time preservation, chunk size, overlap, text normalization | Evidence location, recall, ranking quality |  |
| Retrieval method and cutoffs |  | BM25, BGE-M3 dense, dense plus reranker; candidate/final top-k | nDCG@10, Recall@10, MRR@10, Candidate Recall@50 |  |
| Query set and evidence labels |  | Query categories, answerable status, required evidence groups | Complete Evidence@10 and per-category scores |  |
| Evaluation split and annotation review |  | Pilot split, label review sample, disagreement rule | Reproducibility and label reliability |  |
| Runtime and latency measurement |  | Hardware, batch size, warm/cold run, timing boundary | p50/p95 latency and resource use |  |

At the meeting, decide which rows are feasible for the first pilot and which need more research. Record exact values or leave a named owner and due date; avoid treating a blank as an agreed default.

## Round-robin report prompts

### Hao — research methodology and integration

- Which paper did you read that best frames heterogeneous media retrieval or its evaluation? Explain its question, design, evidence, and limits.
- Is our defined gap precise enough to scope a study across message, PDF, audio, and video evidence?
- Are H1–H4 measurable with the proposed pilot and metrics? What result would contradict each hypothesis?
- Which experiment conditions must be held constant, varied, or recorded for a fair comparison?
- What decisions does the team need today to start Week 2 work?

**Week 1 evidence to bring:** draft research framing, hypothesis-to-metric mapping, experiment matrix, and a first-pass architecture/interface view.

### Thiện — speech recognition and media processing

- Which ASR or multimodal-processing paper did you study? Explain its data, method, evaluation, findings, and limits.
- What did you learn about Whisper large-v3, its multilingual behavior, timestamp outputs, hardware needs, and limitations?
- Which audio/video sample can support a paired clean-versus-ASR comparison?
- How will you normalize transcripts and calculate WER?
- How will transcript segments preserve source IDs and start/end times? How will PDF extraction preserve page numbers?
- What consent, language, recording-quality, or processing constraint is the main risk?

**Week 1 evidence to bring:** model note, candidate data and processing plan, draft transcript/PDF metadata, and a WER protocol. A functioning full pipeline is a Week 2 target, not a Week 1 requirement.

### Quân — dense retrieval and embeddings

- Which embedding or dense-retrieval paper did you study? Explain the model method, training/evaluation setup, findings, and limitations.
- What evidence supports BGE-M3 as the dense-retrieval baseline, and which alternative is worth a bounded comparison?
- How should chunks, vector dimensions, normalization, similarity, and model version be controlled?
- How will dense results retain message/file IDs and page or timestamp locations?
- Which sample queries can reveal paraphrase, exact-term, and cross-source behavior?
- What memory, index-time, or query-latency limitation might constrain the pilot?

**Week 1 evidence to bring:** model comparison note, proposed chunk/vector settings, a draft result contract, and a small set of diagnostic queries.

### Tai — BM25, retrieval strategies, and reranking

- Which paper did you study on lexical retrieval, hybrid search, or reranking? Explain its comparison conditions and evidence.
- What should the BM25 baseline tokenize or normalize, and where should it be strong?
- What supports using BGE-reranker-v2-m3, and what is its runtime cost?
- Can the proposed dense top-50 then rerank-to-top-10 fit the available hardware and time?
- How will candidate recall, reranking latency, and end-to-end latency be reported separately?
- Should hybrid retrieval remain optional until the three primary conditions are working?

**Week 1 evidence to bring:** concise BM25/reranker notes, candidate and final top-k proposal, latency measurement plan, and interface dependencies.

### Xuân Ngân — benchmark, annotation, and evaluation

- Which evaluation or benchmark paper did you study? Explain its relevance labels, metrics, validation method, and limits.
- What precisely counts as relevant evidence, an acceptable alternative, and a complete answer for cross-source questions?
- How will answerable and unanswerable questions be represented?
- Which metrics can be computed reliably from the labels and returned rankings?
- How will labels receive a second-person review and disagreements get resolved?
- What synthetic or consented materials can form a 20–30 question pilot, and what will that small sample not support claiming?

**Week 1 evidence to bring:** draft metric definitions, annotation template, example single-source and cross-source labels, and a pilot corpus plan.

## Week 1 exit checks

Before closing, Hao should be able to check each item as complete or record an owner and due date:

- [ ] Every member has shared a concrete artifact or evidence-backed research note.
- [ ] Every member has explained a relevant paper's method, study conditions, metrics, findings, and limitations in their own words.
- [ ] The scope and primary research question are agreed by all five members.
- [ ] H1–H4 are mapped to proposed pilot metrics, with a possible disconfirming outcome recorded for each.
- [ ] The experiment conditions matrix identifies factors to vary, hold constant, and record; unresolved settings have owners and due dates.
- [ ] Retrieval methods and optional conditions are listed with the rationale and feasibility questions still open.
- [ ] The team has a draft common chunk/result schema with source IDs and locations.
- [ ] The pilot data plan covers all four source categories and records consent/privacy constraints.
- [ ] Xuân Ngân has a draft annotation and scoring protocol, including cross-source evidence groups.
- [ ] Week 2 component demonstrations each have an owner, due date, dependencies, and acceptance check.
- [ ] Decisions, risks, unresolved questions, and next meeting date are written down.

## PM checklist for every meeting

Use this before, during, and immediately after each team meeting. Keep one shared action log and decision log so commitments do not disappear into chat history.

### Before the meeting

- [ ] Check the four-week milestone calendar and list deliverables due before the next meeting.
- [ ] Review the prior action log. Mark items complete only when the promised artifact or evidence is available.
- [ ] Ask each owner to submit status, evidence link, blocker, next step, estimate, and any decision needed.
- [ ] Identify dependencies between ingestion, chunking/embeddings, retrieval, and evaluation; invite the owners needed to resolve them.
- [ ] Set an agenda with time for each owner and protect time at the end to assign dated actions.
- [ ] Flag any task that cannot be completed by its due date early enough to change scope, add help, or reorder work.

### During the meeting

- [ ] Hear from every owner, including work that is behind schedule. Ask for a visible artifact or concrete evidence.
- [ ] For each task, record the owner, deliverable, acceptance check, due date, status, dependency, and next action.
- [ ] Ask what changed since the previous update and what could make the current estimate wrong.
- [ ] Check that blockers have a person responsible for removing them and a date for the follow-up.
- [ ] Separate a finding from a hypothesis, assumption, or interpretation. Ask what evidence supports a claim.
- [ ] Check experimental fairness: same corpus, queries, chunking, labels, retrieval cutoff, and evaluation protocol across configurations unless a change is explicitly part of the experiment.
- [ ] Check that source type is not provided to retrieval as a hidden hint in the unified-index experiment.
- [ ] Keep retrieval results, answer generation, WER, and answer faithfulness as distinct measurements.
- [ ] Record decisions with rationale, affected tasks, decision owner, and any revisit condition.
- [ ] Park topics that do not affect the current milestone, assigning an owner and date if they need later research.
- [ ] Reserve the last minutes to read action items aloud; each owner confirms their commitment.

### After the meeting

- [ ] Send or save notes with decisions, action owners, dates, dependencies, risks, and the next meeting time.
- [ ] Update the four-week plan and action log on the same day.
- [ ] Follow up directly on critical blockers before they threaten the next milestone.
- [ ] Review promised artifacts against their acceptance checks; ask for a specific correction when an item is incomplete.
- [ ] Escalate schedule risk while there is still time to reassign work or narrow scope.
- [ ] Track unplanned scope changes so they do not silently displace required presentation deliverables.

## Status and escalation rules

Use simple statuses and record the reason:

- **On track:** The owner expects to meet the date, and current evidence supports that estimate.
- **At risk:** A named dependency, missing evidence, or likely rework threatens the date; record a mitigation owner and check-in date.
- **Blocked:** Progress requires a decision, resource, or external input; name who will resolve it and by when.
- **Done:** The artifact exists and meets its written acceptance check. “Code written” or “research read” alone is not acceptance evidence.

When a milestone turns at risk or blocked, decide whether to add help, reorder dependencies, reduce optional scope, or move the date. Record the choice and its effect on the Week 4 presentation. Do not silently omit a deliverable.

## Reusable meeting notes

**Date / week:**  
**Attendees:**  
**Milestone:**  
**Meeting target:**

| Owner | Deliverable | Status | Evidence reviewed | Acceptance check | Next action | Due date | Dependency/blocker |
|---|---|---|---|---|---|---|---|
| Hao |  |  |  |  |  |  |  |
| Thiện |  |  |  |  |  |  |  |
| Quân |  |  |  |  |  |  |  |
| Tai |  |  |  |  |  |  |  |
| Xuân Ngân |  |  |  |  |  |  |  |

**Decisions made:**

| Decision | Reason/evidence | Owner | Affected work | Revisit condition/date |
|---|---|---|---|---|
|  |  |  |  |  |

**Risks and blockers:**

| Risk/blocker | Schedule or quality effect | Mitigation owner | Follow-up date |
|---|---|---|---|
|  |  |  |  |

**Next meeting:**  
**Week 4 presentation impact:**
