from flask import flash, render_template, redirect, request, url_for
from flask_babel import gettext as _
from flask_login import current_user, login_user
from sqlalchemy.exc import IntegrityError

from splent_io.splent_feature_signup import signup_bp
from splent_io.splent_feature_signup.forms import RESERVED_FIELD_NAMES, signup_form
from splent_io.splent_feature_auth.routes import landing_url, safe_next_url
from splent_framework.db import db
from splent_framework.front import guarded_form
from splent_framework.guard import RATE_LIMITED, form_guard
from splent_framework.services.service_locator import service_proxy


# Through the locator, so a feature that refines AuthenticationService is
# the one that creates the account.
authentication_service = service_proxy("AuthenticationService")

# What the form carries that is not for the listeners of user-registered:
# the credentials, which go to create_user by name (the second password box
# only ever repeats the first), and the form's plumbing.
_FORM_OWN = {"email", "password", "confirm_password", "next", "submit", "csrf_token"}

# A registered field cannot take one of these names (see forms.py), and a
# field a subclass of the form adds is still kept out here.
_NOT_PASSED_ON = _FORM_OWN | RESERVED_FIELD_NAMES


def _extra_fields(form) -> dict:
    """Whatever other features added to the form (a profile's name, say),
    for the user-registered signal to carry."""
    return {
        name: value for name, value in form.data.items() if name not in _NOT_PASSED_ON
    }


# Sign-ups one address may make an hour (SIGNUP_MAX_PER_HOUR), far above a
# classroom behind one address, and the veto of signup-submitting, the signal
# a captcha listens to.
signup_guard = form_guard(
    "signup", "splent_feature_signup", per_address=200, setting="SIGNUP_MAX_PER_HOUR"
)


def _form_page(form):
    return render_template("signup/signup_form.html", form=form)


@signup_bp.route("/signup/", methods=["GET", "POST"])
@guarded_form
def show_signup_form():
    if current_user.is_authenticated:
        return redirect(safe_next_url(request.args.get("next")) or landing_url())

    form = signup_form()
    # The same rule as the login: a link that asks for the sign-up on the way
    # to a page (/signup/?next=/the/page) ends up on that page, and anything
    # that is not a path on this site is ignored.
    form.next.data = safe_next_url(form.next.data) or safe_next_url(
        request.args.get("next")
    )
    if form.validate_on_submit():
        # After the form is valid, so a mistyped password costs no captcha
        # check, and before the address is looked up, so a refused attempt
        # learns nothing about which addresses have an account.
        refused = signup_guard.check()
        if refused:
            if refused.reason == RATE_LIMITED:
                flash(
                    _("Too many sign-ups from this address. Try again later."), "danger"
                )
            else:
                flash(
                    _("We could not verify this sign-up. Please try again."), "danger"
                )
            return _form_page(form)

        email = (form.email.data or "").strip()
        if not authentication_service.is_email_available(email):
            flash(_("Email %(email)s is already in use", email=email), "danger")
            return _form_page(form)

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
            return _form_page(form)

        # The account is open unless the product confirms addresses first
        # (auth decides, see EMAIL_CONFIRMATION_SERVICE). An open account is
        # logged in straight away and goes where it was heading, or where a
        # login would have sent it; one waiting for its confirmation is told
        # where the link went, on the login page it will need next, which
        # keeps where it was heading for after that login.
        if user.active:
            login_user(user)
            flash(_("Your account was created and you are logged in."), "success")
            return redirect(form.next.data or landing_url())

        flash(
            _(
                "Your account was created. We sent a confirmation link to "
                "%(email)s. Follow it to activate the account, then log in.",
                email=user.email,
            ),
            "info",
        )
        return redirect(url_for("auth.login", next=form.next.data or None))

    return _form_page(form)
