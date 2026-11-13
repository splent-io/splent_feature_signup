"""SIGNUP_BY_REQUEST: where a sign-up only asks for an account someone
approves, every label says «Request access» instead of «Sign up»."""

import pytest


@pytest.fixture
def by_request(test_app, monkeypatch):
    monkeypatch.setitem(test_app.config, "SIGNUP_BY_REQUEST", True)


def test_the_form_says_sign_up_by_default(test_client, test_app, monkeypatch):
    monkeypatch.setitem(test_app.config, "SIGNUP_BY_REQUEST", False)
    html = test_client.get("/signup/").get_data(as_text=True)
    assert "<h1>Sign up</h1>" in html and 'value="Create account"' in html
    assert "Request access" not in html


def test_the_form_says_request_access(test_client, by_request):
    html = test_client.get("/signup/").get_data(as_text=True)
    assert "<h1>Request access</h1>" in html
    assert 'value="Send request"' in html
    assert "<h1>Sign up</h1>" not in html


def test_the_login_page_says_request_access(test_client, by_request):
    html = test_client.get("/login").get_data(as_text=True)
    assert "Request access" in html and "Sign up!" not in html
