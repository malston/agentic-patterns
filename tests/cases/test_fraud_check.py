from agentic_patterns.cases.fraud_check import decide
from agentic_patterns.cases.fraud_check.contracts import Featured, FraudPolicy, StoryFeatures
from agentic_patterns.cases.fraud_check.example import HELD, HIGH_RISK, LOW_RISK, fake_model
from agentic_patterns.cases.fraud_check.pipeline import POLICY, build
from agentic_patterns.cases.fraud_check.replay import replay
from agentic_patterns.core.policy import load_policy
from agentic_patterns.core.seams import model_imports

POL = load_policy(POLICY, FraudPolicy)


def test_low_risk_releases_without_a_model_call():
    model = fake_model()
    res = build(model).run(LOW_RISK, "p1")
    assert res.output.decisions[0].outcome == "release"
    assert model.calls == []


def test_held_payment_with_a_good_story_releases():
    res = build(fake_model()).run(HELD, "p2")
    assert res.status == "completed"


def test_held_payment_with_a_bad_story_goes_to_an_investigator():
    res = build(fake_model(consistent="no", quote="paying my builder")).run(HELD, "p2")
    assert res.status == "escalated"
    assert res.escalation.reason == "INVESTIGATE"
    assert "STORY_INCONSISTENT" in res.escalation.detail


def test_a_consistent_story_cannot_clear_a_high_base_score():
    res = build(fake_model(quote="school fees")).run(HIGH_RISK, "p3")
    assert res.status == "escalated"


def test_block_line_holds_even_with_a_large_story_discount(tmp_path):
    # With a big discount, a consistent story would pull a high base under the release line.
    text = POLICY.read_text().replace("max_story_discount = 0.20", "max_story_discount = 0.60")
    text = text.replace("story_consistent_and_relevant = -0.20", "story_consistent_and_relevant = -0.60")
    p = tmp_path / "policy.toml"
    p.write_text(text)
    res = build(fake_model(quote="school fees"), p).run(HIGH_RISK, "p3")
    assert res.status == "escalated"


def test_issuer_approval_moves_a_mid_risk_case_but_not_a_high_one():
    mid = HELD.model_copy(update={"issuer_approved": True})
    assert build(fake_model(consistent="unclear", quote="builder")).run(mid, "p2").status == "completed"
    high = HIGH_RISK.model_copy(update={"issuer_approved": True})
    assert build(fake_model(quote="school fees")).run(high, "p3").status == "escalated"


def test_invented_quote_escalates():
    res = build(fake_model(quote="I have known him for ten years")).run(HELD, "p2")
    assert res.escalation.reason == "QUOTE_NOT_FOUND"


def test_replay_counts_outcomes_without_a_model():
    s = decide.base_score(POL)(HELD)
    good = Featured(scored=s, features=StoryFeatures(story_consistent="yes", evidence_relevant="yes"))
    bad = Featured(scored=s, features=StoryFeatures(story_consistent="no", evidence_relevant="no"))
    r = replay(POL, [(good, False), (bad, True), (bad, False)])
    assert (r.caught, r.missed, r.false_holds, r.good_released) == (1, 0, 1, 1)


def test_decision_code_has_no_model_import():
    assert model_imports(decide) == []
