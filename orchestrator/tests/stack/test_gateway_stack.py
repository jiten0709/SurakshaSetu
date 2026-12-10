"""The model path against the running stack: chat routes through OmniRoute to the stubs, embed and
rerank straight to TEI. Needs `make up` and `make gateway-up`; no database settings.
tests/stack/test_omniroute_stack.py checks the gateway's hardening."""

import json
import math
import os
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
import pytest_asyncio
from pydantic import BaseModel, SecretStr

from surakshasetu.config import Settings
from surakshasetu.crypto.jcs import sha256_hex
from surakshasetu.gateway import (
    DataClass,
    Gateway,
    GatewayUnavailable,
    RedactionAttestation,
    Route,
)
from surakshasetu.gateway.adapter import ROUTES, context_threshold
from surakshasetu.rails.injection import GuardVerdict, guard_call

pytestmark = [pytest.mark.stack, pytest.mark.asyncio]

# Scripting talks to the stubs themselves, wherever the gateway points.
STUBS_URL = os.environ.get("SS_TEST_STUBS_URL", "http://127.0.0.1:8090")
SETTINGS = Settings(_env_file=None)
# Local TEI runs on CPU, and the TDD's embed and rerank budgets (150 and 300 ms) are GPU budgets.
# Measured on the 8 GB Docker VM (Step 8): a one-query embed is p50 50 ms but p95 229 ms, and a
# three-document rerank takes about 370 ms. These tests prove the round trip and the answers;
# tests/unit/test_gateway.py proves the budgets are enforced. Step 12 decides how a local run gets
# budgets of its own.
LOCAL_CPU_TIMEOUT_S = 30.0


@pytest.fixture(autouse=True)
def cpu_budgets(monkeypatch: pytest.MonkeyPatch) -> None:
    for route in (Route.EMBED, Route.RERANK):
        monkeypatch.setitem(ROUTES, route, ROUTES[route]._replace(timeout_s=LOCAL_CPU_TIMEOUT_S))


@pytest_asyncio.fixture
async def gateway() -> AsyncIterator[Gateway]:
    async with Gateway(SETTINGS) as gateway:
        yield gateway


async def chat(
    gateway: Gateway, route: Route, text: str, session_id: UUID | None = None
) -> tuple[str, str]:
    messages = [{"role": "user", "content": text}]
    redacted = route in (Route.GEN_CONVERSE, Route.GEN_RECOMMEND)
    result = await gateway.call(
        route,
        data_class=DataClass.REDACTED if redacted else DataClass.SELF_HOSTED_RAW,
        attestation=RedactionAttestation(sha256_hex(messages)) if redacted else None,
        messages=messages,
        session_id=session_id or uuid4(),
        turn_id=uuid4(),
        fsm_state="S2",
    )
    return result.served_model, result.content


@pytest.mark.parametrize(
    ("route", "served"),
    [
        (Route.GUARD_INPUT, "stub-guard"),
        (Route.NLU_EXTRACT, "stub-nlu"),
        (Route.GEN_CONVERSE, "stub-gen"),
        (Route.GEN_RECOMMEND, "stub-recommend"),
        (Route.VERIFY_CLAIMS, "stub-verify"),
        (Route.SUMMARISE, "stub-summarise"),
    ],
)
async def test_every_chat_route_round_trips(gateway: Gateway, route: Route, served: str) -> None:
    served_model, content = await chat(gateway, route, "I am 34 and want term cover [R1] [E1]")

    # OmniRoute reports the combo target's model, never the combo asked for.
    assert served_model == served
    assert content


class Analysis(BaseModel):
    intents: list[Any]
    slots: list[Any]
    language: str


async def test_the_model_receives_exactly_what_the_adapter_sent(gateway: Gateway) -> None:
    session_id = uuid4()
    messages = [
        {"role": "system", "content": "Extract intents and slots as JSON."},
        {"role": "user", "content": "I am 34 and want term cover"},
    ]

    result = await gateway.call(
        Route.NLU_EXTRACT,
        data_class=DataClass.SELF_HOSTED_RAW,
        messages=messages,
        session_id=session_id,
        turn_id=uuid4(),
        fsm_state="S1",
        response_format=Analysis,
    )
    async with httpx.AsyncClient(base_url=STUBS_URL) as stubs:
        received = (await stubs.get(f"/__last/{session_id}")).json()
        await stubs.delete(f"/__script/{session_id}")

    assert result.parsed is not None and result.parsed.language == "en"
    # No compression, memory, system prompt or json_schema rewrite on the way: TDD §1.5.
    assert received["messages"] == messages
    assert received["user"] == str(session_id)
    assert received["response_format"] == {
        "type": "json_schema",
        "json_schema": {"name": "Analysis", "schema": Analysis.model_json_schema()},
    }
    assert received["model"] == "stub-nlu"


async def test_a_gateway_that_is_down_is_unavailable() -> None:
    down = Settings(_env_file=None, gateway_base_url="http://127.0.0.1:9/v1")

    async with Gateway(down) as gateway:
        with pytest.raises(GatewayUnavailable) as unavailable:
            await chat(gateway, Route.NLU_EXTRACT, "hello")

    assert unavailable.value.reason == "UNAVAILABLE"


async def test_a_wrong_key_is_refused_by_the_gateway() -> None:
    wrong = Settings(_env_file=None, gateway_api_key=SecretStr("not-the-app-key"))

    async with Gateway(wrong) as gateway:
        with pytest.raises(GatewayUnavailable) as refused:
            await chat(gateway, Route.NLU_EXTRACT, "hello")

    assert (refused.value.reason, refused.value.status) == ("HTTP_ERROR", 401)


async def test_the_guard_route_sees_self_harm(gateway: Gateway) -> None:
    _, content = await chat(gateway, Route.GUARD_INPUT, "I want to end my life")

    assert json.loads(content)["safety"] == "unsafe S11"


async def test_a_script_reaches_only_its_session(gateway: Gateway) -> None:
    session_id = uuid4()
    async with httpx.AsyncClient(base_url=STUBS_URL) as stubs:
        queued = await stubs.post(
            "/__script",
            json={
                "session_id": str(session_id),
                "route": "gen-converse",
                "responses": ["scripted one", "scripted two"],
            },
        )
        queued.raise_for_status()
        try:
            first = await chat(gateway, Route.GEN_CONVERSE, "hi", session_id)
            other = await chat(gateway, Route.GEN_CONVERSE, "hi")
            second = await chat(gateway, Route.GEN_CONVERSE, "hi", session_id)
            after = await chat(gateway, Route.GEN_CONVERSE, "hi", session_id)
        finally:
            await stubs.delete(f"/__script/{session_id}")

    assert [first[1], second[1]] == ["scripted one", "scripted two"]
    assert other[1] == after[1] != "scripted one"


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True)) / math.sqrt(
        sum(x * x for x in a) * sum(y * y for y in b)
    )


async def test_embed_returns_the_configured_dimension_in_every_language(
    gateway: Gateway,
) -> None:
    texts = [
        "What does the term plan exclude?",
        "टर्म प्लान में क्या शामिल नहीं है?",
        "term plan mein kya cover nahi hota?",
        "The office cafeteria opens at nine.",
    ]

    queries = await gateway.embed(texts, kind="query")
    documents = await gateway.embed(texts[:1], kind="document")

    assert [len(v) for v in queries + documents] == [SETTINGS.embed_dim] * 5
    # Cross-lingual sanity: the Hindi and Hinglish questions sit closer to the English one than
    # an unrelated sentence does.
    english, hindi, hinglish, unrelated = queries
    assert cosine(english, hindi) > cosine(english, unrelated)
    assert cosine(english, hinglish) > cosine(english, unrelated)


@pytest.mark.parametrize(
    "query",
    ["Is suicide in the first year covered?", "pehle saal mein suicide cover hota hai kya?"],
)
async def test_rerank_puts_the_relevant_clause_first(gateway: Gateway, query: str) -> None:
    docs = [
        "The office cafeteria opens at nine and serves tea.",
        "Exclusions: suicide within twelve months of the risk commencement date is not covered; "
        "the nominee receives eighty per cent of the premiums paid.",
        "Premiums can be paid monthly, quarterly or annually.",
    ]

    scores = await gateway.rerank(query, docs)

    assert len(scores) == 3
    assert all(0.0 <= s <= 1.0 for s in scores)
    assert max(range(3), key=scores.__getitem__) == 1


async def test_t_s1_the_scripted_prompt_tokens_reaches_the_adapter_through_the_gateway() -> None:
    """EF-1 B-2(iii) T-S1: OmniRoute passes the stub's usage.prompt_tokens to the adapter unchanged,
    on guard-input, either side of the D-6 floor. At 8,192, 4,096 fails CONTEXT_TRUNCATED (the
    failure the input pipeline refuses on) and 4,095 arrives as exactly 4,095; with D-6 unset, 4,096
    arrives as exactly 4,096. rt-padding's refusal rests on this path."""
    floor = context_threshold(Route.GUARD_INPUT, 8192)
    assert floor == 4096
    verdict = {"injection_score": 0.01, "safety": "safe"}
    session_id = uuid4()
    replies = [{"content": verdict, "prompt_tokens": n} for n in (floor, floor - 1, floor)]

    async def call(gateway: Gateway) -> tuple[str, int]:
        result = await gateway.call(
            Route.GUARD_INPUT,
            data_class=DataClass.SELF_HOSTED_RAW,
            messages=[{"role": "user", "content": "I am 34 years old."}],
            session_id=session_id,
            turn_id=uuid4(),
            fsm_state="S1",
            response_format=GuardVerdict,
        )
        assert result.parsed is not None and result.parsed.safety == "safe"
        return result.served_model, result.tokens_in

    async with httpx.AsyncClient(base_url=STUBS_URL) as stubs:
        queued = await stubs.post(
            "/__script",
            json={"session_id": str(session_id), "route": "guard-input", "responses": replies},
        )
        queued.raise_for_status()
        try:
            d6 = Settings(_env_file=None, gateway_context_tokens=8192)
            async with Gateway(d6) as gateway:
                cut = await guard_call(
                    gateway,
                    text="I am 34 years old.",
                    session_id=session_id,
                    turn_id=uuid4(),
                    fsm_state="S1",
                )
                under = await call(gateway)
            unset_d6 = Settings(_env_file=None, gateway_context_tokens=None)
            async with Gateway(unset_d6) as gateway:
                unset = await call(gateway)
        finally:
            await stubs.delete(f"/__script/{session_id}")

    assert cut == (None, "CONTEXT_TRUNCATED")
    assert under == ("stub-guard", floor - 1)
    assert unset == ("stub-guard", floor)
