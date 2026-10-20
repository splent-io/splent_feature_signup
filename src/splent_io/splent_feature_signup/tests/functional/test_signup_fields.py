"""Fields another feature asks for on the sign-up form.

A product that wanted a name and a surname at sign-up used to reach into
SignupForm and set attributes on the class, and a captcha did the same with a
mandatory field of its own, so a product with the captcha and without that
patch refused every sign-up. register_signup_field is the way in now: the
form a request gets is SignupForm plus what is registered, every registered
field is drawn and validated, and its value travels on user-registered.
"""

from wtforms import BooleanField, StringField
from wtforms.validators import DataRequired, Length

from splent_framework.signals.registry import get_signal
from splent_io.splent_feature_auth.models import User
from splent_framework.db import db
from splent_io.splent_feature_signup.forms import (
    register_signup_field,
    remove_signup_field,
)

FORM = {"email": "ada@example.com", "password": "analytical"}


def _account(test_client, email="ada@example.com"):
    with test_client.application.app_context():
        return db.session.query(User).filter_by(email=email).first()


def _name_and_surname():
    register_signup_field(
        "name", StringField("Name", validators=[DataRequired()]), order=10
    )
    register_signup_field(
        "surname", StringField("Surname", validators=[DataRequired()]), order=20
    )


def _heard_on_user_registered(test_client, data):
    heard = []

    def receiver(sender, user, **kwargs):
        heard.append((user.email, kwargs))

    signal = get_signal("user-registered")
    signal.connect(receiver)
    try:
        response = test_client.post("/signup/", data=data)
    finally:
        signal.disconnect(receiver)
    return response, heard


def test_a_registered_field_is_asked_for(test_client):
    _name_and_surname()

    html = test_client.get("/signup/").get_data(as_text=True)

    assert 'name="name"' in html
    assert 'name="surname"' in html


def test_fields_are_drawn_in_their_order(test_client):
    """name at 10 and surname at 20 come before the address (100) and the
    password (200), and a field without an order goes after them."""
    register_signup_field("affiliation", StringField("Affiliation"))
    _name_and_surname()

    html = test_client.get("/signup/").get_data(as_text=True)
    positions = [
        html.index(f'name="{name}"')
        for name in ("name", "surname", "email", "password", "affiliation")
    ]

    assert positions == sorted(positions)
    assert html.index('name="affiliation"') < html.index('name="submit"')


def test_registered_values_travel_on_user_registered(test_client):
    _name_and_surname()

    response, heard = _heard_on_user_registered(
        test_client, {**FORM, "name": "Ada", "surname": "Lovelace"}
    )

    assert response.status_code == 302
    assert heard == [("ada@example.com", {"name": "Ada", "surname": "Lovelace"})]


def test_a_registered_field_is_validated_with_the_form(test_client):
    _name_and_surname()

    response = test_client.post("/signup/", data={**FORM, "name": "Ada"})

    assert response.status_code == 200
    assert b"This field is required." in response.data
    assert _account(test_client) is None


def test_a_field_registered_after_signup_loaded_is_asked_for_at_once(test_client):
    """The form is built when a request needs it, not when signup is
    imported, so the order the product loads its features in does not
    matter."""
    test_client.get("/signup/")
    register_signup_field("nickname", StringField("Nickname"))

    html = test_client.get("/signup/").get_data(as_text=True)

    assert 'name="nickname"' in html


def test_registering_a_name_again_replaces_the_field(test_client):
    register_signup_field("nickname", StringField("Nickname"))
    register_signup_field("nickname", StringField("What should we call you"))

    html = test_client.get("/signup/").get_data(as_text=True)

    assert html.count('name="nickname"') == 1
    assert "What should we call you" in html


def test_a_removed_field_is_no_longer_asked_for(test_client):
    _name_and_surname()
    remove_signup_field("surname")

    html = test_client.get("/signup/").get_data(as_text=True)

    assert 'name="name"' in html
    assert 'name="surname"' not in html


def test_a_field_keeps_its_own_placeholder_and_help(test_client):
    """The page fills placeholders only for its own fields, so it does not
    wipe the one a registered field brings."""
    register_signup_field(
        "orcid",
        StringField(
            "ORCID",
            validators=[Length(max=19)],
            render_kw={"placeholder": "0000-0000-0000-0000"},
            description="Optional, shown on your public profile.",
        ),
    )

    html = test_client.get("/signup/").get_data(as_text=True)

    assert 'placeholder="0000-0000-0000-0000"' in html
    assert "Optional, shown on your public profile." in html


def test_a_checkbox_is_drawn_as_one_and_can_be_required(test_client):
    """A terms box, say, which the visitor must tick to sign up."""
    register_signup_field(
        "terms",
        BooleanField("I accept the terms", validators=[DataRequired()]),
        order=400,
    )

    html = test_client.get("/signup/").get_data(as_text=True)
    assert 'class="form-check-input"' in html
    assert 'type="checkbox"' in html

    refused = test_client.post("/signup/", data=FORM)
    assert refused.status_code == 200
    assert _account(test_client) is None

    accepted = test_client.post("/signup/", data={**FORM, "terms": "y"})
    assert accepted.status_code == 302
    assert _account(test_client) is not None
