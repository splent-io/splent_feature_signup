from flask import flash, render_template, redirect
from flask_babel import gettext as _
from flask_login import current_user
from sqlalchemy.exc import IntegrityError

from splent_io.splent_feature_signup import signup_bp
from splent_io.splent_feature_signup.forms import SignupForm
from splent_io.splent_feature_auth.routes import landing_url
from splent_io.splent_feature_auth.services import AuthenticationService
from splent_framework.db import db


authentication_service = AuthenticationService()


@signup_bp.route("/signup/", methods=["GET", "POST"])
def show_signup_form():
    if current_user.is_authenticated:
        return redirect(landing_url())

    form = SignupForm()
    if form.validate_on_submit():
        email = form.email.data
        if not authentication_service.is_email_available(email):
            flash(_("Email %(email)s is already in use", email=email), "danger")
            return render_template("signup/signup_form.html", form=form)

        try:
            authentication_service.create_user(**form.data)
        except IntegrityError as exc:
            db.session.rollback()
            if "Duplicate entry" in str(exc):
                flash(_("Email %(email)s is already in use", email=email), "danger")
            else:
                flash(_("Error creating user"), "danger")
            return render_template("signup/signup_form.html", form=form)

        return redirect(landing_url())

    return render_template("signup/signup_form.html", form=form)
