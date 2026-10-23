from flask_babel import lazy_gettext as _l
from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_framework.nav.menu_registry import (
    register_menu_item,
    register_user_menu_item,
)

signup_bp = create_blueprint(__name__)


def init_feature(app):
    _register_menus()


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
        _l("Sign up"),
        endpoint="signup.show_signup_form",
        icon="user-plus",
        section="anonymous",
        order=20,
    )
    register_user_menu_item(
        "user_signup",
        _l("Sign up"),
        endpoint="signup.show_signup_form",
        icon="user-plus",
        section="anonymous",
        order=20,
    )


def inject_context_vars(app):
    return {}
