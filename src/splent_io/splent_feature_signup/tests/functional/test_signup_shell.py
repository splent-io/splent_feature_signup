"""The sign-up page extends shell('login'), as the login page does.

AUTH_LOGIN_LAYOUT when the product names one, else the application shell,
which SPLENT_SHELL_APP may point at another layout. A stand-in layout is
served for these tests next to the product's templates.
"""

import pytest
from jinja2 import ChoiceLoader, DictLoader

STAND_IN = "signup_test_shell.html"
STAND_IN_SOURCE = (
    '<!doctype html><main id="signup-test-shell">'
    "{% block content %}{% endblock %}</main>"
)


@pytest.fixture
def layouts(test_app, monkeypatch):
    """The stand-in served, and neither setting, whatever the product sets.

    Empty strings, not None: shell() reads the environment when the config
    holds None, and [tool.splent.config] puts a product's AUTH_LOGIN_LAYOUT
    there.
    """
    monkeypatch.setattr(
        test_app,
        "jinja_loader",
        ChoiceLoader([DictLoader({STAND_IN: STAND_IN_SOURCE}), test_app.jinja_loader]),
    )
    for key in ("AUTH_LOGIN_LAYOUT", "SPLENT_SHELL_APP"):
        monkeypatch.setitem(test_app.config, key, "")
        monkeypatch.delenv(key, raising=False)


def _page(test_client):
    return test_client.get("/signup/").get_data(as_text=True)


def test_the_sign_up_renders_in_the_application_shell_by_default(test_client, layouts):
    html = _page(test_client)

    assert 'class="form-page"' in html
    assert 'id="signup-test-shell"' not in html


@pytest.mark.parametrize("setting", ["AUTH_LOGIN_LAYOUT", "SPLENT_SHELL_APP"])
def test_the_sign_up_follows_the_login_shell(
    test_client, test_app, layouts, monkeypatch, setting
):
    monkeypatch.setitem(test_app.config, setting, STAND_IN)

    html = _page(test_client)

    assert 'id="signup-test-shell"' in html
    assert 'class="form-page"' in html
