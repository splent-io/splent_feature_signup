"""signup's entries in the application shell's menus.

A product hides and orders them by key in [tool.splent.layout.menu], so the
keys, sections and order are pinned here. The registry is emptied for each
test and the product's entries are back when it ends.
"""

import pytest
from flask_babel import force_locale

from splent_framework.nav import menu_registry
from splent_io.splent_feature_signup import _register_menus


@pytest.fixture
def registered(monkeypatch):
    monkeypatch.setattr(menu_registry, "_items", {})
    monkeypatch.setattr(menu_registry, "_user_items", {})
    _register_menus()


def _entries(items):
    return [(i.key, i.section, i.order, i.endpoint, i.icon) for i in items]


def test_the_sidebar_entry(registered):
    assert _entries(menu_registry.get_menu_items()) == [
        ("signup", "anonymous", 20, "signup.show_signup_form", "user-plus"),
    ]


def test_the_user_menu_entry(registered):
    assert _entries(menu_registry.get_user_menu_items()) == [
        ("user_signup", "anonymous", 20, "signup.show_signup_form", "user-plus"),
    ]


def test_the_label_says_request_access_when_sign_up_is_a_request(
    registered, test_app, monkeypatch
):
    """In the request's language, whatever the product's default is: the
    locale is forced, so a product in English and one in Spanish both pass."""
    (item,) = menu_registry.get_menu_items()
    with test_app.test_request_context(), force_locale("en"):
        monkeypatch.setitem(test_app.config, "SIGNUP_BY_REQUEST", False)
        assert str(item.label) == "Sign up"
        monkeypatch.setitem(test_app.config, "SIGNUP_BY_REQUEST", True)
        assert str(item.label) == "Request access"
