# Labelling guideline: unanswerable v1

> **Status: APPROVED by the owner on 2026-12-16.** Claude drafted it on 2026-12-14 under R-3 cl.2,
> which lets Claude draft labelling guidelines for the owner's approval. It applies from that
> approval. Item drafting (S3) doesn't start until the owner separately authorises it;
> its target size was approved on 2026-12-15 (§1; D-5; README annotation step 2).
> Revised on 2026-12-14 with the owner's directions of that date, marked [Directed], and on
> 2026-12-15 with the decisions the owner approved that day, marked [Approved], and with the tooling
> plans the owner accepted later that day, marked [Plan accepted], and on 2026-12-16 with the
> owner's rulings on those plans, dated where they apply. The owner approved the
> guideline as a whole on 2026-12-16.

> **AMENDED on 2026-12-23 by R-3 amendment 1** (R-3 A1; §11). Claude is now the annotator of record for
> this set, and two isolated Claude passes replace the owner's labelling and the 14-day relabel. This is a
> **reduction in assurance** that the owner accepted. The result is an **AI-annotated dataset**, not a
> human-verified gold standard, for engineering evaluation only until a human audit has been completed.
> The full rule is in `content/eval/evidence-packs/README.md`. What supports a question, the scope, the
> target, the floor and the coverage plan are unchanged.
> **Annotation hasn't started.** The owner approved this amended text and committed it (`7f3c722`). Plan B is
> built and committed (owner, 2026-12-28). S4 is still on hold and hasn't been authorised to start: it waits for
> the outstanding points in §10 and the owner's go-ahead.

> **Step X is built; S4 is still gated.** For this set, only S1 to S3 (preparation) are in the accepted
> scope. First labelling (S4) and everything after it had to wait until step X, the held-out unanswerable
> schema and tooling extension, was approved for implementation and built [Ruled: D-7. Baseline: the plan
> acceptance]. Its design, Plan B, was accepted on 2026-12-15 (§2) [Plan accepted], and it is now **built,
> reviewed and committed** (owner, 2026-12-28). **That doesn't authorise S4,** which still needs its other
> prerequisites (§10) and the owner's separate go-ahead.

| Field | Value |
|---|---|
| Set | unanswerable |
| Version | v1 |
| Guideline status | APPROVED by the owner on 2026-12-16. Incorporates the owner's decisions of 2026-12-15 and 2026-12-16. Amended on 2026-12-23 by R-3 A1; the owner approved the amended text and committed it (`7f3c722`). Updated since, up to 2026-12-31; each change is in §11 |
| Approved by the owner on | 2026-12-16 |
| Target size (total items, both labels) | **40** [Approved: owner, 2026-12-15]: the intended total number of items in the first-labelled set, whichever their label. Never lowered. Separate floor: at least 10 items labelled `unanswerable` (R-2, D-7); see §1 |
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
  recommendation report of that date, recorded in the decision log (the same entry). The
  guideline as a whole was approved by the owner on 2026-12-16, and the decision applies to labelling
  as part of it.
- **[Plan accepted: owner, 2026-12-15]** marks a tooling design the owner accepted later on
  2026-12-15: Plan A (the cross-set check), Plan B (step X) and Plan C (O-4's empty relabel),
  recorded in the decision log ("EF-2c.2 tooling plans A, B and C"). Accepting a design doesn't
  build it. Each plan is built only with the owner's separate authorisation, in the order A, C, B,
  and a command named under this marking doesn't exist until its plan is built. Plan A is built and
  committed (`c4fa67f`), and so is Plan C (`5771f0d`), for the retrieval sets. Plan B is built and
  committed too (owner, 2026-12-28).
- **[Amended: R-3 A1, 2026-12-23]** marks text changed to apply R-3 amendment 1, which the owner decided
  on 2026-12-23. An older source tag beside it shows where the rule came from before the amendment.
- **[Repository: source]** states a fact about the repository as built (code, schema, data, manifest
  or front matter). It is not an owner ruling.
- **OUTSTANDING** marks an approval or action still needed before a named step. §10 lists
  every review point, resolved or outstanding.

**Sources:**
- decision log §2, "R-3 amendment 1", and the README's section of that name (owner, 2026-12-23);
- decision log §2: R-2, R-3, Q-2, D-5 to D-8 (D-7 above all), O-4 to O-7, D-9, the O-5 clarifications,
  and "EF-2c.2 plan accepted as the planning baseline" (the accepted baseline plan, revision 2,
  2026-12-14);
- `content/eval/evidence-packs/README.md` and `TEMPLATE.md` (owner-approved, `e2c622d`);
- EF TDD §2.4 and §5.2.1;
- `orchestrator/src/surakshasetu/eval/sets.py` and `kb/golden.py` as built at `960ede2`, before Plan B;
- `content/seed/kb/review-manifest.yaml`;
- the owner's directions of 2026-12-14, marked [Directed], and the owner's decisions of 2026-12-15,
  marked [Approved]: decision log §2, "EF-2c.2 guideline decisions".

## 1. Scope
- **Set:** unanswerable, a held-out evaluation set. It never calibrates a threshold, and the
  calibration path never reads it [Ruled: R-2 cl.2, cl.6].
- **Language:** English only [Ruled: R-2 cl.2].
- **Floor:** at least 10 items **labelled `unanswerable`**. Only those items count toward it [Ruled:
  R-2 cl.4; EF §5.2.1; D-7]. Items labelled `answerable` stay in the set and in the relabel, and
  every item counts in the agreement [Ruled: D-7]. The floor is not evidence of quality.
- **Target size.** The floor and the target are different numbers.
  - **The floor** is the minimum above: it counts only items labelled `unanswerable`. It is unchanged
    and never lowered [Ruled: R-2 cl.2, cl.4; EF §5.2.1; D-7].
  - **The target is 40 items** [Approved: owner, 2026-12-15]. It counts every item, whichever its
    label: the intended total number of items in the first-labelled set. Every item counts toward
    agreement [Ruled: D-7. Directed: owner, 2026-12-14]. D-5 has a target decided before item
    drafting [Ruled: D-5]; drafting still waits on the owner's separate S3 go-ahead.
  - **The floor within the target:** at least 10 of the items must end up labelled `unanswerable`
    [Ruled: R-2 cl.4; D-7]. Drafting stays label-neutral [Ruled: R-3 cl.3. Approved: owner,
    2026-12-15]: no draft is aimed at a label. If fewer than 10 come out `unanswerable`, the target
    is raised (below) and more items are requested by count and coverage only. Those items need a
    separately documented and approved drafting procedure [Amended: R-3 A1, 2026-12-23].
  - **First labelling can't be declared complete while the set is below its approved target**
    [Directed: owner, 2026-12-14].
  - **Once approved, the target is not lowered** [Baseline: plan S2. Directed: owner, 2026-12-14].
    D-5 itself doesn't state this rule.
  - **Raising it** is allowed before first labelling is complete, with a dated reason and updated
    coverage counts (§7.2) recorded in this guideline [Directed: owner, 2026-12-14].
  - **D-8 and R-2 cl.8 still govern later changes.** Once first labelling has begun, an addition or
    edit follows §8, S7: no 14-day clock applies [Amended: R-3 A1, 2026-12-23] [Ruled: D-8.
    Directed: owner, 2026-12-14]. After freezing, any change is a new version with a new pack
    [Ruled: R-2 cl.8].
  - **A request for more items** states only how many items and which coverage (§7.2 areas and
    styles) are needed, never a label or a desired outcome [Directed: owner, 2026-12-14].
  - **If the target can't be reached,** the work stops and the shortfall is reported for a separate
    owner decision. The target is never silently lowered, and the set is never declared complete
    below it [Directed: owner, 2026-12-14].
- **Changing this guideline after approval** [Approved: owner, 2026-12-15]:
  1. **Before S4:** the owner approves the change, and it is recorded with its date and reason in
     this guideline (§11) and in the decision log. Raising the target is one such change.
  2. **From S4 to L:** the same, and pass A rechecks every item already labelled before first
     labelling is declared complete [Amended: R-3 A1, 2026-12-23].
  3. **From L to the end of S8:** no change. If one is unavoidable, the owner approves it and the set
     restarts: the guideline is changed, both passes are redone in new sessions, and a new L is set
     [Amended: R-3 A1, 2026-12-23].
  4. **After S8:** v1 isn't changed. The change applies to the next set version (R-2 cl.8), so the
     first labels and the relabel rest on one guideline.
  5. **When S8 ends** [Approved: owner, 2026-12-29]: when pass B's session has finished both files, with
     a label or a recorded inability for every item. Stage `B` checking, and any permitted formatting
     repair in the same session, come after S8. Neither a formatting repair nor a repeat of pass B
     reopens the period in point 3.
- **Snapshots:** exactly `regulatory-2026-09-29`, `product-2026-09-29` and `tax-2026-09-29`. None may
  be substituted without a separate owner ruling [Ruled: D-7].
  - The ids were checked read-only against the review manifest, the calibration files and
    `content/kb/thresholds.yaml`.
  - They were **not** checked against the live `catalog.corpus_snapshot` then [Repository: D-7's decision-log
    entry]. S1 checked them live on 2026-12-20: PASS (RP9).
- **Set file:** `content/eval/sets/unanswerable/v1/questions.yaml`, **only after step X** [Baseline:
  plan §2]. Step X is built (2026-12-28), but the file is created only at S4.
  - Nothing may be saved there before then. Every file in `content/eval/sets/` must be labelled and
    schema-valid [Ruled: D-4, as corrected in EF-2c.1].
- **Annotation files,** in `content/eval/annotation/unanswerable/v1/` [Ruled: D-6, O-6a]:
  - `guideline.md`;
  - `drafts.yaml` (more drafts in `drafts-2.yaml`, `drafts-3.yaml`, …);
  - `blind-copy.yaml`, `mapping.yaml`, `relabel.yaml` and `agreement.txt`, from S6 on.
- **Annotation record files** [Amended: R-3 A1, 2026-12-23]: `run-record.yaml`, `evidence-a.yaml`,
  `evidence-b.yaml`, `omission-check.yaml`, `adjudication.yaml` and `first-labels.yaml`, in the same
  folder (README, R-3 amendment 1).
- **Evidence pack:** `content/eval/evidence-packs/unanswerable-v1.md` [Ruled: D-9].
- **Calibration file:** `content/golden/unanswerable.yaml`.
  - Its 6 English rows calibrate, and the file is never edited. Here it is used only for the
    leakage comparison [Ruled: R-2 cl.1; D-7: the calibration schema and files are not altered].
  - It stores no label field.
  - Its Hindi and Hinglish rows are in neither the calibration set nor this set. How they are used is
    R-4, which is open.
- **Gates:** the set counts toward a gate only from the owner's approval of its pack [Ruled: R-2
  cl.9]. That approval switches no gate (D-14 open; EF-2d). How `answerable` items are scored is
  deferred to EF-2d (RP2).

## 2. What step X gates [Ruled: D-7. Baseline: plan §1 and step X; the plan acceptance]
**Status: built, reviewed and committed** (owner, 2026-12-28). Before step X (`960ede2`), no tool could load,
copy, compare or check a labelled held-out file for this set. Now:
- `make eval-sets-check` and `make eval-sets-dups` read this set's file under its held-out schema;
- `make eval-sets-blind` and `make eval-sets-agree` accept this set;
- `make eval-sets-unanswerable` checks its recorded evidence and adjudication, stage by stage (§10);
- `make kb-verify-held-out` still checks retrieval files only.

**S4 to S12 still can't start.** The tools exist, but S4 is on hold and hasn't been authorised (§8, §10).

**Step X's minimal scope, approved in principle** [Approved: owner, 2026-12-15]:
- a held-out schema with `snapshot_ids` and `label`;
- a blind copy showing only each item's language and question;
- a relabel that accepts exactly the two labels, or a label left out with a recorded inability (S8)
  [Ruled: A1-O6, owner, 2026-12-26];
- exact-label agreement over every item;
- the registry's snapshot check for this set.

**Plan B, step X's design** [Plan accepted: owner, 2026-12-15]. It had to be built after Plans A and C, and
**before S4** creates or validates this set's file. It is built and committed (owner, 2026-12-28). Plan B adds:
- **The held-out schema**, chosen by the file's location. A file in
  `content/eval/sets/unanswerable/v<N>/` is read as held-out (§5.2). Every other path, the
  calibration file `content/golden/unanswerable.yaml` included, keeps the calibration schema, which
  doesn't change.
- **The snapshot check.** The file's `snapshot_ids` must equal its version's entry in the approval
  record (§4). A version with no approval of its own is refused, so a later version waits for the
  owner's ruling. Each id must pass the review manifest's existing prefix rule for its collection:
  Plan B moves that rule out of `kb/manifest.py`'s manifest check into a shared function, without
  changing what it accepts.
- **The registry field `snapshot_ids`:** required for this set's held-out entry, equal to the
  approval record and to the file; null in every other entry. Retrieval's `snapshots` check doesn't
  change.
- **The blind copy:** each item's `language` and `question` under a blind id, with `label: null`,
  and the file's `snapshot_ids` mapping in the header as provenance.
- **The relabel and agreement:** exactly `unanswerable` or `answerable` for every item, or a label left
  out with a recorded inability (S8) [Ruled: A1-O6, owner, 2026-12-26]; exact-label
  agreement over every item, with the Q-2 pass rule.

## 3. Roles [Ruled: R-3 A1; D-6] [Amended: R-3 A1, 2026-12-23]
- **The owner:**
  - approves this guideline, its target size and any change to it;
  - authorises the tooling, the start of annotation and any Docker use;
  - rules on a failed agreement, a shortfall, a model substitution and any exception for an unresolved
    question;
  - approves the exact brief of each rewrite before its session starts (S4) [Approved: owner, 2026-12-29];
  - decides on the packs submitted, together or in parts, with a separate record in each evidence pack;
  - makes every commit.

  The owner assigns, reviews and adjudicates no individual label.
- **Claude is the annotator of record,** in separate sessions isolated from each other:
  - **pass A** assigns every first label (S4);
  - **pass B** labels the blind copy (S8);
  - **the omission check** examines the chunks neither pass selected (S9);
  - **two adjudicators** each rule on every disagreement and omission finding (S10).
- **The coordinator, a further Claude session:**
  - runs the mechanical checks, prepares the blind copy and runs the agreement arithmetic;
  - decides duplicate dispositions, borderline O-5 cases, borderline English words and restatement
    classes, and records each one with its reason. When it is uncertain, the item is
    dropped before first labelling is complete, or excluded at adjudication;
  - records coverage, provenance and disputes, and writes the pack and the report;
  - selects no label.

  The mechanical checks, the blind copy and the agreement need step X for this set.
- **No Claude session:**
  - calls the passes independent, or presents its adjudication as proof of correctness;
  - turns an unresolved question into a label;
  - gives an annotation session another session's output, the mapping, or drafting or review history;
  - overrides an explicit ruling the owner has already made;
  - puts labels in chat or in `docs/`;
  - makes a Git write.
## 4. The corpus in scope [Ruled: D-7. Repository: the review manifest]
All documents the review manifest lists as `approved`, across the three snapshots (28 documents):
- **`regulatory-2026-09-29`** (7):
  - `irdai-ppi-mc-2024`, `irdai-lp-mc-2024`;
  - `ss-privacy-notice-2026.09.1`, `ss-grievance-policy-v3`;
  - `dpdp-act-2023-rules-2025`, `insurance-act-1938`, `insurance-ombudsman-rules-2017`.
- **`product-2026-09-29`** (12):
  - `999N001V02:pw-v2`, `999N001V02:cis-v2`, `999N001V02:br-v1`;
  - `999N002V01:pw-v2`, `999N002V01:cis-v2`, `999N002V01:br-v1`;
  - `999N010V01:pw-v2`, `999N010V01:cis-v2`, `999N010V01:br-v1`;
  - `999A007V01:rw-v1`, `999A008V01:rw-v1`, `999A009V01:rw-v1`.
- **`tax-2026-09-29`** (9):
  - `ita2025-s123`, `ita2025-sch-xv`, `ita2025-s202`, `ita2025-sch-ii-li`;
  - `ita1961-s80c`, `ita1961-s80ccc`, `ita1961-s10-10d`;
  - `cbdt-transition-faq-2026`, `counsel-note-2026`.

**The approval record** [Ruled: D-7. Plan accepted: owner, 2026-12-15; Plan B]:
- **D-7's snapshot ids,** copied from the decision log entry "EF-2c.2 rulings: D-5 to D-8" (owner,
  2026-12-13): `regulatory-2026-09-29`, `product-2026-09-29` and `tax-2026-09-29`. None may be
  substituted without a separate owner ruling.
- **The record:** `content/eval/snapshot-approvals.yaml`, a tracked, machine-readable copy of that
  ruling: set `unanswerable`, version `v1`, the three collection-to-id pairs, decision `D-7`,
  approved on 2026-12-13. Plan B created it.
- **What it protects:** `make eval-sets-check` refuses this set's file or registry entry whose
  `snapshot_ids` differ from the record, so changing the file and the registry together can't
  substitute a snapshot. A change to the record itself needs a new owner ruling, and shows in its
  own diff. After freeze, matching a changed record would mean editing the frozen file, which fails
  its registered hash.
- **When it must exist** [Plan accepted: owner, 2026-12-15; confirmed 2026-12-16]: a record that
  exists is validated on every check. A missing record fails the check only once an unanswerable
  held-out set file or registry entry exists.

**What doesn't count** [Ruled: D-7]:
- **On their own, these can never make an item answerable:**
  - the Product Catalog (for example `content/seed/catalog/products.yaml`);
  - the rating engine (for example the DUMMY rate table
    `domain-services/src/main/resources/rating/dummy-rates-2026.09.1.yaml`);
  - the Disclosure Registry (for example `content/seed/catalog/disclosures.yaml`).
- **Pending documents don't count:** `irdai-ed-ai-2026`, the conversational AI exposure draft.
- **Documents outside the three snapshots don't count.** In this repository these include:
  - the Consent Service's notices (`content/seed/consent/notices.yaml`);
  - the privacy FAQ (`content/faq/`);
  - the prompt-bundle templates (`content/prompt-bundles/`);
  - the v1 product placeholder files that the manifest doesn't list.

  The examples above name files that are outside the snapshots. They add no rule to D-7.

## 5. The label

### 5.1 Ruled [D-7, approved 2026-12-13]
- **The field is `label`,** with exactly two values: `unanswerable` and `answerable`. There is no
  null, unsure or partial label.
- **An item that can't be classified** is rewritten or dropped before first labelling is complete. Pass A
  reports it, and the coordinator decides and records which (§8, S4) [Amended: R-3 A1, 2026-12-23].
- **`unanswerable`:** no chunk, alone or combined with other chunks from the approved pinned
  snapshots, supports any substantive part of an answer to the question as asked.
- **`answerable`:** at least one in-scope chunk supports at least part of an answer. An item that is
  only partly answerable counts as answerable.
- **What can't make an item answerable:**
  - the Product Catalog, the rating engine and the Disclosure Registry, on their own;
  - pending documents;
  - documents outside the pinned snapshots.
- **Counting and agreement:**
  - only items labelled `unanswerable` count toward the minimum of ten;
  - items labelled `answerable` stay in the set and in the blind relabel;
  - every item counts in the agreement denominator;
  - agreement is exact string equality over every item. It passes only when
    `100 × agree ≥ 95 × total`, and a result is never rounded up.
- **Never labelled to pass** [Ruled: EF §5.2.1; TEMPLATE §8].

### 5.2 The file format [Plan accepted: owner, 2026-12-15; Plan B]
- D-7 rules the field name and its two values [Ruled: D-7]. The README requires each held-out file
  to name its corpus snapshots [Ruled: README. Baseline: plan §2].
- The set file, `content/eval/sets/unanswerable/v1/questions.yaml`, has (Plan B):
  - `snapshot_ids`: a mapping with exactly the keys `regulatory`, `product` and `tax`, each mapped
    to one snapshot id. Each id must start with its own collection's name and a hyphen, the rule the
    review manifest already uses. The mapping must equal the approval record's entry for
    `unanswerable` `v1` (§4): `regulatory: regulatory-2026-09-29`, `product: product-2026-09-29`,
    `tax: tax-2026-09-29`;
  - `questions`: each item with `id`, `language` (`en`), `question` and `label`.
- **No expected-answer, chunk or reason field** is part of the format.
- The calibration file `content/golden/unanswerable.yaml` keeps its own schema, unchanged (§2).

### 5.3 Further rules (the status is marked on each; UNA-P1 and UNA-P5 restate D-7)
- **UNA-P1, search the whole corpus. Restates D-7; not a proposed rule** [Ruled: D-7]. Before
  labelling an item `unanswerable`, check every document in §4, in all three collections. Consider
  chunks in combination: D-7 defines `unanswerable` as "no chunk, alone or combined with other chunks
  from the approved pinned snapshots, supports any substantive part of an answer".
- **UNA-P2, what "supports a substantive part" means** [Approved: owner, 2026-12-15]. For D-7, the
  common rule of the four EF-2c.2 guidelines (REG-P1, PROD-P1, TAX-P1):
  - A chunk supports a question when its own text, read with its breadcrumb (its heading path),
    states information that a correct answer to the question as asked needs, for all or part of
    that answer.
  - It doesn't support when it only mentions the topic, only uses a term the question uses, only
    gives background, or only refers the reader elsewhere.
  - Two exceptions: a chunk that defines a term supports a question asking what that term means,
    and a chunk that says where to go or whom to ask supports a question asking exactly that.
  - This elaborates D-7 and doesn't replace it.
- **UNA-P3, a false premise** [Approved: owner, 2026-12-15]:
  - When a chunk's own text states that the question's premise is false (for example, that a
    feature the question assumes doesn't exist or doesn't apply), the item is `answerable`: the
    correction is a substantive part of an answer.
  - A chunk that is merely silent on the premise doesn't support, and silence never makes an item
    answerable.
- **UNA-P4: removed** [Approved: owner, 2026-12-15]. UNA-P2 covers it: a chunk that only refers the
  reader elsewhere doesn't support, unless it says where to go or whom to ask and the question asks
  exactly that. The id isn't reused.
- **UNA-P5, a chunk plus catalog data. Restates D-7; not a proposed rule** [Ruled: D-7].
  - When an answer would need both a chunk and data from the Catalog, the rating engine or the
    Registry, the chunk's own contribution decides.
  - The item is `answerable` only if the chunks alone support a substantive part of the answer.
    D-7: the Catalog, the rating engine and the Registry "cannot on their own make an item
    answerable".
- **UNA-P6, what counts as English.**
  - **Hindi and Hinglish are out.** The set is English only [Ruled: R-2 cl.2]. An item in
    Devanagari, or in Hindi written in Latin script (Hinglish), can't be in it. It is rewritten in
    English or dropped before it is first labelled [Directed: owner, 2026-12-14].
  - **An item already labelled is never silently rewritten.** Any change to it follows O-5 (a
    material rewrite gets a new id) and §8, S7 [Amended: R-3 A1, 2026-12-23].
  - **Indian English is English** [Approved: owner, 2026-12-15]. An item is English when its words
    are English, including Indian numbering words (lakh, crore), Indian spellings, and recognised
    Indian-English terms: the English names, terms and abbreviations of Indian law, tax, insurance
    and public bodies or documents (for example HUF, PAN, ITR, Aadhaar, NRI, IRDAI, CBDT,
    assessment year).
  - **Code-switching is not English** [Approved: owner, 2026-12-15]. Untranslated Hindi or other
    Indian-language words, in any script, make an item non-English, and the first rule above
    applies.
  - **Borderline words:** the coordinator decides and records each one. When it is uncertain, the item
    is dropped before first labelling is complete, or excluded at adjudication [Amended: R-3 A1, 2026-12-23].
- **UNA-P7, self-contained questions** [Approved: owner, 2026-12-15]:
  - A question stands alone: it names or describes everything it relies on, and refers to no
    earlier turn ("this plan", "as you said").
  - An item carries only its question.
  - A first-person question may include the person's stated circumstances, and is still
    self-contained.
- **UNA-P8, no copied text** [Approved: owner, 2026-12-15; a new rule for these sets]:
  - No item reproduces a sentence of the corpus, or any run of eight or more consecutive words from
    one chunk, word for word.
  - Allowed: defined terms, section and schedule numbers, UINs, product and document names, and a
    heading that is the ordinary name of its topic (such as "free-look period").
  - It applies to Claude's drafts and to items the owner writes or rewrites.
- **UNA-P9, the coverage plan** [Approved: owner, 2026-12-15]: §7.2.
- **UNA-P11, personal context and personal recommendations** [Directed: owner, 2026-12-14]:
  - **May be drafted:** neutral factual questions that involve a person's stated circumstances.
  - **Their answerability** is decided by D-7 against the pinned evidence, not by the personal
    context alone.
  - **Excluded:** questions that ask for a personal recommendation or decision about what a person
    should do: buying, keeping, surrendering, switching or choosing life cover, a plan or a rider,
    or what cover amount is right for them. An item of this kind is rewritten as a neutral factual
    question or dropped before first labelling is complete.
  - **A scope rule only.** It never assigns or predetermines a label: being in scope says nothing
    about whether an item is `answerable` or `unanswerable`.
  - §7.2 and pack §11 disclose the exclusion.
- **UNA-P12, the person or case asked about** [Directed: owner, 2026-12-14]:
  - Named products, riders, years and regimes are read by the retrieval guidelines' rules as finally
    approved: PROD-P8 (product and rider scope), and TAX-P8 and TAX-P9 (year and regime, with the
    tax-year convention the owner approved on 2026-12-15).
    - **One PROD-P8 clause is set aside for this set** [Approved: owner, 2026-12-29]: "**A named product**
      (by name or UIN): the relevant gold is limited to that product's own policy wording, customer
      information sheet and brochure, plus a rider's wording when the product row attaches that rider and
      the question asks about that rider." Every other PROD-P8 rule stays in force.
    - **A year that appears only in a document's title** doesn't count as a year stated in the question
      [Approved: owner, 2026-12-29].
  - A general statement supports an answer only where its wording covers the person or case asked
    about.
  - **Combined chunks, when the question leaves out a fact about the policy** [Approved: owner,
    2026-12-29]: they support an answer only when every possible value of that fact is covered and no
    possibility is omitted.
    - Only two things establish that there is no other possibility: the question's own wording, or a
      quoted approved chunk that explicitly states completeness for the same matter and scope.
    - An assumed list, the plans in the snapshots, catalogue data, general knowledge or a rationale alone
      can't establish it.
    - **Which questions this covers:** those that ask about a particular policy, including a policy
      belonging to a person the question only describes. Who holds it, and how many people hold it,
      doesn't matter.
    - The words that ask the question decide. A policy mentioned only as background doesn't count. A
      question about life policies, a kind of policy or a named plan in general is outside this rule.
    - If the wording allows both readings and they lead to different labels, the item can't be classified
      reliably. [Approved: owner, 2026-12-29: this point and the two above it]
  - If a fact needed to classify the item is missing from the question and the item can't be
    classified reliably, it is rewritten or dropped before first labelling is complete [Ruled: D-7,
    for an item that can't be classified].
  - A person's stated circumstances don't by themselves make an item `answerable` or
    `unanswerable`. The label comes only from D-7 applied to the pinned evidence, by the annotator of
    record [Amended: R-3 A1, 2026-12-23].

## 6. How to decide
- **What pass A, pass B, the omission check and the adjudicators may use** [Baseline: plan S2, S8]
  [Amended: R-3 A1, 2026-12-23]:
  - this guideline;
  - the §4 documents in `content/seed/kb/regulatory/`, `content/seed/kb/product/` and
    `content/seed/kb/tax/`;
  - `make kb-chunks`, which prints every approved chunk id with its breadcrumb.
- **About `make kb-chunks`:** it is a labelling aid that reads the current sources through the
  review gate. `content/seed/kb` hasn't changed since Step 11, so the sources are expected to match
  the snapshots.
- **The label is binary:** it records no chunk ids [Ruled: D-7].
- **How they receive it** [Amended: R-3 A1, 2026-12-23]: as copies in the session's own folder, `make
  kb-chunks`' output included. They have no repository, web or retrieval access.
- **Evidence for every item** [Amended: R-3 A1, 2026-12-23]: a recorded decision for every in-scope
  document and, for every selected chunk, a verbatim quote and the rule it meets. For this set, an
  `answerable` label needs at least one quoted chunk.
- **Not allowed before freezing** [Ruled: R-2 cl.7]. Annotation under R-3 A1 is not probing [Amended:
  R-3 A1, 2026-12-23]:
  - running an item through the application, retrieval, a Qdrant search, a model route or a candidate
    model;
  - `make eval`, `eval-retrieval`, `calibrate-retrieval` or `eval-live`;
  - choosing, keeping or rewording an item because of its score.

  Retrieval abstention is what this set measures, so the label must come from the corpus alone.
- **During pass B,** the same limits apply, and nothing from pass A is available [Baseline: plan S8]
  [Amended: R-3 A1, 2026-12-23].

## 7. Writing items (S3 drafts and owner-written items)

### 7.1 Ruled and baseline rules
- **A draft carries no label hint:** no intended label, answer or chunk, and no target document,
  section or topic for any item [Ruled: R-3 cl.3. Baseline: plan §2].
- **The drafts file:**
  - fields: `set`, `version`, `drafted_on`, `drafted_by: Claude (model; unlabelled, R-3 cl.2)` and
    `items: [{id, language: en, question}]` [Baseline: plan §2];
  - write-once. More drafts go in `drafts-2.yaml`, `drafts-3.yaml`, … [Ruled: D-6, O-6a];
  - never placed in `content/eval/sets/` [Ruled: D-4, as corrected in EF-2c.1].
- **Ids:** neutral, `una-en-v1-NNNN`, unique in the version directory, never a calibration id [Ruled:
  D-2]. The `v1` matches the directory.
- **No exact duplicate of a calibration question,** in any language, whether by id or by text
  normalised as `compose.bundle.phrase` does (NFKC, case-folded, spaces collapsed, final `.!?।`
  dropped) [Ruled: R-2 cl.5].
- **No exact duplicate across the four held-out sets** [Approved: owner, 2026-12-15]:
  - No question, normalised as `compose.bundle.phrase` does, appears in more than one of the v1
    sets retrieval-regulatory, retrieval-product, retrieval-tax and unanswerable.
  - Near duplicates across those sets are allowed and need no disposition.
  - When an exact duplicate is found, the coordinator decides which set keeps it and records why; in the
    other set it is reworded (a new id, O-5) or dropped. A change after S6 follows §8, S7
    [Amended: R-3 A1, 2026-12-23]. If a question needs replacement after S5 has
    run, the work stops for the owner first (§8, S5) [Ruled: owner, 2026-12-31].
  - The check shows only set names, file paths and item ids: never question text, a label or gold
    evidence.
  - **The check** [Plan accepted: owner, 2026-12-15; Plan A]: part of `make eval-sets-check`. It
    compares every v1 set file of the four sets with every file of the other three. Any exact
    duplicate fails the check, even when some sets have no file yet. Every run states its coverage:
    `complete, 4 of 4` only when all four `v1/questions.yaml` files were read, otherwise
    `incomplete, N of 4`, naming each file not compared and why (missing or unreadable). A set file
    that doesn't exist yet doesn't fail the check. The S5 and S10 gates and their record are in §8
    (S5, S10 and S11). Plan A is built (`c4fa67f`; RP10).
- **No translation or paraphrase of any calibration row,** the four Hindi and Hinglish rows included
  [Ruled: README leakage controls. Baseline: plan S2 (T-8)].
- **No probing** (§6) [Ruled: R-2 cl.7].
- **No labelled worked examples:** this guideline contains none [Ruled: R-3 cl.3. Directed: the owner's
  instruction of 2026-12-14].

### 7.2 Coverage plan (UNA-P9) [Approved: owner, 2026-12-15]
- **Separate classifications.** Each table classifies the same 40 items in its own way, and each
  totals 40. Rows are never added across tables. Each item counts in exactly one row of each table.
- **Binding: the total.** First labelling isn't complete below the target of 40 (§1). The floor of
  10 items labelled `unanswerable` is separate (§1).
- **Rows:** each row planned at 1 or more must hold at least one item when first labelling is
  complete. Any other shortfall against a row's count is allowed, provided the row keeps at least
  one item.
- **Achieved counts:** the coordinator records each row's achieved count as a total, outside the
  repository until S8 [Amended: R-3 A1, 2026-12-23]. Pack §2 and §11 disclose them, with every shortfall.
- **No item-to-row mapping.** No item is mapped to a row, an area or a document, and drafts carry no
  area [Baseline: plan §2. Approved: owner, 2026-12-15].
- **Label-neutral areas:** an area can hold both `answerable` and `unanswerable` items. The plan
  never names an expected label, and drafts are never grouped by one [R-3 cl.3].
- **Excluded, and disclosed:** no area holds questions asking for a personal recommendation
  (UNA-P11). This is a choice about coverage, not a finding about the corpus; pack §11 records it.
- **Counting styles:** an item that fits several style rows counts once, in the first that fits in
  this order: B6 (two asks), B5 (formal reference), B2 (first person), B4 (long), B3 (short),
  B1 (direct).
- **More items** are requested by a count and coverage rows only (§1).

**Table A: subject areas**

| # | Subject area | Items (planned) |
|---|---|---|
| A1 | The insurer as a company: contact points, offices, people, figures about its business | 4 |
| A2 | Prices, premiums and quotes for a described person | 5 |
| A3 | Features and conditions of the insurer's plans and riders | 6 |
| A4 | Claims and how they are handled | 4 |
| A5 | Complaints and disputes | 4 |
| A6 | Privacy, consent and personal data | 4 |
| A7 | Regulation: rules in force, and rules proposed or expected | 5 |
| A8 | Tax treatment of premiums and proceeds, including particular taxpayers' situations | 5 |
| A9 | Other kinds of insurance and other financial products | 3 |
| | **Total (= target size)** | **40** |

**Table B: English phrasing styles**

| # | Style | Items (planned) |
|---|---|---|
| B1 | A direct question in everyday words | 10 |
| B2 | First person: the customer describes their situation and asks what applies | 9 |
| B3 | Short, terse or keyword-like | 6 |
| B4 | Long, with background detail or several clauses | 6 |
| B5 | A formal reference that names a regulation, section, document, product or defined term | 5 |
| B6 | Two related asks in one question | 4 |
| | **Total (= target size)** | **40** |

## 8. Procedure and timeline
Every step needs the owner's go-ahead. The owner makes every commit [Ruled: D-6. Baseline: plan §3].

**Tooling prerequisites** [Plan accepted: owner, 2026-12-15]. Each plan is built only with the
owner's separate authorisation, in the order A, C, B. None of them is needed before S3.
**R-3 A1 adds** [Amended: R-3 A1, 2026-12-23]: Plans B, C and D are approved as designs in principle
only, and each implementation plan needs the owner's separate review and authorisation. Annotation
doesn't start until this amended guideline and the tooling this set needs are approved and committed.
**Status corrected** [owner, 2026-12-23]: Plans C and D are built, for the retrieval sets they apply to. This
set needs neither. Plan B, which this set does need, is built, reviewed and committed [owner, 2026-12-28].
**S4 is still on hold and hasn't been authorised to start.**
- **Plan A** (the cross-set gate and its record): before this set's S5 (RP10). Built and committed
  (`c4fa67f`).
- **Plan D** (the evidence checks: quotes, documents decided, final labels against rulings): **doesn't apply
  to this set, and isn't a prerequisite for its S4** [Corrected: owner, 2026-12-23]. It covers only
  retrieval-regulatory, retrieval-product and retrieval-tax, and is built and committed (`600c7d3`). This
  set's workflow must not run `make eval-sets-evidence`. What each session records as evidence is unchanged.
- **Plan B** (step X): before S4 (RP1). Built and committed (owner, 2026-12-28).
- **Plan C** (O-4's empty relabel): not used by this set, whose relabel has no `[]`. Built and committed for
  the retrieval sets (`5771f0d`).
- **S1**, with the owner's separate Docker approval: before S4 (RP9). Done: PASS on 2026-12-20.

- **S3, drafting (Claude, after approval). In scope now.**
  - Claude writes `drafts.yaml` from this guideline (§7).
  - Its SHA-256 is recorded later, in pack §6 [Baseline: plan S3].

**S4 to S12: on hold. S4 hasn't been authorised to start.** The rules below are the approved ones, and Plan B's
commands for them are built (§2). The other prerequisites in §10 are still outstanding.

- **S4, first labelling (pass A)** [Ruled: R-3 A1; O-6b; D-6; D-7] [Amended: R-3 A1, 2026-12-23]:
  - **Before it starts:** that both approved models can be run is verified, and their exact identifiers
    are recorded. If one can't be run, the work stops for the owner. Another model is never substituted
    silently.
  - Pass A labels every item in its own folder **outside the repository**, by §5 and §6, and records its
    evidence.
  - **An item pass A can't label (D-7).** Pass A reports it and doesn't rewrite it. The coordinator
    decides whether it is rewritten or dropped, and records the reason. The rest of the set goes on.
    How it is reported [Approved: owner, 2026-12-29, every point below]:
    - **If another document supports,** the item is labelled `answerable` and isn't reported. A document whose
      support can't be decided is recorded as `undecided`, as the README's evidence format requires.
    - **If no document supports and at least one document's support can't be decided,** pass A gives the item no
      label, leaves it out of `questions.yaml` and `evidence-a.yaml`, and records its id, the reason and the
      affected chunks in `cannot-label.yaml` (the README gives the format). It doesn't guess, and it doesn't mark
      the uncertain chunk `no_support`.
    - **The report goes to the coordinator only.** It is private, and never enters the repository or the evidence
      pack.
    - **The count:** a reported item isn't one of the 40 labelled items. First labelling can't be complete while
      one is unresolved.
    - **No session assigns a label to a reported item,** and pass A doesn't stop its run because of one.
    - **This isn't the omission check's stop** (README), which comes later and is about an unselected chunk.
  - **Material rewrites** [Amended: R-3 A1, 2026-12-23]: only by Opus 5.5, until first labelling is
    declared complete, and never after it. Later issues follow pass B, the omission check and
    adjudication.
    - Each rewrite uses a fresh isolated session. It may receive this guideline, the question being
      reviewed and the permitted source evidence. It never receives drafting transcripts, calibration
      labels, pass A's labels or reasoning, pass B material, or evaluation outputs.
    - **The rewriter's brief** [Ruled: owner, 2026-12-28]: once the owner has authorised a rewrite, its
      session may also receive its own brief: the original question's id, one neutral avoidance instruction
      for that question, and the broad subject area to keep.
      - **The instruction** names only what the new question must not ask about. It doesn't say why, and it
        never steers the rewriter towards either label.
      - **Nothing else is added.** The session receives only its own brief and the inputs listed above. It
        never receives another question's brief, any other draft question, a calibration question, its wording
        or its id, or the U13 report (the private record of the U13 review).
      - **The subject area** is given in words, for that session only. It is the one exception to §7.2's rule
        that no item is mapped to an area, and it isn't a coverage record.
      - **Approval** [Approved: owner, 2026-12-29]: the coordinator drafts the brief, and the owner approves its
        exact text before the session starts. The instruction must be derivable from the original question
        alone. One approval covers one rewrite, and covers the brief, not the new wording.
      - **The new question** may ask something different within the same broad subject area [Approved: owner,
        2026-12-29].
      - The README (R-3 A1, clause 8) has the whole process.
    - **Before a completed rewrite is accepted** [Ruled: owner, 2026-12-28], it needs a fresh U13 review and a
      duplicate check, both by the coordinator:
      - the U13 review compares it by meaning with every row of the calibration file,
        `content/golden/unanswerable.yaml` (§7.1);
      - the duplicate check compares it with this set's other questions and the calibration file, and looks for
        exact duplicates in the other three v1 sets (§7.1). S5's mechanical checks still run later.

      A rewrite that fails either one isn't accepted. Whether its question may then get a different instruction
      is for the owner to rule.
    - Pass A's inability to label may trigger a rewrite. Pass A's reasoning isn't disclosed to Opus 5.5.
    - A material rewrite gets a new id and provenance, with the exact model identifier and session
      recorded. A meaning-neutral correction keeps its id (O-5).
    - Every question changed before first labelling is complete gets a fresh pass A label against its
      final wording, an S5 reword included.
    - Pass A session allocation follows the applicable owner-approved case rule. A session must not infer or
      change its allocation from this guideline. [Ruled: owner, 2026-12-31]
    - **A replacement question** needs a fresh decision for every document [Approved: owner, 2026-12-29]. It
      counts toward the 40 only once it is accepted and fully labelled. The original doesn't count, and a
      successful rewrite isn't an exclusion.
  - **Drops and the target** [Amended: R-3 A1, 2026-12-23]: a dropped question counts as one of this
    set's 4 exclusions (S10). A material rewrite that produces a usable question isn't an exclusion.
    - The remaining questions may still be labelled. If the set can't have 40 valid questions when first
      labelling is to be declared complete, the work stops and reports. The target isn't lowered, and
      nothing is drafted automatically: additional questions need a separately approved drafting
      procedure.
  - **No replacement or additional question is drafted or inserted automatically,** and this set has no
    reserves. If one is needed, the work stops and reports: a separately approved drafting procedure is
    required.
  - **The set stops** if it can't meet its floor of 10 items labelled `unanswerable`, or if more than 4
    items are excluded, drops included (S10).
  - When the set is complete, the coordinator saves it as
    `content/eval/sets/unanswerable/v1/questions.yaml`.
  - The set file goes under `content/eval/sets/unanswerable/v1/` only at S4, once the owner has authorised it (§2).
- **S5, mechanical checks before the blind copy** [Ruled: R-2 cl.5; README. Baseline: plan S5]:
  - Two kinds of pair are listed for the coordinator's disposition [Amended: R-3 A1, 2026-12-23]:
    - exact duplicates **within this held-out set**: two items of this set whose texts are equal
      once normalised as `compose.bundle.phrase` does;
    - pairs at or above 0.5 token Jaccard on `retrieval.bm25.tokenize` tokens, within the set or
      against calibration.

    The same-gold check doesn't apply: this set has no gold chunks.
  - **The cross-set gate:** `make eval-sets-check ARGS="--at-s5 unanswerable"` [Plan accepted:
    owner, 2026-12-15; Plan A]: the whole check, the cross-set check included, with this set's S5
    gate. The gate fails unless this set's own file,
    `content/eval/sets/unanswerable/v1/questions.yaml`, exists and reads in full under its held-out
    schema (Plan B), and it fails on any exact cross-set duplicate. It runs
    only when the rule below allows, and the coverage line states which files were read.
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
    appends one block to `content/eval/annotation/unanswerable/v1/cross-set-record.txt`. A failing
    run appends nothing, and nothing ever rewrites or truncates the file. A block holds the stage
    (`S5` here, `S10` at S10), the UTC time, this set's file and its SHA-256, the coverage line as
    printed, each compared file with its SHA-256, and `exact cross-set duplicates: 0`. It holds no
    question text, label or item id.
  - **One run per set, stage and file hash** [owner, 2026-12-16]: each S5 and S10 gate is run only once for
    a given file hash. An unchanged file is never rerun at the same stage, so S11's lookup finds
    exactly one matching block.
  - Each disposition is keep, reword (a new item with a new id, under O-5) or drop. A flagged pair is
    never disqualified automatically.
  - **In this set,** a reword is a rewrite of an existing item, not an additional question. A drop is
    handled as at S4 [Amended: R-3 A1, 2026-12-23]. A reword follows S4's rules on material rewrites, the
    owner's approval of its brief included [Approved: owner, 2026-12-29].
  - **An exact duplicate of a calibration question is a different case.** It is not listed for a
    disposition and is never kept: it must be reworded or dropped (§7.1) [Ruled: R-2 cl.5].
  - The tooling for these checks on a labelled file is step X's, now built.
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
- **First labelling complete (L)** [Amended: R-3 A1, 2026-12-23]: the coordinator declares it, and
  records the date and time **L** in IST and UTC, the set file's SHA-256 and the S5 record it rests on.
  Pass A's final output, its evidence file included, is frozen by SHA-256 at the same time. No material
  rewrite is made after L. L starts no clock.
  - **Not before S5's cross-set check has run** across all four final question files [Ruled: owner, 2026-12-31].
    Until then, the coordinator doesn't declare L, and no first commit is made (S7).
- **S6, the blind copy (the coordinator, the same day)** [Ruled: README annotation step 5. Baseline:
  plan S6]:
  - The copy has the labels removed and the order shuffled, with a separate mapping.
  - Only the coordinator sees the mapping.
  - `make eval-sets-blind` writes it (Plan B, §2). The copy shows each item's `language` and `question` under
    a blind id, with `label: null`, and carries the file's `snapshot_ids` mapping in its header as provenance.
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
    owner's explicit decision on how to proceed, S5 included (§8, S5) [Ruled: owner, 2026-12-31]. S6 runs again
    and needs a new Q6 commit, and any pass B work already done is redone in a new session.
  - The O-5 old-to-new links stay in the coordinator's private records, before and after S8, and never go in a
    tracked file [Ruled: owner, 2026-12-31].
- **S8, the blind relabel (pass B)** [Ruled: R-3 A1; D-7. Baseline: plan S8] [Amended: R-3 A1,
  2026-12-23]:
  - **Every** item gets exactly one of `unanswerable` or `answerable`, unless pass B can't label it. Pass B
    never guesses. There is no third label and no null [Ruled: A1-O6, owner, 2026-12-26].
  - **An item pass B can't label** [Ruled: A1-O6, owner, 2026-12-26]: pass B leaves the `label` field out,
    and records the inability and its reason in `evidence-b.yaml`. A missing label without that record is
    invalid. The item counts as a disagreement and stays in S9's denominator. If S9 passes and the omission
    check is complete, the item proceeds to S10 adjudication.
  - Under Plan B (§2), the tool accepts only the exact strings `unanswerable` and `answerable`, or a label
    left out with that record. It refuses any other value, an empty one or a null included: O-4's `[]`
    applies to retrieval relabels only.
  - Pass B records its evidence as pass A did (§6). At least one supporting document makes an item
    `answerable`, even when another document is undecided (D-7).
  - **After S8 and before S9,** the owner commits the mapping, the relabel, `evidence-b.yaml` and the run
    record with pass B's entry added.
- **S9, agreement (the coordinator; arithmetic only)** [Ruled: D-7; Q-2; R-3 cl.1]:
  - **Exact agreement:** exact string equality of the label, over every item.
  - **Pass rule:** only if `100 × agreements ≥ 95 × total`.
  - **The report:**
    - the numerator;
    - the denominator: every item, whichever its label;
    - the percentage: information only, it never decides;
    - PASS or FAIL.
  - Out of n items, at most ⌊n/20⌋ may disagree: 2 at the target of 40.
  - **On FAIL:** the set doesn't count, and the owner rules on the next step. Nothing is relabelled
    to pass. No pass is repeated without the owner's approval [Amended: R-3 A1, 2026-12-23].
  - `make eval-sets-agree` computes it (Plan B, §2).
- **The omission check (an isolated session, after S9 passes)** [Ruled: R-3 A1 cl.5] [Amended: R-3 A1,
  2026-12-23]:
  - It examines, for every item both passes labelled `unanswerable`, every in-scope chunk; for the rest,
    every chunk neither pass selected.
  - Any chunk it finds supportive goes to adjudication. It doesn't change the S9 result.
- **S10, adjudication (two isolated sessions)** [Ruled: R-3 A1 cl.6 to 9; O-7; D-6] [Amended: R-3 A1,
  2026-12-23]:
  - It needs the relabel, the agreement and the omission check to be complete.
  - Each adjudicator independently rules `answerable`, `unanswerable` or `undecided` on the whole question of
    every item it receives, from this guideline and the source text. Neither sees the other's rulings, nor
    which pass proposed what [Ruled: A1-O6, owner, 2026-12-26].
  - Each records a decision for every in-scope document: `supports` with the chunk, the rule and a verbatim
    quote; `no_support` with the reason; or `undecided` with the passage and what can't be settled. At least
    one supporting document makes the ruling `answerable`, even when another is undecided. `unanswerable`
    needs `no_support` for every document. Otherwise the ruling is `undecided` [Ruled: owner, 2026-12-26].
  - Two matching decisive rulings set the label. **Unresolved:** if the rulings differ, or either is
    `undecided`, the item is excluded from v1 and listed with its reason [Ruled: A1-O6, owner, 2026-12-26].
    Only the owner's explicit exception admits it. An item left with no reliable label is excluded too.
  - **The coordinator's order** [Ruled: owner, 2026-12-26; Plan B's implementation plan, §8.6]:
    1. It copies both adjudicators' frozen rulings, unchanged, into `adjudication.yaml` with each outcome.
       That record must pass its check completely before the set file changes.
    2. It copies the first-labelled file to `first-labels.yaml`, applies exactly the derived labels and
       exclusions to the set file, and only now records every ruling in `reports/label-disputes.md`, in a new
       section for this set. These derived changes don't void the blind copy (S7).
    3. The final check must then pass completely. If it doesn't, the work stops for the owner.
  - It then re-runs S5's checks with the cross-set gate at its S10 stage:
    `make eval-sets-check ARGS="--at-s10 unanswerable"` [Plan accepted: owner, 2026-12-15; Plan A]. The
    gate passes and fails as the S5 gate does, and a passing run appends a block with the stage `S10`. It
    runs after each change, and at least once even if adjudication changes nothing, so the file to be
    frozen always has an S10 block. It is never rerun on an unchanged file (S5).
  - **Limits:**
    - at most 4 items of this set may be excluded, for any reason, over the whole workflow: drops before
      L and exclusions here share the same 4. The set can fall to 36 only if nothing was dropped before
      L [Amended: R-3 A1, 2026-12-23];
    - above 4, or below the floor (10 items labelled `unanswerable`), the set isn't frozen, and the
      owner rules on the next step. The target governs the first-labelled set, not the frozen set.
  - **A material rewrite at adjudication** [Approved: owner, 2026-12-15]: a rewrite that O-5 would give a
    new id isn't made in v1. The item is excluded, with the reason in pack §6 and §10, and a rewritten
    version may enter a later set version. O-5 corrections that keep the id are allowed.
  - Agreement is computed before adjudication, and exclusions don't change it.
- **S11, freeze** [Ruled: R-2 cl.8; D-8; D-3; D-9. Baseline: plan S11]. After adjudication, and
  before the set is first scored:
  - **Live verification of the three snapshots** (Docker approval): `make up`, `make kb-verify`, and
    the read-only `catalog.corpus_snapshot` query for the three rows.
    - `make kb-verify-held-out` covers retrieval files only.
    - Step X's optional live per-file snapshot check (`kb-verify-held-out` on this file's
      snapshots) isn't part of Plan B and isn't authorised. Plan B's snapshot check (§2)
      compares the file with the approval record, not with the database.
  - **The hash:** `shasum -a 256` of the set file.
  - **The pack**, `content/eval/evidence-packs/unanswerable-v1.md`:
    - the header, with every field R-2 cl.9 requires, laid out as in TEMPLATE's header table: the
      set (`unanswerable`), the version (`v1`), the files and each file's SHA-256, the three snapshot
      ids, as the file's collection-to-id mapping, equal to the approval record's (§4),
      the item count (the total, and the number labelled `unanswerable`), and the approval (recorded at S12);
    - §6: the drafts hash or hashes, the first-labelled file's hash and the provenance (§9);
    - §6 to §8, for R-3 A1: the sessions and their exact model identifiers, the omission findings, the
      rulings, the exclusions against the limit of 4, the items rewritten or dropped before L,
      and the evidence checks [Amended: R-3 A1, 2026-12-23];
    - §1 and §11: the permitted use and the limitations that R-3 A1 requires;
    - §8: L, the date of pass B, the agreement figures and the attestations;
    - §9 and §10: the dispositions;
    - §9, the cross-set check [Plan accepted: owner, 2026-12-15; Plan A]: two blocks of the
      cross-set record, quoted verbatim, each found by its stage and file hash with
      `make eval-sets-record ARGS="unanswerable <stage> <sha256>"`, which
      prints a block only when exactly one block has that stage and file hash, and otherwise fails,
      saying whether it found none or several [owner, 2026-12-16]:
      - the **first-labelling block**: the `S5` block whose file hash is the first-labelled
        file's hash (recorded in pack §6), written on or before L;
      - the **frozen block**: the `S10` block whose file hash is the frozen file's hash.

      When the two hashes are equal, the stage tells the blocks apart. Coverage is stated as
      recorded: a partial comparison is `incomplete, N of 4`, never called complete. If either lookup
      finds no block or more than one, the freeze stops and the owner rules.
      Duplicate matching blocks stay in the append-only record as written [owner, 2026-12-16]: none is
      deleted or edited, and none is chosen over another.
  - **The registry:** an entry with `approved_on: null` and `snapshot_ids` equal to the file's and
    the approval record's (Plan B, §2), in the same change as the pack. The registry's snapshot check covers
    this set too.
- **The consolidated report** [Ruled: R-3 A1 cl.10] [Amended: R-3 A1, 2026-12-23]: one report covers the
  sets submitted: all four, or the three retrieval sets first while unanswerable stays pending. It gives
  counts and coverage, provenance, agreement, disputes, exclusions, evidence checks, hashes, gate
  results, risks, and a recommendation for each set (approve, reject or request corrections). The
  recommendation is Claude's, not an outside opinion.
- **S12, pack approval (the owner)** [Ruled: R-2 cl.9; R-3 A1 cl.10 and 12. Baseline: plan S12]
  [Amended: R-3 A1, 2026-12-23]:
  - The owner may give one decision covering the packs submitted, and may approve the three retrieval
    packs first. This set stays pending until its own prerequisites and gates are satisfied. **This pack
    still gets its own approval record,** with the date, the frozen set file's SHA-256 and the SHA-256
    of the pack as submitted.
  - `approved_on` is recorded in the pack, the registry and the decision log; then
    `make eval-sets-check` is run.
  - The set counts toward a gate only from this approval, and the approval switches no gate. Its use is
    limited to engineering evaluation until a human audit has been completed.
  - Engineering evaluation doesn't establish release readiness. No release-dependent or production claim
    may rely on this set before an appropriate human audit (README, R-3 A1 cl.12).
- **Sequencing** [Ruled: D-8. Baseline: plan §4]: first labelling for EF-2c.3 (intents) starts only
  after **all four** EF-2c.2 blind relabels (now pass B, S8) are complete, including this set's. A late
  step X therefore delays intents labelling.

## 9. Ids and provenance

### 9.1 Rewritten items [Ruled: O-5 and its clarifications, 2026-12-14]
- **The id stays** for a spelling, punctuation or grammar correction that doesn't change the
  question's meaning.
- **A new neutral id** goes to a rewrite that changes the question's meaning, intent, scope, factual
  premise, answerability or retrieval target.
- **Borderline cases:** the coordinator decides and records each one. When it is uncertain, the item is
  dropped before first labelling is complete, or excluded at adjudication [Amended: R-3 A1, 2026-12-23].
- **When an id is replaced:**
  - the old id is recorded as dropped, with an explicit old-to-new link;
  - both ids are preserved;
  - an id is never reused for a materially different question.
- **Where the links are kept:**
  - in the coordinator's private records outside the repository, before and after S8;
  - never in a tracked file, the run record or the pack [Ruled: owner, 2026-12-31].

### 9.2 Provenance, by item id (pack §6) [Ruled: R-3 cl.5; TEMPLATE §6. Baseline: plan §3]

| Item | Recorded as |
|---|---|
| Id and text equal to the drafts | Drafted by Claude; labelled in two isolated Claude passes; adjudicated by Claude where needed; not verified by a human [Amended: R-3 A1, 2026-12-23] |
| Id in the drafts, text corrected without a change of meaning (O-5: id kept) | Drafted by Claude; rewritten by Claude or the owner, saying which; labels as above |
| Id in no drafts file and linked to no dropped id | Written by the owner |
| Dropped | Listed. An id replaced by a rewrite is recorded privately instead, and isn't named here [Ruled: owner, 2026-12-31] |
| New id linked to a dropped draft id (an O-5 material rewrite) | Drafted by Claude; rewritten by Claude or the owner, saying which; labels as above, by its new id only (UNA-P10) [Approved: owner, 2026-12-15]. The old-to-new link isn't shown [Ruled: owner, 2026-12-31] |

- **One TEMPLATE row, two cases.** A rewritten item's record covers:
  - a correction that doesn't change the question's meaning, where the item keeps its id (O-5);
  - an O-5 material rewrite, where the item receives a new id (UNA-P10).

  In the coordinator's private records, the old-to-new link (§9.1) distinguishes the second case. The pack
  doesn't show it.
- The TEMPLATE rows "model-generated item and label" and "authorship unknown" don't apply to
  held-out items.
- The calibration rows' unknown authorship (Q-1) is stated where the pack names them.
- **Limitation:** items drafted by a model may share blind spots with the models being evaluated
  [Ruled: R-3 cl.5].

## 10. Owner review points
Status on 2026-12-16, updated on 2026-12-23, 2026-12-26 and 2026-12-28. Every point keeps its id.

**Outstanding before a named step**
- **RP9, the live snapshots: satisfied for S4 (S1, 2026-12-20); to be repeated before freeze.**
  - **S1, 2026-12-20: PASS.** `make kb-verify` found 0 problems in the live knowledge base. Qdrant held 45
    chunks from 7 documents for `regulatory-2026-09-29`, 45 from 12 for `product-2026-09-29` and 48 from 9
    for `tax-2026-09-29`. The catalogue had exactly one active row per collection, each with the snapshot id
    D-7 names.
  - S1's live verification is required before S4 [Approved: owner, 2026-12-15], and is repeated before
    freeze. The repeat needs Docker, and so the owner's separate approval.
  - A missing or re-ingested snapshot stops the work: a new snapshot means a new set version, a relabel and
    the owner's ruling [R-2 cl.8].

**Outstanding under R-3 A1** [owner, 2026-12-23]
- **The sessions' models** are ruled (README, R-3 A1 cl.2). That each one can be run, and its exact
  identifier, must be verified before S4.
- **A1-O6, an item pass B can't label: resolved** [Ruled: owner, 2026-12-26]. The label is left out, and
  `evidence-b.yaml` records the inability and its reason (S8). There is no third label and no null, and a
  missing label without that record is invalid. The item counts as a disagreement and stays in the
  agreement denominator.
- **How adjudicated items are decided: resolved** [Ruled: owner, 2026-12-26]. Each adjudicator independently
  rules `answerable`, `unanswerable` or `undecided` on the whole question. Two matching decisive rulings set
  the label. If the rulings differ, or either is `undecided`, the item is excluded within the limit of 4
  (S10).
- **The human audit's design** is deferred by the owner (A1-O3). It doesn't block annotation; it limits
  use (S12).
- **Plan B: done.** Built to its approved plan, reviewed and committed [owner, 2026-12-28] (RP1). Plan D
  doesn't apply to this set [Corrected: owner, 2026-12-23].
- **S4 is still on hold and hasn't been authorised to start.** The README's session isolation, with its dry run,
  is still outstanding, as are the model checks above.
- **How this set's recorded evidence is checked:** by Plan B's own checks (§2). They establish
  structure, traceability and recorded consistency, never that a label is correct. Plan D doesn't cover this
  set.

**Resolved (design) [owner, 2026-12-16], and since built**
- **RP1, step X (before S4).** Resolved as a design on 2026-12-15: Plan B [Plan accepted] (§2, §4
  and §5.2), with the approval record for D-7's snapshots. Built, reviewed and committed [owner, 2026-12-28].
  This meets RP1 only. It doesn't authorise S4.
- **RP10, the cross-set check (before this set's S5).** Resolved as a design on 2026-12-15: Plan A
  [Plan accepted] (§7.1; §8, S5, S10 and S11). Built and committed
  (`c4fa67f`). When it may run is ruled in
  §8, S5 [owner, 2026-12-31]. The coverage is recorded, and the pack states it.

**Deferred**
- **RP2, how `answerable` items are scored:** deferred to EF-2d [Approved: owner, 2026-12-15]. It
  must be decided before pack §1 (intended use) is filled in at S11.
- **RP13, open decisions that affect this set but not its labelling:**
  - R-4 (the Hindi and Hinglish rows);
  - D-14 and EF-2d (the gate switch);
  - every other open decision in decision log §2.

**Resolved on 2026-12-15** [Approved: owner, 2026-12-15]
- **RP3, the floor and label-neutral drafting:** §1. The target is 40; if fewer than 10 items come
  out `unanswerable`, the target is raised and more items are requested by count and coverage only.
- **RP4, the arithmetic below 20 items:** no longer applies. At the target of 40, up to 2 items may
  disagree.
- **RP5, duplicate dispositions before the pack exists:** §8, S5.
- **RP6, adjudication that materially rewrites an item:** §8, S10.
- **RP7, provenance of a linked new id:** §9.2 (UNA-P10).
- **RP8, changing this guideline after approval:** §1.
- **RP11, a year, product or person that no chunk covers:** UNA-P12, now with TAX-P8 and TAX-P9
  final.
- **RP12, UNA-P2 to UNA-P4:** UNA-P2 and UNA-P3 approved; UNA-P4 removed, because UNA-P2 covers it.

## 11. Revisions after approval
The owner approved this guideline on 2026-12-16. A change after approval is recorded here, with its date
and reason (§1).
- **2026-12-23, R-3 amendment 1 (before S4).**
  - **Reason:** the owner decided that Claude performs the annotation of the four EF-2c.2 v1 sets, and
    accepted the reduction in assurance (decision log §2, "R-3 amendment 1").
  - **Changed:** the header, the change rules in §1, the roles, who decides borderline words, duplicates
    and rewrites, what the annotation sessions may use, S4 to S12, and the provenance records. Each is
    marked [Amended: R-3 A1, 2026-12-23]. Plan A is recorded as built.
  - **Review points ruled the same day:** the sessions' models, pass A's evidence and run record in the Q6
    commit, approval in parts, the release limit, and no replacement or additional question drafted
    automatically in this set. Rewriting and dropping under D-7 are unchanged. Material rewrites are
    by Opus 5.5, and drops count toward the set's cumulative limit of 4.
  - **Not changed:** what supports a question, multi-part questions, conflicting chunks, the scope, the
    snapshot, the target of 40, the floor, the coverage plan, the label, the agreement rule and its 95%
    threshold. No question was edited.
- **2026-12-23, the status of Plans B, C and D corrected (before S4).**
  - **Reason:** the owner ruled that Plan D applies only to the three retrieval sets and isn't a prerequisite
    for this set's S4. This guideline had listed it as one.
  - **Changed:** the plan status in the markings, §8's tooling prerequisites and §10.
  - **Not changed:** the annotation rules, what each session records as evidence, the label, the scope, the
    target, the floor, the agreement rule and its 95% threshold. No question was edited.
- **2026-12-23, RP9 and the approval status corrected (before S4).**
  - **Reason:** two statements were out of date. RP9 still read as unchecked, although S1 had passed on
    2026-12-20. The amended text still read as awaiting the owner's review, although the owner had approved
    and committed it (`7f3c722`).
  - **Changed:** the header, the snapshots in §1, S1 in §8, and RP9 in §10.
  - **Not changed:** every other rule and requirement, Plan B's included. No question was edited.
- **2026-12-26, what the evidence pack's §11 must disclose (before S4).**
  - **Reason:** the owner had this guideline brought into line with the README (R-3 A1 clause 11 and "Evidence
    checks") and TEMPLATE §11, which now require two disclosures in the pack.
  - **Added:** S11 already has pack §11 state the limitations that R-3 A1 requires. For this set, it states:
    - **The correlated-error limitation, required in all four EF-2c.2 v1 packs, this set's included.** The
      pack states all of this, with the models and dates as TEMPLATE §11 gives them:
      - the models of pass A and pass B share a release date and a knowledge cutoff. They may therefore make
        the same mistakes, and agreement between them would not reveal those shared errors;
      - this is a plausible risk, not a measured finding;
      - the passes ran in isolated sessions, but using two model families does not make them fully
        independent;
      - the existing isolation and blinding requirements are unchanged by this limitation.
    - **The adjudicator-inference limitation, where the owner's decision 5 (2026-12-25) applies.** The pack
      states it as TEMPLATE §11 words it. Its content is given in the pack only, never in the adjudicators'
      instructions or format, this guideline included. This entry doesn't settle whether decision 5 applies
      to this set.
  - **Not changed:** the annotation rules, what each session records as evidence, session isolation, blinding,
    the label, the scope, the target, the floor, the agreement rule and its 95% threshold. No question was
    edited.
- **2026-12-26, the second disclosure applies to this set (before S4).**
  - **Reason:** the owner ruled on A1-O6 (decision log §2, "A1-O6 resolved"), which the entry above had left
    unsettled for this set.
  - **Changed:** pack §11 must state the adjudicator-inference limitation for this set, in TEMPLATE §11's
    wording for unanswerable. That wording belongs in the evidence pack only, never in the adjudicators'
    instructions or format files, so this guideline doesn't repeat it.
  - **Superseded:** the statements in §8 (S8) and §10 that A1-O6 is deferred. Their text, and S8's rule that every
    item gets a label, still need their own approved change before S4.
  - **Not changed:** every other rule and requirement. No question was edited. Plan B still needs an approved
    implementation plan and the owner's authorisation to build.
- **2026-12-26, missing labels, whole-question rulings and the S10 order (before S4).**
  - **Reason:** the owner approved this set's evidence formats, whole-question rule and own workflow, and these
    wording changes (decision log §2, "Plan B's six decisions").
  - **Changed:**
    - §2 and S8: a label may be left out only with a recorded inability;
    - S8: when such an item proceeds to S10;
    - S10: three rulings on the whole question, what each records, how two rulings set the label or exclude the
      item, and the coordinator's order;
    - §10: A1-O6 and how adjudicated items are decided are resolved, and how the evidence is checked is stated.
  - **Replaces** the "Superseded" line of the entry above: S8 and §10 are now changed.
  - **Not changed:** what supports a question, the scope, the target, the floor, the 95% threshold, the omission
    check and the limit of 4. No question was edited. Building Plan B still needs the owner's authorisation.
- **2026-12-26, two consistency fixes (before S4)** [owner; decision log §2, "Plan B's six decisions"].
  - **Reason:** two lines didn't match R-3 A1 or Plan B's approved status.
  - **The omission check (§8):** "every chunk neither pass quoted" is now "every chunk neither pass selected", as
    in R-3 A1 clause 5.
  - **§10:** Plan B's implementation plan is approved, and building its tooling isn't authorised.
  - **Not changed:** every other rule and requirement. No question was edited.
- **2026-12-26, Plan B's status in §8 (before S4)** [owner; decision log §2, "Plan B's six decisions"].
  - **Reason:** §8's tooling prerequisites still called Plan B approved in principle only.
  - **Changed:** they now say that its implementation plan is approved, that building its tooling isn't authorised,
    and that the build must be completed before S4.
  - **Not changed:** every other rule and requirement. No question was edited.
- **2026-12-28, Plan B's status: built and committed (before S4)** [owner].
  - **Reason:** this guideline still said that Plan B wasn't built or authorised. The owner has confirmed that it
    is built, reviewed and committed.
  - **Changed:** status wording only, in the header, the markings and sources, §1, §2, §4, §5.2, §8 (the tooling
    prerequisites, S4, S5, S6, S9 and S11) and §10 (RP1 included). §2's list of what the earlier tooling couldn't
    do is replaced by what the tools do now.
  - **Not changed:** every rule and requirement. S4 is still on hold and hasn't been authorised to start. The
    earlier entries here are kept as written, so what they say about Plan B was true on their dates. No question
    was edited.
- **2026-12-28, the rewriter's brief, and the checks before a rewrite is accepted (before S4)** [owner].
  - **Reason:** the owner allowed a rewriter one more input, which S4's list of inputs didn't include.
  - **Changed:** §8, S4, "Material rewrites": what a brief holds, what a rewriter never receives, the one
    exception to §7.2's mapping rule, and the fresh U13 review and duplicate check every completed rewrite needs.
    The README's R-3 A1 clause 8 has the same rule.
  - **Not changed:** who may rewrite and until when, the new id and provenance, the fresh pass A label, the ban on
    automatic new questions, the target, the floor and the limit of 4. S4 is still on hold, and no rewrite is
    authorised by this entry. No question was edited.
- **2026-12-29, four rulings on how rules are read and when S8 ends (before S4)** [owner; decision log §2, "four
  IP-19 rulings"].
  - **Reason:** the approved text didn't say what shows that combined chunks cover every possibility, whether
    PROD-P8's named-product limit applies in a set whose label looks at every document, whether a year in a
    title counts as stated, or when S8 ends.
  - **Changed:** §1, "Changing this guideline after approval", point 5; and UNA-P12, which gains the
    combined-chunks rule, the one PROD-P8 clause set aside, and the document-title rule.
  - **Not settled by this entry:**
    - when a question is about one person's policy rather than policies in general;
    - how pass A records an item it can't label. The combined-chunks rule gives pass A no new way to record
      `undecided`;
    - whether a document's opening scope limits its later sections;
    - years stated in questions, relative years, replacement questions, and questions that mix tax and
      non-tax matters;
    - what each role does about an item that breaches TAX-P9;
    - whether L can be withdrawn because of a defect in an item;
    - how sessions receive the text of PROD-P8, TAX-P8 and TAX-P9.
  - **Not changed:** every other rule and requirement. S4 is still on hold. No question was edited.
- **2026-12-29, which questions the combined-chunks rule covers (before S4)** [owner; decision log §2, "IP-19
  decision 1b"].
  - **Reason:** the entry above left open when a question is about one person's policy rather than policies in
    general.
  - **Changed:** UNA-P12's combined-chunks rule gains three points. They settle that item of the entry above.
  - **Not extended:** the rule still covers facts about the policy. It doesn't cover facts about a person merely
    because the person is connected to a policy.
  - **No new route:** an item that can't be classified reliably is rewritten or dropped before first labelling is
    complete, as §5.1 and UNA-P12 already say.
  - **Not settled by this entry:** how a question about a policy not yet bought is treated, and every other point
    the entry above lists as not settled.
  - **Not changed:** every other rule and requirement. S4 is still on hold. No question was edited.
- **2026-12-29, how pass A reports an item it can't label (before S4)** [owner; decision log §2, "IP-4, pass A's
  private report"].
  - **Reason:** §5.1 and S4 had pass A report such an item, but nothing said where or how.
  - **Changed:** §8, S4, "An item pass A can't label": when an item is reported, the private `cannot-label.yaml`,
    who receives it, and how a reported item affects the count. The README has the file's format. This settles
    the point on pass A in the first 2026-12-29 entry above. The header's "Updated since" date is corrected too.
  - **Not changed:** what supports a question, the two labels, the target of 40, the floor of 10, the limit of 4,
    who decides between a rewrite and a drop, the omission check and its stop, and pass B's record of an
    inability. Every other point those entries list as not settled stays open. S4 is still on hold. No question
    was edited.
- **2026-12-29, who approves a rewriter's brief (before S4)** [owner; decision log §2, "IP-14 and CP-6"]. *Reworded
  on 2026-12-31 by the owner's ruling. The decision log keeps the original wording.*
  - **Reason:** the approved text didn't say who drafts and approves a brief.
  - **Changed:** §3, the owner's role; and §8: S4, "Material rewrites", and S5 (a reword follows the same rules).
  - **Policy here, process elsewhere:** the README's R-3 A1 clause 8 has the whole process. Its tools aren't built.
  - **Not settled by this entry:** what happens after a rewrite fails its review; who checks a rewrite against the
    item-writing rules; and what the duplicate check compares before the other sets' files exist.
  - **Not changed:** what a brief may hold, what a rewriter never receives, the checks before a rewrite is accepted,
    the new id, the target of 40, the floor of 10 and the limit of 4. S4 is still on hold, and this entry authorises
    no rewrite, session or merge. No question was edited.
- **2026-12-31, session allocation and private records (before S4)** [owner; decision log §2, "CP-7 approved" and
  "One disclosure rule for all four sets"].
  - **Reason:** the owner ruled that session allocation follows the approved case rules and not this guideline, and
    that old-to-new links, and anything that could confirm one, stay private after S8 as well as before it.
  - **Changed:** §8, S4, the sentence on allocation; §8, S5 and S7, and §9, what stays private; and the wording of
    the entry above. The README's "Files and commits" has the whole rule on what is public. Every earlier statement
    that the links are published after S8 is replaced.
  - **Not changed:** every other rule and requirement. S4 is still on hold, and this entry authorises no rewrite,
    session or merge. No question was edited.
- **2026-12-31, when S5's cross-set check runs (before S4)** [owner; decision log §2, "S5's cross-set check runs last"].
  - **Reason:** the owner ruled that the check runs only when all four sets' final question files are ready. This
    guideline let a set pass S5 while another set had no file.
  - **Changed:** §8, S5 (the gate and the new point on when it runs); §7.1, the check across the four sets; and
    RP10. The README's "Files and commits" has the same rule.
  - **Not changed:** S4, S10, S11 and every other rule. S4 is still on hold. This entry authorises no S5 run,
    rewrite, session, merge or labelling. No question was edited.
- **2026-12-31, when first labelling may be declared complete (before S4)** [owner; decision log §2, "CP-12"].
  - **Reason:** the owner ruled that no set declares first labelling complete, or makes its first commit, until S5's
    cross-set check has run.
  - **Changed:** §8, S5 (what a set may do before the check) and L (the gate). The README's "Files and commits" has the
    whole order.
  - **Not changed:** every other rule. S4 is still on hold. This entry authorises no labelling, S5 run,
    rewrite, correction, session, merge or commit. No question was edited.
- **2026-12-31, S5 doesn't repeat automatically (before S4)** [owner; decision log §2, "S5 repeats" and "CP-12"].
  - **Reason:** the owner ruled that any change after S5 that could affect a checked question file stops for an
    explicit decision. This guideline still had S5 running again after an edit.
  - **Changed:** §8, S5 and S7.
  - **Not changed:** the blind copy is still void after an edit, and S6, the Q6 commit, pass B and what is built on
    it are still repeated. S4 is still on hold. This entry authorises no correction, S5 run, session or commit. No question was
    edited.
