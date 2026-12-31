# Labelling guideline: retrieval-tax v1

> **Status: APPROVED by the owner on 2026-12-16.** Claude drafted it on 2026-12-14 under R-3 cl.2,
> which lets Claude draft labelling guidelines for the owner's approval. It applies from that
> approval. Item drafting (S3) doesn't start until the owner separately authorises it;
> its target size was approved on 2026-12-15 (§1; D-5; README annotation step 2).
> Revised on 2026-12-14 with the owner's directions of that date, marked [Directed], and on
> 2026-12-15 with the decisions the owner approved that day, marked [Approved], and with the tooling
> plans the owner accepted later that day, marked [Plan accepted], and on 2026-12-16 with the
> owner's rulings on those plans, dated where they apply. The owner approved the
> guideline as a whole on 2026-12-16.

> **AMENDED on 2026-12-23 by R-3 amendment 1** (R-3 A1; §10). Claude is now the annotator of record for
> this set, and two isolated Claude passes replace the owner's labelling and the 14-day relabel. This is a
> **reduction in assurance** that the owner accepted. The result is an **AI-annotated dataset**, not a
> human-verified gold standard, for engineering evaluation only until a human audit has been completed.
> The full rule is in `content/eval/evidence-packs/README.md`. What supports a question, the scope, the
> target, the floor and the coverage plan are unchanged.
> **Annotation hasn't started.** This amended text and the tooling this set needs (Plans A, C and D) are
> committed. S4 still waits for the outstanding points in §9 and the owner's go-ahead.

| Field | Value |
|---|---|
| Set | retrieval-tax |
| Version | v1 |
| Guideline status | APPROVED by the owner on 2026-12-16. Incorporates the owner's decisions of 2026-12-15 and 2026-12-16. Amended on 2026-12-23 by R-3 A1; the owner committed the amended text (`7f3c722`). Updated on 2026-12-23 for Plan D and RP6, and for the owner's rulings of 2026-12-25 and 2026-12-31 (§10) |
| Approved by the owner on | 2026-12-16 |
| Target size (items) | **40** [Approved: owner, 2026-12-15]: the intended total number of items in the first-labelled set. Floor 20. Never lowered; see §1 |
| Drafted by | Claude, 2026-12-14 (R-3 cl.2) |
| Annotator of record | Claude, in two isolated passes (R-3 A1). No human verifies individual labels |

**Markings**
- **[Ruled: source]** restates a settled owner decision or an owner-approved document, such as the
  evidence-pack README or TEMPLATE. This guideline doesn't change it. The planning baseline is never
  cited under this marking.
- **[Baseline: plan …]** restates content of the EF-2c.2 plan that the owner accepted on 2026-12-14
  as the planning baseline (revision 2, with the owner's six corrections). That acceptance is not a
  separate owner ruling on the content, and it doesn't authorise execution. The content is kept as
  the plan states it; the owner confirmed it as written here by approving this guideline (2026-12-16). When a
  statement has both kinds of source, one tag separates them: [Ruled: …. Baseline: …].
- **[Directed: owner, 2026-12-14]** marks a rule the owner directed, on 2026-12-14, to be written
  into this draft. It was recorded in the decision log on 2026-12-15 (§2, "EF-2c.2 guideline
  decisions"). It applies as part of this guideline, approved by the owner on 2026-12-16.
- **[Approved: owner, 2026-12-15]** marks a decision the owner approved on 2026-12-15, from Claude's
  recommendation report of that date, recorded in the decision log (the same entry). A rule
  that goes beyond the report says so (F3, in the P3 rule). The
  guideline as a whole was approved by the owner on 2026-12-16, and the decision applies to labelling
  as part of it.
- **[Plan accepted: owner, 2026-12-15]** marks a tooling design the owner accepted later on
  2026-12-15: Plan A (the cross-set check), Plan B (step X) and Plan C (O-4's empty relabel),
  recorded in the decision log ("EF-2c.2 tooling plans A, B and C"). Accepting a design doesn't
  build it. Each plan is built only with the owner's separate authorisation, in the order A, C, B,
  and a command named under this marking doesn't exist until its plan is built. Plans A and C are
  built and committed (`c4fa67f`, `5771f0d`). Plan D came later, under R-3 A1, and is built and committed
  too (`600c7d3`).
- **[Ruled: PD-n]** marks one of the owner's Plan D rulings, PD-1 to PD-7, of 2026-12-23. The README
  ("Evidence checks") states them, and the decision log records them ("EF-2c.2 Plan D as built").
- **[Amended: R-3 A1, 2026-12-23]** marks text changed to apply R-3 amendment 1, which the owner decided
  on 2026-12-23. An older source tag beside it shows where the rule came from before the amendment.
- **[Repository: source]** states a fact about the repository as built (code, schema, data, manifest
  or front matter). It is not an owner ruling.
- **OUTSTANDING** marks an approval or action still needed before a named step. §9 lists
  every review point, resolved or outstanding.

**Sources:**
- decision log §2, "R-3 amendment 1", and the README's section of that name (owner, 2026-12-23);
- decision log §2: R-2, R-3, Q-2, D-5 to D-8, O-4 to O-7, D-9, the O-5 clarifications, and "EF-2c.2 plan
  accepted as the planning baseline" (the accepted baseline plan, revision 2, 2026-12-14);
- `content/eval/evidence-packs/README.md` and `TEMPLATE.md` (owner-approved, `e2c622d`);
- EF TDD §2.4 and §5.2.1;
- `orchestrator/src/surakshasetu/eval/sets.py` and `kb/golden.py` as built (`960ede2`);
- `orchestrator/src/surakshasetu/eval/evidence.py` and `sets.py`'s `evidence` command as built (`600c7d3`);
- `content/seed/kb/review-manifest.yaml`;
- the owner's directions of 2026-12-14, marked [Directed], and the owner's decisions of 2026-12-15,
  marked [Approved]: decision log §2, "EF-2c.2 guideline decisions".

## 1. Scope
- **Set:** retrieval-tax, a held-out evaluation set. It never calibrates a threshold, and the
  calibration path never reads it [Ruled: R-2 cl.2, cl.6].
- **Language:** English only. Every item is `language: en` [Ruled: R-2 cl.2. Repository: `eval-sets-check`
  enforces it].
- **Floor:** at least 20 items. That is a floor, not evidence of quality [Ruled: R-2 cl.4; EF §5.2.1].
- **Target size.** The floor and the target are different numbers.
  - **The floor** is the minimum above. It is unchanged and never lowered [Ruled: R-2 cl.2, cl.4;
    EF §5.2.1].
  - **The target is 40 items** [Approved: owner, 2026-12-15]: the intended total number of items in
    the first-labelled set [Directed: owner, 2026-12-14]. D-5 has a target decided before item
    drafting [Ruled: D-5]; drafting still waits on the owner's separate S3 go-ahead.
  - **First labelling can't be declared complete while the set is below its approved target**
    [Directed: owner, 2026-12-14].
  - **Once approved, the target is not lowered** [Baseline: plan S2. Directed: owner, 2026-12-14].
    D-5 itself doesn't state this rule.
  - **Raising it** is allowed before first labelling is complete, with a dated reason and updated
    coverage counts (§6.2) recorded in this guideline [Directed: owner, 2026-12-14].
  - **D-8 and R-2 cl.8 still govern later changes.** Once first labelling has begun, an addition or
    edit follows §7, S7: no 14-day clock applies [Amended: R-3 A1, 2026-12-23] [Ruled: D-8.
    Directed: owner, 2026-12-14]. After freezing, any change is a new version with a new pack
    [Ruled: R-2 cl.8].
  - **If the target can't be reached,** the work stops and the shortfall is reported for a separate
    owner decision. The target is never silently lowered, and the set is never declared complete
    below it [Directed: owner, 2026-12-14].
- **Changing this guideline after approval** [Approved: owner, 2026-12-15]:
  1. **Before S4:** the owner approves the change, and it is recorded with its date and reason in
     this guideline (§10) and in the decision log. Raising the target is one such change.
  2. **From S4 to L:** the same, and pass A rechecks every item already labelled before first
     labelling is declared complete [Amended: R-3 A1, 2026-12-23].
  3. **From L to the end of S8:** no change. If one is unavoidable, the owner approves it and the set
     restarts: the guideline is changed, both passes are redone in new sessions, and a new L is set
     [Amended: R-3 A1, 2026-12-23].
  4. **After S8:** v1 isn't changed. The change applies to the next set version (R-2 cl.8), so the
     first labels and the relabel rest on one guideline.
- **Snapshot:** `tax-2026-09-29` [Baseline: plan §2. Repository: the review manifest].
  - The Step 11 record gives 48 chunks from 9 documents.
  - It has been verified live: S1 on 2026-12-20, and its chunk ids by hash on 2026-12-23 (RP6).
  - The held-out file names the snapshot its gold chunk ids were read from [Ruled: README, R-2 cl.2].
- **Set file:** `content/eval/sets/retrieval-tax/v1/questions.yaml` [Ruled: D-1, D-6.
  Baseline: plan §2].
- **Annotation files** in `content/eval/annotation/retrieval-tax/v1/` [Ruled: D-6, O-6a]:
  `guideline.md`, `drafts.yaml` (further drafts in `drafts-2.yaml`, `drafts-3.yaml`, …),
  `blind-copy.yaml`, `mapping.yaml`, `relabel.yaml` and `agreement.txt`.
- **Annotation record files** [Amended: R-3 A1, 2026-12-23]: `run-record.yaml`, `evidence-a.yaml`,
  `evidence-b.yaml`, `omission-check.yaml`, `adjudication.yaml` and `first-labels.yaml`, in the same
  folder (README, R-3 amendment 1).
- **Evidence pack:** `content/eval/evidence-packs/retrieval-tax-v1.md` [Ruled: D-9].
- **Calibration file:** `content/golden/retrieval/tax.yaml`.
  - Its English rows calibrate, and the file is never edited. Here it is used only for the leakage
    comparison [Ruled: R-2 cl.1].
  - Its Hindi and Hinglish rows are in neither the calibration set nor this set. How they are used is
    R-4, which is open.
- **Gates:** the set counts toward a gate only from the owner's approval of its pack [Ruled: R-2
  cl.9]. That approval switches no gate: the switch is D-14 (open) and EF-2d.

## 2. Roles [Ruled: R-3 A1; D-6] [Amended: R-3 A1, 2026-12-23]
- **The owner:**
  - approves this guideline, its target size and any change to it;
  - authorises the tooling, the start of annotation and any Docker use;
  - rules on a failed agreement, a shortfall, a model substitution and any exception for an unresolved
    question;
  - decides on the packs submitted, together or in parts, with a separate record in each evidence pack;
  - makes every commit, and starts every session [Ruled: owner, 2026-12-25].

  The owner assigns, reviews and adjudicates no individual label.
- **Claude is the annotator of record,** in separate sessions isolated from each other:
  - **pass A** assigns every first label (S4);
  - **pass B** labels the blind copy (S8);
  - **the omission check** examines the chunks neither pass selected (S9);
  - **two adjudicators** each rule on every disagreement and omission finding (S10).
- **The coordinator, a further Claude session:**
  - runs the mechanical checks, prepares the blind copy and runs the agreement arithmetic;
  - decides duplicate dispositions, borderline O-5 cases, borderline English words and restatement
    classes, and records each one with its reason. When it is uncertain, the item is excluded, or
    replaced before first labelling is complete;
  - records coverage, provenance and disputes, and writes the pack and the report;
  - selects no label.
- **No Claude session:**
  - calls the passes independent, or presents its adjudication as proof of correctness;
  - turns an unresolved question into a label;
  - gives an annotation session another session's output, the mapping, or drafting or review history;
  - overrides an explicit ruling the owner has already made;
  - puts labels in chat or in `docs/`;
  - runs a Git command, read-only ones included [Ruled: owner, 2026-12-25].
## 3. The corpus in scope
Only the documents the review manifest lists as `approved` in the tax collection [Baseline:
plan S2. Repository: the review manifest]. The statute, tax-year and regime columns come from each source file's
front matter.

| doc_id | Title | Type | Statute | `tax_years` | `regime` | Effective from |
|---|---|---|---|---|---|---|
| `ita2025-s123` | Income-tax Act 2025: Section 123 (DUMMY excerpt) | statute | ITA2025 | 2026-27 | old | 2026-04-01 |
| `ita2025-sch-xv` | Income-tax Act 2025: Schedule XV (DUMMY excerpt) | statute | ITA2025 | 2026-27 | old | 2026-04-01 |
| `ita2025-s202` | Income-tax Act 2025: Section 202 (DUMMY excerpt) | statute | ITA2025 | 2026-27 | new | 2026-04-01 |
| `ita2025-sch-ii-li` | Income-tax Act 2025: Schedule II, life insurance proceeds (DUMMY excerpt) | statute | ITA2025 | 2026-27 | both | 2026-04-01 |
| `ita1961-s80c` | Income-tax Act 1961: Section 80C (DUMMY excerpt, superseded) | statute | ITA1961 | 2024-25, 2025-26 | old | 2024-04-01 |
| `ita1961-s80ccc` | Income-tax Act 1961: Section 80CCC (DUMMY excerpt, superseded) | statute | ITA1961 | 2024-25, 2025-26 | old | 2024-04-01 |
| `ita1961-s10-10d` | Income-tax Act 1961: Section 10(10D) and section 194DA (DUMMY excerpt, superseded) | statute | ITA1961 | 2024-25, 2025-26 | both | 2024-04-01 |
| `cbdt-transition-faq-2026` | CBDT Transition FAQs on the Income-tax Act 2025 (DUMMY) | faq | ITA2025 | 2025-26, 2026-27 | both | 2026-04-01 |
| `counsel-note-2026` | Tax counsel note: life insurance under the Income-tax Act 2025 (DUMMY) | explainer | ITA2025 | 2025-26, 2026-27 | both | 2026-09-01 |

- **The 1961 Act documents are in scope.** Their titles say "superseded", but the manifest keeps them
  in force as documents (`effective_to` null), and their front matter lists the tax years 2024-25
  and 2025-26 [Repository: the review manifest; the front matter; Step 11 D7].
- **Not in scope:**
  - any document in the regulatory or product collection;
  - anything else outside `tax-2026-09-29`.

## 4. The label

### 4.1 The set file's schema [Repository: `kb/golden.py` `GoldenSet`, `extra="forbid"`. Baseline: plan correction 3]
```yaml
collection: tax
snapshot_id: tax-2026-09-29
questions:
  - id: tax-en-v1-NNNN
    language: en
    question: <the question>
    gold_chunk_ids: [<chunk id>, ...]
```
The file has no other field: no expected answer, note, topic, tax year, regime or source. A field
outside this schema fails the load and `eval-sets-check`.

### 4.2 Ruled and baseline rules
- **Gold** is the complete set of chunks in `tax-2026-09-29` that support an answer to the question
  [Ruled: TEMPLATE §5, "gold = every supporting chunk"; Q-2, "the complete gold chunk-id
  sets". Baseline: plan S2].
- **Support found only in another collection doesn't count** [Baseline: plan S2].
  `make kb-verify-held-out` checks that every gold chunk is in this snapshot.
- **A first label has at least one chunk** [Repository: `GoldenQuestion.gold_chunk_ids`, `min_length=1`. Ruled:
  O-4]. A question with no supporting chunk in this snapshot is rewritten or dropped before first
  labelling is complete [Baseline: plan S2].
- **Gold chunk ids are unordered.** Agreement compares complete sets, in any order [Ruled: Q-2].
- **Never labelled to pass** [Ruled: EF §5.2.1; TEMPLATE §8].

### 4.3 Further rules (the status is marked on each)
TAX-P1 to TAX-P4, TAX-P6 and TAX-P7 have the same text in the four EF-2c.2 guidelines, except that
TAX-P2 and TAX-P4 apply TAX-P8's scope. The unanswerable guideline's UNA-P2 is TAX-P1 read for D-7.
- **TAX-P1, what "supports" means** [Approved: owner, 2026-12-15]:
  - A chunk supports a question when its own text, read with its breadcrumb (its heading path),
    states information that a correct answer to the question as asked needs, for all or part of
    that answer.
  - It doesn't support when it only mentions the topic, only uses a term the question uses, only
    gives background, or only refers the reader elsewhere.
  - Two exceptions: a chunk that defines a term supports a question asking what that term means,
    and a chunk that says where to go or whom to ask supports a question asking exactly that.
- **TAX-P2, search every document** [Approved: owner, 2026-12-15]:
  - For every item, check every document in §3, not only the most obvious one.
  - A tax rule often appears in a statute, a schedule, the CBDT FAQ and the counsel note, and in both
    Acts. Every chunk that supports (TAX-P1) is gold, within the scope TAX-P8 sets for a stated year
    or regime.
- **TAX-P3, questions with more than one part:**
  - A chunk that supports any one part of the question is gold, so the one gold set covers every
    part [Approved: owner, 2026-12-15].
  - **Every part needs supporting evidence.** A multi-part question must have evidence supporting
    every part. If any part has no supporting chunk in this snapshot, the question is rewritten
    or dropped before first labelling is complete. This clause is the operational
    interpretation of the owner's approved requirement that evidence support every part,
    confirmed by the owner on 2026-12-15 after reviewing Claude's reconciliation report. It
    was not in Claude's recommendation report, which proposed only the first clause
    (decision log §2, "EF-2c.2 clarifications: F3 and tax B5").
- **TAX-P4, chunks that conflict:**
  - Every in-scope chunk (TAX-P8) that supports (TAX-P1) is gold, including chunks that conflict
    with each other. Precedence (TDD §2.5) is not a labelling criterion and never excludes a
    chunk [Approved: owner, 2026-12-15].
  - A difference between the two Acts is not by itself a conflict: the CBDT transition FAQ, the
    1961 Act section 80C document, the 2025 Act section 123 document and the counsel note state
    which Act applies to which year [Directed: owner, 2026-12-14].
- **TAX-P5, what counts as English.**
  - **Hindi and Hinglish are out.** The set is English only [Ruled: R-2 cl.2]. An item in
    Devanagari, or in Hindi written in Latin script (Hinglish), can't be in it. It is rewritten in
    English or dropped before it is first labelled [Directed: owner, 2026-12-14].
  - **An item already labelled is never silently rewritten.** Any change to it follows O-5 (a
    material rewrite gets a new id) and §7, S7 [Amended: R-3 A1, 2026-12-23].
  - **Indian English is English** [Approved: owner, 2026-12-15]. An item is English when its words
    are English, including Indian numbering words (lakh, crore), Indian spellings, and recognised
    Indian-English terms: the English names, terms and abbreviations of Indian law, tax, insurance
    and public bodies or documents (for example HUF, PAN, ITR, Aadhaar, NRI, IRDAI, CBDT,
    assessment year).
  - **Code-switching is not English** [Approved: owner, 2026-12-15]. Untranslated Hindi or other
    Indian-language words, in any script, make an item non-English, and the first rule above
    applies.
  - **Borderline words:** the coordinator decides and records each one. When it is uncertain, the item is
    excluded or replaced [Amended: R-3 A1, 2026-12-23].
- **TAX-P6, self-contained questions** [Approved: owner, 2026-12-15]:
  - A question stands alone: it names or describes everything it relies on, and refers to no
    earlier turn ("that section", "the regime I mentioned").
  - An item carries only its question.
  - A first-person question may include the person's stated circumstances, and is still
    self-contained.
- **TAX-P7, no copied text** [Approved: owner, 2026-12-15; a new rule for these sets]:
  - No item reproduces a sentence of the corpus, or any run of eight or more consecutive words from
    one chunk, word for word.
  - Allowed: defined terms, section and schedule numbers, UINs, product and document names, and a
    heading that is the ordinary name of its topic (such as "free-look period").
  - It applies to Claude's drafts and to items the owner writes or rewrites.
- **TAX-P8, a stated tax year or regime** [Directed: owner, 2026-12-14. Final: Approved: owner,
  2026-12-15]. The live pinned snapshot was verified before S4, within the limits RP6 states: the
  live `tax_years` and `regime` values weren't, and must be before this set is frozen (§9).
  - **A stated year** limits the relevant evidence to chunks whose document's front-matter
    `tax_years` includes that year, or whose own text explicitly states what applies in that year.
  - **A stated regime** (old or new) limits the relevant evidence to chunks whose document's
    `regime` is that regime or `both`, or whose own text explicitly states what applies under that
    regime.
  - **Neither stated:** every chunk that supports the answer.
  - Naming an Act or a section doesn't by itself state a year or a regime.
  - In every case, a chunk is gold only if it supports the answer (§4.2).
  - `tax_years` and `regime` are in each source file's front matter (§3); `make kb-chunks` doesn't
    print them. Every chunk carries its document's values [Repository: `kb/manifest.py` `enrich`].
  - **A difference from production, deferred** [Repository: `graph/side_query.py`;
    `eval/retrieval_metrics.py`]: in production, the side-query path filters tax evidence by a year
    (the one the question states, else the current tax year); the retrieval evaluation passes none.
    TAX-P8 labels what supports the answer and copies neither. Scoring is D-14 and EF-2d (open).
- **TAX-P9, reading a stated year** [Directed: owner, 2026-12-14. Final, with the convention
  below: Approved: owner, 2026-12-15]:
  - **The convention for `tax_years`** [Approved: owner, 2026-12-15]: each `tax_years` value names an
    income year, never an assessment year. For the 2025 Act it is that Act's tax year (1 April to
    31 March); for the 1961 Act it is the previous year, that is, the financial year. It agrees with
    the snapshot's sources as read on 2026-12-14 [Repository: the CBDT transition FAQ §1;
    `ita1961-s80c`]. The convention is recorded here and in the decision log, not in the documents'
    front matter or the review manifest: changing an approved document would need a new snapshot.
  - **An explicit reference** maps as follows:
    - a year labelled "FY", "financial year", "tax year" or "previous year" names the income year
      written as the `tax_years` value of the same form;
    - an assessment year (AY) names the income year before it: AY 2026-27 is the income year
      2025-26;
    - a dated event falls in the year that begins on the 1 April on or before it.
  - **A bare `YYYY-YY`** (no FY, AY, tax-year or previous-year label) stays ambiguous: it is never
    read as an income year or as an assessment year. It is rewritten so that its year convention is
    explicit, or dropped if that can't be done without changing the question's meaning.
  - **Nothing is inferred from context.** An assessment year or an income year is never inferred
    from the rest of the question without an explicit, documented basis.
  - **A malformed or unresolvable year:** the item is rewritten or dropped.
  - **A year that no document's `tax_years` lists:** as a general rule, the item stays only if a
    chunk explicitly states what applies in that year; otherwise it is rewritten or dropped.
    This rule doesn't override v1's approved allocation: such an item is in Table B's row B5,
    which is zero, so no such item is in the v1 first-labelled set (§6.2, Table B).
  - Every rewrite or drop under TAX-P9 happens before first labelling is complete.
  - **The live pinned snapshot is verified for S4 (RP6),** within the limits stated there, which leave out
    the live `tax_years` and `regime` values. The
    validation of 2026-12-14 read only the DUMMY source files and the code.
- **TAX-P10, the coverage plan** [Approved: owner, 2026-12-15]: §6.2.

## 5. How to find the supporting chunks
- **What pass A, pass B, the omission check and the adjudicators may use** [Baseline: plan S2, S8]
  [Amended: R-3 A1, 2026-12-23]:
  - this guideline;
  - the §3 documents in `content/seed/kb/tax/`, front matter included;
  - `make kb-chunks`.
- **`make kb-chunks`** prints every approved chunk id with its breadcrumb.
  - It reads the source files through the review gate. It is a labelling aid, not a check.
  - A chunk id is `<collection>:<doc_id>:<section_id>:<first 6 hex of the chunk text's SHA-256>`.
    Copy each id exactly as `make kb-chunks` prints it.
  - It reads the current sources, not the live snapshot. On 2026-12-23 its chunk ids matched the live
    snapshot's by hash (RP6).
- **The chunk export** [Ruled: PD-1]: `make kb-chunks ARGS="--collection tax --out <new file>"` writes
  every approved chunk, its text included, to a new file outside the repository.
  - **Quotes come from the export's `text`,** not from the source document: the parser changes some text.
    The heading path isn't quotable.
  - The coordinator records the export's SHA-256 in the run record, and compares its chunk-id hash with the
    live snapshot's `meta.chunks_sha256` at S5 and S11.
- **`make kb-verify-held-out` is authoritative** for whether a gold id is in the snapshot. The
  coordinator runs it at S5, S10 and S11. It needs the stack, so it needs the owner's Docker approval.
- **How they receive it** [Amended: R-3 A1, 2026-12-23]: as copies in the session's own folder, the
  chunk export included. They have no repository, web or retrieval access.
- **Evidence for every item** [Amended: R-3 A1, 2026-12-23]: a recorded decision for every in-scope
  document and, for every selected chunk, a verbatim quote and the rule it meets. The file format is in
  the README ("Evidence checks").
  - **One decision per §3 document,** none left out:
    - `supports`: at least one of its chunks is selected;
    - `no_support`: none is.
    - `out_of_scope` isn't available in this set: only retrieval-product has it [Ruled: PD-3].
  - **A quote** is a continuous run of the cited chunk's text. Only differences in whitespace are ignored.
  - **The rule** is one of this guideline's `TAX-P` rules, such as `TAX-P1`.
  - **The chunks in the evidence equal the item's label exactly.**
- **Not allowed before freezing** [Ruled: R-2 cl.7]. Annotation under R-3 A1 is not probing [Amended:
  R-3 A1, 2026-12-23]:
  - running an item through the application, retrieval, a Qdrant search, a model route or a candidate
    model;
  - `make eval`, `eval-retrieval`, `calibrate-retrieval` or `eval-live`;
  - choosing, keeping or rewording an item because of its score.
- **During pass B,** the same limits apply, and nothing from pass A is available [Baseline: plan S8]
  [Amended: R-3 A1, 2026-12-23].

## 6. Writing items (S3 drafts and owner-written items)

### 6.1 Ruled and baseline rules
- **A draft carries nothing per item that hints at its label:** no intended answer, gold chunk,
  target document, section or topic [Ruled: R-3 cl.3. Baseline: plan §2].
- **The drafts file:**
  - Its fields are `set`, `version`, `drafted_on`, `drafted_by: Claude (model; unlabelled, R-3
    cl.2)` and `items: [{id, language: en, question}]` [Baseline: plan §2].
  - It is write-once. Further drafts go in `drafts-2.yaml`, `drafts-3.yaml`, … [Ruled: D-6, O-6a].
  - Drafts never go in `content/eval/sets/`: every file there must already be labelled and
    schema-valid [Ruled: D-4, as corrected in EF-2c.1].
- **Ids are neutral:** `tax-en-v1-NNNN`, unique in the version directory, never a calibration id
  [Ruled: D-2. Repository: `eval-sets-check`]. The `v1` matches the directory; this is a convention the check
  doesn't enforce.
- **No exact duplicate of a calibration question**, in any language, whether by id or by text
  normalised as `compose.bundle.phrase` does (NFKC, case-folded, spaces collapsed, final `.!?।`
  dropped) [Ruled: R-2 cl.5. Repository: `eval-sets-check`].
- **No exact duplicate across the four held-out sets** [Approved: owner, 2026-12-15]:
  - No question, normalised as `compose.bundle.phrase` does, appears in more than one of the v1
    sets retrieval-regulatory, retrieval-product, retrieval-tax and unanswerable.
  - Near duplicates across those sets are allowed and need no disposition.
  - When an exact duplicate is found, the coordinator decides which set keeps it and records why; in the
    other set it is reworded (a new id, O-5) or dropped. A change after S6 follows §7, S7
    [Amended: R-3 A1, 2026-12-23]. If a question needs replacement after S5 has
    run, the work stops for the owner first (§7, S5) [Ruled: owner, 2026-12-31].
  - The check shows only set names, file paths and item ids: never question text, a label or gold
    evidence.
  - **The check** [Plan accepted: owner, 2026-12-15; Plan A]: part of `make eval-sets-check`. It
    compares every v1 set file of the four sets with every file of the other three. Any exact
    duplicate fails the check, even when some sets have no file yet. Every run states its coverage:
    `complete, 4 of 4` only when all four `v1/questions.yaml` files were read, otherwise
    `incomplete, N of 4`, naming each file not compared and why (missing or unreadable). A set file
    that doesn't exist yet doesn't fail the check. The S5 and S10 gates and their record are in §7
    (S5, S10 and S11). Plan A is built (`c4fa67f`; RP7).
- **No translation or paraphrase of any calibration row**, the Hindi and Hinglish rows included
  [Ruled: README leakage controls. Baseline: plan S2 (T-8)].
- **No probing** (§5) [Ruled: R-2 cl.7].
- **No labelled worked examples** in this guideline [Ruled: R-3 cl.3. Directed: the owner's instruction of
  2026-12-14].

### 6.2 Coverage plan (TAX-P10) [Approved: owner, 2026-12-15]
- **Separate classifications.** Each table classifies the same 40 items in its own way, and each
  totals 40. Rows are never added across tables. Each item counts in exactly one row of each table.
- **Binding: the total.** First labelling isn't complete below the target of 40 (§1).
- **Rows:** each row planned at 1 or more must hold at least one item when first labelling is
  complete. Any other shortfall against a row's count is allowed, provided the row keeps at least
  one item.
- **Achieved counts:** the coordinator records each row's achieved count as a total, outside the
  repository until S8 [Amended: R-3 A1, 2026-12-23]. Pack §2 and §11 disclose them, with every shortfall.
- **No item-to-row mapping.** No item is mapped to a row, a topic or a document, and drafts carry no
  topic, year or regime [Baseline: plan §2. Approved: owner, 2026-12-15].
- **Counting styles:** an item that fits several style rows counts once, in the first that fits in
  this order: D6 (two asks), D5 (formal reference), D2 (first person), D4 (long), D3 (short),
  D1 (direct).
- **More items** are requested by a count and coverage rows only.

**Table A: topics**

| # | Topic | Items (planned) |
|---|---|---|
| A1 | The deduction for life insurance premium: who can claim, for whom, which payments qualify | 3 |
| A2 | The deduction limit, and the aggregate limit across sections | 3 |
| A3 | The premium-to-sum-assured condition | 3 |
| A4 | Withdrawal or reversal of the deduction on early termination | 3 |
| A5 | Other payments under the same deduction: provident fund, savings instruments, tuition fees, housing loan repayment | 2 |
| A6 | Pension and annuity plans of insurers | 2 |
| A7 | The new (default) regime: what it disallows, rates and rebate, opting out | 4 |
| A8 | The move from the 1961 Act to the 2025 Act: which Act applies to which year, old section references, policies bought before April 2026 | 4 |
| A9 | Tax on maturity and survival proceeds: when they are exempt | 4 |
| A10 | High-premium unit-linked and non-linked policies | 3 |
| A11 | The death benefit | 2 |
| A12 | Tax deducted at source on taxable proceeds | 3 |
| A13 | Term, return-of-premium and savings plans compared for tax | 2 |
| A14 | Tax statements by insurers and intermediaries, and what the assistant may say about tax | 2 |
| | **Total (= target size)** | **40** |

**Table B: tax year stated in the question (see TAX-P8, TAX-P9)**

A stated year counts as TAX-P9 reads it: FY, AY, tax year, previous year, or a dated event.

| # | Tax year stated | Items (planned) |
|---|---|---|
| B1 | Income year 2024-25, stated explicitly | 4 |
| B2 | Income year 2025-26, stated explicitly | 7 |
| B3 | Income year 2026-27, stated explicitly | 9 |
| B4 | None stated | 20 |
| B5 | Another year (one that no document's `tax_years` lists) | **0** in v1: no B5 item is in the v1 first-labelled set (below) |
| | **Total (= target size)** | **40** |

**B5 in v1** [Approved: owner, 2026-12-15; decision log §2, "EF-2c.2 clarifications: F3 and tax B5"]:
- **No B5 item is included in the v1 first-labelled set.** Zero is the row's limit, not only its
  plan: unlike the other rows, B5 can't take an item that another row falls short of.
- Claude drafts no B5 item. Any item that turns out to be in B5, whoever wrote it, is rewritten
  so that it isn't, or dropped, before first labelling is complete.
- TAX-P9 keeps its general rule for an explicitly identified year that no document lists. That
  rule doesn't override this allocation.
- **Including a B5 item needs a separate owner decision,** recorded as a change to this guideline
  (§1) and in the decision log. It is never implemented silently.
- Pack §2 and §11 disclose the gap.

**Table C: regime stated in the question (see TAX-P8)**

| # | Regime stated | Items (planned) |
|---|---|---|
| C1 | Old regime | 6 |
| C2 | New (default) regime | 6 |
| C3 | None stated | 28 |
| | **Total (= target size)** | **40** |

**Table D: English phrasing styles**

| # | Style | Items (planned) |
|---|---|---|
| D1 | A direct question in everyday words | 10 |
| D2 | First person: the customer describes their situation and asks what applies | 8 |
| D3 | Short, terse or keyword-like | 6 |
| D4 | Long, with background detail or several clauses | 6 |
| D5 | A formal reference that names a section, schedule, Act or defined term | 5 |
| D6 | Two related asks in one question (see TAX-P3) | 5 |
| | **Total (= target size)** | **40** |

## 7. Procedure and timeline
Each step needs the owner's go-ahead, and the owner makes every commit [Ruled: D-6. Baseline: plan
§3]. Below, `<set file>` is `content/eval/sets/retrieval-tax/v1/questions.yaml` and `<ann>` is
`content/eval/annotation/retrieval-tax/v1`.

**Tooling prerequisites** [Plan accepted: owner, 2026-12-15]. Each plan is built only with the
owner's separate authorisation, in the order A, C, B. None of them is needed before S3.
**R-3 A1 adds** [Amended: R-3 A1, 2026-12-23]: Plans B, C and D are approved as designs in principle
only, and each implementation plan needs the owner's separate review and authorisation. Annotation
doesn't start until this amended guideline and the tooling this set needs are approved and committed.
*Status since (2026-12-23):* Plans C and D were each reviewed, authorised, built and committed. Plan B isn't
authorised.
- **Plan A** (the cross-set gate and its record): before this set's S5 (RP7). Built and committed
  (`c4fa67f`).
- **Plan C** (O-4's empty relabel): before S4 [Amended: R-3 A1, 2026-12-23]; it was due before the first
  S8 relabel (RP2). Built and committed (`5771f0d`).
- **Plan D** (the evidence checks: quotes, documents decided, final labels against rulings): before S4
  [Amended: R-3 A1, 2026-12-23]. Built and committed (`600c7d3`).
- **Plan B** (step X): before the unanswerable set's S4. This set doesn't use it.
- **S1**, with the owner's separate Docker approval: before S4 (RP6). Done: PASS on 2026-12-20.

**The evidence checks** [Ruled: PD-1 to PD-7]: `make eval-sets-evidence ARGS="retrieval-tax <stage> --chunks
<export>"`, where `<export>` is the absolute path of the chunk export (§5) and `<stage>` is `A` (S5), `B`
(S8), `omission` (after S9) or `final` (S10 and S11). The coordinator runs them.
- **A PASS shows traceability and structural consistency only.** It is never evidence that a label is
  correct: whether a quote answers the question, whether a chunk was missed, and whether a decision or a
  parts list is right all stay judgements. The pack and the report cite it only as "evidence and
  traceability checks".
- **Repairing a mechanical failure** [Ruled: PD-4]. It isn't a repeated pass only when all of these hold:
  - the same session makes the repair, before its output is frozen: pass A before L, pass B before S9;
  - that session sees only the checker's lines;
  - the SHA-256 of both versions, before and after, goes in the run record.
- **A missing decision in pass A or pass B** [Ruled: owner, 2026-12-25]. Of content that is missing, only a
  mechanically required `no_support` decision may be added: by the original session, before its output is
  frozen, from the checker's feedback only, with both hashes in the run record. Anything else missing
  stops the work for the owner. So does a document that turns out to support the question.
- **The coordinator never edits evidence.**
- **The work stops for the owner** if that session is no longer available, or if the repair changes which
  chunks were selected: that is a change of label, not a repair.
- **The omission check and the adjudicators** [Ruled: owner, 2026-12-23, extending PD-4]. Only a mechanical
  formatting or schema error may be corrected:
  - by the same session, before its output is frozen;
  - seeing only the checker's lines about its own output;
  - with the original's and the corrected version's hashes in the run record.

  The work stops for the owner if that session is unavailable, or if the correction would change an omission
  finding, a chunk ruling, a part assessment or a support conclusion.
- **Never a mechanical repair at the omission check or adjudication** [Ruled: owner, 2026-12-23]: a misquoted
  passage or a wrong rule name. The first changes the cited evidence, and the second changes the stated basis
  for the decision. Both stop for the owner's review, even if the intended conclusion stays the same. This
  rule doesn't apply to pass A or pass B, whose repair rules above are unchanged.
- **When those outputs freeze** [Ruled: owner, 2026-12-23]. A frozen output is never repaired.
  - The omission check's output freezes when its stage passes, immediately before adjudication begins.
  - Each adjudicator's output freezes independently, when that adjudicator's own rulings first pass the final
    check. If one passes and the other fails, the one that passed stays frozen, and only the other may make a
    permitted repair.
  - Neither adjudicator sees the other's output or reasoning during a repair.
  - The final check prints one hash for the combined `adjudication.yaml`. It doesn't produce a hash of each
    adjudicator's session output: those are taken separately and recorded in the run record.
  - The README ("Evidence checks") says how the final check shows which adjudicator has passed.
- The tool can't enforce any of the repair rules.

- **S3, drafting (Claude, after approval).** Claude writes `drafts.yaml` from this guideline (§6).
  Its SHA-256 is later recorded in the pack's §6 [Baseline: plan S3].
- **S4, first labelling (pass A)** [Ruled: R-3 A1; O-6b; D-6] [Amended: R-3 A1, 2026-12-23]:
  - **Before it starts:** that both approved models can be run is verified, and their exact identifiers
    are recorded. If one can't be run, the work stops for the owner. Another model is never substituted
    silently.
  - Pass A labels every item in its own folder **outside the repository**, by §4 and §5, and records its
    evidence.
  - **Pass A doesn't rewrite items.** It reports an item it can't support in every part (TAX-P3). The
    coordinator decides whether the item is rewritten (below) or dropped, and records the reason. A
    dropped item's place may be filled from this set's reserves, and that is recorded.
  - **Material rewrites** [Amended: R-3 A1, 2026-12-23]: only by Opus 5.5, until first labelling is
    declared complete, and never after it. Later issues follow pass B, the omission check and
    adjudication.
    - Each rewrite uses a fresh isolated session. It may receive this guideline, the question being
      reviewed and the permitted source evidence. It never receives drafting transcripts, calibration
      labels, pass A's labels or reasoning, pass B material, or evaluation outputs.
    - Pass A's inability to label may trigger a rewrite. Pass A's reasoning isn't disclosed to Opus 5.5.
    - A material rewrite gets a new id and provenance, with the exact model identifier and session
      recorded. A meaning-neutral correction keeps its id (O-5).
    - Every question changed before first labelling is complete gets a fresh pass A label against its
      final wording, an S5 reword included.
  - **Drops and the target** [Amended: R-3 A1, 2026-12-23]: a dropped question counts as one of this
    set's 4 exclusions (S10). A reserve that fills its place doesn't count as a second. A material
    rewrite that produces a usable question isn't an exclusion.
    - The remaining questions may still be labelled. If the set can't have 40 valid questions when first
      labelling is to be declared complete, the work stops and reports. The target isn't lowered, and
      nothing is drafted automatically: additional questions need a separately approved drafting
      procedure.
  - When the set is complete, the coordinator saves it as
    `content/eval/sets/retrieval-tax/v1/questions.yaml`.
- **S5, mechanical checks before the blind copy** (the coordinator)
  [Amended: R-3 A1, 2026-12-23] [Ruled: R-2 cl.5. Baseline: plan S5]:
  - `make eval-sets-check ARGS="--at-s5 retrieval-tax"` [Plan accepted: owner, 2026-12-15; Plan A]:
    the whole check, the cross-set check included, with this set's S5 gate. The gate fails unless
    this set's own file, `content/eval/sets/retrieval-tax/v1/questions.yaml`, exists and reads in
    full under its schema, and it fails on any exact cross-set duplicate. It runs
    only when the rule below allows, and the coverage line states which files were read;
  - `make eval-sets-dups ARGS="retrieval-tax <set file>"`;
  - `make kb-verify-held-out` (needs the stack and the owner's Docker approval).
  - `make eval-sets-evidence ARGS="retrieval-tax A --chunks <export>"`, before L [Ruled: PD-7]: pass A's
    evidence against the set file. It also fails below 40 items.
  - **When the cross-set check runs** [Ruled: owner, 2026-12-31; all four sets]:
    - It runs only after every planned rewrite, replacement and drop across all four sets is settled, and all four
      final question files are ready. The tool doesn't enforce this, so the coordinator confirms it first.
    - The cross-set record holds the hashes of the final files only. It never keeps a superseded question file's
      hash, or anything that could confirm an old-to-new link.
    - If a question needs replacement after S5 has run, the work stops for the owner's explicit decision. Nobody
      edits, regenerates or replaces the record without that approval.
    - Any other change after it that could affect a checked question file also stops for the owner's explicit
      decision on how to proceed. Nobody assumes that S5 repeats, or that the record gains a second hash.
    - This is about S5 only. By itself, it doesn't stop a set from starting first labelling (S4), finishing its labels
      or saving its `questions.yaml`. Saving that file doesn't declare first labelling complete.
  - **The cross-set record** [Plan accepted: owner, 2026-12-15; Plan A]: each passing gate run
    appends one block to `content/eval/annotation/retrieval-tax/v1/cross-set-record.txt`. A failing
    run appends nothing, and nothing ever rewrites or truncates the file. A block holds the stage
    (`S5` here, `S10` at S10), the UTC time, this set's file and its SHA-256, the coverage line as
    printed, each compared file with its SHA-256, and `exact cross-set duplicates: 0`. It holds no
    question text, label or item id.
  - **One run per set, stage and file hash** [owner, 2026-12-16]: each S5 and S10 gate is run only once for
    a given file hash. An unchanged file is never rerun at the same stage, so S11's lookup finds
    exactly one matching block.
- **Dispositions (the coordinator)** [Ruled: R-2 cl.5; README] [Amended: R-3 A1, 2026-12-23]:
  - The coordinator records a disposition, with its reason, for every flagged pair: keep, reword (a new
    item with a new id, under O-5), or drop. A flagged pair is never disqualified automatically. Three
    kinds of pair are flagged:
    - exact duplicates within the set: two items whose texts are equal once normalised as
      `compose.bundle.phrase` does (§6.1) [Ruled: README];
    - pairs at or above 0.5 token Jaccard on `retrieval.bm25.tokenize` tokens, within the set or
      against calibration;
    - a held-out question whose gold set equals a calibration question's.
  - **An exact duplicate of a calibration question** is not listed for a disposition and is never
    kept: it must be reworded or dropped (§6.1) [Ruled: R-2 cl.5].
  - Each change is re-checked, and the last change is the set's **last first label**.
  - **Where dispositions are kept before the pack exists** [Approved: owner, 2026-12-15]:
    - S5 dispositions go in the coordinator's working notes outside the repository, beside the O-5
      links, never in a tracked file before S8 [Amended: R-3 A1, 2026-12-23]. The links themselves
      stay private after S8 too [Ruled: owner, 2026-12-31].
    - The duplicate-check output stays in the coordinator session and is written to no file. No
      annotation session sees it [Amended: R-3 A1, 2026-12-23].
    - **The one exception** [Plan accepted: owner, 2026-12-15; Plan A]: the cross-set record (S5,
      above). Its blocks are written only by a passing gate run, so they list no pair, and they hold
      the stage, the coverage line, file paths and hashes: never question text, a label or an item
      id. A failing run's output, which names the duplicate's item ids, stays in the session like
      every other check output.
    - Between S8 and S11 the coordinator transfers them into pack §9 and §10. Dispositions made at S10,
      after the relabel, go straight into the pack draft.
    - The reason: a same-gold line names a held-out id and a calibration id, and the calibration
      file shows that id's gold chunks, so a tracked record would reveal the held-out label.
- **First labelling complete (L)** [Amended: R-3 A1, 2026-12-23]: the coordinator declares it, and
  records the date and time **L** in IST and UTC, the set file's SHA-256 and the S5 record it rests on.
  Pass A's final output, its evidence file included, is frozen by SHA-256 at the same time. No material
  rewrite is made after L. L starts no clock.
  - **Not before S5's cross-set check has run** across all four final question files [Ruled: owner, 2026-12-31].
    Until then, the coordinator doesn't declare L, and no first commit is made (S7).
- **S6, the blind copy (the coordinator, the same day)** [Ruled: README annotation step 5. Baseline:
  plan S6]:
  - `make eval-sets-blind ARGS="retrieval-tax <set file> --copy <ann>/blind-copy.yaml --mapping <ann>/mapping.yaml"`.
  - The copy shows each item's `language` and `question` under a blind id `b-NNNN`, with
    `gold_chunk_ids` empty, in an order shuffled by a recorded seed.
  - The mapping holds the blind-to-item ids, the seed, and the source path and SHA-256.
  - Neither file is ever overwritten. Only the coordinator
    sees the mapping.
  - The coordinator records the mapping's SHA-256 in the run record before pass B starts [Ruled: owner,
    2026-12-25].
- **S7, the commit and the isolation check. No waiting period** [Ruled: R-3 A1; Q6; O-6c]
  [Amended: R-3 A1, 2026-12-23]:
  - **The owner commits the set file (pass A's labels), the blind copy, the cross-set record,
    `evidence-a.yaml` and `run-record.yaml` with pass A's entry** after S6 and before pass B starts (Q6).
    That run record holds no item decision: those are added after S8. It never holds an old-to-new link,
    or anything that could confirm one. Where this guideline sends a hash to the run record, the README ("Files and
    commits") says which ones the coordinator keeps privately instead [Ruled: owner, 2026-12-31].
    `mapping.yaml` isn't in that commit. It is committed after S8 and before S9 (O-6c). If it is lost,
    it can be regenerated from the unchanged set file and the seed in `blind-copy.yaml`.
  - **That commit holds pass A's labels and evidence,** so pass B must have no repository access. The
    coordinator confirms and records pass B's folder contents, model, prompt and tools before S8.
  - **An edit or addition to the set file after S6** voids the blind copy. The work stops for the
    owner's explicit decision on how to proceed, S5 included (§7, S5) [Ruled: owner, 2026-12-31]. S6 runs again
    and needs a new Q6 commit, and any pass B work already done is redone in a new session.
  - **An approved O-5 correction gets no exception** [Ruled: owner, 2026-12-25]. If pass B is repeated because
    of one, S9, the omission check and adjudication are repeated too, from the new pass B output, with the
    evidence and final checks that apply. The omission check and both adjudicators run in fresh sessions the
    owner authorises. Nothing derived from the old output is reused. If the repeat can't be completed, the work
    stops for the owner.
  - **S10's derived changes don't void the blind copy** and don't repeat pass B [Ruled: owner, 2026-12-25]: only
    the label changes and exclusions that follow mechanically from validated rulings, through S10's one or two
    runs of the final check. No other change to the set file is covered.
  - The O-5 old-to-new links stay in the coordinator's private records, before and after S8, and never go in a
    tracked file [Ruled: owner, 2026-12-31].
- **S8, the blind relabel (pass B)** [Ruled: R-3 A1; O-4. Baseline: plan S8] [Amended: R-3 A1,
  2026-12-23]:
  - Pass B copies `blind-copy.yaml` to `relabel.yaml` and fills in `gold_chunk_ids` for **every** item.
  - The `id`, `language` and `question` fields stay unchanged: the tool refuses an altered item, and it
    refuses a partial relabel.
  - **No supporting chunk:** under O-4, `[]` is permitted in the relabel only, and it counts as a
    disagreement against the non-empty first label. Plan C, built and committed
    (`5771f0d`), implements this [Plan accepted: owner, 2026-12-15]: the tool accepts `[]`, and S9's
    report adds `no supporting chunk: N`, the number of `[]` items. That line doesn't change PASS or
    FAIL (**RP2**).
  - Pass B records its evidence as pass A did (§5). For an item it labels `[]`, no document is `supports`.
  - **`unsupported_part`** [Ruled: PD-5]: for every item, pass B also records `true` or `false`: whether any
    part of the question has no supporting chunk (TAX-P3). A missing value fails the check. `true` sends
    the item to adjudication even when both passes chose the same chunks. It doesn't change S9.
  - **The check,** before the commit below:
    `make eval-sets-evidence ARGS="retrieval-tax B --chunks <export>"`. It opens only the relabel, pass B's
    evidence, this guideline, the review manifest and the export: never pass A's files or the mapping.
  - **After S8 and before S9,** the owner commits the mapping, the relabel, `evidence-b.yaml` and the run
    record with pass B's entry added.
- **S9, agreement (the coordinator; arithmetic only)** [Ruled: Q-2; R-3 cl.1.
  Baseline: plan correction 4 and S9]:
  - `make eval-sets-agree ARGS="retrieval-tax <set file> --copy <ann>/relabel.yaml --mapping <ann>/mapping.yaml" > <ann>/agreement.txt`.
  - **Exact agreement:** the two complete gold chunk-id sets are equal, in any order.
  - **The pass rule:** `100 × agreements ≥ 95 × total`, in integers.
  - **The report gives:**
    - the numerator (the items that agree);
    - the denominator (every relabelled item);
    - the percentage, truncated to two decimals: information only, it never decides the result;
    - PASS or FAIL;
    - the ids that disagree.
  - 19 of 20 passes; 189 of 199 shows 94.97% and fails. Out of n items, at most ⌊n/20⌋ may disagree.
  - **On a FAIL**, the set doesn't count, and the owner rules on the next step. Nothing is relabelled
    to pass. No pass is repeated without the owner's approval [Amended: R-3 A1, 2026-12-23].
  - Agreement measures consistency, not validity.
- **The omission check (an isolated session, after S9 passes)** [Ruled: R-3 A1 cl.5] [Amended: R-3 A1,
  2026-12-23]:
  - It examines, for every item, every in-scope chunk that neither pass selected. It gets one combined list per
    item of the chunks already chosen, which doesn't show which pass chose what [Ruled: owner, 2026-12-25].
  - Any chunk it finds supportive goes to adjudication. It doesn't change the S9 result.
  - It records `omission-check.yaml` in the evidence format (§5). There `supports` means a further chunk was
    found, and `no_support` means none was. A finding is never a chunk that a pass already chose.
  - **The check:** `make eval-sets-evidence ARGS="retrieval-tax omission --chunks <export>"`. It
    lists the items that need adjudication. A PASS freezes the omission check's output.
- **S10, adjudication (two isolated sessions)** [Ruled: R-3 A1 cl.6 to 9; O-7; D-6] [Amended: R-3 A1,
  2026-12-23]:
  - It needs the relabel, the agreement and the omission check to be complete.
  - **What goes to adjudication:** every item with a disputed chunk (one that only one pass chose, or an
    omission finding), and every item pass B marked `unsupported_part: true` [Ruled: PD-2, PD-5].
  - **Each adjudicator rules on every disputed chunk, and only on those,** from this guideline and the source
    text. The chunks both passes chose stand [Ruled: PD-2]. Neither adjudicator sees the other's rulings,
    nor which pass proposed what. A ruling cites the rule and a verbatim quote, or states why there is no
    support.
  - **What each adjudicator gets** [Ruled: owner, 2026-12-25]: for each item, the question, the ids of the
    chunks both passes chose and the ids of the disputed chunks. It gets no quote, and nothing says who
    proposed a chunk.
  - **Each adjudicator assesses the whole question,** for every adjudicated item: it lists every part and
    marks each one `supported` (with a chunk, rule and quote), `unsupported` or `undecided` (with a reason)
    [Ruled: PD-5]. A one-part question has one entry. The tool can't tell whether a list covers the whole
    question, so this is the adjudicator's duty. Different part counts are reported and decide nothing.
  - **Unresolved:** if the two rulings differ, or either adjudicator can't decide, the item is excluded
    from v1 and listed with its reason. Only the owner's explicit exception admits it. An item left with
    no supporting chunk, or with a part that either adjudicator marks `unsupported` or `undecided`, is
    excluded too [Ruled: PD-5].
  - **No exception field exists** [Ruled: PD-6]. The final check fails if an excluded item is in the set
    file. If an exception is ever needed, the work stops for the owner's specific ruling.
  - **The final label** is the chunks both passes chose plus the disputed chunks both adjudicators rule
    `supports`. The check derives it from the labels and rulings, never from the recorded outcome.
  - **Before the final check** [Ruled: owner, 2026-12-23]: the coordinator copies the first-labelled file to
    `first-labels.yaml`, and may compile the adjudicators' already-issued rulings into `adjudication.yaml`. It
    must not change, reinterpret or pre-empt their conclusions. It makes no substantive change to the set
    file, and no dispute-resolution change in `reports/label-disputes.md`.
  - **The final check, before the S10 gate:**
    `make eval-sets-evidence ARGS="retrieval-tax final --chunks <export>"`. It recomputes both
    passes, the agreement, the omission findings, the rulings and the exclusions from the files, then
    compares the result with the set file. `adjudication.yaml` also lists the ids dropped before L, so
    that drops and exclusions are counted together (limits, below). It lists an O-5 correction, with its reason,
    only where the wording differs from `first-labels.yaml`.
    Each adjudicator's output freezes when its own rulings first pass this check.
  - **Outcomes and exclusion reasons** [Ruled: owner, 2026-12-25] may be derived mechanically from the rulings
    when they are compiled, without inventing or altering a conclusion. They are provisional until the final
    check validates the rulings, and it must recompute both independently and reject any difference. The README
    ("Evidence checks") says what the tool checks today.
  - **One run of the final check, or two** [Ruled: owner, 2026-12-23]:
    - **First run: is the compiled evidence valid?** It is validated only if every check other than the
      set-file comparison passes: evidence, provenance, adjudication, the exclusion limit and all the rest.
      The only failures allowed are set-file differences mechanically derived from that otherwise-valid
      evidence. The tool still reports FAIL for such a run, but that doesn't mean the evidence failed
      validation. The README ("Evidence checks") says which output lines are such differences.
    - **If the first run passes completely (exit 0),** the evidence is validated, the set file already matches
      the derived results, and the freeze points are established. No second run is required when no changes
      are made. The coordinator then records the rulings in `reports/label-disputes.md`, as below.
    - **If the only failures are those permitted differences,** the coordinator applies exactly those derived
      changes to the set file, and records every ruling in `reports/label-disputes.md`, in a new section for this set. This is not
      permission to reinterpret a ruling, choose a label by hand or make any discretionary change.
    - **Second run: does the updated set file match?** It is required only after those changes, to verify the
      updated set file. It must pass completely, with no exception. If it doesn't, the work stops.
  - **If the first run has any other failure** [Ruled: owner, 2026-12-23]: the coordinator stops and follows
    the applicable repair or owner-review rule. It must not change the set file or the dispute record to
    bypass the failure. If one adjudicator's own output fails, only that adjudicator's session may repair it.
  - **O-5 wording corrections come before S10** [Ruled: owner, 2026-12-23]:
    - Before L, the rules in S4 and S5 apply unchanged. Once S5's cross-set check has run, any change stops for
      the owner first (S5) [Ruled: owner, 2026-12-31].
    - After L, only a meaning-preserving spelling, punctuation or grammatical correction may be considered. The
      owner approves the exact proposed wording before the question is changed, and before the new wording is
      shown to an adjudicator. The id is kept.
    - The original wording, the corrected wording, the approval and the provenance are recorded in the pack and
      the run record.
    - The approved correction is applied exactly, before the first run, and S6 runs after it. The work first
      stops for the owner's explicit decision on how to proceed, S5 included: S5 isn't assumed to repeat
      [Ruled: owner, 2026-12-31]. After S6, S7 applies in full [Ruled: owner, 2026-12-25].
    - It isn't listed in `adjudication.yaml`'s `corrections` once `first-labels.yaml` has the corrected wording:
      the final check rejects an entry that changes nothing. The same holds for a correction made before L. If
      the wording still differs from `first-labels.yaml`, keep the entry that the final check requires
      [Ruled: owner, 2026-12-25].
    - **Pass A's files, for a correction after L** [Ruled: owner, 2026-12-25], a narrow exception to the freeze
      at L: the original pass A session changes only that question's wording, to the approved wording, in both
      its labels and `evidence-a.yaml`. The original frozen files are kept unchanged with their hashes, and the
      corrected files are new versions with their own. The run record holds both sets of hashes. A comparison
      must show that nothing else changed. If that session is unavailable, or anything else changed, the work
      stops for the owner.
    - A material rewrite after L isn't authorised. If one is wanted, the work stops for a separately approved
      procedure. R-3 isn't bypassed, and S7's rule on edits after S6 is unchanged.
    - An O-5 correction isn't part of the set-file-difference exception, the coordinator can't improvise one,
      and it permits no other substantive edit.
  - **A mistake the coordinator makes while compiling** stops for the owner's review [Ruled: owner,
    2026-12-23]. The coordinator has no permission to repair it. An adjudicator isn't asked to repair an
    output that already passed its own checks merely to correct the coordinator's transcription.
  - The coordinator then re-runs S5's other checks, `kb-verify-held-out` included, with the cross-set gate at its S10 stage:
    `make eval-sets-check ARGS="--at-s10 retrieval-tax"` [Plan accepted: owner, 2026-12-15; Plan A]. The
    gate passes and fails as the S5 gate does, and a passing run appends a block with the stage `S10`. It
    runs after each change, and at least once even if adjudication changes nothing, so the file to be
    frozen always has an S10 block. It is never rerun on an unchanged file (S5).
  - **Limits:**
    - at most 4 items of this set may be excluded, for any reason, over the whole workflow: drops before
      L and exclusions here share the same 4. The set can fall to 36 only if nothing was dropped before
      L [Amended: R-3 A1, 2026-12-23];
    - above 4, or below the floor (20 items), the set isn't frozen, and the owner rules on the next
      step. The target governs the first-labelled set, not the frozen set.
  - **A material rewrite at adjudication** [Approved: owner, 2026-12-15]: a rewrite that O-5 would give a
    new id isn't made in v1. The item is excluded, with the reason in pack §6 and §10, and a rewritten
    version may enter a later set version. O-5 corrections that keep the id are allowed
    within the O-5 limits above.
  - Agreement is computed before adjudication, and exclusions don't change it.
- **S11, freeze** [Ruled: R-2 cl.8; D-8; D-3; D-9. Baseline: plan S11]. It happens after adjudication
  and before the set is first scored:
  - **Live verification again** (Docker approval): `make up`, `make kb-verify` and the read-only
    `catalog.corpus_snapshot` query; then `make kb-verify-held-out`.
  - **The live tax metadata** (§9): the separate check of the live `tax_years` and `regime` values must have
    been done. The commands above don't cover them.
  - **The evidence check again:** the `final` stage (S10), on an export whose chunk-id hash matches the live
    snapshot's.
  - **The hash:** `shasum -a 256 <set file>`.
  - **The pack,** `content/eval/evidence-packs/retrieval-tax-v1.md`, made from TEMPLATE:
    - the header, with every field R-2 cl.9 requires, laid out as in TEMPLATE's header table: the
      set (`retrieval-tax`), the version (`v1`), the files and each file's SHA-256, the snapshot id,
      the item count, and the approval (recorded at S12);
    - §6: the drafts hash or hashes, the first-labelled file's hash (`mapping.source_sha256`) and the
      provenance (§8);
    - §6, for each owner-approved O-5 correction: the item id, the original and corrected wording, the approval
      and its date, and the provenance [Ruled: owner, 2026-12-23];
    - §6 to §8, for R-3 A1: the sessions and their exact model identifiers, the omission findings, the
      rulings, the exclusions against the limit of 4, the replacements made at S4, and the evidence checks
      [Amended: R-3 A1, 2026-12-23];
    - §1 and §11: the permitted use and the limitations that R-3 A1 requires;
    - §11: also the limitation on adjudication that the README requires ("Evidence checks") [Ruled: owner,
      2026-12-25];
    - §8: L, the date of pass B, the agreement figures and the attestations;
    - §9 and §10: the dispositions;
    - §9, the cross-set check [Plan accepted: owner, 2026-12-15; Plan A]: two blocks of the
      cross-set record, quoted verbatim, each found by its stage and file hash with
      `make eval-sets-record ARGS="retrieval-tax <stage> <sha256>"`, which
      prints a block only when exactly one block has that stage and file hash, and otherwise fails,
      saying whether it found none or several [owner, 2026-12-16]:
      - the **first-labelling block**: the `S5` block whose file hash is the first-labelled
        file's hash (`mapping.source_sha256`), written on or before L or, after an approved O-5
        correction, at a new S5 run that the owner explicitly decided on (S5). The original L record and its `S5` block are kept unchanged;
      - the **frozen block**: the `S10` block whose file hash is the frozen file's hash.

      When the two hashes are equal, the stage tells the blocks apart. Coverage is stated as
      recorded: a partial comparison is `incomplete, N of 4`, never called complete. If either lookup
      finds no block or more than one, the freeze stops and the owner rules.
      Duplicate matching blocks stay in the append-only record as written [owner, 2026-12-16]: none is
      deleted or edited, and none is chosen over another.
  - **The registry:** an entry in `content/eval/sets/registry.yaml` with `approved_on: null`, in the
    same change as the pack.
  - **Checks:** `make eval-sets-check` and `make check-py`.
  - A frozen file is never edited. Any change is a new version with a new pack.
- **The consolidated report** [Ruled: R-3 A1 cl.10] [Amended: R-3 A1, 2026-12-23]: one report covers the
  sets submitted: all four, or the three retrieval sets first while unanswerable stays pending. It gives
  counts and coverage, provenance, agreement, disputes, exclusions, evidence checks, hashes, gate
  results, risks, and a recommendation for each set (approve, reject or request corrections). The
  recommendation is Claude's, not an outside opinion.
- **S12, pack approval (the owner)** [Ruled: R-2 cl.9; R-3 A1 cl.10 and 12. Baseline: plan S12]
  [Amended: R-3 A1, 2026-12-23]:
  - The owner may give one decision covering the packs submitted, and may approve the three retrieval
    packs without waiting for unanswerable. **This pack still gets its own approval
    record,** with the date, the frozen set file's SHA-256 and the SHA-256 of the pack as submitted.
  - `approved_on` is recorded in the pack, the registry and the decision log; then
    `make eval-sets-check` is run.
  - The set counts toward a gate only from this approval, and the approval switches no gate. Its use is
    limited to engineering evaluation until a human audit has been completed.
  - Engineering evaluation doesn't establish release readiness. No release-dependent or production claim
    may rely on this set before an appropriate human audit (README, R-3 A1 cl.12).
- **Sequencing** [Ruled: D-8]: EF-2c.3 (intents) first labelling starts only after **all four**
  EF-2c.2 blind relabels (now pass B, S8) are complete, unanswerable's included, which waits on step X.

## 8. Ids and provenance

### 8.1 Rewritten items [Ruled: O-5 and its clarifications, 2026-12-14]
- **The id stays** for a spelling, punctuation or grammar correction that doesn't change the
  question's meaning.
- **A new neutral id** is given for a rewrite that changes the question's meaning, intent, scope,
  factual premise, answerability or retrieval target.
- **Borderline cases:** the coordinator decides and records each one. When it is uncertain, the item is
  excluded or replaced [Amended: R-3 A1, 2026-12-23].
- **When an id is replaced:**
  - the old id is recorded as replaced, with an explicit old-to-new link. It isn't a drop and doesn't count as
    an exclusion [Ruled: owner, 2026-12-25];
  - both ids are preserved;
  - an id is never reused for a materially different question.
- **Where the links are kept:**
  - They stay in the coordinator's private `item-decisions.yaml` and working notes, outside the
    repository, before and after S8, and are never exposed.
  - The ledger records every link and the approval that applies [Ruled: owner, 2026-12-25].
  - They never go in a tracked file, the run record or the pack [Ruled: owner, 2026-12-31].

### 8.2 Provenance, by item id (pack §6) [Ruled: R-3 cl.5; TEMPLATE §6. Baseline: plan §3]

| Item | Recorded as |
|---|---|
| Id and text equal to the drafts | Drafted by Claude; labelled in two isolated Claude passes; adjudicated by Claude where needed; not verified by a human [Amended: R-3 A1, 2026-12-23] |
| Id in the drafts, text corrected without a change of meaning (O-5: id kept) | Drafted by Claude; rewritten by Claude or the owner, saying which; labels as above |
| Id in no drafts file and linked to no replaced id | Written by the owner |
| Dropped | Listed |
| Replaced by an O-5 material rewrite | Not a drop [Ruled: owner, 2026-12-25]. Recorded privately, and not named here [Ruled: owner, 2026-12-31] |
| New id linked to a replaced draft id (an O-5 material rewrite) | Drafted by Claude; rewritten by Claude or the owner, saying which; labels as above, by its new id only (TAX-P11) [Approved: owner, 2026-12-15]. The old-to-new link isn't shown [Ruled: owner, 2026-12-31] |

- **One TEMPLATE row, two cases.** A rewritten item's record covers:
  - a correction that doesn't change the question's meaning, where the item keeps its id (O-5);
  - an O-5 material rewrite, where the item receives a new id (TAX-P11).

  In the coordinator's private records, the old-to-new link (§8.1) distinguishes the second case. The pack
  doesn't show it.
- The TEMPLATE rows "model-generated item and label" and "authorship unknown" don't apply to held-out
  items. The pack states the calibration rows' unknown authorship (Q-1) where it names them.
- **Limitation:** items drafted by a model may share blind spots with the models being evaluated
  [Ruled: R-3 cl.5].

## 9. Owner review points
Status on 2026-12-16, updated on 2026-12-23 and for the rulings of 2026-12-25. Every point keeps
its id.

**Outstanding before a named step**
- **RP6, the live snapshot: satisfied for S4 (2026-12-23); to be repeated before freeze (S11).**
  - **S1, 2026-12-20: PASS.** `make kb-verify` found 0 problems in the live knowledge base. For
    `tax-2026-09-29`, Qdrant held 48 chunks from 9 documents. The catalogue had one active row for this
    collection, with this snapshot id.
  - **2026-12-23, the chunk export:** it matched the approved snapshot id, with 48 chunks from 9
    documents. It is built from the repository's sources, not from the live stores.
  - **2026-12-23, a read-only PostgreSQL query:** `catalog.corpus_snapshot` had exactly one active row for
    this collection, and its `meta.chunks_sha256` equals the export's chunk-id hash
    (`b058c1b4ccb1d6e44dabe04edbdc12b7fc703c6e7aaccf3f0d75e4bfb37ed915`).
  - **Limit:** Qdrant wasn't running on 2026-12-23, so that query says nothing about Qdrant. The Qdrant
    evidence is S1's.
  - **Not covered: the live `tax_years` and `regime` values** (TAX-P8, TAX-P9). A chunk id covers its
    document, section and text, not the front matter. So the 2026-12-23 hash match says nothing about those
    two fields, and S1 didn't compare them either. The next point covers them.
  - **If a later check finds the snapshot missing or re-ingested,** the work stops: a new snapshot means a
    new set version, a relabel and the owner's ruling [R-2 cl.8].
- **The live tax metadata (before this set is frozen, S11): OUTSTANDING** [Ruled: owner, 2026-12-23]. A
  separate check must verify the live store's `tax_years` and `regime` values against the approved source
  documents' front matter. No tool or procedure for it exists yet, and it needs the owner's approval to run.
  It is separate from RP6, and labelling doesn't wait for it.

**Outstanding under R-3 A1** [owner, 2026-12-23]
- **The sessions' models** are ruled (README, R-3 A1 cl.2). That each one can be run, and its exact
  identifier, must be verified before S4.
- **The human audit's design** is deferred by the owner (A1-O3). It doesn't block annotation; it limits
  use (S12).
- **Session isolation** (the prompts, clean folders and a dry run on invented text): the design is approved in
  principle, conditional on a successful dry run [Ruled: owner, 2026-12-25]. It isn't built or tested, and
  each stage needs its own authorisation. S4 needs it (README, "Isolation"). The README stays the
  canonical specification of the evidence format. The design must give each session an isolated copy of only
  the evidence instructions and schema that apply to it, with the source and version, or the hash, recorded
  [Ruled: owner, 2026-12-23]. That is a requirement, not something built.

**Resolved; implementation built** [designs: owner, 2026-12-15 and 2026-12-16]
- **RP2, O-4's tooling (before the first S8 relabel of any retrieval set).** O-4's rule is approved
  (2026-12-14). Its tooling is Plan C, whose design the owner accepted on 2026-12-15 [Plan
  accepted]: `[]` is accepted in a relabel only, counts as a disagreement against the non-empty
  first label, and is counted in S9's report. Built on the owner's separate authorisation, reviewed
  and committed on 2026-12-23 (`5771f0d`), before S4 as R-3 A1 requires.
- **RP7, the cross-set check (before this set's S5).** Resolved as a design on 2026-12-15: Plan A
  [Plan accepted] (§6.1; §7, S5, S10 and S11). Built and committed
  (`c4fa67f`). When it may run is ruled in
  §7, S5 [owner, 2026-12-31]. The coverage is recorded, and the pack states it.
- **Plan D, the evidence checks (before S4).** The owner approved revision 2 with PD-1 to PD-7. It is built,
  reviewed and committed (`600c7d3`, 2026-12-23). See §5 and §7.

**Deferred: they affect this set but not its labelling**
- **RP9, open decisions:**
  - R-4 (the Hindi and Hinglish rows);
  - D-14 and EF-2d (the gate switch, and how the set is scored);
  - the difference from production that TAX-P8 records;
  - every other open decision listed in decision log §2.

**Resolved on 2026-12-15** [Approved: owner, 2026-12-15]
- **RP1, duplicate dispositions before the pack exists:** §7, S5.
- **RP3, adjudication that materially rewrites an item:** §7, S10.
- **RP4, provenance of a linked new id:** §8.2 (TAX-P11).
- **RP5, changing this guideline after approval:** §1.
- **RP8, chunks that conflict, and the tax-year convention:** TAX-P4; TAX-P8 and TAX-P9 are
  final, with the convention in TAX-P9. The live snapshot is RP6.

## 10. Revisions after approval
The owner approved this guideline on 2026-12-16. A change after approval is recorded here, with its date
and reason (§1).
- **2026-12-23, R-3 amendment 1 (before S4).**
  - **Reason:** the owner decided that Claude performs the annotation of the four EF-2c.2 v1 sets, and
    accepted the reduction in assurance (decision log §2, "R-3 amendment 1").
  - **Changed:** the header, the change rules in §1, the roles, who decides borderline words, duplicates
    and rewrites, what the annotation sessions may use, S4 to S12, and the provenance records. Each is
    marked [Amended: R-3 A1, 2026-12-23]. Plan A is recorded as built.
  - **Review points ruled the same day:** the sessions' models, pass A's evidence and run record in the Q6
    commit, approval in parts, the release limit, material rewrites by Opus 5.5 until first labelling is
    complete, and one cumulative limit of 4 exclusions for the set.
  - **Not changed:** what supports a question, multi-part questions, conflicting chunks, the scope, the
    snapshot, the target of 40, the floor, the coverage plan, the label, the agreement rule and its 95%
    threshold. No question was edited.
- **2026-12-23, Plan C built (before S4).** Implementation status only; no labelling rule changed.
  - **Reason:** the owner authorised Plan C (O-4's tooling), then reviewed and committed it (`5771f0d`).
  - **O-4's behaviour, now in the tool:** in the second labelling pass (the blind relabel, S8), an empty
    retrieval relabel (`[]`) is accepted and counts as a disagreement. The agreement report states how
    many there are.
  - **Changed:** the header's status row, the plans' status in the source markings and in §7, S8, and RP2
    with its heading in §9. The header also records that the owner committed R-3 amendment 1
    (`7f3c722`).
  - **Not changed:** the 95% agreement threshold and the first-labelling requirements: a first label
    still needs at least one gold chunk. No question was edited.
- **2026-12-23, Plan D built, and RP6 corrected (before S4).**
  - **Reason:** the owner approved Plan D with PD-1 to PD-7, then reviewed and committed it (`600c7d3`). RP6
    still read as outstanding, although S1 had passed on 2026-12-20.
  - **Changed:** the header; the markings and sources; the snapshot's status in §1; the evidence rules and
    the chunk export in §5; the evidence checks and the repair rules in §7, with S5, S8, the omission check,
    S10 and S11; RP6, session isolation and Plan D's status in §9. The snapshot notes in TAX-P8 and TAX-P9.
  - **What the new rules add:** pass B states whether any part is unsupported; adjudication is per disputed
    chunk; both adjudicators assess every part of the question; a mechanical failure is repaired only under
    PD-4.
  - **Not changed:** what supports a question, the scope, the snapshot, the target of 40, the limit of 4
    exclusions, the coverage plan, the label, the agreement rule and its 95% threshold. No question was
    edited.
- **2026-12-23, follow-up rulings on Plan D (before S4).**
  - **Reason:** the owner extended PD-4 to the omission check and the adjudicators, set a requirement for how
    each session gets the evidence format, and ruled that the live `tax_years` and `regime` values need their
    own check before freeze, because the chunk-id hash doesn't cover them.
  - **Changed:** the repair rules in §7; session isolation in §9; the limits of the live check in TAX-P8,
    TAX-P9 and RP6; a new outstanding point in §9; and a step in S11.
  - **Not changed:** the repair rules for passes A and B, what supports a question, the label, the agreement
    rule and its 95% threshold. No question was edited.
- **2026-12-23, freeze points and substantive errors (before S4).**
  - **Reason:** the owner ruled when the omission check's and each adjudicator's output freezes, and that at
    those two stages a misquoted passage or a wrong rule name is a substantive error, never a mechanical one.
    The owner also clarified the adjudication hashes, and ruled when the final check needs a second run, that
    O-5 corrections are made before S10, with the owner approving the exact wording after L, and that a
    compiling mistake by the coordinator stops for the owner.
  - **Changed:** the repair rules in §7 for the omission check and the adjudicators, the omission check,
    S10's order around the final check, and O-5 corrections in S10 and S11.
  - **Not changed:** the repair rules for passes A and B, what supports a question, the label, the agreement
    rule and its 95% threshold. No question was edited.
- **2026-12-25, rulings on sessions, corrections and records (before S4).**
  - **Reason:** the owner ruled on the points still open in the session procedure (decision log §2, the entries
    of 2026-12-25).
  - **Changed:** who starts sessions and runs Git, in §2; in §7, the one missing decision that passes A and B
    may add, the mapping's hash, what repeats after an O-5 correction, how pass A's files take one after L,
    S10's derived changes, what the omission check and the adjudicators get, compiled outcomes and reasons, when
    a correction is listed in `corrections`, and two pack items in S11; in §8, a rewritten item's old id is
    replaced, not dropped; in §9, session isolation.
  - **Not changed:** what supports a question, multi-part questions, conflicting chunks, the scope, the
    snapshot, the target of 40, the limit of 4 exclusions, the coverage plan, the label, the agreement rule and
    its 95% threshold. No question was edited.
- **2026-12-31, old-to-new links, and what could confirm one, stay private (before S4)** [owner; decision log §2,
  "CP-7 approved" and "One disclosure rule for all four sets"].
  - **Reason:** the owner ruled that old-to-new links stay private after S8 as well as before it, and that no public
    record holds an id, hash or count that could confirm one.
  - **Changed:** in §7, the run record, the links and where dispositions are kept; in §8, where the links are kept and
    what the pack shows for a rewritten question. The README's "Files and commits" has the whole rule.
  - **Not changed:** every other rule and requirement. This entry authorises no session. No question was edited.
- **2026-12-31, when S5's cross-set check runs (before S4)** [owner; decision log §2, "S5's cross-set check runs last"].
  - **Reason:** the owner ruled that the check runs only when all four sets' final question files are ready. This
    guideline let a set pass S5 while another set had no file.
  - **Changed:** §7, S5 (the gate and the new point on when it runs); §6.1, the check across the four sets; and
    RP7. The README's "Files and commits" has the same rule.
  - **Not changed:** S4, S10, S11 and every other rule. This entry authorises no S5 run, rewrite, session, merge or
    labelling. No question was edited.
- **2026-12-31, when first labelling may be declared complete (before S4)** [owner; decision log §2, "CP-12"].
  - **Reason:** the owner ruled that no set declares first labelling complete, or makes its first commit, until S5's
    cross-set check has run.
  - **Changed:** §7, S5 (what a set may do before the check) and L (the gate). The README's "Files and commits" has the
    whole order.
  - **Not changed:** every other rule. This entry authorises no labelling, S5 run, rewrite, correction,
    session, merge or commit. No question was edited.
- **2026-12-31, S5 doesn't repeat automatically (before S4)** [owner; decision log §2, "S5 repeats" and "CP-12"].
  - **Reason:** the owner ruled that any change after S5 that could affect a checked question file stops for an
    explicit decision. This guideline still had S5 running again after an edit.
  - **Changed:** §7, S5, S7, S10 (O-5 corrections) and S11 (the first-labelling block).
  - **Not changed:** the blind copy is still void after an edit, and S6, the Q6 commit, pass B and what is built on
    it are still repeated. This entry authorises no correction, S5 run, session or commit. No question was
    edited.
