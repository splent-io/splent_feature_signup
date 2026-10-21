"""The sign-up with an auth older than its password policy.

auth's passwords module is newer than signup's first releases, and a product
may still pin an auth without it. The sign-up then keeps the rule it had (at
least 8 characters, asked once) instead of stopping the product at start-up.
Each test loads its own copy of forms.py with that module missing, and the
copy the product uses is left alone.
"""

import importlib.util
import sys
import types

import pytest
from flask import Flask
from flask_babel import Babel

from splent_io.splent_feature_signup import forms

AUTH_PASSWORDS = "splent_io.splent_feature_auth.passwords"


@pytest.fixture(params=["no module", "no names"])
def older_forms(request, monkeypatch):
    """forms.py as an auth without passwords.py, or with a passwords module
    that lacks the policy, leaves it."""
    if request.param == "no module":
        monkeypatch.setitem(sys.modules, AUTH_PASSWORDS, None)
    else:
        monkeypatch.setitem(sys.modules, AUTH_PASSWORDS, types.ModuleType("passwords"))
    spec = importlib.util.spec_from_file_location(
        "signup_forms_with_an_older_auth", forms.__file__
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def app():
    app = Flask(__name__)
    app.config.update(SECRET_KEY="test", WTF_CSRF_ENABLED=False)
    Babel(app)
    return app


def _posted(app, older_forms, password):
    with app.test_request_context(
        "/signup/",
        method="POST",
        data={"email": "ada@example.com", "password": password},
    ):
        form = older_forms.SignupForm()
        form.validate()
        return form


def test_the_form_asks_for_the_password_once(app, older_forms):
    with app.test_request_context("/signup/"):
        form = older_forms.SignupForm()

    assert "password" in form._fields
    assert "confirm_password" not in form._fields


def test_a_short_password_is_refused_as_before(app, older_forms):
    form = _posted(app, older_forms, "1234567")

    assert form.password.errors == ["The password needs at least 8 characters."]


def test_eight_characters_are_enough(app, older_forms):
    assert not _posted(app, older_forms, "12345678").errors


def test_the_newer_settings_change_nothing(app, older_forms):
    """They belong to the newer auth, which is not installed."""
    app.config.update(AUTH_PASSWORD_MIN_LENGTH=12, AUTH_PASSWORD_CONFIRM=True)

    form = _posted(app, older_forms, "12345678")

    assert not form.errors
    assert "confirm_password" not in form._fields
