"""The way to sign up comes first under the login form.

A product that wanted "Don't have an account?" before reset's "Forgot your
password?" had to move the hook itself, and every other product read them
the other way round. signup now registers it ahead of the default order the
other links take.
"""

import importlib.util

import pytest

from splent_framework.hooks import template_hooks
from splent_io.splent_feature_signup.hooks import SIGNUP_LOGIN_FOOTER_ORDER

DEFAULT_ORDER = 100


def _registered_by_signup(monkeypatch):
    """The slots signup's hooks.py fills, run on an empty registry.

    The product under test has booted by now, and may have moved this very
    hook, so the registry it left would say what the product did, not what
    signup does. A fresh copy of the module runs instead, and the product's
    registry is back when the test ends.
    """
    monkeypatch.setattr(template_hooks, "_hooks", {})
    spec = importlib.util.find_spec("splent_io.splent_feature_signup.hooks")
    spec.loader.exec_module(importlib.util.module_from_spec(spec))
    return template_hooks._hooks


def test_signup_registers_its_link_before_the_default_order(monkeypatch):
    footer = _registered_by_signup(monkeypatch)["auth.login.form_footer"]

    assert [(entry.func.__name__, entry.order) for entry in footer] == [
        ("signup_login_footer", SIGNUP_LOGIN_FOOTER_ORDER)
    ]
    assert SIGNUP_LOGIN_FOOTER_ORDER < DEFAULT_ORDER


def test_the_sign_up_link_comes_before_the_reset_link(test_client, test_app):
    if "reset.forgot" not in test_app.view_functions:
        pytest.skip("the product under test has no reset")

    page = test_client.get("/login").get_data(as_text=True)

    assert "Don't have an account?" in page
    assert "Forgot your password?" in page
    assert page.index("Don't have an account?") < page.index("Forgot your password?")
