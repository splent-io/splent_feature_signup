from flask import flash, render_template, redirect, url_for
from flask_babel import gettext as _
from flask_login import current_user, login_user
from sqlalchemy.exc import IntegrityError

from splent_io.splent_feature_signup import signup_bp
from splent_io.splent_feature_signup.forms import SignupForm
from splent_io.splent_feature_auth.routes import landing_url
from splent_framework.db import db
from splent_framework.services.service_locator import service_proxy


# Through the locator, so a feature that refines AuthenticationService is
# the one that creates the account.
authentication_service = service_proxy("AuthenticationService")

# What the form carries that is not for the listeners of user-registered:
# the credentials, which go to create_user by name, and the form's plumbing.
_FORM_OWN = {"email", "password", "submit", "csrf_token"}

# Names a refining feature's field must never fill. role and active decide who
# the account is and whether it opens, and that is never the visitor's choice
# (a "your role in the group" box would otherwise mint an admin, or skip the
# e-mail confirmation). user and sender are the signal's own arguments.
_RESERVED = {"role", "active", "user", "sender"}

_NOT_PASSED_ON = _FORM_OWN | _RESERVED


def _extra_fields(form) -> dict:
    """Whatever a refining feature added to the form (a profile's name, say),
    for the user-registered signal to carry."""
    return {
        name: value for name, value in form.data.items() if name not in _NOT_PASSED_ON
    }


@signup_bp.route("/signup/", methods=["GET", "POST"])
def show_signup_form():
    if current_user.is_authenticated:
        return redirect(landing_url())

    form = SignupForm()
    if form.validate_on_submit():
        email = (form.email.data or "").strip()
        if not authentication_service.is_email_available(email):
            flash(_("Email %(email)s is already in use", email=email), "danger")
            return render_template("signup/signup_form.html", form=form)

        try:
            # A public signup always mints a plain user; whether it opens
            # at once is auth's call (active is left out on purpose).
            user = authentication_service.create_user(
                email=email,
                password=form.password.data,
                role="user",
                **_extra_fields(form),
            )
        except IntegrityError as exc:
            db.session.rollback()
            if "Duplicate entry" in str(exc):
                flash(_("Email %(email)s is already in use", email=email), "danger")
            else:
                flash(_("Error creating user"), "danger")
            return render_template("signup/signup_form.html", form=form)

        # The account is open unless the product confirms addresses first
        # (auth decides, see EMAIL_CONFIRMATION_SERVICE). An open account is
        # logged in straight away and goes where a login would have sent it;
        # one waiting for its confirmation is told where the link went, on
        # the login page it will need next.
        if user.active:
            login_user(user)
            flash(_("Your account was created and you are logged in."), "success")
            return redirect(landing_url())

        flash(
            _(
                "Your account was created. We sent a confirmation link to "
                "%(email)s. Follow it to activate the account, then log in.",
                email=user.email,
            ),
            "info",
        )
        return redirect(url_for("auth.login"))

    return render_template("signup/signup_form.html", form=form)
