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

> **Gated by step X.** For this set, only S1 to S3 (preparation) are in the accepted scope. First
> labelling (S4) and everything after it wait until step X, the held-out unanswerable schema and
> tooling extension, is **approved for implementation and built** [Ruled: D-7. Baseline: the plan
> acceptance]. Its minimal scope was approved in principle on 2026-12-15, and its design, Plan B,
> was accepted later that day (§2) [Plan accepted]. Building it is not authorised, and approving
> this guideline doesn't authorise it; Plan B must be built before S4 creates or validates this
> set's file. The tooling as built (`960ede2`) **does not support** a held-out unanswerable first
> labelling, blind copy, relabel or agreement (§2).

| Field | Value |
|---|---|
| Set | unanswerable |
| Version | v1 |
| Guideline status | APPROVED by the owner on 2026-12-16. Incorporates the owner's decisions of 2026-12-15 and 2026-12-16. |
| Approved by the owner on | 2026-12-16 |
| Target size (total items, both labels) | **40** [Approved: owner, 2026-12-15]: the intended total number of items in the first-labelled set, whichever their label. Never lowered. Separate floor: at least 10 items labelled `unanswerable` (R-2, D-7); see §1 |
| Drafted by | Claude, 2026-12-14 (R-3 cl.2). Claude is not an annotator. |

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
  and a command named under this marking doesn't exist until its plan is built.
- **[Repository: source]** states a fact about the repository as built (code, schema, data, manifest
  or front matter). It is not an owner ruling.
- **OUTSTANDING** marks an approval or action still needed before a named step. §10 lists
  every review point, resolved or outstanding.

**Sources:**
- decision log §2: R-2, R-3, Q-2, D-5 to D-8 (D-7 above all), O-4 to O-7, D-9, the O-5 clarifications,
  and "EF-2c.2 plan accepted as the planning baseline" (the accepted baseline plan, revision 2,
  2026-12-14);
- `content/eval/evidence-packs/README.md` and `TEMPLATE.md` (owner-approved, `e2c622d`);
- EF TDD §2.4 and §5.2.1;
- `orchestrator/src/surakshasetu/eval/sets.py` and `kb/golden.py` as built (`960ede2`);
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
    is raised (below) and more items are requested by count and coverage only.
  - **First labelling can't be declared complete while the set is below its approved target**
    [Directed: owner, 2026-12-14].
  - **Once approved, the target is not lowered** [Baseline: plan S2. Directed: owner, 2026-12-14].
    D-5 itself doesn't state this rule.
  - **Raising it** is allowed before first labelling is complete, with a dated reason and updated
    coverage counts (§7.2) recorded in this guideline [Directed: owner, 2026-12-14].
  - **D-8 and R-2 cl.8 still govern later changes.** Once first labelling has begun, an addition or
    edit follows D-8, including restarting the 14-day clock where D-8 requires it [Ruled: D-8.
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
  2. **From S4 to L:** the same, and the owner rechecks every item already labelled before
     declaring first labelling complete.
  3. **From L to S8 (the wait):** no change. If one is unavoidable, the set restarts: the guideline
     is changed, every item is rechecked, and a new L is set (D-8).
  4. **After S8:** v1 isn't changed. The change applies to the next set version (R-2 cl.8), so the
     first labels and the relabel rest on one guideline.
- **Snapshots:** exactly `regulatory-2026-09-29`, `product-2026-09-29` and `tax-2026-09-29`. None may
  be substituted without a separate owner ruling [Ruled: D-7].
  - The ids were checked read-only against the review manifest, the calibration files and
    `content/kb/thresholds.yaml`.
  - They were **not** checked against the live `catalog.corpus_snapshot` [Repository: D-7's decision-log entry]. See
    RP9.
- **Set file:** `content/eval/sets/unanswerable/v1/questions.yaml`, **only after step X** [Baseline:
  plan §2].
  - Nothing may be saved there before then. Every file in `content/eval/sets/` must be labelled and
    schema-valid [Ruled: D-4, as corrected in EF-2c.1], and today's unanswerable schema has no `label`
    field.
- **Annotation files,** in `content/eval/annotation/unanswerable/v1/` [Ruled: D-6, O-6a]:
  - `guideline.md`;
  - `drafts.yaml` (more drafts in `drafts-2.yaml`, `drafts-3.yaml`, …);
  - `blind-copy.yaml`, `mapping.yaml`, `relabel.yaml` and `agreement.txt`. Today's tooling can't
    produce the last four for this set (§2).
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
As built (`960ede2`), the tooling:
- loads an unanswerable file only through the calibration schema (`UnanswerableSet`,
  `extra="forbid"`, no `label`). A labelled held-out file therefore fails `make eval-sets-check` and
  `check-py`'s check of the working tree;
- makes `make eval-sets-dups` load through the same schema, so it can't read a labelled file either;
- has `make eval-sets-blind` refuse unanswerable ("waits on D-7");
- has `make eval-sets-agree` refuse unanswerable;
- checks registry snapshots for retrieval sets only;
- has `make kb-verify-held-out` check retrieval files only.

So S4 to S12 below set out the **approved rules only**. None of them can be carried out for this set
until step X is approved for implementation and built.

**Step X's minimal scope, approved in principle** [Approved: owner, 2026-12-15]:
- a held-out schema with `snapshot_ids` and `label`;
- a blind copy showing only each item's language and question;
- a relabel that accepts exactly the two labels;
- exact-label agreement over every item;
- the registry's snapshot check for this set.

**Plan B, step X's design** [Plan accepted: owner, 2026-12-15]. Building it is not authorised: it is
built only with the owner's separate authorisation, after Plans A and C, and **before S4** creates
or validates this set's file. Plan B adds:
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
- **The relabel and agreement:** exactly `unanswerable` or `answerable` for every item; exact-label
  agreement over every item, with the Q-2 pass rule.

## 3. Roles [Ruled: R-3; D-6. Baseline: plan §4]
- **The owner is the annotator of record.** The owner:
  - approves this guideline and sets the target size;
  - may write items, and may rewrite or drop drafted ones;
  - assigns every first label;
  - records every duplicate disposition;
  - decides every borderline O-5 case;
  - declares first labelling complete, with the date;
  - does the blind relabel;
  - adjudicates every disagreement and dispute, and records each ruling;
  - rules on the next step if agreement fails;
  - approves the evidence pack;
  - makes every commit.
- **Claude:**
  - drafted this guideline;
  - after approval, drafts unlabelled questions (S3);
  - runs the mechanical checks;
  - prepares the blind copy;
  - runs the agreement arithmetic.

  The last three need step X for this set.
- **Claude never:**
  - proposes or assigns a label;
  - adjudicates or relabels;
  - counts as an annotator;
  - decides a borderline O-5 case;
  - opens or shows the mapping;
  - puts labels in chat;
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
  approved on 2026-12-13. Plan B creates it; it doesn't exist yet.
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
- **An item the owner can't classify** is rewritten or dropped before first labelling is complete.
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
- The set file, `content/eval/sets/unanswerable/v1/questions.yaml`, has (Plan B; not built yet):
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
    material rewrite gets a new id) and D-8, including restarting the clock where D-8 requires it.
  - **Indian English is English** [Approved: owner, 2026-12-15]. An item is English when its words
    are English, including Indian numbering words (lakh, crore), Indian spellings, and recognised
    Indian-English terms: the English names, terms and abbreviations of Indian law, tax, insurance
    and public bodies or documents (for example HUF, PAN, ITR, Aadhaar, NRI, IRDAI, CBDT,
    assessment year).
  - **Code-switching is not English** [Approved: owner, 2026-12-15]. Untranslated Hindi or other
    Indian-language words, in any script, make an item non-English, and the first rule above
    applies.
  - **Borderline words** are the owner's decision. Claude doesn't decide them.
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
  - A general statement supports an answer only where its wording covers the person or case asked
    about.
  - If a fact needed to classify the item is missing from the question and the item can't be
    classified reliably, it is rewritten or dropped before first labelling is complete [Ruled: D-7,
    for an item that can't be classified].
  - A person's stated circumstances don't by themselves make an item `answerable` or
    `unanswerable`. The label comes only from D-7 applied to the pinned evidence, by the owner.

## 6. How to decide
- **What the owner may use** [Baseline: plan S2, S8]:
  - this guideline;
  - the §4 documents in `content/seed/kb/regulatory/`, `content/seed/kb/product/` and
    `content/seed/kb/tax/`;
  - `make kb-chunks`, which prints every approved chunk id with its breadcrumb.
- **About `make kb-chunks`:** it is a labelling aid that reads the current sources through the
  review gate. `content/seed/kb` hasn't changed since Step 11, so the sources are expected to match
  the snapshots.
- **The label is binary:** it records no chunk ids [Ruled: D-7].
- **Not allowed before freezing** [Ruled: R-2 cl.7]:
  - running an item through retrieval, a Qdrant search or a model;
  - `make eval`, `eval-retrieval`, `calibrate-retrieval` or `eval-live`;
  - choosing, keeping or rewording an item because of its score.

  Retrieval abstention is what this set measures, so the label must come from the corpus alone.
- **During the blind relabel,** the owner uses only this guideline, the corpus and `make kb-chunks`
  [Baseline: plan S8].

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
  - When an exact duplicate is found, the owner decides which set keeps it; in the other set it is
    reworded (a new id, O-5) or dropped. Claude never chooses. A change to a set in its wait follows
    D-8.
  - The check shows only set names, file paths and item ids: never question text, a label or gold
    evidence.
  - **The check** [Plan accepted: owner, 2026-12-15; Plan A]: part of `make eval-sets-check`. It
    compares every v1 set file of the four sets with every file of the other three. Any exact
    duplicate fails the check, even when some sets have no file yet. Every run states its coverage:
    `complete, 4 of 4` only when all four `v1/questions.yaml` files were read, otherwise
    `incomplete, N of 4`, naming each file not compared and why (missing or unreadable). A set file
    that doesn't exist yet doesn't fail the check. The S5 and S10 gates and their record are in §8
    (S5, S10 and S11). Building Plan A is outstanding (RP10).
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
- **Achieved counts:** the owner records each row's achieved count as a total, outside the
  repository until S8. Pack §2 and §11 disclose them, with every shortfall.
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
- **Plan A** (the cross-set gate and its record): before this set's S5 (RP10).
- **Plan B** (step X): before S4 creates or validates this set's file (RP1).
- **Plan C** (O-4's empty relabel): not used by this set, whose relabel has no `[]`; it is built
  before Plan B.
- **S1**, with the owner's separate Docker approval: before S4 (RP9).

- **S3, drafting (Claude, after approval). In scope now.**
  - Claude writes `drafts.yaml` from this guideline (§7).
  - Its SHA-256 is recorded later, in pack §6 [Baseline: plan S3].

**S4 to S12: blocked until step X, Plan B, is separately authorised and built (§2).** The rules
below are the approved ones. The commands that would carry them out don't support this set today.

- **S4, first labelling (the owner only)** [Ruled: R-3 cl.1; O-6b; D-6; D-7]:
  - The owner labels in a working copy kept **outside the repository**, by §5 and §6, and may
    rewrite, drop or add items. O-5 applies (§9).
  - The set file goes under `content/eval/sets/unanswerable/v1/` only once Plan B (step X) is built:
    Plan B must be built before S4 creates or validates the set file (§2).
- **S5, mechanical checks before the clock starts** [Ruled: R-2 cl.5; README. Baseline: plan S5]:
  - Two kinds of pair are listed for the owner's disposition:
    - exact duplicates **within this held-out set**: two items of this set whose texts are equal
      once normalised as `compose.bundle.phrase` does;
    - pairs at or above 0.5 token Jaccard on `retrieval.bm25.tokenize` tokens, within the set or
      against calibration.

    The same-gold check doesn't apply: this set has no gold chunks.
  - **The cross-set gate:** `make eval-sets-check ARGS="--at-s5 unanswerable"` [Plan accepted:
    owner, 2026-12-15; Plan A]: the whole check, the cross-set check included, with this set's S5
    gate. The gate fails unless this set's own file,
    `content/eval/sets/unanswerable/v1/questions.yaml`, exists and reads in full under its held-out
    schema (Plan B), and it fails on any exact cross-set duplicate. Incomplete coverage of sets that
    have no file yet is allowed, and the coverage line states it.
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
  - **An exact duplicate of a calibration question is a different case.** It is not listed for a
    disposition and is never kept: it must be reworded or dropped (§7.1) [Ruled: R-2 cl.5].
  - The tooling for these checks on a labelled file is step X's.
  - Each change is re-checked, and the last change is the set's **last first label**.
  - **Where dispositions are kept before the pack exists** [Approved: owner, 2026-12-15]:
    - S5 dispositions go in the owner's external working notes, beside the O-5 links, never in a
      tracked file before S8.
    - Claude shows the duplicate-check output in the session only, and writes it to no file. The
      owner doesn't revisit it during the wait.
    - **The one exception** [Plan accepted: owner, 2026-12-15; Plan A]: the cross-set record (S5,
      above). Its blocks are written only by a passing gate run, so they list no pair, and they hold
      the stage, the coverage line, file paths and hashes: never question text, a label or an item
      id. A failing run's output, which names the duplicate's item ids, stays in the session like
      every other check output.
    - Between S8 and S11 the owner transfers them into pack §9 and §10. Dispositions made at S10,
      after the relabel, go straight into the pack draft.
- **The clock** [Ruled: D-8]: the owner declares first labelling complete, with the date **L**. That
  starts the 14-day clock.
- **S6, the blind copy (Claude, the same day)** [Ruled: README annotation step 5. Baseline: plan S6]:
  - The copy has the labels removed and the order shuffled, with a separate mapping.
  - Only the item count and the seed reach the owner.
  - Today `make eval-sets-blind` refuses this set. Under Plan B (§2) the copy shows each item's
    `language` and `question` under a blind id, with `label: null`, and carries the file's
    `snapshot_ids` mapping in its header as provenance.
- **S7, the wait: at least 14 days** [Ruled: R-3 cl.1; D-8; O-5 clarifications; O-6c]:
  - Any edit or addition restarts the clock.
  - **The owner doesn't inspect** the set file, the mapping, any diff or log of them, the
    drafts-to-set comparison, or this set's dispute entries (there are none before S10; O-7).
  - **Claude doesn't** open the mapping or put labels in chat.
  - `mapping.yaml` is committed after S8 and before S9, never during the wait.
  - The O-5 old-to-new links stay in the owner's external notes, never in a tracked file.
  - Only preparation happens during the wait (D-8, option B).
- **S8, the blind relabel (the owner, on or after L + 14 days)** [Ruled: R-3 cl.1; D-7; D-8.
  Baseline: plan S8]:
  - **Every** item gets exactly one of `unanswerable` or `answerable`.
  - The owner uses only this guideline, the corpus and `make kb-chunks`.
  - Under Plan B (§2), the tool accepts only the exact strings `unanswerable` and `answerable`, for
    every item, and refuses any other value, an empty one included: O-4's `[]` applies to retrieval
    relabels only.
- **S9, agreement (Claude; arithmetic only)** [Ruled: D-7; Q-2; R-3 cl.1]:
  - **Exact agreement:** exact string equality of the label, over every item.
  - **Pass rule:** only if `100 × agreements ≥ 95 × total`.
  - **The report:**
    - the numerator;
    - the denominator: every item, whichever its label;
    - the percentage: information only, it never decides;
    - PASS or FAIL.
  - Out of n items, at most ⌊n/20⌋ may disagree: 2 at the target of 40.
  - **On FAIL:** the set doesn't count, and the owner rules on the next step. Nothing is relabelled
    to pass.
  - Today `make eval-sets-agree` refuses this set; Plan B adds it (§2).
- **S10, adjudication (the owner)** [Ruled: R-3 cl.1; D-8; O-7; D-6]:
  - It needs the relabel and the agreement to be complete.
  - The owner settles every disagreement and dispute, and records each ruling in
    `reports/label-disputes.md`, in a new section for this set. Rulings are recorded only at this
    point.
  - The owner updates the set file, and Claude re-runs the checks, with the cross-set gate at its
    S10 stage: `make eval-sets-check ARGS="--at-s10 unanswerable"` [Plan accepted: owner,
    2026-12-15; Plan A]. It passes and fails as the S5 gate does, and a passing run appends a block
    with the stage `S10`. It runs after each change, and at least once even if adjudication changes
    nothing, so the file to be frozen always has an S10 block.
    It is never rerun on an unchanged file (S5).
  - **A material rewrite at adjudication** [Approved: owner, 2026-12-15]:
    - At S10 the owner may change any label, and make O-5 corrections that keep the id.
    - A rewrite that O-5 would give a new id isn't made in v1. The item is dropped, with the reason
      in pack §6 and §10, and a rewritten version may enter a later set version.
    - Agreement is computed before adjudication, and drops don't change it.
    - If drops or label changes leave the set below its floor (10 items labelled `unanswerable`), it isn't frozen, and
      the owner rules on the next step. The target governs the first-labelled set, not the frozen
      set.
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
    - §8: L, the relabel date, the agreement figures and the attestations;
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
    the approval record's (Plan B, §2), in the same change as the pack. Today the registry checks
    snapshots for retrieval sets only; Plan B extends the check to this set.
- **S12, pack approval (the owner)** [Ruled: R-2 cl.9]:
  - `approved_on` is recorded in the pack, the registry and the decision log.
  - The set counts toward a gate only from then, and the approval switches no gate.
- **Sequencing** [Ruled: D-8. Baseline: plan §4]: first labelling for EF-2c.3 (intents) starts only
  after **all four** EF-2c.2 blind relabels are complete, including this set's. A late step X
  therefore delays intents labelling.

## 9. Ids and provenance

### 9.1 Rewritten items [Ruled: O-5 and its clarifications, 2026-12-14]
- **The id stays** for a spelling, punctuation or grammar correction that doesn't change the
  question's meaning.
- **A new neutral id** goes to a rewrite that changes the question's meaning, intent, scope, factual
  premise, answerability or retrieval target.
- **Borderline cases:** the owner decides each one explicitly. Claude doesn't.
- **When an id is replaced:**
  - the old id is recorded as dropped, with an explicit old-to-new link;
  - both ids are preserved;
  - an id is never reused for a materially different question.
- **Where the links are kept:**
  - during the wait, in the owner's external working notes, never in a tracked file, and never
    exposed;
  - after S8 and before freeze, in the pack's §6.

### 9.2 Provenance, by item id (pack §6) [Ruled: R-3 cl.5; TEMPLATE §6. Baseline: plan §3]

| Item | Recorded as |
|---|---|
| Id and text equal to the drafts | Drafted by Claude, labelled by the owner |
| Id in the drafts, text corrected without a change of meaning (O-5: id kept) | Drafted by Claude, rewritten by the owner |
| Id in no drafts file and linked to no dropped id | Written by the owner |
| Dropped | Listed, with its link if replaced |
| New id linked to a dropped draft id (an O-5 material rewrite) | Drafted by Claude, rewritten by the owner, with the old-to-new link shown (UNA-P10) [Approved: owner, 2026-12-15] |

- **One TEMPLATE row, two cases.** The row "Drafted by Claude, rewritten by the owner" covers:
  - a correction that doesn't change the question's meaning, where the item keeps its id (O-5);
  - an O-5 material rewrite, where the item receives a new id (UNA-P10).

  The old-to-new link (§9.1) distinguishes the second case.
- The TEMPLATE rows "model-generated item and label" and "authorship unknown" don't apply to
  held-out items.
- The calibration rows' unknown authorship (Q-1) is stated where the pack names them.
- **Limitation:** items drafted by a model may share blind spots with the models being evaluated
  [Ruled: R-3 cl.5].

## 10. Owner review points
Status on 2026-12-16. Every point keeps its id.

**Outstanding before a named step**
- **RP9, the live snapshots (before S4).** The three snapshot ids haven't been checked against
  `catalog.corpus_snapshot`. S1's live verification is required before S4 [Approved: owner,
  2026-12-15], and is repeated before freeze. S1 needs Docker, which is not authorised: it needs the
  owner's separate approval. A missing or re-ingested snapshot stops the work: a new snapshot means
  a new set version, a relabel and the owner's ruling [R-2 cl.8].

**Resolved (design); implementation outstanding** [owner, 2026-12-16]
- **RP1, step X (before S4).** Resolved as a design on 2026-12-15: Plan B [Plan accepted] (§2, §4
  and §5.2), with the approval record for D-7's snapshots. Outstanding: building it, which needs the
  owner's separate authorisation (after Plans A and C) and must be done before S4 creates or
  validates this set's file. Until then, S4 to S12 can't run for this set.
- **RP10, the cross-set check (before this set's S5).** Resolved as a design on 2026-12-15: Plan A
  [Plan accepted] (§7.1; §8, S5, S10 and S11). Outstanding: building it, which needs the owner's
  separate authorisation and must be done before this set's S5. Incomplete coverage of sets that
  have no file yet doesn't block this set's S5: the coverage is recorded, and the pack states it.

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
None. The owner approved this guideline on 2026-12-16; a change after approval is recorded here, with its date
and reason (§1).
