from flask import current_app
from flask_babel import LazyString
from flask_babel import gettext as _
from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_framework.nav.menu_registry import (
    register_menu_item,
    register_user_menu_item,
)

signup_bp = create_blueprint(__name__)


def init_feature(app):
    _register_menus()


def _menu_label():
    """«Request access» where a sign-up only asks for an account that someone
    approves (SIGNUP_BY_REQUEST, which account_approval sets), «Sign up»
    everywhere else."""
    if current_app.config.get("SIGNUP_BY_REQUEST"):
        return _("Request access")
    return _("Sign up")


def _register_menus():
    """The way to sign up, in the application shell's sidebar and user menu,
    right after auth's Log in (order 10).

    A shell that draws the menu registry shows them. The sidebar and navbar
    hooks in hooks.py stay for one minor, for the shells that still draw
    those slots, and a shell draws one or the other, never both. The user
    menu's key carries the user_ prefix because a product's hide and order
    apply to both menus.
    """
    register_menu_item(
        "signup",
        LazyString(_menu_label),
        endpoint="signup.show_signup_form",
        icon="user-plus",
        section="anonymous",
        order=20,
    )
    register_user_menu_item(
        "user_signup",
        LazyString(_menu_label),
        endpoint="signup.show_signup_form",
        icon="user-plus",
        section="anonymous",
        order=20,
    )


def inject_context_vars(app):
    return {}
