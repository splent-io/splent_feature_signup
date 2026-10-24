"""What a person sees once the signup form is accepted.

The account used to be created inactive, waiting for a confirmation e-mail
the product never sent, and the person was dropped on the home page with no
word. Logging in then said the password was wrong. Now the account opens at
once, the person is logged in and told so, and lands where a login would
have sent them; unless the product installs an e-mail confirmation step, in
which case they are told to check their e-mail.
"""

import pytest
from wtforms import BooleanField, StringField

from splent_framework.db import db
from splent_framework.signals.registry import get_signal
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_auth.routes import landing_url
from splent_io.splent_feature_auth.services import EMAIL_CONFIRMATION_SERVICE
from splent_io.splent_feature_signup import forms as signup_forms
from splent_io.splent_feature_signup.forms import SignupForm

FORM = {"email": "ada@example.com", "password": "analytical"}


class _Confirmation:
    """Stands in for the service a confirmation feature registers."""


@pytest.fixture
def with_confirmation(test_client, monkeypatch):
    monkeypatch.setitem(
        test_client.application.splent_services,
        EMAIL_CONFIRMATION_SERVICE,
        _Confirmation,
    )
    return test_client


def _account(test_client, email):
    with test_client.application.app_context():
        return db.session.query(User).filter_by(email=email).first()


def _flashed(test_client):
    """The messages waiting for the next page, without consuming them."""
    with test_client.session_transaction() as session:
        # As pairs, whichever way the product's session stores them (a
        # session kept as JSON gives them back as lists).
        return [tuple(flash) for flash in session.get("_flashes", [])]


def _landing(test_client):
    with test_client.application.test_request_context():
        return landing_url()


def test_signup_opens_the_account_and_logs_the_person_in(test_client):
    response = test_client.post("/signup/", data=FORM)

    assert response.status_code == 302
    assert response.headers["Location"] == _landing(test_client)
    assert _flashed(test_client) == [
        ("success", "Your account was created and you are logged in.")
    ]
    assert _account(test_client, "ada@example.com").active is True
    # Logged in: a page behind the login gate opens.
    assert test_client.get("/account").status_code == 200


def test_the_new_account_can_log_in_again_later(test_client):
    test_client.post("/signup/", data=FORM)
    test_client.get("/logout")
    response = test_client.post(
        "/login", data={"email": FORM["email"], "password": FORM["password"]}
    )
    assert response.status_code == 302


def test_with_a_confirmation_step_the_person_is_told_to_check_their_email(
    with_confirmation,
):
    response = with_confirmation.post("/signup/", data=FORM)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    [(category, message)] = _flashed(with_confirmation)
    assert category == "info"
    assert "ada@example.com" in message
    assert "confirmation link" in message

    # The login page it lands on shows the message.
    page = with_confirmation.get("/login")
    assert b"ada@example.com" in page.data

    assert _account(with_confirmation, "ada@example.com").active is False
    # Not logged in until the address is confirmed.
    assert with_confirmation.get("/account").status_code == 302


# ── A product that keeps unconfirmed accounts out ────────────────────────────
#
# AUTH_REQUIRE_VERIFIED_EMAIL decides, whatever is installed: true keeps a new
# account closed until its address is confirmed, false opens it at once even
# with a confirmation step.


@pytest.fixture
def requiring(test_app, monkeypatch):
    monkeypatch.setitem(test_app.config, "AUTH_REQUIRE_VERIFIED_EMAIL", True)


def test_where_addresses_must_be_confirmed_nobody_is_logged_in(test_client, requiring):
    response = test_client.post("/signup/", data=FORM)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    [(category, message)] = _flashed(test_client)
    assert category == "info"
    assert "ada@example.com" in message
    assert _account(test_client, "ada@example.com").active is False
    with test_client.session_transaction() as session:
        assert "_user_id" not in session
    assert test_client.get("/account").status_code == 302


def test_where_addresses_must_be_confirmed_the_login_waits_for_the_link(
    test_client, requiring
):
    test_client.post("/signup/", data=FORM)

    response = test_client.post(
        "/login", data={"email": FORM["email"], "password": FORM["password"]}
    )

    assert response.status_code == 200
    assert b'data-reason="inactive"' in response.data


def test_a_product_that_signs_in_unconfirmed_accounts_logs_the_person_in(
    with_confirmation, monkeypatch
):
    monkeypatch.setitem(
        with_confirmation.application.config, "AUTH_REQUIRE_VERIFIED_EMAIL", False
    )

    response = with_confirmation.post("/signup/", data=FORM)

    assert response.headers["Location"] == _landing(with_confirmation)
    assert with_confirmation.get("/account").status_code == 200


def test_the_form_asks_only_for_what_is_kept(test_client):
    """It asked for a name and a surname that nothing stored."""
    assert {"name", "surname"}.isdisjoint(SignupForm.__dict__)
    html = test_client.get("/signup/").get_data(as_text=True)
    assert 'name="email"' in html
    assert 'name="password"' in html
    assert 'name="name"' not in html
    assert 'name="surname"' not in html


def test_listeners_hear_about_the_account_and_no_form_plumbing(test_client):
    heard = []

    def receiver(sender, user, **kwargs):
        heard.append((user.email, kwargs))

    signal = get_signal("user-registered")
    signal.connect(receiver)
    try:
        test_client.post("/signup/", data=FORM)
    finally:
        signal.disconnect(receiver)

    assert heard == [("ada@example.com", {})]


def test_a_taken_address_is_refused_on_the_form(test_client):
    test_client.post("/signup/", data=FORM)
    test_client.get("/logout")
    response = test_client.post("/signup/", data=FORM)
    assert response.status_code == 200
    assert b"ada@example.com is already in use" in response.data


def test_signup_errors_are_styled_as_errors_in_any_shell(test_client):
    response = test_client.post("/signup/", data={})
    assert response.status_code == 200
    assert b'class="form-error text-danger' in response.data


def test_the_signup_page_extends_the_login_shell(test_client):
    """Same shell as the login page (AUTH_LOGIN_LAYOUT), same markup."""
    html = test_client.get("/signup/").get_data(as_text=True)
    assert 'class="form-page"' in html
    assert 'class="form-field mb-3"' in html


# ── Fields a subclass of the form adds ───────────────────────────────────────
#
# register_signup_field refuses these names outright (see test_signup_fields).
# A subclass of the form can still declare them, and whatever it adds travels
# on user-registered. A field that happens to be called role or active must
# not choose who the account is or whether it opens, and one called user or
# sender must not collide with the signal's own arguments.


class _RefinedSignupForm(SignupForm):
    role = StringField("Your role in the group")
    active = BooleanField("Active in the group")
    user = StringField("User name")
    sender = StringField("Sender")
    affiliation = StringField("Affiliation")


REFINED = {
    **FORM,
    "role": "admin",
    "active": "y",
    "user": "ada",
    "sender": "me",
    "affiliation": "Analytical Society",
}


@pytest.fixture
def refined_form(monkeypatch):
    monkeypatch.setattr(signup_forms, "SignupForm", _RefinedSignupForm)


def test_a_field_called_role_does_not_choose_the_role(test_client, refined_form):
    response = test_client.post("/signup/", data=REFINED)

    assert response.status_code == 302
    account = _account(test_client, "ada@example.com")
    assert account.role == "user"
    assert account.active is True


def test_a_field_called_active_does_not_skip_the_confirmation(
    with_confirmation, refined_form
):
    response = with_confirmation.post("/signup/", data=REFINED)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    account = _account(with_confirmation, "ada@example.com")
    assert account.role == "user"
    assert account.active is False


def test_listeners_hear_the_added_fields_but_not_the_reserved_ones(
    test_client, refined_form
):
    heard = []

    def receiver(sender, user, **kwargs):
        heard.append((user.email, kwargs))

    signal = get_signal("user-registered")
    signal.connect(receiver)
    try:
        test_client.post("/signup/", data=REFINED)
    finally:
        signal.disconnect(receiver)

    assert heard == [("ada@example.com", {"affiliation": "Analytical Society"})]


def test_a_short_password_is_refused_as_on_the_admin_form(test_client):
    """The admin panel asks for at least 8 characters; signup asked for any."""
    response = test_client.post(
        "/signup/", data={"email": "short@example.com", "password": "1234567"}
    )

    assert response.status_code == 200
    assert b"The password needs at least 8 characters." in response.data
    assert _account(test_client, "short@example.com") is None
