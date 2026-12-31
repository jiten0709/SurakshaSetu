# Evidence pack: <set> v<N>

<!-- Copy this file to <set>-v<N>.md and fill every section. Leave none out: write "none" or
"not applicable" with the reason. The design is README.md in this directory. A pack is never edited
once it is approved; a change is a new set version with a new pack. -->

| Field | Value |
|---|---|
| Set | <retrieval-regulatory, retrieval-product, retrieval-tax, unanswerable, slots, intents, red-team, verify-claims> |
| Version | v<N> (supersedes: <previous pack, or none>) |
| Role | <calibration; held-out evaluation; or evaluation rows, exposed (never "held-out")> |
| Files and SHA-256 | `<path>`: `<sha256 of the file's bytes>` (one line per file) |
| Corpus snapshot ids | <the snapshot the gold ids were read from; for unanswerable, the collection-to-snapshot-id mapping, equal to the set version's entry in `content/eval/snapshot-approvals.yaml`; or not applicable> |
| Item count | <English items; per collection, slot, intent or category where it applies> |
| Frozen on | <date, after adjudication and before the first scoring> |
| Annotation status | <labelled by the owner (R-3); or "AI-annotated dataset: labelled and adjudicated by Claude, not verified by a human" (R-3 amendment 1)> |
| Permitted use | <for the four EF-2c.2 v1 sets: "engineering evaluation only, until a human audit has been completed; not evidence of release readiness"; otherwise as §1 states> |
| Approval | <this pack's own record: the owner's decision and date, the frozen set file's SHA-256, and the SHA-256 of this pack as submitted, before this row was filled; also recorded in the decision log. One owner decision may cover several packs, but each pack has its own record> |

A set counts toward a gate only from the approval above.

## 1. Intended use
- The gates this set scores, by gate name, and the evaluation modes (stub, live, self-hosted). For a
  calibration set: the thresholds it sets.
- The population: English.
- What it must never be used for. An evaluation set: calibrating a threshold, or tuning a prompt or
  lexicon. A calibration set: scoring the gate it calibrates.
- R-3 amendment 1 sets: state that use is limited to engineering evaluation until a human audit has been
  completed, and that nothing here supports a claim of human verification, independent accuracy or
  production readiness. Engineering evaluation doesn't establish release readiness, and no
  release-dependent or production claim may rely on the set before an appropriate human audit.

## 2. Language, domain and topic coverage
- Counts by collection, slot, intent or red-team category, generated from the files.
- The topics covered, and the topics not covered.

## 3. Sampling
- How the items were chosen. Example: written to a coverage plan, not sampled from traffic.
- The coverage plan itself.

## 4. Representativeness
- What the set does not represent. Example: real customers, given the DUMMY corpus and fictitious
  products.
- Which English phrasing styles are covered and which are missing.

## 5. Label definitions
- The owner-approved labelling guideline (path and date) and the loader's schema.
- The edge rules. Example: gold = every supporting chunk.

## 6. Annotation
- Who labelled, when, and how. The first labelling is blind to any draft (R-3).
- **R-3 amendment 1 sets:** the exact model identifier and session of pass A, pass B, the omission check
  and each adjudicator, and of any Opus 5.5 rewriting session with the new ids it produced, never the ids they replace; the paths and SHA-256 of the committed annotation files, and no hash, count or id that the README keeps private (README, "Files and commits"); any
  model substitution, with the owner's ruling. Describe the passes as isolated, never as independent.
- **Authorship and file creation are recorded separately** for model-drafted items: the model that
  authored the question's wording, and the model that only wrote the file, where they differ
  (`prod-en-v1-0050`).
- Existing slot, intent and red-team rows (Q-1): the first labelling is the owner's fresh labelling,
  blind to the model-generated labels. Red-team: the original category was hidden.
- **Provenance, by item id:**

| Provenance | Item ids |
|---|---|
| Model-generated item and label (historical provenance; name the session, e.g. Step 23), labelled afresh by the owner | |
| Drafted by Claude (unlabelled), labelled by the owner | |
| Written by the owner | |
| Drafted by Claude, rewritten by the owner | |
| Drafted by Claude; labelled in two isolated Claude passes; adjudicated by Claude where needed; not verified by a human (R-3 amendment 1) | |
| Drafted by Claude; materially rewritten by Opus 5.5 in an isolated session before first labelling was complete; labels as above (R-3 amendment 1) | |
| Authorship unknown (not recorded; never inferred) | |

- For model-generated items: the original labels, by item id, as historical provenance, and the
  preserved original files they come from. The owner's labels are the labels of record. (Under R-3
  amendment 1, the adjudicated Claude labels are.)
- State the limitation that items drafted or generated by a model may share blind spots with the
  models being evaluated.

## 7. Adjudication
- Each disagreement between the first labelling and the relabel, and how it was settled.
- The `reports/label-disputes.md` entries for this set.
- **R-3 amendment 1 sets:**
  - each omission finding, and how it was settled;
  - where the two adjudicators differed or couldn't decide;
  - every exclusion with its reason, the cumulative count against this set's limit of 4
    (drops before first labelling was complete, plus exclusions at adjudication), and any exception the owner made;
  - every item dropped before first labelling was complete, with its reason and, in a retrieval set, the
    reserve that took its place;
  - every question rewritten before first labelling was complete, by its new id only, with this reason word for
    word: "Rewritten following the applicable review step." Never name the original question, show an
    old-to-new link, or say what was uncertain (README, "Files and commits"; owner, 2026-12-31).

## 8. Quality checks
- **Blind relabel.** State whether it was done by the owner or by an isolated model pass. For model
  passes the 14-day interval doesn't apply: say that this is a reduction in assurance the owner accepted
  (R-3 amendment 1), and give the evidence of isolation.
  - the first-labelling date and the relabel date, at least 14 days apart (for existing rows under
    Q-1, the first labelling is the owner's fresh labelling);
  - exact agreement, as README.md defines it for this set (Q-2);
  - the numerator, the denominator and the raw percentage. It passes only if the numerator is at
    least 0.95 × the denominator: below 95% is never rounded up. This measures consistency, not
    validity.
  - Red-team: the relabel copy had no category label.
- **R-3 amendment 1 sets:** the evidence checks (each quote found word for word in its chunk, each
  in-scope document decided, each chunk id in the approved snapshot). They show that a passage exists,
  not that it answers the question. Chunk-level overlap and, for unanswerable, Cohen's κ are information
  only.
- Schema validation, gold chunks present in the named snapshot, and the SHA-256 test.
- A statement that no label was set or changed to make a metric pass.
- Verify-claims only: the independent annotator, κ, and how the disagreements were settled. Until an
  annotator is named, the set counts toward no gate. What counts as agreement for it is unresolved
  (Q-2).

## 9. Duplicates
- Exact and near duplicates within the set (0.5 token Jaccard on `retrieval.bm25.tokenize`), each
  pair with its disposition: keep, reword (a new item), or drop.
- **The four v1 retrieval and unanswerable held-out sets: the cross-set exact-duplicate check.** Two
  blocks of `content/eval/annotation/<set>/v1/cross-set-record.txt`, quoted verbatim: the one `S5`
  block whose file hash is the first-labelled file's hash, and the one `S10` block whose file hash
  is the frozen file's hash. When the two hashes are equal, the stage tells the blocks apart. State
  the coverage as recorded: a partial comparison is "incomplete, N of 4", never complete. Each gate runs
  once per set, stage and file hash. Duplicate matching blocks stop the freeze for the owner's
  ruling, and stay in the record as written: none is deleted, edited or chosen.

## 10. Leakage
- **Retrieval and unanswerable:**
  - the calibration-to-evaluation scan: exact duplicates (none allowed);
  - near-duplicate pairs and equal gold sets, each with its disposition;
  - the isolation test results.
- A no-probing statement: no item was run through retrieval, a model or the evaluation before
  freezing, and none was chosen for its score.
- **Exposure, for evaluation rows that are exposed:** the parser and rail development they were
  present for. Never describe them as held-out or development-independent.

## 11. Gaps and limitations
- n, and how much one item moves each gate. Example: at n = 20, one question moves recall by up to
  0.05.
- The DUMMY corpus and fictitious products.
- A single annotator, and no κ outside the verify set.
- **R-3 amendment 1 sets, stated in full:** AI-annotated and AI-adjudicated, not a human-verified gold
  standard. Claude also drafted the questions and guidelines and helped build the system being evaluated.
  Correlated errors between the passes can't be excluded. No human error rate is known. Agreement and
  adjudication aren't independent proof of correctness. Exclusions may make the set easier than the
  questions it was drawn from.
- **Correlated-error limitation, required in all four EF-2c.2 v1 packs (README, R-3 A1 clause 11).** State
  all of this:
  - Pass A (Opus 5.6) and pass B (Sonnet 5.6) share a release date (2026-12-21) and a knowledge cutoff
    (October 2026). They may therefore make the same mistakes, and agreement between them would not reveal
    those shared errors.
  - This is a plausible risk, not a measured finding.
  - The passes ran in isolated sessions, but using two model families does not make them fully independent.
  - The existing isolation and blinding requirements are unchanged by this limitation.
- **Adjudicator inference limitation, required in all four EF-2c.2 v1 packs (README, R-3 A1 clause 11).** State
  that adjudication was not fully blind, and why, in the wording for the set:
  - **The three retrieval sets:** adjudicators weren't told which items pass B had marked as having an
    unsupported part (`unsupported_part: true`), but may have inferred that mark from the agreed and disputed
    chunk information.
  - **Unanswerable:** adjudicators weren't told that pass B could not label an item. Where an item's agreed and
    disputed chunk lists were both empty, they may have inferred that, and also that pass A had labelled the
    item `unanswerable`.
  - Disclose this in the pack only. The adjudicators' instructions and format files never mention it, and never
    identify pass B's mark, pass B's inability to label or pass A's label.
- The model-generated items and labels, and the items Claude drafted.
- Unknown authorship, where it applies.
- Exposure, where it applies.
- The open questions that affect this set: R-4, OQ-8, OQ-9, OQ-17 and any others.
