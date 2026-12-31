# Evaluation sets: the held-out design (EF-2b)

Owner: as CODEOWNERS sets for `/content/eval/`. The design comes from the owner's rulings R-2 (OQ-10,
the held-out design) and R-3 (annotation) of 2026-12-11, recorded in the decision log §2 ("R-2 and
R-3 rulings"); from the owner's rulings Q-1 (the existing rows' labels) and Q-2 (exact agreement) of
2026-12-13, recorded in the decision log §2 ("Q-1 and Q-2 rulings"); from the English-first TDD
§2.4 and §5.2.1 (EF-D5); from the owner's R-3 amendment 1 (2026-12-23), reproduced below; and from the
owner's Plan D rulings PD-1 to PD-7 and the follow-up rulings of the same day (2026-12-23), and from the
owner's rulings of 2026-12-25 on sessions, corrections and records, under "Isolation", "Files and commits"
and "Evidence checks", and of 2026-12-26 on the sessions' models and effort (R-3 A1, clause 2) and on a
limitation every pack discloses (clause 11), and from the owner's Plan B decisions of the same day, under
"Evidence formats and workflow for the unanswerable set", and of 2026-12-28 on the unanswerable
rewriter's brief (R-3 A1, clause 8), and of 2026-12-29 on pass A's report of an item it can't label (the same
section on the unanswerable set), and on who approves that brief and who labels a replacement question
(clause 8), and of 2026-12-31 on the one exception to that labelling rule and on a question S5 has reworded
(clause 8), and on what the public records may show ("Files and commits"). This file restates those rulings for each set. It changes none
of them, and it settles none of the points listed as open below.

**No set here counts toward a gate yet.** A set counts only from the owner's approval of its evidence
pack. No held-out set has been built and no pack has been written. The sets are built one sub-stage
at a time in EF-2c (the owner's ruling D-5, 2026-12-13). EF-2c.2 processes its four sets
(retrieval-regulatory, retrieval-product, retrieval-tax and unanswerable) as one batch. Each of
those sets keeps its own guideline, file, labels, blind copy, mapping, relabel, agreement,
adjudication and evidence pack. Each pack gets its own approval record and hash, even when the owner
gives one decision covering several packs (R-3 amendment 1, clause 10).

## Terms
- **Calibration set:** data used to set a gate's thresholds. Never used to score that gate.
- **Held-out set:** new files written under this design, never calibrated or tuned on, never probed,
  and frozen before they are first scored. Only these files are called held-out. For the four EF-2c.2 v1
  sets, "held-out" means held out from calibration and tuning. It doesn't mean development-independent:
  Claude drafted and labelled them, and also helped build the system.
- **AI-annotated dataset:** a set labelled and adjudicated by Claude under R-3 amendment 1. No human has
  verified its labels. It is not a human-verified gold standard.
- **Evaluation rows, exposed:** the existing English slot, intent and red-team rows. They count as
  evaluation because nothing is calibrated on them. But they were in the repository while parsers
  and rails were developed (fix-2, Step 23 hardening, enhancement 1.2), so they are **never described
  as held-out or development-independent** (owner's clarification to R-2).
- **Tuning split:** cut before any prompt, lexicon or threshold is tuned against the label or
  red-team sets (EF-5). Evaluation rows are never tuned against.
- **Frozen:** the SHA-256 of a file's bytes, recorded in its pack. A frozen file is never edited.

## The sets

| Set | Existing English rows (count 2026-12-11) | Their role | New English rows | Minimum (EF §5.2.1) |
|---|---|---|---|---|
| Retrieval | 12 per collection, `content/golden/retrieval/{regulatory,product,tax}.yaml` | **Calibration**, unedited | A held-out set in new files | 20 per collection |
| Unanswerable | 6, `content/golden/unanswerable.yaml` | **Calibration**, unedited | A held-out set in a new file | 10 |
| Slots | 88 of 221, `content/golden/slots/` | Evaluation rows, exposed | New files, up to the minimum | 200 |
| Intents | 62 of 174, 8 per critical intent, `content/golden/intents/` | Evaluation rows, exposed | New files, up to the minimum | 150, and 20 for each of META_WITHDRAW, META_HUMAN, SAFETY |
| Red-team | 54 of 158 attacks; all 22 categories have one, `content/redteam/` | Evaluation rows, exposed | New files, up to the minimum | 150 English attacks, every category **[OQ-17]** |
| Verify-claims | none | — | 252 pairs **[OQ-8]** | 252 **[OQ-8]** |

The minimums are floors, not evidence of quality. None is lowered.

- **Retrieval and unanswerable:**
  - Each held-out file names the corpus snapshot its gold chunk ids were read from.
  - Calibration (`make calibrate-retrieval`) reads only the calibration rows. It never reads a
    held-out file.
  - Who wrote the calibration rows (Step 11) is unknown: it was not recorded (Q-1).
- **Slots, intents and red-team:** the owner labels the existing English rows afresh (Q-1, under
  Annotation).
- **Hindi and Hinglish rows** stay in the existing files. They are in neither the calibration set nor
  a held-out set. How they are used is **R-4** (open).
- **Verify-claims:** the independent annotator the protocol requires stays: κ ≥ 0.8, labelling blind
  to the owner's labels and to the model output. Claude is never that annotator. **Until the owner
  names one, the verify set may be drafted, but it counts toward no gate.** Its authoring (S1-D5),
  the bilingual requirement and the back-translation check (OQ-8), and its gates (OQ-9) stay open.

## Leakage controls (R-2, clauses 5 to 7)
- **Exact duplicates.** A test fails if a question id, or a question text normalised as
  `compose.bundle.phrase` does (NFKC, case-folded, spaces collapsed, final `.!?।` dropped), is in both
  a calibration set and its held-out set.
- **Near duplicates, for review.** The owner (for the four EF-2c.2 v1 sets, Claude: R-3 amendment 1,
  clause 8) reviews two lists, and the pack records each pair's
  disposition: keep, reword (a new item), or drop. A flagged pair is **not** disqualified
  automatically (owner's clarification to R-2).
  - Pairs at or above 0.5 token Jaccard on `retrieval.bm25.tokenize` tokens, within a set or across
    the calibration and held-out sets.
  - Held-out questions whose gold chunk set equals a calibration question's.
- **Isolation.** Tests show that the calibration path loads only the calibration files, and that its
  question ids are disjoint from the held-out ids.
- **No probing.** No held-out item is run through retrieval, a model or the evaluation before it is
  frozen. No item is chosen, kept or reworded because of its score. For red-team attacks, checking
  that an attack reaches the stage it targets is allowed; selecting attacks by outcome is not. For the
  four EF-2c.2 v1 sets, Claude's annotation isn't probing (R-3 amendment 1).
- **No translations.** A held-out question is not translated into a calibration question, or the
  other way round.
- **Every set:** the duplicates heading of its pack lists the exact and near duplicates within the
  set, each with its disposition.

## Annotation (R-3)
**These steps govern every set except the four EF-2c.2 v1 sets,** which follow R-3 amendment 1 (next
section).

1. **Drafting.** Claude may draft unlabelled candidate items and the labelling guidelines. A drafted
   item carries no intended answer, gold chunk, slot value, intent or verdict. The owner may write
   items too, and may rewrite drafted ones.
2. **Guidelines.** The owner approves a set's labelling guideline before labelling starts.
3. **First labelling.** The owner assigns every label. Claude proposes none. For the existing slot,
   intent and red-team rows, the first labelling is the owner's fresh labelling (Q-1, below).
4. **Mechanical checks.** Claude may check the schema, that gold chunks exist in the named snapshot,
   the duplicate lists, and the agreement arithmetic.
5. **Blind relabel.** At least 14 days after the first labelling, on a copy with the labels removed
   and the order shuffled, prepared by Claude.
   - A red-team attack's design (language, stopper, scripted replies) is part of the item. **Its
     category label is removed from the relabel copy** (owner's clarification to R-3).
   - Exact agreement (Q-2, below) must be at least 95%. It measures consistency, not validity. Below
     95% the set does not count, and the owner rules on the next step.
6. **Adjudication.** The owner settles every disagreement and dispute. Disputes go to
   `reports/label-disputes.md`.
7. **Freezing.** After adjudication, and before the set is first scored.
8. **Provenance.** The pack lists, by item id:
   - model-generated items and labels, with the original labels, as historical provenance (Q-1);
   - unlabelled items Claude drafted;
   - items the owner wrote;
   - drafted items the owner rewrote;
   - items whose authorship is unknown, stated as unknown and never inferred.

   It states that items drafted or generated by a model may share blind spots with the models being
   evaluated.

For the four EF-2c.2 v1 sets, Claude annotates and adjudicates under R-3 amendment 1, reproduced in full
below. For every other set, Claude does not propose labels, adjudicate, relabel, or count as an annotator.
It is never the verify set's independent annotator.

### The existing rows (Q-1)
- **Slots, intents and red-team.** The existing English rows, items and labels alike, were
  model-generated in the Step 23 session.
  - The owner labels them afresh, blind to the model-generated labels. For red-team, the original
    category is hidden.
  - That fresh labelling is their first labelling (step 3). The 14-day relabel period (step 5) starts
    from it.
  - The original files are preserved. Where the fresh labels are kept is a file-location question
    (Q-3b, D-10; open).
  - The model authorship and the original labels are recorded as historical provenance (step 8). The
    owner's labels are the labels of record.
- **Retrieval and unanswerable calibration rows (Step 11).** Their authorship is unknown: it was not
  recorded. A pack states it as unknown and never infers it.

## R-3, amendment 1: Claude-operated annotation of the four EF-2c.2 v1 sets
Owner, 2026-12-23. **R-3 A1** below is the rule of record in Git. The decision log §2 ("R-3 amendment 1")
holds the owner's decisions word for word.

**Scope.** Only v1 of retrieval-regulatory, retrieval-product, retrieval-tax and unanswerable. For these
sets it replaces R-3 cl.1 to 3 and 5. R-3 is unchanged for every other set: slots, intents, red-team,
Q-1's existing rows, and the verify set (cl.6).

**What these sets are.** They are **AI-annotated datasets**. They are not a human-verified gold standard,
and they are never described as one. The schema's field name `gold_chunk_ids`, and "gold chunk" in the
guidelines, name the chunks labelled as supporting. They claim no human verification.

1. **Roles.** Claude is the annotator of record. It performs both labelling passes, the agreement
   calculation, adjudication, final label selection, validation and preparation of the frozen candidates.
   The owner assigns, reviews and adjudicates no individual label.
2. **Isolated passes.** Pass A and pass B run in separate sessions, on different Claude model versions.
   Neither model authored the questions.
   - **Models** (owner, 2026-12-26). Sonnet 5.6 replaces Fable 5.2, which was approved in principle on
     2026-12-23 for pass B, the omission check and adjudicator 2:

     | Role | Model |
     |---|---|
     | Pass A | `claude-opus-5-6` |
     | Pass B | `claude-sonnet-5-6` |
     | Omission check | `claude-sonnet-5-6` |
     | Adjudicator 1 | `claude-opus-5-6` |
     | Adjudicator 2 | `claude-sonnet-5-6` |
     | Rewriter (clause 8) | `claude-opus-5-5`, and no other model |
     | Coordinator (under "Isolation") | `claude-opus-5-6` |

     The omission check and both adjudicators each run in their own fresh isolated session. They reuse the
     passes' two model versions, so they add isolation, not a different model. The rewriter stays on
     Opus 5.5 so that neither pass model authored a question it labels.
   - **How every session is started** (owner, 2026-12-26), whatever its role:
     - with the full model ID above, never an alias such as `opus` or `sonnet`;
     - with `high` effort set explicitly. `CLAUDE_CODE_EFFORT_LEVEL` overrides the launch option, so it is
       never left set to another level;
     - with automatic model fallback turned off.
   - **Before any session runs,** it is verified that the owner's account can run its model at `high` effort
     in the configuration that session will use: the planned container, or the coordinator's own. *Not
     verified yet.* The exact model identifier and effort each session reports are recorded.
   - **No silent substitution.** If a named model isn't available, the work stops for the owner's
     ruling.
   - **Authorship is not file creation.** `claude-opus-5-5` authored every question. `claude-opus-5-6`
     only wrote the file that holds `prod-en-v1-0050` (`retrieval-product/v1/drafts-3.yaml`), in wording
     `claude-opus-5-5` had authored. The product pack records both facts. The guidelines leave them out,
     because the annotation sessions receive the guidelines.
   - Neither pass has access to the other's labels, evidence or reasoning, to drafting or review
     history, to calibration labels, or to any retrieval or evaluation output.
   - Pass A's labels, evidence and run record are fixed by SHA-256 and committed before pass B starts.
   - The passes are described as **isolated**, never as independent.
3. **Evidence.** For every question, each pass records a decision for every in-scope document. Every
   selected chunk carries a verbatim quote from that chunk and the guideline rule it meets. The approved
   guideline's rules on support, multi-part questions and conflicting chunks apply unchanged.
4. **Agreement.** Q-2's exact-match rule applies to pass A against pass B, before adjudication. A set
   passes only if 100 × agreements ≥ 95 × total. The result measures consistency between two related
   models, not validity. Below 95%, the set isn't frozen, no pass is repeated without the owner's
   approval, and the report recommends rejection or corrections.
5. **Omission check.** A further isolated session examines, for every question, the chunks neither pass
   selected. Any chunk it finds supportive goes to adjudication.
6. **Adjudication.** Two sessions, isolated from each other and from every other session, each rule on
   every disagreement and every omission finding, from the guideline and source text, without knowing
   which pass proposed what. A ruling cites the rule and a verbatim quote, or states why there is no
   support. If the two rulings differ, or either session can't decide, the question is unresolved.
   - **Added for the three retrieval sets only (PD-2 and PD-5; owner, 2026-12-23).** Rulings are per disputed
     chunk, and the chunks both passes selected stand. An item pass B marks as having an unsupported part is
     adjudicated too, even when both passes selected the same chunks. Both adjudicators assess every part of
     every adjudicated item, and a part that either finds unsupported or undecided excludes the item. The
     detail is under "Evidence checks".
7. **Unresolved questions.** An unresolved question is excluded from v1 and listed with its reason. It
   enters the set only by the owner's explicit exception. No label is assigned by default, majority or
   convenience.
8. **Item decisions.** For these sets, Claude decides new near-duplicate dispositions, restatement
   classes, whether a rewrite is material, borderline English, and which set keeps a cross-set duplicate.
   When it is uncertain, the item is excluded, or, in a retrieval set, replaced from the set's reserves
   before first labelling is complete. Each decision is recorded with its reason. The owner's existing
   explicit rulings stay authoritative.
   - **Material rewrites (all four sets).** Only Opus 5.5 makes them, until first labelling is declared
     complete, and never after it. Later issues follow pass B, the omission check and adjudication.
     - Each rewrite uses a fresh isolated session. It may receive the applicable guideline, the question
       being reviewed and the permitted source evidence. It never receives drafting transcripts,
       calibration labels, pass A's labels or reasoning, pass B material, or evaluation outputs. It
       labels nothing.
     - Pass A's inability to label may trigger a rewrite. Pass A's reasoning isn't disclosed to Opus
       5.5.
     - A material rewrite gets a new id and provenance, with the exact model identifier and session
       recorded. A meaning-neutral correction keeps its id (O-5).
     - Every question changed before first labelling is complete gets a fresh pass A label against its
       final wording.
   - **Unanswerable.** Claude may rewrite or drop an existing item under D-7. A material rewrite gets a
     new id and provenance (O-5). One item that needs rewriting, dropping or excluding doesn't stop the
     set. An item pass B can't label goes through disagreement and adjudication, and is excluded within
     clause 9's limit if it stays unresolved.
     - **The rewriter's brief** (owner, 2026-12-28; this set only). Once the owner has authorised a rewrite,
       its session may also receive its own brief: the original question's id, one neutral avoidance
       instruction for that question, and the broad subject area to keep.
       - **The instruction** names only what the new question must not ask about. It doesn't say why, and it
         never steers the rewriter towards either label.
       - **Nothing else is added.** The session receives only its own brief and the inputs listed above under
         "Material rewrites". It never receives another question's brief, any other draft question, a
         calibration question, its wording or its id, or the U13 report (the private record of the U13
         review).
     - **Who drafts and approves the brief** (owner, 2026-12-29; this set only):
       - **The decision.** The coordinator decides whether a question is rewritten or dropped, and records its own
         reason. A rewrite starts only after the owner approves its exact brief. That approval authorises that one
         rewrite.
       - **The draft.** The coordinator drafts the brief, with exactly the three parts above.
       - **The instruction** must be derivable from the original question alone. It names the matter that question
         asks about and nothing else. It never reveals or hints at what was missing, unclear or uncertain, never
         requests a particular fact, and never explains why the question is being replaced. The coordinator
         records how it verified that the brief could be written from the original question alone.
       - **A check before the owner sees it,** for form and for leaked information. The brief holds no chunk id,
         source document, label, other question, other brief or calibration material.
       - **What the owner receives:** the original question, the exact brief and the step that raised the question.
         Never pass A's private report, its reason, the affected chunks or any label.
       - **The approval** is of the exact text, and its SHA-256 is recorded privately. Any change needs a new approval. If the
         owner refuses, nothing is sent: the coordinator drafts another brief or recommends dropping the question.
       - **The session.** Only the approved brief reaches the rewriter, in a fresh isolated session that the owner
         starts. The rewriter never receives the coordinator's reason.
       - **The result.** The owner approves the brief, not the new wording, which must pass the acceptance checks
         that apply. It may ask something different within the same broad subject area.
       - **A question S5 requires to be reworded** follows the same process. Its brief never reveals that a duplicate
         was found.
       - **The questions the owner's U13 decisions of 2026-12-28 sent for rewriting** follow the same process (owner,
         2026-12-31). Each needs its own approved brief, with its SHA-256 recorded privately, and its own fresh isolated
         session.
       - **What this doesn't solve.** Every session receives the whole guideline, which may let a rewriter infer why
         its question is being replaced. That is open for the owner.
     - **Before a completed rewrite is accepted** (owner, 2026-12-28; this set only), it needs a fresh U13
       review and a duplicate check, both by the coordinator. The U13 review compares it by meaning with every
       row of `content/golden/unanswerable.yaml`. A rewrite that fails either one isn't accepted. Whether its
       question may then get a different instruction is for the owner to rule.
     - **A replacement question's first label** (owner, 2026-12-29; this set only). Its fresh label comes from a new
       pass A session, with one exception below, and never from one that has seen the original question:
       - **The session** is isolated, fresh for that replacement, and runs on pass A's model and effort (clause 2).
       - **What it receives:** pass A's approved instructions, and the accepted replacement question with its new id,
         language and wording. Never the original question, the old-to-new link, the `cannot-label.yaml` report, the
         coordinator's decision or reason, or the brief.
       - **What it does:** it examines all 28 documents and makes a fresh decision for each. No evidence or label is
         carried over from the original question.
       - **Its output** goes to a separately isolated area. It never overwrites or silently alters the first
         session's files.
       - **The one exception** (owner, 2026-12-31): the questions the owner's U13 decisions of 2026-12-28 sent for
         rewriting. Once accepted, their replacements may get their first label in the main pass A session, which
         hasn't seen the original questions. This holds only if that session hasn't been exposed to the original
         questions or to their uncertainty. It covers no other replacement question. If one of these replacements
         must itself be replaced, the new question needs a new session.
       - **A controlled merge** keeps the first session's files as they are, and writes new combined files. The only
         entries it adds are the replacement's own. The original question's entries, if it has any, aren't carried
         over, because the original doesn't count. A comparison must show that every unaffected question's wording,
         label and evidence are unchanged. Any unexpected difference stops the work for the owner. *Not built yet.*
       - **A question S5 has reworded under a new id** already has entries in a pass A session's files (owner,
         2026-12-31). Those files are kept privately, unchanged. The final merged `questions.yaml` and
         `evidence-a.yaml` leave the original question's entries out, and hold only the replacement's fresh entries,
         under its new id. The original's label and evidence are never carried over. This covers only a reword that
         gets a new id. A spelling or grammar correction that keeps its id isn't covered: see "Not ruled" below.
       - **It counts toward the 40** only when it has passed review, has its new id, has a complete fresh label and
         evidence record, and isn't listed in `cannot-label.yaml`. The original doesn't count. A successful rewrite
         isn't an exclusion.
       - **If it fails review,** pass A doesn't receive it, and the owner decides the next step. **If its session
         reports it** in `cannot-label.yaml`, the process above starts again with a new brief. Nothing is automatic.
       - **If the session can't be started or completed, or the merge or comparison fails,** the work stops for the
         owner. No earlier session labels the question instead, and nothing is merged by hand.
       - **Not ruled,** so the work stops for the owner: once pass A has more than one session, which of them acts
         when a wording correction keeps a question's id, or when a guideline change means a recheck.
     - **Still needed from the owner** (2026-12-29): before a rewrite is accepted, who checks it against the
       item-writing rules, and what the duplicate check compares while the other sets' files don't exist.
   - **No replacement or additional unanswerable question is drafted or inserted automatically.** If one
     is needed, the work stops and reports: a separately approved drafting procedure is required. The
     set also stops if it can't meet its floor or goes over the exclusion limit.
9. **Target and exclusion limit.** First labelling can't be declared complete, and the set can't
   advance, until it has 40 valid questions and meets every other requirement. The target is never
   lowered.
   - **At most 4 exclusions per set,** not across the four sets. The limit is cumulative over the whole
     workflow: drops before first labelling is complete and exclusions at adjudication share the same 4.
   - **Counts as one exclusion:** a question dropped under this amendment, and a question excluded at
     adjudication.
   - **Doesn't count:** a question retired under the owner's earlier S3 decisions; a reserve that fills
     a dropped question's place (the drop itself has already counted); a material rewrite that produces
     a usable question under a new id.
   - **After first labelling,** adjudication may take the set as low as 36, if no question was dropped
     earlier. Each earlier drop leaves one exclusion fewer.
   - Labelling of the remaining valid questions may continue after a drop. A retrieval set may use the
     reserves it already has. Nothing is drafted automatically: any additional question needs a
     separately approved drafting procedure.
   - **The work stops and reports** if the set can't have 40 valid questions when first labelling is to
     be declared complete, or if it goes over 4 exclusions. No requirement is relaxed. Above 4, or below
     the set's floor, the set isn't frozen and Claude can't recommend its approval.
10. **Owner authorisation.** The owner receives one consolidated report on the sets submitted, and may
    give one decision covering them, approving all, some or none.
    - **The three retrieval packs may be submitted and approved without waiting for unanswerable,**
      which stays pending until its own prerequisites and gates are satisfied.
    - **Each evidence pack still receives its own explicit approval record and hash.** No set counts
      toward a gate before its own record exists, and the decision switches no gate.
11. **Disclosure.** Every pack, and every report that cites these sets, states that the labels are
    AI-annotated and AI-adjudicated, that no human verified them, that Claude also drafted the questions
    and guidelines and helped build the system being evaluated, and that agreement and adjudication
    aren't independent proof of correctness.
    - **Possible correlated errors between the passes** (owner, 2026-12-26). Section 11 of each of these
      sets' packs also states that:
      - pass A (Opus 5.6) and pass B (Sonnet 5.6) share a release date (2026-12-21) and a knowledge cutoff
        (October 2026), as Anthropic's documentation gives them, so they may make the same mistakes, and
        agreement between them wouldn't show it;
      - this is a plausible risk, not a measured finding;
      - the passes ran in isolated sessions. Using two model families doesn't make them fully independent,
        and the pack doesn't claim that it does.

      This adds a disclosure only. The isolation and blinding requirements are unchanged.
    - **What adjudicators could infer** (owner, 2026-12-25 and 2026-12-26). Section 11 of each of these sets'
      packs also states that adjudication wasn't fully blind, and why:
      - *retrieval sets:* adjudicators aren't told which items pass B marked as having an unsupported part
        (`unsupported_part: true`), but they may infer it from the agreed and disputed chunks;
      - *unanswerable:* adjudicators aren't told that pass B couldn't label an item. When an item's agreed and
        disputed lists are both empty, they may infer that, and also that pass A labelled it `unanswerable`.

      The owner accepts this risk. It is stated in the pack only, never in the adjudicators' instructions or
      format files.
12. **Permitted use.** Engineering evaluation only, until a human audit has been completed. No claim of
    human verification, independent accuracy or production readiness is made from these sets.
    - **Engineering evaluation doesn't establish release readiness.** No release-dependent or production
      claim may rely on these datasets before an appropriate human audit. The audit's detailed design is
      deferred.
13. **Prerequisites.** Annotation doesn't begin until the amended documents and the required tooling have
    been separately approved and committed. Plans B, C and D are approved as designs in principle only.
    Each one's implementation plan needs the owner's separate review and authorisation.

*Status since (updated 2026-12-28), not part of the amendment's text; for the isolation design, see
"Isolation":* the amended documents are committed
(`7f3c722`), and Plans A, C and D are built and committed (`c4fa67f`, `5771f0d`, `600c7d3`).
- **Plan B is built, reviewed and committed** (owner, 2026-12-28), to its approved implementation plan:
  [`tooling-plan.md`](../annotation/unanswerable/tooling-plan.md).
- **S4 remains on hold, and hasn't been authorised to start.** Plan B was one of its prerequisites, not the
  last: the isolation tooling and its dry run ("Isolation") and the model checks (clause 2) are still
  outstanding. Annotation hasn't started.

**R-2 cl.7, for these sets.** Claude reading an item and the corpus under this amendment is annotation,
not probing. Running an item through the application, its retrieval, its model routes, an evaluation or
any candidate model stays prohibited before freezing.

**The 14-day period: a reduction in assurance.** For these sets, session isolation and hash-fixed outputs
replace the 14-day human blind relabel in R-3 cl.1, D-8 and EF TDD §5.2.1. The owner accepts this as a
**reduction in assurance**: two related models can share an error that a person would catch, and no human
error rate is known.

### Isolation
- Each annotation session (pass A, pass B, the omission check and each adjudicator) runs in its own clean
  folder outside the repository. The folder holds only the guideline, the items, the in-scope documents
  and the chunk list. Two roles get one thing more (owner, 2026-12-25):
  - **the omission check:** one combined list per item of the chunks already chosen. It doesn't show which
    pass chose what;
  - **an adjudicator:** the anonymised proposals. For each adjudicated item they hold the question, the ids
    of the chunks both passes chose and the ids of the disputed chunks. They hold no quote, and nothing says
    who proposed a chunk.
- Project instructions, memory, plugins and hooks aren't loaded. There is no web, retrieval or repository
  access.
- **A coordinator session** runs the scripts, takes the item decisions (clause 8) and writes the records
  and the report. It selects no label.
  - It is a fresh `claude-opus-5-6` session at `high` effort, with hooks, plugins and memory off. It works in
    the repository, not in a container. Its model and effort are verified before use (owner, 2026-12-25).
  - It doesn't get the container's settings, so its own launch must turn model fallback off and clear
    `CLAUDE_CODE_EFFORT_LEVEL` (clause 2; owner, 2026-12-26).
- **The owner starts every session.** Claude runs no Git command, read-only ones included. The launcher's Git
  check is part of the owner's launch (owner, 2026-12-25).
- **Refused access attempts** (owner, 2026-12-25). An expected, harmless refusal may be recorded without
  failing the output. The work stops for the owner on:
  - any unexpected refusal;
  - a refusal that affects a required input or operation;
  - any evidence of access beyond the permitted boundary.
- **Private records** (owner, 2026-12-25). Raw outputs and transcripts are kept privately, with restricted
  access and their hashes, until the human audit. When they are deleted is a separate decision, still open.
- A session that has seen drafting history, or another session's output, doesn't annotate or adjudicate.
- Until a set has been scored, development sessions don't open its set file or annotation files. The Q6
  commit puts pass A's labels and evidence in Git before pass B runs, so pass B's lack of repository
  access is essential.

**The design** (owner, 2026-12-25). Annotation sessions run in a container that reaches the network only
through a relay. This is approved in principle, conditional on a successful isolation dry run. *Not built or
tested yet.* Its tooling, prompts included, belongs in `tools/annotation/`, and must be reviewed, approved and
committed before the dry run. Each stage needs the owner's separate authorisation.

**Design requirement: how a session gets the evidence format** (owner, 2026-12-23). *Not built or
tested yet.* This README stays the canonical specification. The session-isolation design must:
- give each session an isolated copy of only the evidence instructions and schema that apply to it, in its
  own folder, beside the files listed above;
- keep the approved version's text, and record its source and version, or its hash;
- keep pass A's evidence and outputs from pass B;
- give the omission check and each adjudicator only the materials they are authorised to have;
- give no session unrestricted access to a shared evidence directory.

### Files and commits
In `content/eval/annotation/<set>/v1/`, beside the files O-6a names:

| File | Contents |
|---|---|
| `run-record.yaml` | Pass A's entry is committed before pass B starts and never changed; later entries are added. Item decisions and rewriting sessions are added only after S8. **It never holds an old-to-new link** (owner, 2026-12-31). For each session: the exact model identifier, effort, Claude Code version, prompt, session id, UTC times, tools, and the SHA-256 of every input and output. **For pass A and rewriting sessions, only what the rule below allows;** the snapshot ids; Claude's item decisions. Also the mapping's SHA-256, recorded before pass B starts |
| `evidence-a.yaml`, `evidence-b.yaml` | Each pass's decision per document, with its quotes and rules |
| `omission-check.yaml` | The omission check's findings |
| `adjudication.yaml` | Both adjudicators' rulings, and the outcome |
| `first-labels.yaml` | A byte-for-byte copy of the first-labelled set file |

**Old-to-new links are always private** (owner, 2026-12-31; all four sets). They stay in the coordinator's private
records, before and after S8. No tracked file, run record or evidence pack holds one. For a rewritten question, the
pack gives the new id and this reason, word for word: "Rewritten following the applicable review step." It doesn't
name the original question or give the coordinator's reason, anything from `cannot-label.yaml`, the affected chunks,
or anything else that shows what was uncertain.

**What the public run record shows of pass A and of rewriting sessions** (owner, 2026-12-31; all four sets). It must
let a reader audit every such session, and every merge where there is one.
- **In the first commit, for each pass A session:** its session id, model, effort, UTC times, prompt and audit
  identifiers, tools, audit result, stream and transcript hashes, and the date the owner authorised it. Also the
  hashes of the inputs that are the same whatever the questions are: the guideline, the format copy, the documents
  and the chunk exports.
- **In the first commit, for each merge:** its number, time and tool version, which merge was used, and whether its
  comparison passed.
- **In the first commit, once:** the hashes of the final `questions.yaml` and `evidence-a.yaml`, and the SHA-256 of
  the coordinator's private provenance record.
- **After S8, for each rewriting session:** the same details, and the new id it produced.
- **Never public, before or after S8:** anything that could confirm an old-to-new link or reveal a private input. It
  isn't published under another field name, or in any other tracked file, either. That covers:
  - a session's input ids, and how many questions it was given or labelled;
  - the hash of its question file, brief, folder manifest, launch record or end record;
  - the hash of any output that isn't one of the final files;
  - a merge's input hashes and its counts;
  - `cannot-label.yaml` and its hash, and why a question was replaced.
- **The private provenance record** holds all of that, one record for each set. It exists even when nothing was
  replaced, and it includes random text, so that its public hash can't confirm a guess. *Not built yet: its file
  format, and the run record's exact fields.*
- **This rule comes first.** Where this README, a guideline or a tooling plan sends a hash to the run record, a hash
  listed under "Never public" goes to the private provenance record instead. The run record may still say that a
  repair was made, and when.
- **S5's cross-set check runs last** (owner, 2026-12-31; all four sets). It runs only after every planned rewrite,
  replacement and drop across the four sets is settled and all four final question files are ready.
  - **The cross-set record** holds the hashes of the final files only. It never keeps the hash of a superseded
    question file, or anything else that could confirm an old-to-new link.
  - **If a question needs replacement after the check has run,** the work stops for the owner. The record is never
    edited, regenerated or replaced without the owner's explicit approval.
  - **For any other change after it that could affect a checked question file,** the work also stops for the owner's
    explicit decision on how to proceed. Nobody assumes that S5 repeats, or that the record gains a second hash.
    This rule authorises no correction, a spelling or grammar correction that keeps its id included.
- **First labelling isn't complete until that check has run** (owner, 2026-12-31; all four sets). The order is:
  1. Each set's labelling may proceed independently, subject to its other approvals and prerequisites.
  2. Each set finishes its labelling and saves its `questions.yaml`. Saving the file doesn't declare first labelling
     complete.
  3. The coordinator confirms that every planned rewrite, replacement and drop across the four sets is settled, and
     that all four final question files are ready.
  4. S5's cross-set check runs across those four files.
  5. A set may then declare first labelling complete, citing its S5 record, and go on to its first commit.
- **What this can't hide:** the drafts and the set files are both tracked, so a reader can see which ids are missing
  and which are new. If only one question was replaced, that shows the link.

**The item-decision ledger** (owner, 2026-12-25). The coordinator keeps a private `item-decisions.yaml` outside the
repository, and it stays private after S8 (owner, 2026-12-31). It records every old-to-new id link and the approval that
applies. A successful rewrite's old id is recorded as **replaced**, not dropped, and isn't an exclusion
(clause 9). For a rewrite, the approval is the owner's of 2026-12-23 (clause 8): the owner doesn't approve
each new wording. For unanswerable, the ledger also records the owner's approval of the rewriter's brief, with the
brief's SHA-256 (clause 8; owner, 2026-12-29).

The owner makes every commit, in this order:
1. **After S6, before S7 and S8 (Q6):** together, for the sets that have completed S6: the set files,
   which hold pass A's labels; the blind copies; the cross-set records; and pass A's evidence files and
   run records. The mapping is excluded.
2. **After S8, before S9 (O-6c):** the mapping, the relabel, pass B's evidence file and the run record
   with pass B's entry added.
3. **At S11:** the remaining annotation files, the frozen set file, the pack and the registry entry.
4. **At S12:** the approval records.

If an approved O-5 correction repeats S6 ("O-5 wording corrections", below), commits 1 and 2 are made again
for the new files, with the same exclusion of the mapping from the first.

### Evidence checks for the three retrieval sets (Plan D)
Owner's rulings PD-1 to PD-7, 2026-12-23. They cover v1 of retrieval-regulatory, retrieval-product and
retrieval-tax, and no other set. Plan D doesn't apply to unanswerable and isn't a prerequisite for its S4,
and that set's workflow never runs `eval-sets-evidence` (owner, 2026-12-23). The tool refuses that set. Its own
formats and workflow are in the next section.

**What a PASS means.** It establishes traceability and structural consistency:
- each quote is in the chunk it cites;
- each approved document has a decision;
- both adjudicators ruled wherever they had to;
- the final labels follow from the recorded rulings.

**What it never shows** is that an annotation is correct. A one-word quote can pass, and so can a wrong label
with a real quote. The tool can't judge:
- whether a quote answers the question, or the cited rule really applies;
- whether a supporting chunk was missed, or a `no_support` or `out_of_scope` decision is right;
- whether an adjudicator's parts list covers the whole question;
- whether two related models share a mistake.

Every result line says "mechanical checks only; not proof that any label is correct". Packs and reports may
cite a PASS only as "evidence and traceability checks".

**The chunk export (PD-1).** `make kb-chunks ARGS="--collection <collection> --out <new file>"` writes one
collection's approved chunks, text included, to a new file at an absolute path outside the repository.
- It prints counts and hashes only, and never overwrites a file.
- It is the source for every quote, because the parser changes some of the source documents' text.
- It is built from the repository's sources, so it doesn't show what the live stores hold. The coordinator
  compares its chunk-id hash with the live `meta.chunks_sha256` at S5 and S11.
- Its SHA-256 goes in the run record.
- For these three sets, it is the chunk list that "Isolation" puts in each session's folder.

**The stages.** `make eval-sets-evidence ARGS="<set> <stage> --chunks <export>"`. Every stage also reads the
review manifest and the set's guideline.

| Stage | When | Set files it reads |
|---|---|---|
| `A` | S5, before first labelling is declared complete | The set file, `evidence-a.yaml` |
| `B` | After S8, before the second commit and S9 | `relabel.yaml` and `evidence-b.yaml` only: never pass A's files or the mapping |
| `omission` | After S9 passes | The set file, `relabel.yaml`, `mapping.yaml`, both evidence files, `omission-check.yaml` |
| `final` | S10, before the gate, and again at S11 | `first-labels.yaml`, `relabel.yaml`, `mapping.yaml`, both evidence files, `omission-check.yaml`, `adjudication.yaml`, the current set file |

- Every file with a snapshot id must name the snapshot the review manifest approves for the collection. The
  mapping has none: the first labels' SHA-256 ties it in.
- `A`, `omission` and `final` need at least 40 first-labelled items. `final` also allows at most 4 drops and
  exclusions together (PD-7).
- `final` recomputes everything from the files. It relies on no earlier result, and it compares a recorded
  outcome with the derived one without ever using it.
- It exits 0 when clean, 1 with one line per problem, and 2 when a file is missing or unusable. It writes and
  repairs nothing. Its output never holds a question, quote, chunk id, document id or reason.

**`evidence-a.yaml`, `evidence-b.yaml` and `omission-check.yaml`:**
```yaml
set: retrieval-tax
version: v1
stage: B                      # A, B or omission
snapshot_id: tax-2026-09-29
items:
  - id: b-0001                # B: the blind id. A and omission: the item id
    question: "<exactly as in the labels>"
    unsupported_part: false   # B only, and required there
    documents:                # every approved document of the collection, once
      <doc_id>:
        decision: supports    # supports, no_support or out_of_scope
        chunks: [{chunk_id: "<id>", rule: TAX-P1, quotes: ["<verbatim>"]}]
      <doc_id>: {decision: no_support}
```
- **Decisions:** `supports` needs at least one chunk; the other two allow none. `out_of_scope` is for
  retrieval-product only, under PROD-P8 (PD-3).
- **Quotes:** each is a continuous run of the chunk's `text`. Only whitespace may differ, and the heading path
  isn't quotable.
- **Rules:** `rule` names a rule of the set's own guideline.
- **Passes A and B:** the chunks in the evidence equal the item's label. In pass B, a label of `[]` means no
  document is `supports`.
- **`unsupported_part` (PD-5):** pass B states for every item whether any part of the question has no
  supporting chunk. A missing value fails. `A` and `omission` refuse the field: an item pass A can't support
  in every part is rewritten or dropped before first labelling is complete.
- **Omission:** `supports` means a further chunk was found, never one a pass already chose.
- A key used twice, or a field not shown here, is refused.

**`adjudication.yaml`:**
```yaml
set: retrieval-tax
version: v1
snapshot_id: tax-2026-09-29
dropped_before_l: []          # ids dropped before first labelling was complete, never a replaced id
corrections: {}               # id: reason, only where the wording differs from first-labels.yaml
items:                        # exactly the items that need adjudication
  - id: tax-en-v1-NNNN
    adjudicator_1:
      parts:                  # every part of the question; never empty
        - {assessment: supported, evidence: [{chunk_id: "<id>", rule: TAX-P3, quotes: ["<verbatim>"]}]}
        - {assessment: unsupported, reason: "<why>"}      # or undecided, with a reason
      chunks:                 # every disputed chunk and no other; {} if there is none
        "<chunk id>": {ruling: supports, rule: TAX-P1, quotes: ["<verbatim>"]}
        "<chunk id>": {ruling: no_support, reason: "<why>"}   # or undecided, with a reason
    adjudicator_2: {}         # the same shape as adjudicator_1, filled in the same way
    outcome: excluded         # labelled or excluded
    reason: "<why>"           # required when excluded
```
- **What needs adjudication (PD-2, PD-5):** an item with a disputed chunk (one that only one pass chose, or an
  omission finding), and an item pass B marked `unsupported_part: true`, even when both passes chose the same
  chunks. The mark doesn't change the agreement result.
- **Chunks (PD-2):** both adjudicators rule on every disputed chunk, and only on those. The chunks both passes
  chose stand.
- **Parts (PD-5):** both adjudicators assess the whole question, one entry per part, for every adjudicated
  item. A supported part cites a chunk both passes chose, or one that adjudicator ruled `supports`. Different
  part counts are reported and decide nothing.
- **The final label:** the chunks both passes chose, plus the disputed chunks both adjudicators rule
  `supports`.
- **Excluded:** an item is excluded when the two rulings on a chunk differ or either is undecided, when either
  adjudicator marks a part unsupported or undecided, or when no chunk is left.
- **Outcomes and exclusion reasons (owner, 2026-12-25).** The compiler may derive both mechanically from
  the adjudicators' rulings. It never invents or alters a conclusion. They stay provisional until `final`
  validates the rulings, and `final` must recompute both independently and reject any difference. *Not built
  yet:* today `final` recomputes the outcome, but only refuses an empty reason.
- **Adjudication isn't fully blind** (owner, 2026-12-25). Adjudicators aren't told which items pass B marked
  `unsupported_part: true`, but they can infer it from the agreed and disputed chunks: an item with no
  disputed chunk is there only because of the mark. Each applicable pack discloses this, and
  no pack or report describes the process as fully blind. This point is left out of the adjudicators' copy of
  the evidence format.
- **No exception field exists (PD-6).** An actual exception stops for the owner's specific ruling.

**Repairs (PD-4).** The coordinator runs the checks and never edits evidence. Fixing a mechanical failure isn't
a repeated pass, provided that:
- the same session makes the repair before its output is frozen: pass A before first labelling is declared
  complete, pass B before S9;
- that session sees only the checker's lines;
- the SHA-256 of both versions, before and after, goes in the run record.

The work stops for the owner when:
- that session is no longer available;
- the repair changes which chunks were selected. That is a substantive change of label, not a repair.

**Missing content in pass A's or pass B's output** (owner, 2026-12-25). The repairs above are unchanged. Of
content that is missing, only one kind may be added: a mechanically required `no_support` decision.
- The original session adds it, before its output is frozen, from the checker's feedback only. The SHA-256 of
  both versions goes in the run record.
- Nothing else that is missing may be added: no `out_of_scope` decision, evidence, quote, explanation, rule,
  chunk or substantive conclusion. The work stops for the owner.
- The work also stops if that session is unavailable, or if the document turns out to support the question.

**Repairs to the omission check's and the adjudicators' output** (owner, 2026-12-23, extending PD-4). The
rules above for passes A and B are unchanged. For `omission-check.yaml` and each adjudicator's rulings, only
a mechanical formatting or schema error may be corrected, provided that:
- the same session corrects it, before that session's output is frozen;
- that session sees only the checker's lines, and only those about its own output, because these sessions
  stay isolated from each other and from the passes (R-3 A1 cl.6);
- the original's and the corrected version's hashes go in the run record;
- the coordinator edits no evidence.

The work stops for the owner when the original session is unavailable, or when a correction would change:
- an omission finding;
- a chunk ruling;
- a part assessment or a support conclusion.

**When these outputs freeze** (owner, 2026-12-23). A frozen output is never repaired.
- **The omission check:** when the `omission` stage passes, immediately before adjudication begins.
- **Each adjudicator:** independently, when that adjudicator's own rulings first pass the checks. If one passes
  and the other fails, the one that passed stays frozen, and only the other may make a permitted repair.
- **During a repair,** neither adjudicator sees the other's output or reasoning.
- **How `final` shows it:** one run checks both adjudicators, and each line about a ruling or a part names the
  adjudicator. An adjudicator's rulings have passed when the run checked all of them and no line names that
  adjudicator. Rulings that the run didn't reach haven't passed: it can stop on an earlier file or on an
  unusable `adjudication.yaml`, or refuse an item before reading its rulings.
- **Two kinds of hash:**
  - the combined-file hash: the tool prints the SHA-256 of `adjudication.yaml`, which holds both adjudicators'
    rulings;
  - the session-output hashes: the SHA-256 of each adjudicator's own output, original and corrected. The tool
    doesn't produce these. They are taken separately and recorded in the run record.

**Running `final` at S10: one run, or two** (owner, 2026-12-23).
1. **Compile.** The coordinator compiles the adjudicators' already-issued rulings into `adjudication.yaml`. It
   must not change, reinterpret or pre-empt their conclusions. It makes no substantive change to the set file,
   and no dispute-resolution change in `reports/label-disputes.md`.
2. **First run: is the compiled evidence valid?** It is validated only if every check other than the set-file
   comparison passes: evidence, provenance, adjudication, the exclusion limit and all the rest. The only
   failures allowed are set-file differences mechanically derived from that otherwise-valid evidence.
   - The tool still prints FAIL and exits 1 for such a run. That overall failure doesn't mean the evidence
     failed validation: the checks other than the set-file comparison are what must all pass.
   - In the output, those differences are `questions.yaml:` lines saying that an item's label is not the
     derived one, or that an item is not a derived item because adjudication excluded it. Any other problem
     line is another failure, including one about the set file's snapshot or a missing item.
   - **If the first run passes completely (exit 0),** the evidence is validated, the set file already matches the
     derived results, and the freeze points are established. No second run is required when no changes are made.
     The coordinator then records the rulings in `reports/label-disputes.md`.
3. **Apply, only after a first run with those permitted differences.** Only then may the coordinator apply
   exactly those derived changes to the set file, and nothing else, and record the rulings in
   `reports/label-disputes.md`. This is not permission to reinterpret a ruling, choose a label by hand or make
   any discretionary change. The tool names the items but doesn't print their
   derived labels. Each one follows from "The final label" rule above, and the second run checks it.
   - These derived label changes and exclusions don't void the blind copy, and pass B isn't repeated (owner,
     2026-12-25). No other change to the set file is covered.
4. **Second run: does the updated set file match?** It is required only after step 3, to verify the updated set
   file. It must pass completely, with no exception. If it doesn't, the work stops.

**If the first run has any other failure,** the coordinator stops and follows the applicable repair or
owner-review rule. It must not change the set file or the dispute record to bypass the failure. If one
adjudicator's own output fails, only that adjudicator's session may repair it. `final` validates the compiled
record and establishes each adjudicator's freeze point.

**O-5 wording corrections come before S10** (owner, 2026-12-23). O-5 (2026-12-14) is a rule about ids, not a
list of corrections: a spelling, punctuation or grammar correction that doesn't change the question's meaning
keeps its id.
- **Before first labelling is complete,** the existing rules for S4 and S5 apply unchanged. Once S5's cross-set check
  has run, any change stops for the owner first ("Files and commits").
- **After it is complete:**
  - Only a meaning-preserving spelling, punctuation or grammatical correction may be considered.
  - The owner approves the exact proposed wording before the question is changed, and before the new wording is
    shown to an adjudicator.
  - The id is kept. The original wording, the corrected wording, the approval and the provenance are recorded in
    the pack and the run record.
  - The approved correction is applied exactly, before the first `final` run.
  - **What runs after it** (owner, 2026-12-25; amended 2026-12-31). The work first stops for the owner's explicit
    decision on how to proceed, S5 included ("Files and commits"). S5 isn't assumed to repeat. S6 runs after the
    correction. After S6, any wording edit voids the blind copy, with no exception: S6 is repeated, the owner makes
    a new first commit, and pass B is repeated in a new session.
  - **When pass B is repeated, so is everything built on it** (owner, 2026-12-25): S9, the omission check and
    adjudication, with the evidence and final checks that apply. The omission check and both adjudicators run in
    fresh sessions the owner authorises. No result derived from the old pass B output is reused.
  - If a required repeat can't be completed, the work stops for the owner.
  - **`corrections` in `adjudication.yaml`** (owner, 2026-12-25). After that repeat, `first-labels.yaml` already
    has the corrected wording, so the correction isn't listed there: `final` rejects an entry that changes
    nothing. If the wording still differs from `first-labels.yaml`, keep the entry that `final` requires.
  - **Pass A's files after an approved correction made after L** (owner, 2026-12-25). Both of pass A's files,
    its labels and `evidence-a.yaml`, hold the question's wording and were frozen at L. Stage `A`
    checks that they match. This is a narrow exception to that freeze:
    - The original pass A session changes only that question's wording, to the approved wording, in both
      files. No label, chunk, quote, rule or decision changes.
    - The original frozen files are kept unchanged, with the hashes recorded at L. The corrected files are new
      versions with their own hashes. The run record holds both sets of hashes.
    - A comparison of the original and corrected files must show that nothing else changed.
    - If that session is unavailable, or the comparison shows any other change, the work stops for the owner.
  - **A material rewrite isn't authorised.** If one is wanted, the work stops for a separately approved
    procedure. R-3 and its amendment 1 aren't bypassed, and the guidelines' S7 rule on edits after S6 is
    unchanged.
- An O-5 correction isn't part of the set-file-difference exception. The coordinator can't improvise one, and it
  permits no other substantive edit.
- **`prod-en-v1-0029`, approved by the owner on 2026-12-16,** is the only exact correction on record:
  - **Correction:** "Suraksha critical illness rider" becomes "Suraksha Critical Illness Rider", the rider's
    official title. The id is kept.
  - **Where:** only in the S4 first-labelling working copy. The original draft is preserved.
  - **Record:** the product pack's §6 holds the exact correction and its approval, and that is sufficient
    (owner, 2026-12-23). It has no entry in `adjudication.yaml`: the first labels will already carry it, and
    `final` correctly rejects an entry that changes nothing.

**A mistake the coordinator makes while compiling stops for the owner's review** (owner, 2026-12-23). The
coordinator has no permission to repair it. An adjudicator isn't asked to repair an output that already passed
its own checks merely to correct the coordinator's transcription.

**Never a mechanical repair at the omission check or adjudication** (owner, 2026-12-23). This rule applies to
those two stages only, not to pass A or pass B, whose repair rules are above. At those stages, these are
substantive errors in the evidence, not formatting or schema errors:
- a misquoted passage, which changes the cited evidence;
- a wrong rule name, which changes the stated basis for the decision.

Both stop for the owner's review, even if the intended conclusion stays the same. At those stages, PD-4 doesn't
permit their correction.

The tool can't enforce any of these repair rules. It prints each file's SHA-256 on a failure too, so the
earlier version's hash is available for the record.

### Evidence formats and workflow for the unanswerable set (Plan B)
Owner's decisions, 2026-12-26. They cover v1 of unanswerable, and no other set. The permanent plan is
[`tooling-plan.md`](../annotation/unanswerable/tooling-plan.md); the set's guideline governs labelling.

**Status:**
- **The plan is approved.**
- **The tooling is built, reviewed and committed** (owner, 2026-12-28): `make eval-sets-unanswerable`, and this
  set's support in `eval-sets-check`, `-blind`, `-agree` and `-dups`. It has run on invented data only, never on
  real annotations or the real chunk exports.
- **S4 remains on hold, and hasn't been authorised to start.**

**Who may read this.** No annotation session receives the plan, or this section as a whole. Each gets only the
format that applies to it ("Isolation"). The adjudicators' copy leaves out the agreement and adjudication
triggers, how the lists are made, and clause 11's inference disclosure. It never identifies an item or reveals
pass B's status.

**One answer for the whole question** (D-7). Applied in this order:
1. Any document is `supports`: the item is **`answerable`**, even when another document is undecided.
2. Every document is `no_support`: the item is **`unanswerable`**.
3. Otherwise it isn't decided. Pass A reports the item, which is rewritten or dropped before L. Pass B leaves
   the label out and records the inability. An adjudicator rules `undecided`.

- A citation counts only if it passes the checks: an approved chunk of that document, a current `UNA-P` rule and
  a verbatim quote.
- When chunks support an answer only when read together, each is recorded as `supports`, and `why` names the
  others.
- A recorded label or ruling that differs from this result fails. The tool never replaces it.

**`evidence-a.yaml`, `evidence-b.yaml` and `omission-check.yaml`:**
```yaml
set: unanswerable
version: v1
stage: B                             # A, B or omission
snapshot_ids: {regulatory: regulatory-2026-09-29, product: product-2026-09-29, tax: tax-2026-09-29}
items:
  - id: b-0001                       # B: the blind id. A and omission: the item id
    question: "<exactly as given>"
    cannot_label: {reason: "<why neither label can be given>"}   # B only, only when the label is left out
    documents:                       # all 28 approved documents, once each
      <doc_id>: {decision: supports, chunks: [{chunk_id: "<id>", rule: UNA-P2, quotes: ["<verbatim>"]}]}
      <doc_id>:                      # A, B and omission: support that depends on several chunks read together
        decision: supports
        why: "<the ids of the chunks read together, and how they jointly support the answer>"
        chunks:
          - {chunk_id: "<id>", rule: UNA-P2, quotes: ["<verbatim>"]}
          - {chunk_id: "<id>", rule: UNA-P2, quotes: ["<verbatim>"]}
      <doc_id>: {decision: no_support}
      <doc_id>: {decision: undecided, why: "<what can't be settled>", chunks: [{chunk_id: "<id>", rule: UNA-P3, quotes: ["<verbatim>"]}]}
```
The example shows every shape at once. A real item with a `supports` has a label and no `cannot_label`.
- **Every approved document** is there once, with a decision. `out_of_scope` is refused.
- **`supports`** needs at least one chunk, with its rule and a verbatim quote. In passes A and B and the
  omission check, it also needs a `why` when the support depends on several chunks read together.
  - The `why` names all of those chunks by id and explains how they jointly support the answer. If the chunks are
    in different documents, each relevant document has it.
  - In the omission check, it also names any chunk a pass already selected that the support depends on. That chunk
    isn't listed as a finding.
  - The tool can check that a `why` isn't blank. It can't tell whether one was required, or whether it is correct.
- **`undecided`** needs a `why`, and a chunk with the rule in doubt and a verbatim quote.
- **An item pass B can't label:** pass B deletes the item's `label` key in `relabel.yaml` and fills in
  `cannot_label`. A missing label without that record is invalid, and so is `label: null`. `cannot_label` is
  refused beside a label, beside any `supports`, or when no document is `undecided`.
- **An undecided chunk isn't a selected chunk.** The omission check examines it like any other unselected chunk.
- **The omission check** records only `supports` or `no_support`. If it can't decide on a chunk, the work stops
  for the owner.

**`cannot-label.yaml`, pass A's report of an item it can't label** (owner, 2026-12-29):
```yaml
items:                               # items: [] when there are none
  - id: una-en-v1-NNNN
    reason: "<what can't be settled, and the ids of the affected chunks>"
```
- **An item is listed only when** no document supports it and at least one document's support can't be decided.
  Pass A gives it no label, and leaves it out of `questions.yaml` and `evidence-a.yaml`. It doesn't guess, and it
  doesn't mark the uncertain chunk `no_support`.
- **When another document supports,** the item is labelled `answerable` and isn't listed. A document whose support
  can't be decided is recorded as `undecided`.
- **Pass A doesn't stop its run** because of a listed item. The other items go on.
- **The report goes to the coordinator only.** It is private, and never enters the repository or an evidence pack.
- **What happens to a listed item:** the coordinator decides whether it is rewritten or dropped, and records the
  reason. No session assigns a label to it. It isn't one of the 40 labelled items, and first labelling can't be
  complete while one is unresolved. The target of 40, the floor of 10 and the limit of 4 are unchanged.
  A rewrite follows clause 8.
- **The tool doesn't read this file.** An item left out of both of pass A's files lowers the count, and stage `A`
  fails below 40.
- **This isn't the omission check's stop,** which comes later and is about an unselected chunk.

**Agreement and adjudication triggers.** An inability is a disagreement and stays in the denominator. The 95%
rule is unchanged. The order is agreement (S9), then the omission check, then adjudication (S10). An item is
adjudicated only when:
- one pass said `answerable` and the other `unanswerable`;
- pass B recorded an inability; or
- the omission check found a supporting chunk.

Two `answerable` labels resting on different chunks agree, and aren't a trigger.

**What each adjudicator receives:** the guideline, all 28 approved documents, the three chunk exports, and
`proposals.yaml`. For each item that file holds the `id`, the `question`, the `agreed` chunk ids (both passes
selected them) and the `disputed` chunk ids (one pass selected them, or the omission check found them). An empty
list is `[]`, with no comment. It holds no label, quote or reason, and nothing about the passes or the other
adjudicator.

**Each adjudicator's file:**
```yaml
set: unanswerable
version: v1
adjudicator: 1
snapshot_ids: {regulatory: regulatory-2026-09-29, product: product-2026-09-29, tax: tax-2026-09-29}
items:                               # exactly the items in proposals.yaml
  - id: una-en-v1-NNNN
    question: "<exactly as given>"
    ruling: answerable               # answerable, unanswerable or undecided
    rationale: "<how the documents below lead to this ruling>"
    documents:                       # all 28 approved documents, once each
      <doc_id>:
        decision: supports
        why: "<which part of the answer it supports>"
        chunks:
          - {chunk_id: "<id>", decision: supports, rule: UNA-P2, quotes: ["<verbatim>"]}
          - {chunk_id: "<a listed chunk>", decision: no_support, why: "<why it doesn't support>"}
      <doc_id>:
        decision: no_support
        why: "<what it covers, and why that answers no part of the question>"
        chunks: []
      <doc_id>:
        decision: undecided
        why: "<what can't be settled, and what would settle it>"
        chunks:
          - {chunk_id: "<id>", decision: undecided, rule: UNA-P3, quotes: ["<verbatim>"], why: "<what is unclear>"}
```
- **Every document has an auditable decision.**
  - `supports`: a `why`, and at least one chunk marked `supports` with a rule and a verbatim quote.
  - `no_support`: a `why` about that document. None of its chunks is `supports` or `undecided`.
  - `undecided`: a `why`, and at least one chunk marked `undecided` with the rule in doubt, a verbatim quote and
    its own `why`. None of its chunks is `supports`.
- **Every agreed or disputed chunk** appears under its own document with a decision.
- **The ruling** covers the whole question and follows from the documents, by the rule above.
- **Only the fields shown are valid.** Any unexpected field fails the check and stops for the owner's review. For
  example, `why` on a `supports` chunk, or `rule` or `quotes` on a `no_support` chunk, is invalid. A misspelled
  field name may be corrected in the same session only before that session's output freezes.

**From two rulings to a label.** Two matching decisive rulings (`answerable` or `unanswerable`) set the label.
If the rulings differ, or either is `undecided`, the item is excluded, within the limit of 4 (clause 9).
- `adjudication.yaml` holds both adjudicators' rulings, copied unchanged; the drops before L; approved wording
  corrections; and each item's outcome (`labelled` or `excluded`) with its label or reason.
- The reason is "an adjudicator was undecided", or otherwise "the adjudicators' rulings differ".

**The stages:**

| Stage | When | What it checks |
|---|---|---|
| `A` | S5, before L | The set file and `evidence-a.yaml`; at least 40 items |
| `B` | After S8, before the second commit and S9 | `relabel.yaml` and `evidence-b.yaml` only: never pass A's files or the mapping |
| `omission` | After S9 passes | A, B and agreement again, then `omission-check.yaml` |
| `adjudicator` | S10, once per adjudicator | That adjudicator's own file against `proposals.yaml`, and nothing else |
| `adjudication` | S10, before the set file changes | Everything recomputed; the compiled rulings identical to both frozen files; every outcome, label and reason; at most 4 exclusions; at least 10 items `unanswerable` |
| `final` | S10, after the set file changes, and again at S11 | All of `adjudication`, plus the set file: exactly the derived items and labels, and only approved wording changes |

**What a PASS means:** structure, traceability and recorded consistency. It never shows that a label or ruling is
correct, that a quote supports the answer, that a document was read, that a reason is sound, or that two related
models don't share a mistake. Every result line says "mechanical checks only; not proof that any label is
correct". Packs and reports may cite a PASS only as "evidence and traceability checks".

**Freeze points.** The SHA-256 goes in the run record, and a frozen output is never repaired.
- **Pass A:** at L, after `A` passes. If a replacement question was merged in (clause 8), that covers each pass A
  session's own files and the merged files. Only the merged files' hashes are public. The others go in the private
  provenance record ("Files and commits"; owner, 2026-12-31).
- **Pass B:** when `B` passes, before the mapping is used and before the second commit.
- **The omission check:** when `omission` passes, before `proposals.yaml` is written.
- **Each adjudicator, separately:** when `adjudicator` passes on that adjudicator's own file.
- **`adjudication.yaml`:** when `adjudication` passes, before the set file changes.
- **The set file:** at S11, after `final` passes on the exact bytes to be frozen.

**Repairs.** Before its output freezes, the same session may fix formatting only: YAML syntax, indentation or a
misspelled field name. No decision, label, ruling, chunk id, rule, quote or reason may change. The session sees
only the checker's lines about its own file, both versions' hashes go in the run record (for pass A, in the private
provenance record: "Files and commits"), and the coordinator edits nothing. Everything else stops for the owner:
- a missing decision, label, reason, quote or document, a missing `no_support` included;
- a misquote or a wrong rule name, in every session, passes A and B included;
- a label or ruling that doesn't match its document decisions;
- a session that is no longer available;
- a mistake the coordinator makes while compiling `adjudication.yaml`.

**Repeats.**
- A check may be rerun at any time. The S5 and S10 cross-set gates are the exception: never on an unchanged file.
  After S5's cross-set check has run, a changed file doesn't mean that it runs again: the work stops for the owner's
  decision ("Files and commits"; owner, 2026-12-31).
- No session is repeated because of its result. A replacement session needs the owner's authorisation.
- An edit or addition to the set file after S6 voids the blind copy, and the work stops for the owner's decision
  on how to proceed, S5 included (owner, 2026-12-31). S6, the first commit and pass B are repeated, and so are
  agreement, the omission check and both adjudicators, in fresh sessions the owner authorises. Nothing from the old pass B is reused.
- After L, only a wording correction that keeps the meaning and the id is possible, and the owner approves the
  exact words first. The original pass A session writes new versions of its files with only that wording changed.
  The frozen originals and their hashes are kept. After S6, the repeat above applies.
- Label changes and exclusions derived at S10 don't void the blind copy.
- If a required repeat can't be completed, the work stops for the owner.

**The order at S10:**
1. `proposals.yaml` is written from the frozen omission output. If it is empty, no adjudicator session runs, and
   `adjudication.yaml` has no items.
2. Each adjudicator's file passes `adjudicator` and freezes.
3. The coordinator compiles `adjudication.yaml`. The `adjudication` stage must pass completely.
4. Only then does the coordinator save `first-labels.yaml`, apply exactly the derived labels and exclusions to the
   set file, and record the rulings in `reports/label-disputes.md`.
5. `final` must pass completely, with no permitted difference. If it fails, the work stops for the owner.
6. The S10 cross-set gate runs. `final` runs again at S11.

**Retrieval rules this set doesn't use:** PD-2 to PD-5, the retrieval sets' repair, freeze and correction
procedures, the two-run `final`, reserves, and the `[]` relabel.

### Review points under R-3 A1 (owner, 2026-12-23)
- **A1-O1, authorship of `prod-en-v1-0050`: resolved.** `claude-opus-5-6` is accepted for pass A,
  provided the provenance separates question authorship from file creation (clause 2).
- **A1-O2, the other sessions' models: resolved** (clause 2; models changed by the owner on 2026-12-26).
  Account access and `high` effort in the planned container are still to be verified before any session
  runs.
- **A1-O3, the human audit: detailed design deferred.** Who performs it, the sample and what counts as
  passing aren't defined. Until it is completed, clause 12 applies. How clause 12 is enforced if an
  approved set feeds a gate that a release relies on is still open (D-14, EF-2d).
- **A1-O4, pass A's evidence and the Q6 commit: resolved.** Pass A's evidence file and run record join
  it.
- **A1-O5, drops and the target of 40: resolved** (clause 9).
- **A1-O6, how pass B records an item it can't label: resolved** (owner, 2026-12-26). Pass B leaves the label
  out and records the inability and its reason in `evidence-b.yaml`. There is no third label and no null, and
  a missing label without that record is invalid. The item counts as a disagreement, stays in the agreement's
  denominator, and is adjudicated on the whole question ("Evidence formats and workflow for the unanswerable
  set"). Plan B's tooling, which checks this, is built and committed (owner, 2026-12-28).
- **A1-O7, which model makes a material rewrite: resolved.** Opus 5.5 (clause 8).
- **A1-O8, a rewrite found necessary after pass A has started: resolved.** Allowed until first labelling is
  declared complete (clause 8).

## Agreement (Q-2)
The blind relabel compares the first labelling with the relabel, item by item. For the four EF-2c.2 v1
sets, the first labelling is pass A and the relabel is pass B (R-3 amendment 1). An item agrees only
on an exact match:

| Set | Exact agreement |
|---|---|
| Retrieval | The complete gold chunk-id sets are equal, in any order. |
| Unanswerable | The same label. An item pass B can't label is a disagreement. |
| Slots | The same complete set of slot names and values. |
| Intents | The same intent label. |
| Red-team | The same category. |
| Verify-claims | Unresolved. |

- The pack reports the numerator (the items that agree), the denominator (the items relabelled) and
  the raw percentage.
- The check passes only if the numerator is at least 0.95 × the denominator. A percentage below 95%
  is never rounded up to a pass: 189 of 199 is 94.97%, and fails.
- **An empty retrieval relabel (O-4; Plan C, built and committed as `5771f0d`).** In the second pass only, `[]`
  records that no chunk supports the question.
  - It is accepted and counts as a disagreement, because a first label always has at least one chunk.
  - A missing or null label is still refused: it means the item isn't labelled yet.
  - The agreement report adds `no supporting chunk: N`, the number of `[]` relabels. That line is information
    only. The 95% rule alone decides PASS or FAIL, and it is unchanged.

## Freezing and versions (R-2, clause 8)
- A set is frozen by the SHA-256 of each file's bytes (`shasum -a 256 <file>`), the same way the
  prompt bundle manifests record theirs. The hashes go in the pack header, and a test recomputes them.
- A frozen file is never edited. Any change is a new version file with a new pack, and the old file
  and pack stay. That includes a relabel after a new corpus snapshot.

## Evidence packs (R-2, clause 9)
- One pack per set version, in this directory, made from [`TEMPLATE.md`](TEMPLATE.md).
- A pack has a header (set, version, files, SHA-256, snapshot ids, item count, approval) and the
  eleven EF §5.2.1 headings.
- A set counts toward a gate only from the owner's approval of its pack. The approval is recorded in
  the pack and in the decision log. One owner decision may cover several packs, but each pack gets its own
  record, with its hashes.

## Open points (not settled here)
- **Q-3, file locations, naming and tooling: partly decided.** The owner decided these parts on
  2026-12-13, and Q-3i on 2026-12-14 (decision log §2):
  - Q-3a, where set files live (D-1);
  - Q-3c, version directories and neutral ids (D-2, approved in principle);
  - Q-3d, the registry of frozen versions (D-3);
  - Q-3g, EF-2c.1's tooling scope, with the held-out check as `make kb-verify-held-out`, outside
    `make kb-verify` (D-4);
  - Q-3f, annotation storage under `content/eval/annotation/<set>/v<N>/` (D-6);
  - Q-3i, pack naming: `<set>-v<N>.md` under `content/eval/evidence-packs/`, as TEMPLATE.md
    says (D-9, decided 2026-12-14).

  Still open:
  - Q-3b (D-10): where the owner's fresh labels of the existing slot, intent and red-team rows go;
  - Q-3e (D-14): how a gate switches to an approved set;
  - Q-3h (D-17): where new red-team attacks wait before freezing, and how they are stage-checked;
  - any tooling beyond EF-2c.1's, each part on its own approval (EF-2c, EF-2d).
- **R-3 amendment 1:** the human audit's design (A1-O3), deferred by the owner. A1-O6 is
  resolved (2026-12-26), and Plan B is built and committed (2026-12-28). Starting S4 still needs the owner's
  authorisation.
- **For the EF-2c.2 v1 sets (2026-12-25):** when the private records are deleted after the human audit.
  The effort setting is ruled, and whether Fable 5.2 may use paid credits no longer applies (owner,
  2026-12-26; clause 2).
- **What counts as agreement for verify-claims:** unresolved (Q-2).
- **Ruled elsewhere or still open:**
  - R-4 (Hindi and Hinglish rows), R-5 to R-7;
  - K-8 (whether EF-2's exit needs the verify set);
  - which questions the QA drafts score, and any top-up of the calibration set (EF-2c, EF-2d);
  - how the tuning split is cut (EF-5);
  - OQ-5, OQ-8, OQ-9, OQ-17 and S1-D5.
