"""register_signup_field refuses what would break the form or the account.

A field is registered when a feature loads, so a mistake there stops the
product at start-up with a message that says what to change, instead of
showing up later as a sign-up that hands the visitor a role, hides one of
the form's attributes or never validates.
"""

import pytest
from wtforms import StringField

from splent_io.splent_feature_signup import forms
from splent_io.splent_feature_signup.forms import (
    DEFAULT_FIELD_ORDER,
    SignupForm,
    register_signup_field,
    remove_signup_field,
    signup_form_class,
)


@pytest.fixture(autouse=True)
def no_registered_fields(monkeypatch):
    monkeypatch.setattr(forms, "_registered", {})
    monkeypatch.setattr(forms, "_built", None)


@pytest.mark.parametrize("name", ["role", "active", "user", "sender"])
def test_names_that_decide_the_account_or_the_signal_are_refused(name):
    with pytest.raises(ValueError, match="never"):
        register_signup_field(name, StringField(name))


@pytest.mark.parametrize(
    "name", ["email", "password", "confirm_password", "next", "submit", "csrf_token"]
)
def test_the_forms_own_fields_cannot_be_taken(name):
    with pytest.raises(ValueError, match="sign-up form itself"):
        register_signup_field(name, StringField(name))


@pytest.mark.parametrize(
    "name", ["data", "errors", "validate", "hidden_tag", "meta", "form_errors"]
)
def test_a_name_that_would_hide_part_of_the_form_is_refused(name):
    with pytest.raises(ValueError, match="attribute of the form"):
        register_signup_field(name, StringField(name))


@pytest.mark.parametrize("name", ["_secret", "two words", "1st", "", None])
def test_a_name_must_be_a_plain_identifier(name):
    with pytest.raises(ValueError, match="cannot name a sign-up field"):
        register_signup_field(name, StringField("x"))


def test_the_field_must_be_unbound():
    with pytest.raises(TypeError, match="unbound field"):
        register_signup_field("name", "Name")


def test_nothing_is_registered_when_refused():
    with pytest.raises(ValueError):
        register_signup_field("role", StringField("Role"))

    assert signup_form_class() is SignupForm


def test_without_registered_fields_the_class_is_signupform_itself():
    assert signup_form_class() is SignupForm


def test_a_registered_field_is_on_the_class_built_from_signupform():
    register_signup_field("name", StringField("Name"), order=10)

    built = signup_form_class()

    assert issubclass(built, SignupForm)
    assert built is not SignupForm
    assert hasattr(built, "name")
    assert built._field_order["name"] == 10
    # SignupForm itself is left as it was.
    assert not hasattr(SignupForm, "name")
    assert "name" not in SignupForm._field_order


def test_a_field_without_an_order_goes_after_the_password():
    register_signup_field("nickname", StringField("Nickname"))

    assert signup_form_class()._field_order["nickname"] == DEFAULT_FIELD_ORDER
    assert DEFAULT_FIELD_ORDER > SignupForm._field_order["password"]


def test_removing_a_field_takes_it_off_the_next_form():
    register_signup_field("nickname", StringField("Nickname"))
    remove_signup_field("nickname")
    remove_signup_field("never-registered")

    assert signup_form_class() is SignupForm


# ── The class is built once for each state of the registry ──────────────────


def test_the_same_fields_give_the_same_class():
    register_signup_field("name", StringField("Name"), order=10)

    assert signup_form_class() is signup_form_class()


def test_registering_another_field_gives_a_new_class_with_it():
    register_signup_field("name", StringField("Name"), order=10)
    first = signup_form_class()

    register_signup_field("nickname", StringField("Nickname"))
    second = signup_form_class()

    assert second is not first
    assert hasattr(second, "nickname") and not hasattr(first, "nickname")
    assert signup_form_class() is second


def test_replacing_a_field_gives_a_class_with_the_new_one():
    register_signup_field("name", StringField("Name"), order=10)
    first = signup_form_class()
    replacement = StringField("Full name")

    register_signup_field("name", replacement, order=10)

    assert signup_form_class() is not first
    assert signup_form_class().name is replacement


def test_a_new_order_gives_a_class_with_the_new_order():
    field = StringField("Name")
    register_signup_field("name", field, order=10)
    signup_form_class()

    register_signup_field("name", field, order=250)

    assert signup_form_class()._field_order["name"] == 250


def test_removing_the_new_field_gives_the_earlier_fields_back():
    register_signup_field("name", StringField("Name"), order=10)
    register_signup_field("nickname", StringField("Nickname"))
    signup_form_class()

    remove_signup_field("nickname")

    assert not hasattr(signup_form_class(), "nickname")
    assert hasattr(signup_form_class(), "name")
