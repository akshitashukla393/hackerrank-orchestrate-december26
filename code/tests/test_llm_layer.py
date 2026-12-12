"""LLM layer: providers, mocked Gemini errors, quota/resume, validation of model output, secret hygiene.

No test makes a network call: Gemini is exercised through a stub client injected in place of the SDK client.
"""
from __future__ import annotations

import json
import os
import types as pytypes
from pathlib import Path

import pytest
from google.genai import errors as gerrors

import main as agent_main
from agent import enrich
from agent.data import Dataset
from agent.enrich import CaseAnswer, make_enricher
from agent.llm import LLM, Part, ProviderError
from agent.llm.client import load_dotenv
from agent.llm.control import DailyQuota, RateLimiter, ResponseCache, redact
from agent.llm.gemini import GeminiProvider, classify
from agent.llm.providers import FakeProvider, NoneProvider
from agent.planner import build_row
from agent.trace import Tracer
from evaluation.checks import FAIL, SourceIndex, check_case

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "code" / "prompts"
FAKE_KEY = "AIzaSyTESTONLY_not_a_real_key_0123456789"


@pytest.fixture(scope="module")
def real():
    ds = Dataset(ROOT / "dataset")
    reqs = {r["case_id"]: r for r in ds.load_requests(ROOT / "dataset" / "sample_marketing_requests.csv")}
    return ds, SourceIndex(ds), reqs


@pytest.fixture(autouse=True)
def _no_env_provider(monkeypatch):
    for k in ("LLM_PROVIDER", "GEMINI_MAX_CALLS", "GEMINI_DAILY_LIMIT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr("agent.llm.client.load_dotenv", lambda *a, **k: None)


def _llm(provider, tmp_path, **kw):
    return LLM(provider, prompt_version="test", cache=ResponseCache(tmp_path / "cache"), **kw)


def _run(ds, req, llm, tmp_path=None):
    tr = Tracer(req["case_id"], "test")
    enr = make_enricher(llm, PROMPTS, ROOT / "dataset", None)
    row = build_row(ds, req, tr, enr)
    return row, tr.events


def _det(ds, req):
    return build_row(ds, req, Tracer(req["case_id"], "det"))


def _ev(events, kind, name=None):
    return [e for e in events if e.get("kind") == kind and (name is None or e.get("name") == name)]


def _answer(**kw):
    base = {"constraints": [], "creative_recommendations": [], "proposed_tests": [], "rationale": "Keep the plan."}
    base.update(kw)
    return base


# ----------------------------------------------------------------------------- defaults & providers
def test_default_provider_is_none_and_enricher_is_off():
    llm = LLM.from_config(None)
    assert llm.provider.name == "none" and not llm.enabled
    assert make_enricher(llm, PROMPTS, ROOT / "dataset") is None
    with pytest.raises(ProviderError) as e:
        NoneProvider().generate_json("s", [], {}, case_id="c", purpose="p")
    assert e.value.kind == "disabled"


def test_gemini_requires_explicit_allow_api():
    with pytest.raises(PermissionError):
        LLM.from_config("gemini", allow_api=False)


def test_main_refuses_gemini_without_allow_api(tmp_path, capsys):
    rc = agent_main.main(["--llm", "gemini", "--cases", "case_01", "--out", str(tmp_path / "o.csv"),
                          "--traces", str(tmp_path / "t"), "--cache-dir", str(tmp_path / "c")])
    assert rc == 2 and not (tmp_path / "o.csv").exists()


def test_unknown_provider_rejected():
    with pytest.raises(ValueError):
        LLM.from_config("openai")


def test_fake_provider_rows_pass_evaluator_and_keep_allocation(real, tmp_path):
    ds, idx, reqs = real
    llm = _llm(FakeProvider(), tmp_path)
    for cid in ("case_01", "case_30", "case_32", "case_636", "case_637"):
        req = reqs[cid]
        row, events = _run(ds, req, llm)
        det = _det(ds, req)
        assert row["allocations_json"] == det["allocations_json"]
        assert row["unallocated_budget_usd"] == det["unallocated_budget_usd"]
        v = check_case(ds, idx, req, row, events)
        assert not [c for c in v.checks if c.status == FAIL], (cid, [c for c in v.checks if c.status == FAIL])
        comps = json.loads(row["comparisons_json"])
        assert any(c["status"] == "proposed" for c in comps)
        assert json.loads(row["creative_recommendations_json"])


def test_proposed_test_cost_is_computed_by_python(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_637"]
    row, _ = _run(ds, req, _llm(FakeProvider(), tmp_path))
    prop = [c for c in json.loads(row["comparisons_json"]) if c["status"] == "proposed"][0]
    rollout = sum(a["allocation_usd"] for a in json.loads(row["allocations_json"]))
    assert prop["available_for_test_usd"] == float(req["budget_usd"]) - rollout
    assert prop["fits_budget"] == (prop["estimated_cost_usd"] <= prop["available_for_test_usd"])


def test_cache_prevents_repeat_calls(real, tmp_path):
    ds, _, reqs = real
    fake = FakeProvider()
    row1, _ = _run(ds, reqs["case_01"], _llm(fake, tmp_path))
    n = len(fake.calls)
    fake2 = FakeProvider()
    llm2 = _llm(fake2, tmp_path)
    row2, ev2 = _run(ds, reqs["case_01"], llm2)
    assert n == 1 and fake2.calls == [] and row1 == row2
    assert _ev(ev2, "llm_call", "case_reasoning")[0]["status"] == "cached"
    assert llm2.ledger.summary()["per_model"]["fake-model"]["cached_calls"] == 1


def test_case_not_needing_model_makes_no_call(real, tmp_path):
    ds, _, reqs = real
    fake = FakeProvider()
    llm = _llm(fake, tmp_path)
    for req in reqs.values():
        need, _ = enrich.needs_llm(req, [])
        if not need:
            _run(ds, req, llm)
            assert fake.calls == []
            return
    pytest.skip("every sample case needs the model")


# ----------------------------------------------------------------------------- mocked Gemini SDK
class StubModels:
    def __init__(self, script):
        self.script, self.calls = list(script), 0

    def generate_content(self, *, model, contents, config):
        self.calls += 1
        item = self.script.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def _resp(data, n_in=1200, n_out=300, n_th=200):
    text = data if isinstance(data, str) else json.dumps(data)
    um = pytypes.SimpleNamespace(prompt_token_count=n_in, candidates_token_count=n_out, thoughts_token_count=n_th)
    return pytypes.SimpleNamespace(text=text, usage_metadata=um, model_version="gemini-3.1-flash-lite-001")


def _err429(quota_id, delay="7s"):
    return gerrors.ClientError(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "Quota exceeded",
                                               "details": [{"@type": "type.googleapis.com/google.rpc.QuotaFailure",
                                                            "violations": [{"quotaId": quota_id}]},
                                                           {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": delay}]}})


def _gemini(script, sleeps=None, **kw):
    models = StubModels(script)
    client = pytypes.SimpleNamespace(models=models)
    sl = sleeps if sleeps is not None else []
    return GeminiProvider("gemini-3.1-flash-lite", client=client, sleep=sl.append, **kw), models, sl


def test_gemini_per_minute_429_waits_retry_delay_then_succeeds():
    prov, models, sleeps = _gemini([_err429("GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "7s"), _resp(_answer())])
    r = prov.generate_json("sys", [Part.t("x")], {}, case_id="c", purpose="p")
    assert models.calls == 2 and r.attempts == 2 and 7 <= sleeps[0] <= 8
    assert (r.input_tokens, r.output_tokens, r.thinking_tokens) == (1200, 300, 200)


def test_gemini_daily_quota_is_not_retried():
    prov, models, sleeps = _gemini([_err429("GenerateRequestsPerDayPerProjectPerModel-FreeTier", "3600s")])
    with pytest.raises(ProviderError) as e:
        prov.generate_json("sys", [Part.t("x")], {}, case_id="c", purpose="p")
    assert e.value.kind == "quota_exhausted" and models.calls == 1 and sleeps == []


def test_gemini_server_errors_backoff_then_succeed():
    prov, models, sleeps = _gemini([gerrors.ServerError(503, {"error": {"code": 503, "message": "overloaded"}}),
                                    gerrors.ServerError(500, {"error": {"code": 500, "message": "internal"}}),
                                    _resp(_answer())])
    r = prov.generate_json("sys", [Part.t("x")], {}, case_id="c", purpose="p")
    assert r.attempts == 3 and len(sleeps) == 2 and sleeps[1] > sleeps[0] - 1


def test_gemini_timeouts_exhaust_attempts():
    class ReadTimeout(Exception):
        pass
    prov, models, sleeps = _gemini([ReadTimeout("t")] * 4)
    with pytest.raises(ProviderError) as e:
        prov.generate_json("sys", [Part.t("x")], {}, case_id="c", purpose="p")
    assert e.value.kind == "timeout" and models.calls == 4 and len(sleeps) == 3


@pytest.mark.parametrize("code,kind", [(401, "auth"), (403, "auth"), (404, "unavailable"), (400, "bad_request")])
def test_gemini_client_errors_not_retried(code, kind):
    prov, models, sleeps = _gemini([gerrors.ClientError(code, {"error": {"code": code, "message": "no"}})])
    with pytest.raises(ProviderError) as e:
        prov.generate_json("sys", [Part.t("x")], {}, case_id="c", purpose="p")
    assert e.value.kind == kind and models.calls == 1 and sleeps == []


def test_gemini_missing_key_is_auth_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ProviderError) as e:
        GeminiProvider("m").generate_json("s", [Part.t("x")], {}, case_id="c", purpose="p")
    assert e.value.kind == "auth"


def test_gemini_empty_or_non_json_text_is_invalid_response():
    for bad in ("", "Sure! Here is the plan", "[1, 2]"):
        prov, _, _ = _gemini([_resp(bad)])
        with pytest.raises(ProviderError) as e:
            prov.generate_json("s", [Part.t("x")], {}, case_id="c", purpose="p")
        assert e.value.kind == "invalid_response"


def test_gemini_request_config_is_json_schema_temperature_zero():
    prov, models, _ = _gemini([_resp(_answer())])
    seen = {}
    orig = models.generate_content

    def spy(**kw):
        seen.update(kw)
        return orig(**kw)
    models.generate_content = spy
    prov.generate_json("SYSTEM", [Part.t("x"), Part("image", data=b"\xff\xd8jpeg", mime="image/jpeg")],
                       enrich.RESPONSE_SCHEMA, case_id="c", purpose="p")
    cfg = seen["config"]
    assert cfg.response_mime_type == "application/json" and cfg.temperature == 0.0
    assert cfg.response_json_schema == enrich.RESPONSE_SCHEMA and cfg.system_instruction == "SYSTEM"
    assert len(seen["contents"]) == 2 and seen["model"] == "gemini-3.1-flash-lite"


# ----------------------------------------------------------------------------- facade: repair, breaker, quota, resume
def test_malformed_json_gets_one_repair_then_succeeds(real, tmp_path):
    ds, idx, reqs = real
    prov, models, _ = _gemini([_resp("not json at all"), _resp(_answer(rationale="Fund the plan as computed."))])
    llm = _llm(prov, tmp_path)
    row, events = _run(ds, reqs["case_01"], llm)
    assert models.calls == 2 and row["rationale"] == "Fund the plan as computed."
    s = llm.ledger.summary()["per_model"]["gemini-3.1-flash-lite"]
    assert s["failed_calls"] == 1 and s["fresh_calls"] == 1


def test_malformed_json_twice_falls_back_to_deterministic_row(real, tmp_path):
    ds, idx, reqs = real
    prov, models, _ = _gemini([_resp("{oops"), _resp("still not json")])
    row, events = _run(ds, reqs["case_01"], _llm(prov, tmp_path))
    assert row == _det(ds, reqs["case_01"])
    assert _ev(events, "llm_call")[-1]["status"] == "fallback"


def test_schema_invalid_answer_repaired_or_falls_back(real, tmp_path):
    ds, idx, reqs = real
    bad = {"constraints": "none", "rationale": ""}            # wrong types, empty rationale
    prov, models, _ = _gemini([_resp(bad), _resp(bad)])
    row, events = _run(ds, reqs["case_01"], _llm(prov, tmp_path))
    assert models.calls == 2 and row == _det(ds, reqs["case_01"])


def test_daily_quota_opens_breaker_and_remaining_cases_fall_back(real, tmp_path):
    ds, idx, reqs = real
    prov, models, _ = _gemini([_resp(_answer()), _err429("GenerateRequestsPerDayPerProjectPerModel-FreeTier")])
    llm = _llm(prov, tmp_path)
    cases = ["case_01", "case_30", "case_32", "case_33"]
    rows = {c: _run(ds, reqs[c], llm) for c in cases}
    assert models.calls == 2 and llm.breaker
    for c in cases[1:]:
        row, events = rows[c]
        assert row == _det(ds, reqs[c])
        assert _ev(events, "llm_call")[-1]["error_kind"] == "quota_exhausted"
        assert not [x for x in check_case(ds, idx, reqs[c], row, events).checks if x.status == FAIL]
    assert any(e["kind"] == "quota_exhausted" for e in llm.ledger.summary()["events"])


def test_quota_exhaustion_then_resume_next_day_uses_cache(real, tmp_path):
    ds, idx, reqs = real
    cases = ["case_01", "case_30", "case_32", "case_33", "case_34", "case_636"]
    now = [1_800_000_000.0]
    quota = DailyQuota(tmp_path / "cache", "fake-model", limit=3, clock=lambda: now[0])
    fake = FakeProvider()
    llm = _llm(fake, tmp_path, quota=quota)
    day1 = {c: _run(ds, reqs[c], llm) for c in cases}
    assert len(fake.calls) == 3 and quota.used() == 3
    fell_back = [c for c in cases if _ev(day1[c][1], "llm_call")[-1]["status"] == "fallback"]
    assert len(fell_back) == 3
    # Next Pacific day, same cache, fresh process: done cases come from cache, only the rest are sent.
    now[0] += 86400
    fake2 = FakeProvider()
    llm2 = _llm(fake2, tmp_path, quota=DailyQuota(tmp_path / "cache", "fake-model", limit=3, clock=lambda: now[0]))
    day2 = {c: _run(ds, reqs[c], llm2) for c in cases}
    assert sorted(x["case_id"] for x in fake2.calls) == sorted(fell_back)
    statuses = [_ev(day2[c][1], "llm_call")[-1]["status"] for c in cases]
    assert statuses.count("cached") == 3 and statuses.count("ok") == 3


def test_max_calls_budget_stops_fresh_calls(real, tmp_path):
    ds, idx, reqs = real
    fake = FakeProvider()
    llm = _llm(fake, tmp_path, max_calls=1)
    _run(ds, reqs["case_01"], llm)
    row, events = _run(ds, reqs["case_30"], llm)
    assert len(fake.calls) == 1 and _ev(events, "llm_call")[-1]["error_kind"] == "budget_exhausted"
    assert row == _det(ds, reqs["case_30"])


def test_provider_crash_never_breaks_a_case(real, tmp_path):
    ds, idx, reqs = real

    class Boom(FakeProvider):
        def generate_json(self, *a, **k):
            raise RuntimeError("unexpected SDK bug")
    row, events = _run(ds, reqs["case_01"], _llm(Boom(), tmp_path))
    assert row == _det(ds, reqs["case_01"])


def test_rate_limiter_spaces_calls():
    t, slept = [0.0], []

    def sleep(s):
        slept.append(s)
        t[0] += s
    rl = RateLimiter(60, clock=lambda: t[0], sleep=sleep)
    for _ in range(3):
        rl.wait()
    assert slept == [1.0, 1.0]


# ----------------------------------------------------------------------------- invalid recommendations
def _with(ds, reqs, tmp_path, cid, answer):
    return _run(ds, reqs[cid], _llm(FakeProvider(script=[answer]), tmp_path))


def test_invalid_creative_items_are_dropped_or_cleaned(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_01"]
    peer = next(a for a, ad in ds.ads.items() if ad["ad_source"] == "peer")
    text_ad = next(a for a, ad in ds.ads.items() if ad["campaign_id"] == req["campaign_id"]
                   and ad["ad_source"] == "campaign" and not (ad["media_path"] or "").endswith(".mp4"))
    ans = _answer(creative_recommendations=[
        {"ad_variant_id": "ad_99999", "element": "copy", "proposed_change": "x"},                    # unknown
        {"ad_variant_id": peer, "element": "copy", "proposed_change": "x"},                         # peer ad
        {"ad_variant_id": "ad_13", "element": "video opening", "reference": "00:41", "proposed_change": "Cut",
         "source_id": "video-segment_999"},                                                       # past video end
        {"ad_variant_id": text_ad, "element": "primary copy", "reference": "\"Words never served\"",
         "proposed_change": "Rewrite"}])                                                          # misquote
    row, events = _with(ds, reqs, tmp_path, "case_01", ans)
    recs = json.loads(row["creative_recommendations_json"])
    assert {r["ad_variant_id"] for r in recs} <= {"ad_13", text_ad}
    assert all("reference" not in r and "source_id" not in r for r in recs)
    rej = _ev(events, "llm_validation")[0]["rejected"]
    assert len(rej) >= 4
    assert not [c for c in check_case(ds, idx, req, row, events).checks if c.status == FAIL]


def test_invalid_tests_are_dropped(real, tmp_path):
    ds, idx, reqs = real
    ans = _answer(proposed_tests=[{"arms": ["a", "b", "c"], "varied": ["x"], "held_fixed": [], "decision_rule": "r"}])
    row, _ = _with(ds, reqs, tmp_path, "case_01", ans)
    assert not [c for c in json.loads(row["comparisons_json"]) if c["status"] == "proposed"]
    ans = _answer(proposed_tests=[{"arms": ["a", "b"], "varied": ["x", "y"], "held_fixed": [], "decision_rule": "r"}])
    row, _ = _with(ds, reqs, tmp_path / "2", "case_01", ans)
    assert not [c for c in json.loads(row["comparisons_json"]) if c["status"] == "proposed"]


def test_unquoted_or_loosening_constraints_cannot_change_allocation(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_01"]
    det = _det(ds, req)
    funded = json.loads(det["allocations_json"])[0]
    s, a = funded["scope"]["scope_id"], funded["ad_variant_id"]
    ineligible = next(x["scope_id"] for x in ds.case_scopes(req["case_id"]) if not x["eligible"]) \
        if any(not x["eligible"] for x in ds.case_scopes(req["case_id"])) else "scope_000"
    ans = _answer(constraints=[
        {"kind": "exclude_pair", "scope_id": s, "ad_id": a, "quote": "the client said so", "reason": "made up"},
        {"kind": "fund_pair", "scope_id": ineligible, "ad_id": a, "quote": req["question"][:30], "reason": "x"},
        {"kind": "cap_pair", "scope_id": s, "ad_id": a, "amount_usd": 1e9, "quote": req["question"][:40], "reason": "x"},
        {"kind": "exclude_scope", "scope_id": "scope_not_in_case", "quote": req["question"][:40], "reason": "x"}])
    row, events = _with(ds, reqs, tmp_path, "case_01", ans)
    assert row["allocations_json"] == det["allocations_json"]
    assert not [c for c in check_case(ds, idx, req, row, events).checks if c.status == FAIL]


def test_quoted_tightening_constraint_is_applied_and_still_valid(real, tmp_path):
    ds, idx, reqs = real
    req = dict(reqs["case_01"])
    det = json.loads(_det(ds, req)["allocations_json"])
    target = det[0]
    sc = ds.scopes[target["scope"]["scope_id"]]
    req["question"] = req["question"] + f" Do not book anything in {sc['region']} this week."
    ans = _answer(constraints=[{"kind": "exclude_scope", "scope_id": sc["scope_id"],
                                "quote": f"Do not book anything in {sc['region']}", "reason": "the client closed that market"}],
                  rationale="Fund $999999 everywhere.")
    row, events = _run(ds, req, _llm(FakeProvider(script=[ans]), tmp_path))
    allocs = json.loads(row["allocations_json"])
    assert sc["scope_id"] not in {x["scope"]["scope_id"] for x in allocs}
    assert "$999999" not in row["rationale"]                    # rationale rebuilt for the re-solved plan
    v = check_case(ds, idx, req, row, events)
    assert not [c for c in v.checks if c.status == FAIL]


def test_rationale_with_invented_dollar_amount_is_rejected(real, tmp_path):
    ds, idx, reqs = real
    row, events = _with(ds, reqs, tmp_path, "case_01", _answer(rationale="Put $12345.67 into Boston."))
    assert row["rationale"] == _det(ds, reqs["case_01"])["rationale"]
    assert any("$12345.67" in r for r in _ev(events, "llm_validation")[0]["rejected"])


def test_case_answer_model_rejects_bad_shapes():
    with pytest.raises(Exception):
        CaseAnswer.model_validate({"constraints": [], "creative_recommendations": [], "proposed_tests": [], "rationale": ""})
    with pytest.raises(Exception):
        CaseAnswer.model_validate({"creative_recommendations": [{"ad_variant_id": "ad_1"}], "rationale": "x"})


# ----------------------------------------------------------------------------- media
def test_missing_media_is_skipped_not_fatal(real, tmp_path):
    from agent import media
    a = media.Asset("ad_x", "media/nope/missing.mp4", "video", "test", [0])
    imgs, err = media.load_asset_images(ROOT / "dataset", a)
    assert imgs == [] and "missing" in err


def test_vision_only_for_visual_questions(real):
    from agent import media
    assert media.wants_vision("Propose a single opening-shot test with a timestamp")
    assert not media.wants_vision("Divide the $180 between Boston and Seattle by cost per order")


# ----------------------------------------------------------------------------- secrets
def test_redact_removes_configured_and_key_shaped_values(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "sekret-value-123456")
    assert "sekret" not in redact("key=sekret-value-123456 and AIzaSyABCDEFGHIJKLMNOPQRSTUVWX")
    assert "AIzaSy" not in redact("AIzaSyABCDEFGHIJKLMNOPQRSTUVWX")


def test_api_key_never_written_to_traces_manifest_ledger_or_stdout(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    leaky = gerrors.ClientError(401, {"error": {"code": 401, "message": f"API key {FAKE_KEY} not valid"}})
    stub = pytypes.SimpleNamespace(models=StubModels([leaky] * 50 + [_resp(_answer())] * 50))
    seen_keys = []

    def fake_client(self):
        seen_keys.append(self._api_key or os.environ.get("GEMINI_API_KEY"))
        return stub
    monkeypatch.setattr(GeminiProvider, "_get_client", fake_client)
    out = tmp_path / "out.csv"
    rc = agent_main.main(["--llm", "gemini", "--allow-api", "--requests", str(ROOT / "dataset" / "sample_marketing_requests.csv"),
                          "--cases", "case_01", "case_30", "--out", str(out), "--traces", str(tmp_path / "traces"),
                          "--cache-dir", str(tmp_path / "cache"), "--workers", "1"])
    assert rc == 0 and seen_keys and seen_keys[0] == FAKE_KEY       # the key was available to the client ...
    blobs = [capsys.readouterr().out, out.read_text()]
    for p in list((tmp_path / "traces").rglob("*")) + list((tmp_path / "cache").rglob("*")):
        if p.is_file():
            blobs.append(p.read_text(encoding="utf-8", errors="replace"))
    assert all(FAKE_KEY not in b for b in blobs)                    # ... but never written anywhere
    assert any("auth" in b for b in blobs)


def test_dotenv_loader_does_not_override_env(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("GEMINI_MODEL=from-file\nLLM_SCOPE_TEST=1\n# comment\n")
    monkeypatch.setenv("GEMINI_MODEL", "from-env")
    monkeypatch.delenv("LLM_SCOPE_TEST", raising=False)
    load_dotenv([env])
    assert os.environ["GEMINI_MODEL"] == "from-env" and os.environ["LLM_SCOPE_TEST"] == "1"
    monkeypatch.delenv("LLM_SCOPE_TEST")


def test_estimate_is_offline_and_covers_all_cases(real, monkeypatch):
    import socket
    from agent.estimate import estimate_run

    def no_net(*a, **k):
        raise AssertionError("network used during estimate")
    monkeypatch.setattr(socket, "create_connection", no_net)
    monkeypatch.setattr(socket.socket, "connect", no_net)
    ds, _, reqs = real
    est = estimate_run(ds, list(reqs.values()), PROMPTS, "gemini-3.1-flash-lite")
    assert est["n_requests_in_file"] == len(reqs)
    assert est["cases_needing_model_call"] + est["cases_deterministic_only"] == len(reqs)
    assert est["models"]["gemini-3.1-flash-lite"]["paid_equivalent_usd"] > 0


# ----------------------------------------------------------------------------- pilot safety
def test_max_attempts_one_never_retries(monkeypatch):
    prov, models, sleeps = _gemini([gerrors.ServerError(503, {"error": {"code": 503, "message": "busy"}}),
                                    _resp(_answer())], max_attempts=1)
    with pytest.raises(ProviderError) as e:
        prov.generate_json("s", [Part.t("x")], {}, case_id="c", purpose="p")
    assert e.value.kind == "server" and models.calls == 1 and sleeps == []
    monkeypatch.setenv("GEMINI_MAX_ATTEMPTS", "1")
    llm = LLM.from_config("gemini", allow_api=True, gemini_client=object(), cache_dir=None)
    assert llm.provider.max_attempts == 1


def test_check_model_is_metadata_only_and_needs_allow_api(monkeypatch, capsys, tmp_path):
    class Models:
        gen = 0

        def get(self, *, model):
            return pytypes.SimpleNamespace(name=f"models/{model}", display_name="Lite", version="001",
                                           input_token_limit=1000, output_token_limit=100,
                                           supported_actions=["generateContent"], thinking=True)

        def generate_content(self, **k):
            Models.gen += 1
    monkeypatch.setattr(GeminiProvider, "_get_client", lambda self: pytypes.SimpleNamespace(models=Models()))
    assert agent_main.main(["--check-model", "--model", "m1", "--out", str(tmp_path / "o.csv")]) == 2
    assert agent_main.main(["--check-model", "--allow-api", "--model", "m1", "--out", str(tmp_path / "o.csv")]) == 0
    out = capsys.readouterr().out
    assert '"available": true' in out and "models/m1" in out and Models.gen == 0 and not (tmp_path / "o.csv").exists()


# ----------------------------------------------------------------------------- reference field (pilot finding)
PILOT_ANSWER = {  # the live pilot's case_01 answer: timestamp inside proposed_change, invalid source_id
    "constraints": [], "proposed_tests": [],
    "creative_recommendations": [{"ad_variant_id": "ad_13", "element": "opening shot", "source_id": "ad_13",
                                  "proposed_change": "Replace the opening shot (0:00-0:03) showing a person holding a "
                                                     "drink with a shot of the app's mobile ordering interface.",
                                  "reason": "Show the app first."}],
    "rationale": "Keep the plan."}


def _seg_covering(ds, req, ad, ms):
    return next(s["segment_report_id"] for d in ds.ad_deliveries(ad, req["as_of"]) for s in ds.segments(d["delivery_id"], req["as_of"])
                if s["segment_start_ms"] <= ms < s["segment_end_ms"])


def test_timestamp_in_change_text_moves_to_reference_with_segment_citation(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_01"]
    row, events = _with(ds, reqs, tmp_path, "case_01", PILOT_ANSWER)
    rec = json.loads(row["creative_recommendations_json"])[0]
    # moved out of proposed_change, then (opening edit) pointed at the later shot being moved forward
    assert rec["reference"] == "00:03–00:04"
    assert rec["source_id"] == _seg_covering(ds, req, "ad_13", 3000)
    notes = _ev(events, "llm_validation")[0]["rejected"]
    assert any("moved from proposed_change to reference" in n for n in notes)
    assert not [c for c in check_case(ds, idx, req, row, events).checks if c.status == FAIL]


def test_reference_timestamp_is_normalized_to_worked_example_format(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_01"]
    ans = copy_answer = json.loads(json.dumps(PILOT_ANSWER))
    copy_answer["creative_recommendations"][0].update(reference="0:03-0:04", source_id=None,
                                                      proposed_change="Open with the phone shot.")
    row, _ = _with(ds, reqs, tmp_path, "case_01", ans)
    rec = json.loads(row["creative_recommendations_json"])[0]
    assert rec["reference"] == "00:03–00:04" and rec["source_id"] == _seg_covering(ds, req, "ad_13", 3000)
    assert list(rec) == ["ad_variant_id", "element", "reference", "proposed_change", "reason", "source_id"]


def test_timestamp_not_invented_for_text_ads(real, tmp_path):
    ds, idx, reqs = real
    req = reqs["case_01"]
    text_ad = next(a for a, ad in ds.ads.items() if ad["campaign_id"] == req["campaign_id"]
                   and ad["ad_source"] == "campaign" and not (ad["media_path"] or "").endswith(".mp4"))
    ans = json.loads(json.dumps(PILOT_ANSWER))
    ans["creative_recommendations"][0]["ad_variant_id"] = text_ad
    row, _ = _with(ds, reqs, tmp_path, "case_01", ans)
    recs = json.loads(row["creative_recommendations_json"])
    assert recs and "reference" not in recs[0] and "source_id" not in recs[0]


def test_prompt_requires_timestamps_in_reference_field():
    text = (PROMPTS / "system.md").read_text(encoding="utf-8")
    assert "put it in `reference`" in text and "Do not put" in text and "source_id" in text
