"""The sign-up as this feature ships it, whatever the product around it.

These tests run inside a product, and the product decides things the tests
must not depend on: a profile feature may register required fields, a
captcha may refuse every post that has not solved it, a confirmation feature
or AUTH_REQUIRE_VERIFIED_EMAIL may keep new accounts closed, the product may
ask for longer passwords, or speak Spanish. Each test starts from the bare
feature instead and adds back only what it is about. Everything is restored
afterwards.
"""

import pytest

from splent_framework.hooks import template_hooks
from splent_io.splent_feature_auth.services import EMAIL_CONFIRMATION_SERVICE
from splent_io.splent_feature_auth.passwords import MIN_LENGTH_FLOOR
from splent_io.splent_feature_signup import forms as signup_forms
from splent_io.splent_feature_signup.signals import signup_submitting

SIGNUP_SLOTS = ("signup.form_fields", "signup.providers")


@pytest.fixture(autouse=True)
def signup_alone(test_app, test_client, monkeypatch):
    # No field registered by another feature.
    monkeypatch.setattr(signup_forms, "_registered", {})

    # The page's own slots empty, every other slot as the product left it.
    monkeypatch.setattr(
        template_hooks,
        "_hooks",
        {
            name: list(callbacks)
            for name, callbacks in template_hooks._hooks.items()
            if name not in SIGNUP_SLOTS
        },
    )

    # No confirmation step: the account opens at once. auth's default for
    # whether one is asked for, which follows whether a confirmation feature
    # is installed (a product such as uvlhub sets it to true).
    monkeypatch.delitem(
        test_app.splent_services, EMAIL_CONFIRMATION_SERVICE, raising=False
    )
    monkeypatch.setitem(test_app.config, "AUTH_REQUIRE_VERIFIED_EMAIL", None)

    # auth's defaults for the password policy.
    monkeypatch.setitem(test_app.config, "AUTH_PASSWORD_MIN_LENGTH", MIN_LENGTH_FLOOR)
    monkeypatch.setitem(test_app.config, "AUTH_PASSWORD_CONFIRM", False)
    monkeypatch.setitem(test_app.config, "AUTH_PASSWORD_BREACH_CHECK", False)

    # English, the language these tests read, offered for the length of the
    # test if the product does not offer it.
    supported = list(test_app.config.get("BABEL_SUPPORTED_LOCALES") or ["en"])
    if "en" not in supported:
        monkeypatch.setitem(
            test_app.config, "BABEL_SUPPORTED_LOCALES", [*supported, "en"]
        )
    with test_client.session_transaction() as session:
        session["locale"] = "en"

    # Nobody checks the sign-up (a captcha the product installed would
    # refuse every post here). Through blinker's own API, and put back as
    # they were.
    checks = list(signup_submitting.receivers_for(None))
    for check in checks:
        signup_submitting.disconnect(check)
    try:
        yield test_client
    finally:
        for check in checks:
            signup_submitting.connect(check)
