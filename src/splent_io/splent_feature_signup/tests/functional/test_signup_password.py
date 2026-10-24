"""The sign-up follows the product's password policy, which is auth's.

The form carried its own 8, so a product that wanted longer passwords, or the
password typed twice, patched SignupForm. It now asks auth's passwords module,
which reads AUTH_PASSWORD_MIN_LENGTH and AUTH_PASSWORD_CONFIRM at request time.
"""

import pytest

from splent_framework.db import db
from splent_framework.signals.registry import get_signal
from splent_io.splent_feature_auth.models import User

LONGER = 12


@pytest.fixture
def longer_passwords(test_app, monkeypatch):
    monkeypatch.setitem(test_app.config, "AUTH_PASSWORD_MIN_LENGTH", LONGER)


@pytest.fixture
def ask_twice(test_app, monkeypatch):
    monkeypatch.setitem(test_app.config, "AUTH_PASSWORD_CONFIRM", True)


def _account(test_client, email):
    with test_client.application.app_context():
        return db.session.query(User).filter_by(email=email).first()


def _sign_up(test_client, password, **extra):
    return test_client.post(
        "/signup/",
        data={"email": "ada@example.com", "password": password, **extra},
    )


def test_the_minimum_is_the_products(test_client, longer_passwords):
    refused = _sign_up(test_client, "eleven-char")

    assert refused.status_code == 200
    assert b"The password needs at least 12 characters." in refused.data
    assert _account(test_client, "ada@example.com") is None

    accepted = _sign_up(test_client, "twelve-chars")
    assert accepted.status_code == 302
    assert _account(test_client, "ada@example.com") is not None


def test_a_minimum_below_eight_is_eight(test_client, test_app, monkeypatch):
    monkeypatch.setitem(test_app.config, "AUTH_PASSWORD_MIN_LENGTH", 4)

    refused = _sign_up(test_client, "1234567")

    assert refused.status_code == 200
    assert b"The password needs at least 8 characters." in refused.data


def test_by_default_the_password_is_asked_once(test_client):
    html = test_client.get("/signup/").get_data(as_text=True)

    assert 'name="password"' in html
    assert 'name="confirm_password"' not in html


def test_when_the_product_asks_twice_there_is_a_second_box(test_client, ask_twice):
    html = test_client.get("/signup/").get_data(as_text=True)

    assert 'name="confirm_password"' in html
    assert html.index('name="password"') < html.index('name="confirm_password"')
    assert html.index('name="confirm_password"') < html.index('name="submit"')
    assert "Repeat the password" in html


def test_two_different_passwords_are_refused(test_client, ask_twice):
    response = _sign_up(test_client, "analytical", confirm_password="analytica1")

    assert response.status_code == 200
    assert b"The two passwords are not the same." in response.data
    assert _account(test_client, "ada@example.com") is None


def test_a_blank_second_box_is_refused(test_client, ask_twice):
    response = _sign_up(test_client, "analytical")

    assert response.status_code == 200
    assert b"The two passwords are not the same." in response.data
    assert _account(test_client, "ada@example.com") is None


def test_the_same_password_twice_opens_the_account(test_client, ask_twice):
    response = _sign_up(test_client, "analytical", confirm_password="analytical")

    assert response.status_code == 302
    account = _account(test_client, "ada@example.com")
    assert account is not None
    assert account.check_password("analytical")


def test_the_second_copy_is_not_passed_on(test_client, ask_twice):
    """It is the password again, and nothing for user-registered's listeners."""
    heard = []

    def receiver(sender, user, **kwargs):
        heard.append(kwargs)

    signal = get_signal("user-registered")
    signal.connect(receiver)
    try:
        _sign_up(test_client, "analytical", confirm_password="analytical")
    finally:
        signal.disconnect(receiver)

    assert heard == [{}]


# ── A password found in a known breach (auth's AUTH_PASSWORD_BREACH_CHECK) ──


@pytest.fixture
def breach_check(test_app, monkeypatch):
    """The breach check on, with the range API replaced: only the password
    "password1234" is listed. Nothing reaches the network."""
    passwords = pytest.importorskip("splent_io.splent_feature_auth.passwords")
    if not hasattr(passwords, "is_breached"):
        pytest.skip("this auth has no breach check")
    monkeypatch.setitem(test_app.config, "AUTH_PASSWORD_BREACH_CHECK", True)
    monkeypatch.setattr(passwords, "is_breached", lambda p: p == "password1234")


def test_a_breached_password_opens_no_account(test_client, breach_check):
    refused = _sign_up(test_client, "password1234")

    assert refused.status_code == 200
    assert b"data breach" in refused.data
    assert _account(test_client, "ada@example.com") is None

    assert _sign_up(test_client, "nobody-leaked-this-1").status_code == 302
