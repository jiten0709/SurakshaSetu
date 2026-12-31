# Unanswerable tooling (Plan B, step X): implementation plan

**Status: final, 2026-12-26. The owner approved the six decisions in section 12. Built, reviewed and committed (owner, 2026-12-28).** S4 is still on hold, and hasn't been authorised to start.

**How to read the labels**
- **Ruled:** the owner's decision, with its source. "Review" means the owner's review of the first draft.
- **Approved:** proposed by Claude, and approved by the owner on 2026-12-26 (section 12).
- **Follows:** a direct consequence of a rule that already applies to this set.
- **Detail:** Claude's implementation choice, not ruled on individually. The owner can change it when authorising the build.

This isn't the separate helper-script plan, also called "Plan B", which accepts only the retrieval sets.

## 1. What it builds

**Accepted design (Ruled, 2026-12-15), unchanged:**
- The held-out schema, chosen by location (`content/eval/sets/unanswerable/v<N>/`): `snapshot_ids` for the three collections, and per item `id`, `language`, `question` and `label`. The calibration schema doesn't change.
- `content/eval/snapshot-approvals.yaml`, D-7's approval record. The file's and the registry's `snapshot_ids` must equal it, and a version without its own approval is refused.
- `Entry.snapshot_ids` in the registry: required for this set's held-out entry, null everywhere else.
- `kb/manifest.py`'s snapshot-prefix rule, moved to a shared function that accepts exactly what it does today.
- The blind copy: language and question, `label: null`, and `snapshot_ids` in the header.
- Exact-label agreement over every item.

**Changed (Ruled, A1-O6):** a label may be left out, but only with a recorded inability.

**Added (Ruled, review):** mechanical evidence and adjudication checks, with explicit limits (section 9). This set still never runs `eval-sets-evidence`, and that command keeps refusing it.

## 2. From documents to one answer for the whole question

**Ruled (D-7; review):** at least one valid supporting document makes the item `answerable`, even if another document is undecided.

**The rule, applied in this order** (step 1 is Ruled; steps 2 and 3 Follow):
1. Any document is `supports`: **`answerable`**. Undecided documents don't change that.
2. Every document is `no_support`: **`unanswerable`**.
3. Otherwise, so no support and at least one `undecided`: **not decided**. An adjudicator rules `undecided`. Pass B leaves the label out and records the inability. Pass A reports the item, which is rewritten or dropped before L.

- **Valid** means the citation passes the checks: an approved chunk of that document, a current `UNA-P` rule and a verbatim quote (Approved). The tool can't tell whether the quote really supports an answer.
- **Support from chunks read together** (D-7, "alone or combined"): each one is recorded as `supports`, and `why` names the others (Approved).
- **The recorded label or ruling must equal the result of this rule.** A mismatch fails. The tool never replaces it.

## 3. What passes A and B record

**Ruled:** a decision for every in-scope document, and a rule and verbatim quote for every selected chunk (clause 3). Pass B's inability and its reason go in `evidence-b.yaml`. No third label, no `null`, and a missing label without that record is invalid.

**Approved format:**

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

(The example shows every shape at once. A real item with a `supports` has a label and no `cannot_label`.)

- **`why` under `supports`, in passes A and B and the omission check** (Ruled, 2026-12-26): required when the support depends on several chunks read together. It names all of those chunks by id and explains how they jointly support the answer. If the chunks are in different documents, each relevant document has it. The tool can check that a `why` isn't blank. It can't tell whether one was required, or whether it is correct.
- **In the omission check,** `why` also names any chunk a pass already selected that the support depends on. That chunk isn't listed as a finding (section 9).
- **In `relabel.yaml`,** pass B deletes the `label` key of an item it can't label. A leftover `label: null` means "unfinished" and is refused.
- **`cannot_label` is refused** beside a label, beside any `supports`, or when no document is `undecided`.
- **`undecided` beside a `supports` is allowed,** and the label is `answerable`.
- **`out_of_scope` is refused:** PD-3 allows it for retrieval-product only.
- **An undecided chunk isn't a selected chunk.** It never enters the agreed or disputed list, and the omission check examines it like any other unselected chunk.
- **The omission check** records only `supports` or `no_support`. If it can't decide on a chunk, the work stops for the owner.

## 4. Agreement, and what reaches adjudication

**Ruled:**
- An inability is a disagreement and stays in the denominator. The set passes only if `100 × agreements ≥ 95 × total`: at 40 items, 38 passes and 37 fails.
- The order is S9, then the omission check, then adjudication. At most 4 exclusions, drops before L included.

**An item is adjudicated only when** (Follows, clauses 5 and 6 and A1-O6):
1. one pass said `answerable` and the other `unanswerable`;
2. pass B recorded an inability; or
3. the omission check found a supporting chunk.

**Not triggers:** both passes say `answerable`, whether they cite the same chunks or different ones, and there is no omission finding. The passes agree. Claude's first assessment wrongly treated the same-chunks case as one adjudicators would see.

**Detail:** `agree` takes `--evidence <evidence-b.yaml>`, required for this set and refused for others. It prints `could not label: N`, which decides nothing and goes to the coordinator only.

## 5. What each adjudicator receives

**Ruled:** the question, the applicable documents and guideline, and the agreed and disputed chunk ids. No pass identities, and no explanation of why the item is there.

**Details:**
- **Documents:** all 28 and the three chunk exports, for every item. A shorter list for some items would be a clue.
- **`proposals.yaml`:** always `id`, `question`, `agreed` and `disputed`. An empty list is `[]`, with no comment.
- **`agreed`:** chunks both passes selected. **`disputed`:** chunks only one pass selected, plus omission findings.
- **Never included:** a pass's label, the inability or its reason, quotes, counts by cause, or the other adjudicator's output.

**The accepted inference risk (Ruled):**
- Both lists are empty only when pass B couldn't label the item, pass A said `unanswerable` and the omission check found nothing. Adjudicators may then infer both facts.
- **It is disclosed in the evidence pack only.** Adjudicator prompts, format files and the guideline don't describe it, warn about it or explain an empty list, and they never identify an item or reveal pass B's status. They say only: "Examine every document for every item, whatever the lists contain."
- The tool doesn't pad, hide or flag an empty list.
- This plan describes the risk, so no annotation session may receive this plan.

## 6. What each adjudicator records

**Ruled:** each rules `answerable`, `unanswerable` or `undecided` on the whole question. A ruling cites the rule and a verbatim quote, or says why there is no support (clause 6). Every document has an auditable decision with its evidence or rationale (review).

**Approved format,** one file per adjudicator, so neither ever handles the other's:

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

**What each decision needs:**
- **`supports`:** a `why`, and at least one chunk marked `supports` with a rule and a verbatim quote.
- **`no_support`:** a `why` about that document. No chunk in it may be `supports` or `undecided`.
- **`undecided`:** a `why`, and at least one chunk marked `undecided` with the rule in doubt, a verbatim quote and its own `why`. No chunk may be `supports`. General doubt with no passage behind it isn't accepted.

**Every agreed or disputed chunk** must appear under its own document with a decision. A document's decision must follow from its chunks: any `supports` wins, then any `undecided`, otherwise `no_support`.

## 7. From two rulings to a label

**Ruled:**
- Both `answerable`: the label is `answerable`. Both `unanswerable`: the label is `unanswerable`.
- Anything else, either `undecided` included: the item is excluded, within the limit of 4.

**Follows:** if both rule `answerable` on different chunks, the label stands, because it records no chunk.

**A consequence to know:** an omission finding on an item both passes called `answerable` also sends the whole question to adjudication. If the adjudicators then differ, an item the passes agreed on is excluded.

**Approved, in `adjudication.yaml`:** both adjudicators' rulings copied unchanged; the drops before L; approved wording corrections; and for each item an `outcome` (`labelled` or `excluded`), then its `label` or fixed `reason`. The two reasons are "an adjudicator was undecided" and "the adjudicators' rulings differ". If either is undecided, the first applies.

## 8. This set's own workflow

### 8.1 Rules that already apply to this set (not new)
- **Models and isolation** (clause 2; README, "Isolation"): exact models at `high`, separate sessions, no repository access. The owner starts every session and makes every commit. Refused access follows the owner's 2026-12-25 ruling.
- **First labelling** (clauses 8 and 9; guideline S4): 40 valid questions, no automatic new questions, and no material rewrite after L.
- **Freezing pass A** (clause 2; S7): frozen at L, and committed before pass B starts. The mapping's hash is recorded before pass B, and the mapping is committed only after S8.
- **Set-file edits** (S7): an edit or addition after S6 voids the blind copy. S5, S6, the owner's first commit and pass B are repeated.
- **No repeat to get a pass** (clause 4): below 95%, the set stops for the owner.
- **Exclusions** (clauses 7 and 9; S10): an unresolved item is excluded, at most 4 in all, and at least 10 items must stay `unanswerable`. Only the owner's explicit exception admits an unresolved item, and no format has a field for one.

### 8.2 Retrieval-only rules, not used here
- **PD-2 and PD-5:** rulings per disputed chunk, agreed chunks that stand, parts, and the `unsupported_part` mark. This set rules on the whole question.
- **PD-3:** `out_of_scope`.
- **PD-4, its extension and decision 7:** repairs, including adding a missing `no_support`. Replaced by 8.4.
- **The two-run `final`,** with its permitted set-file differences. Replaced by 8.6.
- **Decisions 14 and 17:** changes after S6 or L, written for the retrieval procedure. Replaced by 8.5.
- **Reserves and the `[]` relabel:** this set has neither.

### 8.3 Freeze points (Approved; pass A's at L was already Ruled)
- **Pass A:** at L, after stage `A` passes.
- **Pass B:** when stage `B` passes, before the mapping is used and before the owner's second commit.
- **The omission check:** when stage `omission` passes, before `proposals.yaml` is written.
- **Each adjudicator, separately:** when stage `adjudicator` passes on that adjudicator's own file. One can be frozen while the other isn't.
- **`adjudication.yaml`:** when stage `adjudication` passes, before the set file changes.
- **The set file:** at S11, after `final` passes on the exact bytes to be frozen.

At each point the SHA-256 goes in the run record. A frozen output is never repaired. *Since 2026-12-31 (owner): only the final files' hashes are public for pass A. The README ("Files and commits") says which hashes go in the private provenance record instead.*

### 8.4 Repairs (Approved)
**One permission, for every session output:** the same session may fix formatting before its output freezes, such as YAML syntax, indentation or a misspelled field name. The decisions, labels, rulings, chunk ids, rules, quotes and reasons must stay exactly the same.
- The session sees only the checker's lines about its own file.
- Both versions' hashes go in the run record. The coordinator edits nothing. *Since 2026-12-31 (owner): for pass A, they go in the private provenance record (README, "Files and commits").*

**Everything else stops for the owner:**
- a missing decision, label, reason, quote or document;
- a misquote or a wrong rule name, in every session, passes A and B included;
- a label or ruling that doesn't match its document decisions;
- a session that is no longer available;
- a coordinator's copying mistake in `adjudication.yaml`.

**Why it is stricter than the retrieval rules:** an `unanswerable` label rests on all 28 `no_support` decisions. A missing one is part of the evidence for the label, not a formality. A misquote changes the evidence itself.

### 8.5 Repeats (Approved, beyond S7)
- **A check may be rerun at any time,** because it changes nothing. The S5 and S10 cross-set gates are the exception: never rerun on an unchanged file (Ruled, 2026-12-16).
- **A session is never repeated because of its result.** A replacement session needs the owner's authorisation.
- **When S7 repeats pass B, everything after it is repeated too:** agreement, the omission check and both adjudicators, in fresh sessions the owner authorises. Nothing from the old pass B is reused.
- **A wording correction after L** needs the owner's approval of the exact words first, and keeps the meaning and the id. After S6 it also triggers S7's repeat. The original pass A session writes new versions of its files with only that wording changed. The frozen originals and their hashes are kept.
- **Label changes and exclusions derived at S10** don't void the blind copy. S10 now says so.
- **If a required repeat can't be completed,** the work stops for the owner.

### 8.6 The order at S10, with one clean final run (Approved)
1. The omission output is frozen, and the tool writes `proposals.yaml`. If it is empty, no adjudicator session runs, and `adjudication.yaml` has no items.
2. Each adjudicator's file passes `adjudicator` and freezes.
3. The coordinator copies both into `adjudication.yaml` and fills in the outcomes. Stage `adjudication` must pass completely. It doesn't look for label changes in the set file.
4. Only then does the coordinator save `first-labels.yaml`, apply exactly the derived labels and exclusions, and update `reports/label-disputes.md`.
5. **`final` must pass completely, with no permitted differences.** If it fails, the work stops. Nothing is changed to get past it.
6. The S10 cross-set gate runs. `final` runs again at S11 on the files to be frozen.

Checking the rulings before the set file changes removes the need for a first run that is allowed to fail.

## 9. The checks, and their limits

**Command (Detail):** `make eval-sets-unanswerable ARGS="<stage> --chunks <regulatory> <product> <tax>"`. Exit 0 is clean, 1 prints one line per problem, 2 means a file is unusable. Every stage also reads the review manifest and the guideline.

- **`A`** (S5): the set file and `evidence-a.yaml`. At least 40 items.
- **`B`** (after S8): `relabel.yaml` and `evidence-b.yaml` only. It never opens pass A's files or the mapping.
- **`omission`** (after S9 passes): rechecks A, B and agreement, then `omission-check.yaml`. A finding can't be a chunk a pass already selected.
  - `--chosen <new file>` writes the selected chunks for the omission session, without saying which pass chose them.
  - `--proposals <new file>` writes the adjudicators' list once the stage passes.
- **`adjudicator`** (also takes `--rulings <file>`): one adjudicator's file against `proposals.yaml` only, so its output can't reveal anything about the passes or the other adjudicator.
- **`adjudication`** (also takes both adjudicators' frozen files, which stay outside the repository with the other raw outputs): recomputes everything, checks that the triggers match `proposals.yaml`, that both rulings are identical to the two frozen files, and that every outcome, label and reason equals its own result. Also the limit of 4 and the floor of 10.
- **`final`:** all of `adjudication`, plus the changed set file, which must hold exactly the derived items and labels, with only approved wording changes.

**A PASS establishes:**
- *structure:* every required field and document is there, and nothing unexpected is;
- *traceability:* every quote is in the chunk it cites, and every chunk is in an approved snapshot;
- *recorded consistency:* labels, rulings, outcomes and counts follow from what was recorded.

**A PASS never establishes:**
- that a label or ruling is correct;
- that a quote supports the answer, or that the cited rule applies;
- that a document was read, or that a `no_support` is right;
- that a `why` or `rationale` is true or sensible. The tool checks only that it isn't blank;
- that the sessions were isolated, or didn't share a mistake.

Every result line says "mechanical checks only; not proof that any label is correct". Packs and reports may cite a PASS only as "evidence and traceability checks".

**Output** never holds a question, quote, chunk id, document id, label or reason. Lines about one session's file go to that session only.

## 10. The guideline

**Applied on 2026-12-26 (Approved),** in `v1/guideline.md`, with a dated §11 entry. The guideline is the text of record, so it isn't repeated here.
- **§2 and S8:** a label may be left out only with a recorded inability. If S9 passes and the omission check is complete, such an item proceeds to S10 adjudication.
- **S10:** the three whole-question rulings, what each records, how they set a label or exclude an item, and the order in 8.6.
- **§10:** A1-O6 and the adjudication rule are resolved, and the evidence checks are described with their limits.

S8 states a general rule only. No adjudicator material may identify an item it applies to, or reveal pass B's status.

## 11. Files, tests and location

**Code (built and committed; owner, 2026-12-28):**
- **New:** `eval/una_evidence.py` (pure functions), `content/eval/snapshot-approvals.yaml` and `tests/unit/test_eval_una_evidence.py`.
- **Changed:** `kb/golden.py` (schema), `kb/manifest.py` (shared prefix function), `eval/sets.py` (loading, registry, approval record, blind copy, agreement, the command) and the `Makefile`.
- **Reused from `eval/evidence.py`, behaviour unchanged:** YAML loading, the export check once per collection, quote matching, rule names and the exclusion limit. `UNA-P4` is refused, because it was removed.
- **Existing tests that change:** the two D-7 refusals, and the message in `test_unanswerable_waits_for_plan_b`.
- **Documents:** the README needs this set's formats, stages and 8.3 to 8.6. The adjudicators' format file is copied from only the part that applies to them, without the inference risk.

**Build order, each step test-first:**
1. Schema, approval record and registry field.
2. Blind copy and agreement.
3. Stages `A` and `B`.
4. `omission` and the two written lists.
5. `adjudicator`, `adjudication` and `final`.
6. `make check-py`, then the owner's review and commit.

**Tests that must exist:**
- **Whole-question rule:** one `supports` with one `undecided` gives `answerable`; all `no_support` gives `unanswerable`; one `undecided` and no support gives no decision. The same for passes and adjudicators.
- **Missing label:** accepted with a record. Refused without one, with `null`, beside a label, or beside a `supports`.
- **Adjudicator evidence:** removing any one required `why`, rule, quote, document or listed chunk fails.
- **All nine pairs of rulings,** with the expected results written by hand.
- **Agreement:** 38 of 40 passes and 37 fails, inabilities included.
- **Triggers:** the three list an item, and the two non-triggers don't. An empty pair of lists looks the same as any other entry.
- **`adjudication` and `final`:** a changed ruling, outcome, label or reason fails. So do a fifth exclusion, 9 `unanswerable` items and any extra set-file change.
- **Isolation of output:** `B` never opens pass A's files, `adjudicator` opens only its own file and the proposals, and no output or log holds a planted question, quote, label or reason.
- **No side effects:** calibration and the three retrieval sets behave exactly as before.

**Location (Approved):** this file, `content/eval/annotation/unanswerable/tooling-plan.md`. It is beside this set's `v1/` folder, not inside it, because the tooling serves every version. The tooling scans only `content/eval/sets/`, so it can't be read as a set or a pack.

## 12. The owner's decisions (2026-12-26)

1. **Formats and whole-question rule** (sections 2, 3, 6 and 7): approved, including `undecided` for a document and the required passage behind it.
2. **This set's own workflow** (8.3 to 8.6): approved.
3. **Misquotes in pass A or B:** always stop for owner review. No same-session repair.
4. **Guideline changes to §2, S8, S10 and §10:** approved and applied (section 10).
5. **S8 keeps the general rule** that an item pass B can't label proceeds to S10, once S9 has passed and the omission check is complete. It identifies no item and doesn't reveal pass B's status.
6. **Permanent location:** this file.

**Plan B's part is done:** its build, review and commit (owner, 2026-12-28). **S4 still needs** its other prerequisites, which this plan doesn't cover (below), and then the owner's separate authorisation to start.

**Not covered, each needing its own approval:** session isolation and prompts, model checks, Docker, S4, how `answerable` items are scored (RP2), the review of this set's drafts against the calibration questions (U13), and the human audit.
