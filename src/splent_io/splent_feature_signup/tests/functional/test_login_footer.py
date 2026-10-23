"""The way to sign up comes first under the login form.

uvlhub put "Don't have an account?" before reset's "Forgot your password?"
by moving the hook from the product, and every other product read them the
other way round. signup now registers it ahead of the default order the
other links take.
"""

import pytest

from splent_framework.hooks import template_hooks
from splent_io.splent_feature_signup.hooks import (
    SIGNUP_LOGIN_FOOTER_ORDER,
    signup_login_footer,
)

DEFAULT_ORDER = 100


def test_signup_registers_its_link_before_the_default_order():
    orders = [
        entry.order
        for entry in template_hooks._hooks.get("auth.login.form_footer", [])
        if entry.func is signup_login_footer
    ]

    assert orders == [SIGNUP_LOGIN_FOOTER_ORDER]
    assert SIGNUP_LOGIN_FOOTER_ORDER < DEFAULT_ORDER


def test_the_sign_up_link_comes_before_the_reset_link(test_client, test_app):
    if "reset.forgot" not in test_app.view_functions:
        pytest.skip("the product under test has no reset")

    page = test_client.get("/login").get_data(as_text=True)

    assert "Don't have an account?" in page
    assert "Forgot your password?" in page
    assert page.index("Don't have an account?") < page.index("Forgot your password?")
