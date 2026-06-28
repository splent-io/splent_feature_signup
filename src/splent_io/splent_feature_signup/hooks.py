"""Template hooks for splent_feature_signup.

This feature is OPTIONAL in the SPL. When it is installed it advertises the
public self-registration route by injecting a "Sign up" link wherever auth shows
its "Login" link: the login form footer, the anonymous navbar and the anonymous
sidebar. If the product does not include signup, none of these appear and there
is simply no public registration — access is granted by the admin.
"""

from splent_framework.hooks.template_hooks import register_template_hook
from flask import render_template


def signup_login_footer():
    return render_template("hooks/login_footer.html")


def signup_navbar():
    return render_template("hooks/navbar_signup.html")


def signup_sidebar():
    return render_template("hooks/sidebar_signup.html")


register_template_hook("auth.login.form_footer", signup_login_footer)
register_template_hook("layout.navbar.anonymous", signup_navbar)
register_template_hook("layout.anonymous_sidebar", signup_sidebar)
