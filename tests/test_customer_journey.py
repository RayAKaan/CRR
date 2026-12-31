"""End-to-end returns through the invited account boundary using synthetic records."""

import json
from uuid import uuid4

import pytest
from test_nazmak import FORM, grant
from test_nazmak import customer as customer

from crr import invited
from crr.accounts import destination
from crr.showcase import story_facts

pytestmark = pytest.mark.parametrize("customer", [True], indirect=True)


def test_catalogue_returns(customer):
    facts = json.loads(story_facts())
    assert len(facts["samples"]) == len(facts["uses"]) == 16
    c = customer
    url = "/workspace/paths?sample=source-agriculture"
    assert "destination=source-agriculture" in c.get(url).headers["location"]
    login = c.get("/login?destination=source-agriculture")
    assert "Date seeds" in login.text and "example=source-agriculture" in login.text
    grant(c)
    assert (
        c.post("/auth/verify", data=FORM | {"destination": "source-agriculture"}).headers[
            "location"
        ]
        == url
    )
    for name, slug in facts["samples"].items():
        assert name in facts["uses"] and invited.examples()[slug] == name
        for intent in ("source", "supply", "cost", "quality"):
            target = f"{intent}-{slug}"
            params = {"destination": target}
            assert destination(params, False) == (False, "")
            result = c.get("/login", params=params, follow_redirects=True)
            assert result.status_code == 200 and result.url.params["sample"] == target
            assert name in result.text
            if intent == "source" and facts["uses"][name]:
                assert "Compare inputs for this use" in result.text
    for bad in (
        "source-//evil",
        "cost-wood?q=x",
        "quality-demo-material-paper",
        "source-wood/..",
        "draft-wood",
    ):
        assert c.get("/login", params={"destination": bad}).headers["location"] == "/workspace"
        assert c.get("/workspace/paths", params={"sample": bad}).status_code == 404


def test_invitation_and_preferences(customer):
    c = customer
    grant(c)
    assert 'value="welcome"' in c.get("/signup").text
    first = c.post("/auth/verify", data=FORM | {"intent": "signup"}, follow_redirects=True)
    assert "Welcome to CRR" in first.text
    assert "Welcome to CRR" not in c.get("/app/crr", follow_redirects=True).text
    assert "theme=dark" in c.get("/settings").text
    c.get("/workspace?ar=1")
    assert 'dir="rtl"' in c.get("/settings").text
    c.get("/settings?ar=0")
    assert 'dir="ltr"' in c.get("/workspace").text
    r = c.post("/logout?recover=1&ar=1", follow_redirects=True)
    assert 'dir="rtl"' in r.text and 'name="reset" value="1"' in r.text
    assert c.get("/workspace").status_code == 303


def test_recovery_in_both_languages(customer):
    c = customer
    grant(c)
    form = FORM | {"code": "٥٦٧٨٩٠", "reset": "1", "destination": "cost-paper"}
    assert "Send reset code" in c.get("/login?method=reset").text
    challenge = c.post("/login", data=form)
    assert 'required minlength="12"' in challenge.text
    translated = c.post("/auth/verify", data=form | {"translate": "1"})
    assert 'dir="rtl"' in translated.text and 'value="cost-paper"' in translated.text
    assert c.post("/auth/verify", data=form).status_code == 422
    assert len(c.app.state.calls) == 1
    password = "synthetic phrase"
    c.app.state.profile["factors"] = [
        {"id": str(uuid4()), "status": "verified", "factor_type": "totp"}
    ]
    r = c.post("/auth/verify", data=form | {"new_password": password})
    assert 'action="/auth/factor"' in r.text and password not in r.text
    assert 'href="/login?ar=0&amp;destination=cost-paper&amp;method=reset"' in r.text
    assert ("user", {"password": password}) not in c.app.state.calls
    r = c.post("/auth/factor", data=form | {"new_password": password, "code": "۱۲۳۴۵۶"})
    assert r.headers["location"] == "/workspace/paths?sample=cost-paper"
    assert ("user", {"password": password}) in c.app.state.calls


def test_expired_factor_preserves_recovery_intent(customer):
    form = FORM | {"reset": "1", "destination": "cost-paper", "new_password": "synthetic phrase"}
    result = customer.post("/auth/factor", data=form)
    assert result.status_code == 401
    assert "Send reset code" in result.text and "synthetic phrase" not in result.text
    assert 'value="cost-paper"' in result.text
    assert not customer.app.state.calls
