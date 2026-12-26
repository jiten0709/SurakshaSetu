# One entry point for local work and CI. Placeholder targets are filled in by later steps.
COMPOSE := docker compose -f infra/compose.yaml --profile core
PYTEST_MARKERS := not stack and not golden and not redteam and not live and not db
PLACEHOLDERS :=
SPEC := contracts/openapi/domain-services.v1.yaml
CONV_SPEC := contracts/openapi/conversation-api.v1.yaml
MODELS := src/surakshasetu/domain/models.py

# Host-side database steps use the same passwords as compose: infra/.env when present, otherwise
# the dummy defaults from infra/.env.example.
-include infra/.env
POSTGRES_PASSWORD ?= surakshasetu-dev
APP_RW_PASSWORD ?= surakshasetu-dev-app-rw
KEYVAULT_RW_PASSWORD ?= surakshasetu-dev-keyvault-rw
CATALOG_LOADER_PASSWORD ?= surakshasetu-dev-catalog-loader
ERASURE_RW_PASSWORD ?= surakshasetu-dev-erasure-rw
COMPLIANCE_RO_PASSWORD ?= surakshasetu-dev-compliance-ro
DOMAIN_TOKEN ?= surakshasetu-dev-domain-token
DOMAIN_INTERNAL_TOKEN ?= surakshasetu-dev-domain-internal-token
MINIO_ROOT_USER ?= surakshasetu
MINIO_ROOT_PASSWORD ?= surakshasetu-dev-minio
OMNIROUTE_INITIAL_PASSWORD ?= surakshasetu-dev-omniroute
DATABASES := surakshasetu surakshasetu_test
# The knowledge base's corpus snapshots live in the dev database; retrieval reads them as app_rw.
PG_DSN_KB := postgresql://app_rw:$(APP_RW_PASSWORD)@127.0.0.1:5432/surakshasetu
MINIO_ENV := SS_MINIO_ACCESS_KEY="$(MINIO_ROOT_USER)" SS_MINIO_SECRET_KEY="$(MINIO_ROOT_PASSWORD)"
# domain-services' tokens as compose starts it (infra/.env, else the dummy defaults).
DOMAIN_ENV := SS_DOMAIN_TOKEN="$(DOMAIN_TOKEN)" SS_DOMAIN_INTERNAL_TOKEN="$(DOMAIN_INTERNAL_TOKEN)"
# What the db- and stack-marked tests connect with (tests/conftest.py).
TEST_ENV := SS_TEST_PG_DSN_ADMIN="postgresql://postgres:$(POSTGRES_PASSWORD)@127.0.0.1:5432/surakshasetu_test" \
	SS_TEST_PG_DSN_KEYVAULT="postgresql://keyvault_rw:$(KEYVAULT_RW_PASSWORD)@127.0.0.1:5432/surakshasetu_test" \
	SS_TEST_PG_DSN_CATALOG_LOADER="postgresql://catalog_loader:$(CATALOG_LOADER_PASSWORD)@127.0.0.1:5432/surakshasetu_test" \
	SS_TEST_PG_DSN_KB="$(PG_DSN_KB)" \
	SS_TEST_PG_DSN_APP="postgresql://app_rw:$(APP_RW_PASSWORD)@127.0.0.1:5432/surakshasetu_test" \
	SS_TEST_PG_DSN_ERASURE="postgresql://erasure_rw:$(ERASURE_RW_PASSWORD)@127.0.0.1:5432/surakshasetu_test" \
	$(MINIO_ENV) $(DOMAIN_ENV)

.PHONY: up down logs check check-py check-java check-stubs check-db check-stack check-contracts \
	db-migrate seed-catalog contracts contracts-lint contract-test verify-audit gateway-up \
	gateway-verify kb-ingest kb-verify kb-chunks check-ingest calibrate-retrieval eval-retrieval \
	bakeoff-embed bakeoff-rerank test-invariants eval eval-live seed-eval e2e-scripted \
	eval-sets-check eval-sets-record eval-sets-blind eval-sets-agree eval-sets-dups eval-sets-evidence \
	eval-sets-unanswerable kb-verify-held-out \
	timers-once serve local-setup verify-release-gate dossier app-up start ui-deps ui ui-types ui-check \
	ui-e2e gateway-live-up gateway-live-verify gateway-live-down check-gateway-live \
	eval-live-self-hosted $(PLACEHOLDERS)

# Postgres first, then the migrations, so domain-services finds its domain_rw role on a fresh
# volume. `up --wait` treats an exited one-shot as a failure, so the one-shots run on their own.
up:
	$(COMPOSE) up -d --wait postgres
	@$(MAKE) --no-print-directory db-migrate
	$(COMPOSE) up -d --build --wait --scale minio-init=0 --scale flyway=0
	$(COMPOSE) run --rm minio-init

down:
	$(COMPOSE) --profile gateway --profile app --profile gateway-live down

# Step 25: the orchestrator image in compose (profile app): the Conversation API on 127.0.0.1:8000
# (the port `make serve` uses, so run one of the two) and the `scheduler` running the inactivity
# timers. Since 2026-10-23 it also starts `ui`, the chat UI's Vite dev server on 127.0.0.1:5173 (the
# port `make ui` uses: run one of the two). Needs `make up`, and `make gateway-up` for GET /readyz
# to answer 200. The first start of `ui` runs `npm ci` in its own volume (about a minute).
app-up:
	$(COMPOSE) --profile app up -d --build --wait orchestrator scheduler ui

# One command from any machine state to the running demo (API, timers, UI): each stage runs only
# when its probe finds it missing, so a set-up machine starts in seconds. The probes read the
# services themselves (the volumes, not stamp files, hold the state). No tests: local-setup is the
# proof (TDD §7.5).
start:
	@$(MAKE) --no-print-directory up
	@$(MAKE) --no-print-directory gateway-verify >/dev/null 2>&1 \
		|| $(MAKE) --no-print-directory gateway-up
	@$(MAKE) --no-print-directory kb-verify >/dev/null 2>&1 \
		|| { $(MAKE) --no-print-directory seed-catalog && $(MAKE) --no-print-directory kb-ingest \
			&& $(MAKE) --no-print-directory kb-verify; }
	@$(MAKE) --no-print-directory app-up

# SurakshaSetu's hardened OmniRoute (profile gateway, 127.0.0.1:20130), in front of the stubs for
# the chat routes: start it, then apply infra/omniroute/seed.json and read every value back.
# Idempotent. Separate from `up`, which never needs it.
SEED := cd orchestrator && OMNIROUTE_INITIAL_PASSWORD="$(OMNIROUTE_INITIAL_PASSWORD)" \
	SS_LOG_FORMAT=text uv run --locked python scripts/omniroute_seed.py
gateway-up:
	$(COMPOSE) --profile gateway up -d --build --wait omniroute
	@$(SEED) apply

# Exit 1 if any seeded value has drifted (every drift is logged).
gateway-verify:
	@$(SEED) verify

# The live configuration's gateway (Step 1.5b, design E, D-1): omniroute-live (profile gateway-live,
# 127.0.0.1:20131), seeded with seed.json + seed.live.json merged in memory. Isolation from the stub
# gateway (omniroute, :20130, volume omniroute-data):
# - every docker command here is `docker compose ... <command> omniroute-live`, and `up` passes
#   --no-deps, so no other container is started, recreated, stopped or removed;
# - nothing here passes -v or names a volume: omniroute-live has none, so removing its container
#   discards the live database and nothing else;
# - the seed script writes to :20131 only with --live, and refuses :20131 without it.
# A failed `ps` is never read as "no container". The targets that start omniroute-live remove it
# again after a failure or an interruption (best effort against repeated signals: see
# HARDENING.md, "Live instance"). Needs `make up`.
LIVE_URL := http://127.0.0.1:20131/v1
LIVE_ENV := SS_GATEWAY_BASE_URL=$(LIVE_URL) OMNIROUTE_INITIAL_PASSWORD="$(OMNIROUTE_INITIAL_PASSWORD)"
LIVE_SEED := cd orchestrator && $(LIVE_ENV) SS_LOG_FORMAT=text \
	uv run --locked python scripts/omniroute_seed.py
LIVE_COMPOSE := $(COMPOSE) --profile gateway-live
LIVE_UP := $(LIVE_COMPOSE) up -d --no-deps --force-recreate --wait omniroute-live
LIVE_DOWN := $(MAKE) --no-print-directory -C "$(CURDIR)" gateway-live-down

# Recreate omniroute-live empty and seed it; after a failure (apply --live refuses the overlay's
# __UNSET__ model until C5 sets one) or an interruption, remove it again.
gateway-live-up:
	@sig=; rc=0; trap 'sig=130' INT; trap 'sig=143' TERM; \
	$(LIVE_UP) || rc=$$?; \
	if [ "$$rc" -eq 0 ] && [ -z "$$sig" ]; then ($(LIVE_SEED) apply --live) || rc=$$?; fi; \
	if [ -n "$$sig" ] || [ "$$rc" -ne 0 ]; then \
		trap '' INT TERM; \
		$(LIVE_DOWN) || echo "gateway-live-up: removing omniroute-live failed; run make gateway-live-down" >&2; \
	fi; \
	exit $${sig:-$$rc}

# Read every seeded value back from omniroute-live (exit 1 on any drift).
gateway-live-verify:
	@$(LIVE_SEED) verify --live

# Save omniroute-live's log (to $LIVE_LOG when set: eval-live-self-hosted's exact path; else a
# timestamped name), then stop and remove its container (no -v). Nothing to do when it doesn't
# exist; a listing that fails stops the target before anything is removed. Removal is then
# confirmed by a second, checked listing.
gateway-live-down:
	@ids=$$($(LIVE_COMPOSE) ps --all --quiet omniroute-live) \
		|| { echo "gateway-live-down: listing omniroute-live failed; nothing removed" >&2; exit 1; }; \
	if [ -n "$$ids" ]; then \
		mkdir -p orchestrator/.cache; \
		log="$${LIVE_LOG:-orchestrator/.cache/live-gateway-$$(date -u +%Y%m%dT%H%M%SZ).log}"; \
		$(LIVE_COMPOSE) logs --no-color --timestamps omniroute-live > "$$log" 2>&1 \
			|| echo "gateway-live-down: saving the log failed; removing omniroute-live anyway" >&2; \
		$(LIVE_COMPOSE) rm --stop --force omniroute-live \
			|| echo "gateway-live-down: rm --stop --force omniroute-live failed" >&2; \
	fi; \
	left=$$($(LIVE_COMPOSE) ps --all --quiet omniroute-live) \
		|| { echo "gateway-live-down: listing omniroute-live failed; removal not confirmed" >&2; exit 1; }; \
	[ -z "$$left" ] || { echo "gateway-live-down: omniroute-live is still there" >&2; exit 1; }

# Start omniroute-live alone, run its stack test (which seeds it with a placeholder model), then
# remove it whatever happened. The recipe exits with the test's status (130 or 143 if interrupted),
# or 1 when only the removal failed.
check-gateway-live:
	@sig=; rc=0; trap 'sig=130' INT; trap 'sig=143' TERM; \
	$(LIVE_UP) || rc=$$?; \
	if [ "$$rc" -eq 0 ] && [ -z "$$sig" ]; then \
		(cd orchestrator && $(LIVE_ENV) uv run --locked pytest -m stack \
			tests/stack/test_gateway_live_stack.py) || rc=$$?; \
	fi; \
	trap '' INT TERM; \
	$(LIVE_DOWN) || { echo "check-gateway-live: removing omniroute-live failed; run make gateway-live-down" >&2; [ "$$rc" -ne 0 ] || rc=1; }; \
	exit $${sig:-$$rc}

logs:
	$(COMPOSE) logs -f

check: check-py check-java check-stubs

check-py: check-contracts
	cd orchestrator && uv run --locked ruff check && uv run --locked ruff format --check \
		&& uv run --locked mypy src/surakshasetu && uv run --locked pytest -m "$(PYTEST_MARKERS)"

contracts-lint:
	cd orchestrator && uv run --locked openapi-spec-validator ../$(SPEC)

# Regenerate the committed Python models; options live in orchestrator/pyproject.toml. The Java
# side regenerates on every Maven build, so only Python needs this.
contracts: contracts-lint
	cd orchestrator && uv run --locked datamodel-codegen --output $(MODELS)

# Drift check: lint the Conversation API spec (Step 26; hand-written, nothing is generated from
# it here), then regenerate the domain models to a temp file and diff them against the committed
# ones. Generating to stdout keeps ruff on orchestrator's config wherever the temp file lives.
check-contracts: contracts-lint
	cd orchestrator && uv run --locked openapi-spec-validator ../$(CONV_SPEC)
	@cd orchestrator && tmp=$$(mktemp) && trap 'rm -f "$$tmp"' EXIT \
		&& uv run --locked datamodel-codegen > "$$tmp" && diff -u $(MODELS) "$$tmp" \
		|| { echo "check-contracts: $(MODELS) differs from $(SPEC); run make contracts" >&2; exit 1; }

check-java:
	cd domain-services && ./mvnw -B verify

# Step 15: the Hypothesis properties and row tables of the pure transition function. Unmarked, so
# check-py runs them too; this target runs only them.
test-invariants:
	cd orchestrator && uv run --locked pytest tests/property

check-stubs:
	cd tools/stubs && uv run --locked ruff check && uv run --locked ruff format --check \
		&& uv run --locked pytest

# Flyway per database, then the LangGraph checkpointer creates its tables in langgraph as app_rw.
# Silent (@) so passwords from infra/.env never reach the terminal.
db-migrate:
	@for db in $(DATABASES); do \
		echo "db-migrate: $$db"; \
		$(COMPOSE) run --rm -e FLYWAY_URL=jdbc:postgresql://postgres:5432/$$db flyway migrate \
			|| exit 1; \
		(cd orchestrator && SS_PG_DSN_APP="postgresql://app_rw:$(APP_RW_PASSWORD)@127.0.0.1:5432/$$db" \
			uv run --locked python -m surakshasetu.graph.checkpointer_setup) || exit 1; \
	done

# Load content/seed (catalog, disclosure registry, notices, reference masters) into surakshasetu
# with the service's own code (profile catalog-sync), then exit. Idempotent; needs `make up`.
seed-catalog:
	$(COMPOSE) run --rm --build -e SPRING_PROFILES_ACTIVE=catalog-sync domain-services

# Knowledge base (Step 11), with the ingest dependency group (docling, dagster, qdrant-client; torch
# comes with docling), which check-py and CI's python job never install. kb-ingest runs the Dagster
# assets over content/seed/kb into Qdrant and catalog.corpus_snapshot (as catalog_loader);
# idempotent per snapshot id. kb-verify checks the result and the golden sets. kb-chunks lists the
# approved chunk ids, for relabelling golden sets deliberately. All need `make up`, except kb-chunks,
# which is offline. With ARGS, kb-chunks exports one collection's chunks with their text to a new file
# outside the repository, and prints only counts and hashes (Plan D):
#   make kb-chunks ARGS="--collection tax --out /absolute/path/chunks.json"
INGEST := cd orchestrator && SS_LOG_FORMAT=text \
	SS_PG_DSN_CATALOG_LOADER="postgresql://catalog_loader:$(CATALOG_LOADER_PASSWORD)@127.0.0.1:5432/surakshasetu" \
	uv run --locked --group ingest python -m surakshasetu_ingest
kb-ingest:
	@$(INGEST) ingest

kb-verify:
	@$(INGEST) verify

kb-chunks:
	@$(INGEST) chunks $(ARGS)

# mypy on the ingest package, then tests/ingest (the stack-marked one writes to its own Qdrant
# collections and surakshasetu_test, and cleans up). Needs `make up`.
check-ingest: db-migrate
	@cd orchestrator && uv run --locked --group ingest mypy src/surakshasetu_ingest \
		&& $(TEST_ENV) SS_TEST_INGEST=1 uv run --locked --group ingest pytest tests/ingest

# Retrieval (Step 12): the golden sets through the real pipeline (Qdrant, TEI, the dev catalog as
# app_rw). calibrate-retrieval picks the sufficiency thresholds and writes content/kb/thresholds.yaml;
# eval-retrieval prints the metrics and exits 1 below the gates (recall@8 >= 0.90, precision@8 >=
# 0.80, abstention >= 0.95). CPU TEI misses the GPU budgets, so both scale the embed and rerank
# timeouts (dev and test only; pilot and prod refuse it). Rerank scores are cached in
# orchestrator/.cache/rerank, so only the first run is slow (about an hour on CPU). Need `make up`
# and `make kb-ingest`.
EVAL := cd orchestrator && SS_LOG_FORMAT=text SS_TEI_TIMEOUT_SCALE=1000 SS_PG_DSN_APP="$(PG_DSN_KB)" \
	uv run --locked python -m surakshasetu.eval.retrieval_metrics
calibrate-retrieval:
	@$(EVAL) calibrate

eval-retrieval:
	@$(EVAL) eval

# The Step 12 bake-off (guide 7b; the human makes the call): the challenger TEI services run in
# profile bakeoff (:8083 embed, :8084 rerank), pinned in infra/compose.yaml. bakeoff-embed indexes
# the approved chunks with the challenger embedder into bakeoff_kb_* collections (no catalog row)
# and compares first-stage recall; bakeoff-rerank reranks one candidate pool with both rerankers
# (hours on CPU). Each downloads its model on first start.
bakeoff-embed:
	$(COMPOSE) --profile bakeoff up -d --wait tei-embed-challenger
	@export SS_TEI_TIMEOUT_SCALE=1000 && $(INGEST) bakeoff-embed

bakeoff-rerank:
	$(COMPOSE) --profile bakeoff up -d --wait tei-rerank-challenger
	@$(EVAL) bakeoff-rerank

# The db-marked tests: privileges, the audit chain, subject keys. Needs `make up`; kept out of
# check-py because CI's python job has no database.
check-db: db-migrate
	@cd orchestrator && $(TEST_ENV) uv run --locked pytest -m db

# Schemathesis against the running domain-services (SS_DOMAIN_BASE_URL, default :8080): every
# operation and the spec's links, checking not_a_server_error and response_schema_conformance.
# Needs `make up`. Consent records it creates land in the dev database.
contract-test:
	@cd orchestrator && $(DOMAIN_ENV) uv run --locked pytest -m stack tests/stack/test_domain_contract.py

# The stack-marked tests: the anchor against MinIO's object lock and the Schemathesis contract
# tests. Needs `make up`.
# omniroute-live's stack test runs only under check-gateway-live, which starts the live instance.
check-stack: db-migrate
	@cd orchestrator && $(TEST_ENV) uv run --locked pytest -m stack \
		--ignore=tests/stack/test_gateway_live_stack.py

# The evaluation (Steps 17 and 23, TDD §5.2/§5.3). First every golden conversation and the red-team
# suite (content/redteam) against the running stack: the orchestrator in-process with its real
# lifespan, over the dev database (domain-services writes consent there), valkey, domain-services and
# OmniRoute in front of the stubs. Each writes a record (counts, ids, timings) and deletes its rows
# (conv, checkpoints, audit, consent, its subject key); the active prompt bundle's CONFIG_RELEASE
# stays. Then `python -m surakshasetu.eval` adds the labelled slots and intents, retrieval and the QA
# drafts (model-dependent metrics are informational against the stub), applies the gates and the
# waivers (content/eval/waivers.yaml), writes reports/eval-<ts>.json and .md, and prints the summary.
# Exit non-zero when a conversation or an enforced gate fails. Only the report step scales the TEI
# budgets (CPU retrieval); the conversations run at production budgets, as their latency is a gate.
# Needs `make up`, `make gateway-up`, `make seed-catalog` and `make kb-ingest`. Run it with nothing
# else busy on the machine.
# What the orchestrator runs with over the dev database (make serve, the goldens, the timers).
APP_ENV := SS_PG_DSN_APP="$(PG_DSN_KB)" \
	SS_PG_DSN_KEYVAULT="postgresql://keyvault_rw:$(KEYVAULT_RW_PASSWORD)@127.0.0.1:5432/surakshasetu" \
	SS_PG_DSN_ERASURE="postgresql://erasure_rw:$(ERASURE_RW_PASSWORD)@127.0.0.1:5432/surakshasetu" \
	SS_REDIS_URL="redis://127.0.0.1:6379/0" $(DOMAIN_ENV)
# The stub evaluation targets pin the stub gateway (design E's condition 4): never omniroute-live.
GOLDEN_ENV := SS_EVAL_PG_DSN_ADMIN="postgresql://postgres:$(POSTGRES_PASSWORD)@127.0.0.1:5432/surakshasetu" \
	SS_GATEWAY_BASE_URL=http://127.0.0.1:20130/v1 $(APP_ENV)
EVAL_RECORDS := $(CURDIR)/orchestrator/.cache/eval-records
EVAL_REPORT = cd orchestrator && $(GOLDEN_ENV) SS_LOG_FORMAT=text $(1) \
	uv run --locked python -m surakshasetu.eval run
eval: db-migrate
	@rm -rf "$(EVAL_RECORDS)" reports/eval-latest.md && mkdir -p "$(EVAL_RECORDS)"
	@rc=0; rc2=0; \
		(cd orchestrator && $(GOLDEN_ENV) SS_EVAL_RECORDS="$(EVAL_RECORDS)" \
			uv run --locked pytest -m "golden or redteam") || rc=$$?; \
		($(call EVAL_REPORT,SS_TEI_TIMEOUT_SCALE=1000) --mode stub --records "$(EVAL_RECORDS)") \
			|| rc2=$$?; \
		cat reports/eval-latest.md 2>/dev/null; \
		if [ $$rc2 -ne 0 ]; then exit $$rc2; fi; exit $$rc

# Every §5.2 gate enforced on provisioned model routes (D2): the labelled slots and intents, retrieval
# and the QA drafts through OmniRoute's real combos. Exit 2, "eval-live requires provisioned model
# routes (D2)", while a stub still answers any route. SS_EVAL_PRIMARY_MODELS names each route's
# primary model for the fallback rate. The scripted suites stay with `make eval`. Retrieval runs on
# CPU TEI, so the TEI scale is set here, never inherited (U6, O5); the report states both scales.
eval-live:
	@rm -f reports/eval-latest.md; rc=0; ($(call EVAL_REPORT,SS_TEI_TIMEOUT_SCALE=1000) --mode live) \
		|| rc=$$?; \
		cat reports/eval-latest.md 2>/dev/null; exit $$rc

# The partial live evaluation (Step 1.5f, C6, D-4): only the self-hosted routes (guard-input,
# nlu-extract, verify-claims) need a model, on omniroute-live; the gen routes stay on the stubs
# (O4), so the QA gates are WAITING on RD-1 and fallback counts the self-hosted calls only. It
# creates and seeds omniroute-live (apply --live refuses __UNSET__ until C5b names a model), runs
# the report against :20131 with the context check (D-6) and the chat scale, then removes
# omniroute-live whatever happened. Needs what eval-live needs, plus Ollama on the host with
# OLLAMA_CONTEXT_LENGTH=8192. `make eval-live` is unchanged. LIVE_SCALE=N sets the scale (1-15).
# Bug #43's gate (decision log §2): after teardown, `eval gateway-log` reads the log this run's own
# gateway-live-down saved (LIVE_LOG, named by the report's stamp; never the stub gateway's) with
# the routes the report says the probe pinged. It fails on a REASONING_SANITIZE event, or closed
# on a log that can't vouch for the run, records the gate in the report, and its failure fails the
# target. It runs whenever the report step ran, except after an interruption; the summary prints
# after it.
LIVE_SCALE := 15
LIVE_CONTEXT := 8192
LIVE_EVAL_ENV := SS_TEI_TIMEOUT_SCALE=1000 SS_GATEWAY_BASE_URL=$(LIVE_URL) \
	SS_GATEWAY_TIMEOUT_SCALE=$(LIVE_SCALE) SS_GATEWAY_CONTEXT_TOKENS=$(LIVE_CONTEXT)
LIVE_GATE := cd orchestrator && SS_LOG_FORMAT=text uv run --locked python -m surakshasetu.eval gateway-log
eval-live-self-hosted:
	@sig=; rc=0; trap 'sig=130' INT; trap 'sig=143' TERM; \
	ran=; stamp=$$(date -u +%Y%m%dT%H%M%SZ); log="orchestrator/.cache/live-gateway-$$stamp.log"; \
	$(MAKE) --no-print-directory -C "$(CURDIR)" gateway-live-up || rc=$$?; \
	if [ "$$rc" -eq 0 ] && [ -z "$$sig" ]; then \
		rm -f reports/eval-latest.md; ran=1; \
		($(call EVAL_REPORT,$(LIVE_EVAL_ENV)) --mode live --routes self-hosted --stamp "$$stamp") \
			|| rc=$$?; \
	fi; \
	trap '' INT TERM; \
	LIVE_LOG="$$log" $(LIVE_DOWN) || { echo "eval-live-self-hosted: removing omniroute-live failed; run make gateway-live-down" >&2; [ "$$rc" -ne 0 ] || rc=1; }; \
	if [ -n "$$ran" ] && [ -z "$$sig" ]; then \
		grc=0; ($(LIVE_GATE) --log "$(CURDIR)/$$log" --stamp "$$stamp") || grc=$$?; \
		[ "$$rc" -ne 0 ] || rc=$$grc; \
		cat reports/eval-latest.md 2>/dev/null; \
	fi; \
	exit $${sig:-$$rc}

# Validate the evaluation's sets offline (TDD §7.5 step 4): the golden conversations and the
# scripted S0-S3 conversation, the retrieval golden sets, the labelled slots and intents, the
# red-team suite and the gate waivers. No stack needed.
seed-eval:
	cd orchestrator && uv run --locked pytest -q tests/unit/test_eval_sets.py \
		tests/unit/test_golden_assertions.py tests/unit/test_retrieval_metrics.py tests/unit/test_metrics.py

# EF-2c evaluation sets (content/eval/sets; the owner's rulings D-1 to D-4, 2026-12-13; design in
# content/eval/evidence-packs/README.md). eval-sets-check: the registry, every frozen file's
# SHA-256 and its pack, the layout (<set>/v<N>/), neutral English ids, and no held-out question
# shared with calibration or between the four v1 retrieval and unanswerable sets. Offline. It prints
# how many of those four it compared. With ARGS it is also one set's S5 or S10 gate, and a pass
# appends a block to content/eval/annotation/<set>/v1/cross-set-record.txt, once per set, stage and
# file hash; eval-sets-record prints the one block of a stage and file hash, or fails:
#   make eval-sets-check ARGS="--at-s5 retrieval-tax"        (or --at-s10)
#   make eval-sets-record ARGS="retrieval-tax S5 <sha256 of the set file>"
# The others take ARGS too, with paths relative to the repository root:
#   make eval-sets-blind ARGS="retrieval-tax <set file> --copy <copy> --mapping <mapping>"
#   make eval-sets-agree ARGS="retrieval-tax <set file> --copy <filled copy> --mapping <mapping>"
#   make eval-sets-dups ARGS="retrieval-tax <set file>"
#   make eval-sets-evidence ARGS="retrieval-tax A --chunks <export>"   (or B, omission, final)
# The unanswerable set (Plan B, content/eval/annotation/unanswerable/tooling-plan.md): agree also needs
# --evidence <evidence-b.yaml>, and it has its own checks, with the three exports in this order:
#   make eval-sets-unanswerable ARGS="A --chunks <regulatory> <product> <tax>"      (or B)
#   make eval-sets-unanswerable ARGS="omission --chunks ... --chosen <new file>"    (the session's input)
#   make eval-sets-unanswerable ARGS="omission --chunks ... --proposals <new file>"
#   make eval-sets-unanswerable ARGS="adjudicator --chunks ... --proposals <file> --rulings <file>"
#   make eval-sets-unanswerable ARGS="adjudication --chunks ... --proposals <file> --rulings <1> <2>"
#   (or final, with the same arguments; no --rulings when nothing needed adjudication)
# blind writes the relabel copy (labels removed, order shuffled, seed recorded) and its mapping,
# never over an existing file; agree prints the Q-2 agreement (numerator, denominator, raw
# percentage; exit 1 below 95%) and, for retrieval, how many relabels are [] (no supporting chunk:
# each is a disagreement, O-4); dups lists exact and near duplicates (exit 1 on one shared with
# calibration); evidence checks a retrieval set's evidence files against kb-chunks' export (Plan D):
# mechanical traceability only, never that a label is correct (exit 1 on a problem, 2 on a file it
# can't use). Nothing here scores a set or switches a gate. No setup target runs any of them
# (owner, 2026-12-13), so a set file never blocks start or local-setup; check-py's test of the
# committed tree runs eval-sets-check's checks.
SETS_CLI := cd orchestrator && SS_LOG_FORMAT=text uv run --locked python -m surakshasetu.eval.sets
eval-sets-check:
	@$(SETS_CLI) check $(ARGS)

eval-sets-record:
	@$(SETS_CLI) record $(ARGS)

eval-sets-blind:
	@$(SETS_CLI) blind $(ARGS)

eval-sets-agree:
	@$(SETS_CLI) agree $(ARGS)

eval-sets-dups:
	@$(SETS_CLI) dups $(ARGS)

eval-sets-evidence:
	@$(SETS_CLI) evidence $(ARGS)

eval-sets-unanswerable:
	@$(SETS_CLI) unanswerable $(ARGS)

# Every held-out retrieval file (content/eval/sets/retrieval-*/v<N>/), registered/frozen or awaiting
# freeze, against the snapshot it names. All files not yet frozen are included in validation.
# Unlabelled working drafts are not set files and must remain outside content/eval/sets/: every file
# there must already be labelled and satisfy the complete set-file schema. Each file is checked: it
# parses, fits the schema, names a snapshot of its collection recorded in
# catalog.corpus_snapshot and held in full by Qdrant, and every gold chunk is in it. A malformed file
# is reported, not a crash; exit 1 on any problem. Required before a retrieval set is frozen and its
# pack approved (the pack's "gold chunks present in the named snapshot"). Never part of kb-verify,
# start or local-setup (owner, 2026-12-13). Needs `make up` and the snapshots it names in Qdrant.
kb-verify-held-out:
	@cd orchestrator && SS_LOG_FORMAT=text SS_PG_DSN_APP="$(PG_DSN_KB)" \
		uv run --locked python -m surakshasetu.eval.sets held-out

# The scripted S0-S3 conversation of TDD §7.4 alone (Step 21): greeting, consent, eligibility, needs,
# the recommendation with its disclosures, a chosen rider set re-quoted, the acknowledgment and the
# signed hand-off to the stub application journey. `make eval` runs it too. Same needs as eval.
# Step 24: this target keeps the session (its audit chain, consent record and subject key stay in the
# dev database) and writes its id to orchestrator/.cache/e2e-scripted-session, for `make dossier` and
# local-setup's verify-audit; `make eval` still deletes everything it creates.
E2E_SESSION := orchestrator/.cache/e2e-scripted-session
e2e-scripted: db-migrate
	@mkdir -p orchestrator/.cache && cd orchestrator && $(GOLDEN_ENV) \
		SS_GOLDEN_KEEP="$(CURDIR)/$(E2E_SESSION)" uv run --locked pytest -m golden -k scripted-s0-s3

# One look of the inactivity timers (Step 22, TDD §3.9's CC3) against the dev database: every
# post-consent session idle past its state's timeout (SS_INACTIVITY_TIMEOUTS) is paused by a timer
# turn, committed and audited like any turn; sessions before consent are never touched (V3). The
# compose `scheduler` service (profile app, `make app-up`) runs it every SS_TIMER_INTERVAL_S.
# Needs `make up` (and `make gateway-up` for the pause's output rails).
timers-once:
	@cd orchestrator && $(GOLDEN_ENV) uv run --locked python -m surakshasetu.jobs.timers --once

# Verify every audit chain active on DATE (UTC) and anchor the day's Merkle root in MinIO and
# audit.chain_anchor, as app_rw. DB=surakshasetu_test checks the test database instead.
DB ?= surakshasetu
verify-audit:
	@test -n "$(DATE)" || { echo "usage: make verify-audit DATE=YYYY-MM-DD [DB=surakshasetu]" >&2; exit 2; }
	@cd orchestrator && $(MINIO_ENV) \
		SS_PG_DSN_APP="postgresql://app_rw:$(APP_RW_PASSWORD)@127.0.0.1:5432/$(DB)" \
		uv run --locked python -m surakshasetu.audit.verify --date "$(DATE)"

# The session dossier (Step 24, TDD §4.3): one session's transcript, decisions, disclosures and
# acknowledgments, consent history and pins, verified against its chain first (a broken chain exits 1
# and writes nothing). Reads the audit and consent store as compliance_ro and payloads through the key
# service; writes reports/dossiers/dossier-<id>.{json,html} (gitignored: decrypted personal data).
# SESSION defaults to the session the last `make e2e-scripted` kept.
SESSION ?= $(shell cat $(E2E_SESSION) 2>/dev/null)
dossier:
	@test -n "$(SESSION)" || { echo "usage: make dossier SESSION=<session id> [DB=surakshasetu]" >&2; exit 2; }
	@cd orchestrator && \
		SS_PG_DSN_COMPLIANCE="postgresql://compliance_ro:$(COMPLIANCE_RO_PASSWORD)@127.0.0.1:5432/$(DB)" \
		SS_PG_DSN_KEYVAULT="postgresql://keyvault_rw:$(KEYVAULT_RW_PASSWORD)@127.0.0.1:5432/$(DB)" \
		uv run --locked python -m surakshasetu.audit.dossier --session "$(SESSION)" --out ../reports/dossiers

# TDD §7.5 step 6's DUMMY half (Step 24): the scripted S0-S3 conversation replayed with the runtime on
# env=pilot; every response carrying DUMMY text must be blocked by rail 8's RC-DUMMY, so none reaches a
# pilot customer. Pilot refuses the DUMMY bundle and privacy FAQ at load, and that refusal is unchanged:
# only the test loads them as dev (after asserting the refusal). Prints a BLOCK line per turn. Same
# needs as eval; it deletes what it creates.
verify-release-gate: db-migrate
	@cd orchestrator && $(GOLDEN_ENV) uv run --locked pytest -m golden \
		tests/golden/test_release_gate_pilot.py

# The Conversation API on 127.0.0.1:8000 over the dev database, for a demo with the terminal chat
# client (`cd orchestrator && uv run python scripts/chat.py`). Needs `make local-setup` (or `make up`,
# `make gateway-up`, `make seed-catalog` and `make kb-ingest`). Ctrl-C stops it.
serve:
	@cd orchestrator && $(APP_ENV) SS_LOG_FORMAT=text \
		uv run --locked uvicorn surakshasetu.api.app:create_app --factory --port 8000

# Step 27: the chat UI (frontend/: Vite, React, TypeScript; npm, Node per frontend/.nvmrc). Each
# target checks Node first (with fnm: `fnm install 24 && fnm use 24`), and runs `npm ci` when
# package-lock.json is newer than the install. `ui` serves 127.0.0.1:5173 and proxies /v1 to the
# API on :8000 (`make serve`). `ui-types` regenerates the committed types from the Step 26 spec;
# ui-check fails when they drift, then typechecks, lints, tests and builds. `make app-up` runs the
# same dev server in the compose `ui` service (proxying to the `orchestrator` service), so `ui` is
# the host-side alternative: both want :5173.
UI_TYPES := src/conversation-api.ts
UI_TYPEGEN := npm exec --no -- openapi-typescript ../$(CONV_SPEC)
ui-deps:
	@node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 24 ? 0 : 1)' 2>/dev/null \
		|| { echo "ui: needs Node 24 (frontend/.nvmrc); with fnm: fnm install 24 && fnm use 24" >&2; \
			exit 1; }
	@cd frontend && { [ node_modules/.package-lock.json -nt package-lock.json ] || npm ci; }

ui: ui-deps
	cd frontend && npm run dev

ui-types: ui-deps
	cd frontend && $(UI_TYPEGEN) -o $(UI_TYPES)

ui-check: ui-deps
	@cd frontend && tmp=$$(mktemp) && trap 'rm -f "$$tmp"' EXIT \
		&& $(UI_TYPEGEN) > "$$tmp" && diff -u $(UI_TYPES) "$$tmp" \
		|| { echo "ui-check: frontend/$(UI_TYPES) differs from $(CONV_SPEC); run make ui-types" >&2; \
			exit 1; }
	cd frontend && npm run typecheck && npm run lint && npm test && npm run build

# Step 30: one browser smoke test (Playwright, Chromium; frontend/e2e/smoke.e2e.ts): the scripted
# customer from the greeting through S1, S2 and the recommendation to the signed hand-off, in the UI.
# Needs the API ready on :8000 (`make serve`, after `make local-setup`) and the browser installed
# once (`cd frontend && npx playwright install chromium`). A running `make ui` is reused, else
# Playwright starts the dev server. Turns are paced for the API's rate limit (~2 minutes). A failure
# names the step, never message text. Not part of `make check` or `ui-check`.
ui-e2e: ui-deps
	@curl -sf -o /dev/null --max-time 5 http://127.0.0.1:8000/readyz || { echo "ui-e2e: the \
	Conversation API is not ready on 127.0.0.1:8000; start it with make serve (after make \
	local-setup)" >&2; exit 1; }
	cd frontend && npm exec --no -- playwright test

# TDD §7.5 steps 1-6 in order, each its own target (idempotent; stops at the first failure): the
# stack and migrations, the gateway, the catalog with its hashes, the KB through the review gate,
# the evaluation sets, the invariant properties and the scripted S0-S3 conversation; then step 6
# (Step 24): every audit chain active today (UTC) verified and the day anchored, and the pilot DUMMY
# gate. In dev, anchoring today anchors an open day: the anchor row is insert-only, so a later run
# the same day logs "anchored while open" and still exits 0 (pilot and prod refuse an open day).
# Step 25: it starts the stack itself and refuses one already running (containers from an earlier
# build or session); stopped volumes are fine, so `make down && make local-setup` reruns warm.
local-setup:
	@if [ -n "$$($(COMPOSE) --profile gateway --profile app ps -q)" ]; then \
		echo "local-setup: the stack is already running; run 'make down' first" >&2; exit 1; fi
	@for t in up gateway-up seed-catalog kb-ingest kb-verify seed-eval test-invariants e2e-scripted \
		"verify-audit DATE=$$(date -u +%F)" verify-release-gate; do \
		echo "== local-setup: $$t"; $(MAKE) --no-print-directory $$t || exit 1; done

$(PLACEHOLDERS):
	@echo "$@: not implemented yet"
