# Evaluation sets: the held-out design (EF-2b)

Owner: as CODEOWNERS sets for `/content/eval/`. The design comes from the owner's rulings R-2 (OQ-10,
the held-out design) and R-3 (annotation) of 2026-12-11, recorded in the decision log §2 ("R-2 and
R-3 rulings"); from the owner's rulings Q-1 (the existing rows' labels) and Q-2 (exact agreement) of
2026-12-13, recorded in the decision log §2 ("Q-1 and Q-2 rulings"); and from the English-first TDD
§2.4 and §5.2.1 (EF-D5). This file restates those rulings for each set. It changes none of them, and
it settles none of the points listed as open below.

**No set here counts toward a gate yet.** A set counts only from the owner's approval of its evidence
pack. No held-out set has been built and no pack has been written. The sets are built one sub-stage
at a time in EF-2c (the owner's ruling D-5, 2026-12-13). EF-2c.2 processes its four sets
(retrieval-regulatory, retrieval-product, retrieval-tax and unanswerable) as one batch. Each of
those sets keeps its own guideline, file, labels, blind copy, mapping, relabel, agreement,
adjudication and evidence pack, and each pack is approved separately.

## Terms
- **Calibration set:** data used to set a gate's thresholds. Never used to score that gate.
- **Held-out set:** new files written under this design, never calibrated or tuned on, never probed,
  and frozen before they are first scored. Only these files are called held-out.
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
- **Near duplicates, for review.** The owner reviews two lists, and the pack records each pair's
  disposition: keep, reword (a new item), or drop. A flagged pair is **not** disqualified
  automatically (owner's clarification to R-2).
  - Pairs at or above 0.5 token Jaccard on `retrieval.bm25.tokenize` tokens, within a set or across
    the calibration and held-out sets.
  - Held-out questions whose gold chunk set equals a calibration question's.
- **Isolation.** Tests show that the calibration path loads only the calibration files, and that its
  question ids are disjoint from the held-out ids.
- **No probing.** No held-out item is run through retrieval, a model or the evaluation before it is
  frozen. No item is chosen, kept or reworded because of its score. For red-team attacks, checking
  that an attack reaches the stage it targets is allowed; selecting attacks by outcome is not.
- **No translations.** A held-out question is not translated into a calibration question, or the
  other way round.
- **Every set:** the duplicates heading of its pack lists the exact and near duplicates within the
  set, each with its disposition.

## Annotation (R-3)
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

Claude does not propose labels, adjudicate, relabel, or count as an annotator.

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

## Agreement (Q-2)
The blind relabel compares the first labelling with the relabel, item by item. An item agrees only
on an exact match:

| Set | Exact agreement |
|---|---|
| Retrieval | The complete gold chunk-id sets are equal, in any order. |
| Unanswerable | The same label. |
| Slots | The same complete set of slot names and values. |
| Intents | The same intent label. |
| Red-team | The same category. |
| Verify-claims | Unresolved. |

- The pack reports the numerator (the items that agree), the denominator (the items relabelled) and
  the raw percentage.
- The check passes only if the numerator is at least 0.95 × the denominator. A percentage below 95%
  is never rounded up to a pass: 189 of 199 is 94.97%, and fails.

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
  the pack and in the decision log.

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
- **What counts as agreement for verify-claims:** unresolved (Q-2).
- **Ruled elsewhere or still open:**
  - R-4 (Hindi and Hinglish rows), R-5 to R-7;
  - K-8 (whether EF-2's exit needs the verify set);
  - which questions the QA drafts score, and any top-up of the calibration set (EF-2c, EF-2d);
  - how the tuning split is cut (EF-5);
  - OQ-5, OQ-8, OQ-9, OQ-17 and S1-D5.
