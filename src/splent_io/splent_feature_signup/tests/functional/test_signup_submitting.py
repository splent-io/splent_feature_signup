"""signup-submitting lets a captcha or a spam filter turn a sign-up down.

A captcha used to patch a mandatory field onto SignupForm. Now it listens to
signup-submitting, as it listens to contact-submitting and
comment-submitting, and returns False to refuse. The form comes back with a
generic error, and no account is made.
"""

import pytest

from splent_framework.db import db
from splent_framework.signals.registry import get_registry, get_signal
from splent_framework.signals.signal_utils import connect_signal
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_signup.signals import signup_submitting

FORM = {"email": "ada@example.com", "password": "analytical"}
REFUSED = b"We could not verify this sign-up. Please try again."


def _account(test_client, email="ada@example.com"):
    with test_client.application.app_context():
        return db.session.query(User).filter_by(email=email).first()


@pytest.fixture
def listen():
    """Connect a check for the length of one test."""
    connected = []

    def connect(check):
        signup_submitting.connect(check)
        connected.append(check)
        return check

    yield connect
    for check in connected:
        signup_submitting.disconnect(check)


def test_the_signal_is_signups_and_listeners_find_it_by_name():
    assert get_signal("signup-submitting") is signup_submitting


def test_a_check_that_says_no_refuses_the_sign_up(test_client, listen):
    listen(lambda sender, **kwargs: False)

    response = test_client.post("/signup/", data=FORM)

    assert response.status_code == 200
    assert REFUSED in response.data
    assert _account(test_client) is None


def test_a_refused_sign_up_keeps_what_was_typed(test_client, listen):
    listen(lambda sender, **kwargs: False)

    html = test_client.post("/signup/", data=FORM).get_data(as_text=True)

    assert 'value="ada@example.com"' in html


def test_a_refused_sign_up_announces_no_account(test_client, listen):
    listen(lambda sender, **kwargs: False)
    heard = []

    def receiver(sender, user, **kwargs):
        heard.append(user)

    signal = get_signal("user-registered")
    signal.connect(receiver)
    try:
        test_client.post("/signup/", data=FORM)
    finally:
        signal.disconnect(receiver)

    assert heard == []


@pytest.mark.parametrize("answer", [True, None])
def test_a_check_that_says_yes_or_nothing_lets_it_through(test_client, listen, answer):
    listen(lambda sender, **kwargs: answer)

    response = test_client.post("/signup/", data=FORM)

    assert response.status_code == 302
    assert _account(test_client) is not None


def test_one_no_is_enough(test_client, listen):
    listen(lambda sender, **kwargs: True)
    listen(lambda sender, **kwargs: False)

    response = test_client.post("/signup/", data=FORM)

    assert response.status_code == 200
    assert _account(test_client) is None


def test_the_check_reads_the_posted_form_and_the_address(test_client, listen):
    seen = []

    def check(sender, form=None, remoteip=None, **kwargs):
        seen.append((form.get("email"), form.get("captcha-answer"), remoteip))
        return True

    listen(check)
    test_client.post(
        "/signup/",
        data={**FORM, "captcha-answer": "XK7Q"},
        environ_base={"REMOTE_ADDR": "203.0.113.9"},
    )

    assert seen == [("ada@example.com", "XK7Q", "203.0.113.9")]


def test_an_invalid_form_is_not_checked(test_client, listen):
    """A mistyped password costs no captcha check."""
    seen = []
    listen(lambda sender, **kwargs: seen.append(kwargs) or True)

    response = test_client.post(
        "/signup/", data={"email": "ada@example.com", "password": "short"}
    )

    assert response.status_code == 200
    assert seen == []


def test_a_refusal_does_not_reveal_that_the_address_is_taken(test_client, listen):
    """The check runs before the address is looked up."""
    test_client.post("/signup/", data=FORM)
    test_client.get("/logout")
    listen(lambda sender, **kwargs: False)

    response = test_client.post("/signup/", data=FORM)

    assert REFUSED in response.data
    assert b"already in use" not in response.data


def test_a_listener_connected_by_name_is_heard(test_client):
    """The way a captcha feature connects, with connect_signal in its
    signals.py."""
    calls = []

    @connect_signal("signup-submitting", "splent_feature_test_captcha")
    def refuse(sender, **kwargs):
        calls.append(kwargs)
        return False

    try:
        response = test_client.post("/signup/", data=FORM)
    finally:
        signup_submitting.disconnect(refuse)
        listeners = get_registry()["signup-submitting"]["listeners"]
        listeners.remove("splent_feature_test_captcha")

    assert len(calls) == 1
    assert REFUSED in response.data
    assert _account(test_client) is None


def test_the_refusal_is_translated(test_client, test_app, listen, monkeypatch):
    supported = list(test_app.config.get("BABEL_SUPPORTED_LOCALES") or ["en"])
    if "es" not in supported:
        monkeypatch.setitem(
            test_app.config, "BABEL_SUPPORTED_LOCALES", [*supported, "es"]
        )
    with test_client.session_transaction() as session:
        session["locale"] = "es"
    listen(lambda sender, **kwargs: False)

    html = test_client.post("/signup/", data=FORM).get_data(as_text=True)

    assert "No hemos podido verificar este registro. Inténtalo de nuevo." in html
