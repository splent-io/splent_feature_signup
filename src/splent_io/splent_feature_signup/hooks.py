"""Template hooks for splent_feature_signup.

This feature is OPTIONAL in the SPL. When it is installed it advertises the
public self-registration route by injecting a "Sign up" link wherever auth shows
its "Login" link: the login form footer, the anonymous navbar and the anonymous
sidebar. If the product does not include signup, none of these appear and there
is simply no public registration, and access is granted by the admin.

The sign-up page opens slots of its own for other features, see
templates/signup/signup_form.html and the README.
"""

from splent_framework.hooks.template_hooks import register_template_hook
from flask import render_template, request

from splent_io.splent_feature_auth.routes import safe_next_url


def signup_login_footer():
    # A visitor sent to the login on the way to a page who has no account
    # yet signs up instead, and should still end up on that page. The login
    # carries it in the query string, and in its form after a failed try.
    heading_to = safe_next_url(request.form.get("next")) or safe_next_url(
        request.args.get("next")
    )
    return render_template("hooks/login_footer.html", next_url=heading_to)


def signup_navbar():
    return render_template("hooks/navbar_signup.html")


def signup_sidebar():
    return render_template("hooks/sidebar_signup.html")


# Before the other links under the login form, which take the default
# order (reset's "Forgot your password?"), so a visitor without an account
# reads how to open one first, in any product.
SIGNUP_LOGIN_FOOTER_ORDER = 50

register_template_hook(
    "auth.login.form_footer", signup_login_footer, order=SIGNUP_LOGIN_FOOTER_ORDER
)
register_template_hook("layout.navbar.anonymous", signup_navbar)
register_template_hook("layout.anonymous_sidebar", signup_sidebar)
