"""A sign-up on the way to a page ends up on that page.

The login already honoured /login?next=<the page>, and the sign-up dropped
it: a visitor who met a gate, had no account and signed up landed on the home
page and had to find the page again. The sign-up now follows a next that is
a path on this site, with auth's own rule, and ignores anything else.
"""

import pytest
from flask import url_for

from splent_framework.db import db
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_auth.routes import landing_url
from splent_io.splent_feature_auth.services import EMAIL_CONFIRMATION_SERVICE

FORM = {"email": "ada@example.com", "password": "analytical"}
TARGET = "/account"


class _Confirmation:
    """Stands in for the service a confirmation feature registers."""


@pytest.fixture
def with_confirmation(test_client, monkeypatch):
    monkeypatch.setitem(
        test_client.application.splent_services,
        EMAIL_CONFIRMATION_SERVICE,
        _Confirmation,
    )
    return test_client


def _url(test_client, endpoint, **values):
    with test_client.application.test_request_context():
        return url_for(endpoint, **values)


def _landing(test_client):
    with test_client.application.test_request_context():
        return landing_url()


def test_the_page_carries_where_the_visitor_is_heading(test_client):
    html = test_client.get(f"/signup/?next={TARGET}").get_data(as_text=True)

    assert f'name="next" type="hidden" value="{TARGET}"' in html


def test_after_signing_up_the_visitor_lands_on_that_page(test_client):
    response = test_client.post(f"/signup/?next={TARGET}", data=FORM)

    assert response.status_code == 302
    assert response.headers["Location"] == TARGET


def test_the_page_travels_in_the_form_too(test_client):
    """A form posted back without the query string still knows it."""
    response = test_client.post("/signup/", data={**FORM, "next": TARGET})

    assert response.status_code == 302
    assert response.headers["Location"] == TARGET


def test_a_refused_attempt_keeps_where_the_visitor_was_heading(test_client):
    refused = test_client.post(
        "/signup/",
        data={"email": "ada@example.com", "password": "short", "next": TARGET},
    )
    assert f'value="{TARGET}"' in refused.get_data(as_text=True)


@pytest.mark.parametrize(
    "elsewhere",
    [
        "https://evil.example/",
        "//evil.example/",
        "/\\evil.example/",
        "javascript:alert(1)",
        "account",
    ],
)
def test_anything_but_a_path_on_this_site_is_ignored(test_client, elsewhere):
    response = test_client.post("/signup/", data={**FORM, "next": elsewhere})

    assert response.status_code == 302
    assert response.headers["Location"] == _landing(test_client)


def test_without_a_next_the_visitor_lands_where_a_login_would_send_them(
    test_client,
):
    response = test_client.post("/signup/", data=FORM)

    assert response.headers["Location"] == _landing(test_client)


def test_waiting_for_confirmation_the_login_keeps_where_it_was_heading(
    with_confirmation,
):
    response = with_confirmation.post(f"/signup/?next={TARGET}", data=FORM)

    assert response.status_code == 302
    assert response.headers["Location"] == _url(
        with_confirmation, "auth.login", next=TARGET
    )


def test_waiting_for_confirmation_without_a_next_goes_to_the_bare_login(
    with_confirmation,
):
    response = with_confirmation.post("/signup/", data=FORM)

    assert response.headers["Location"] == _url(with_confirmation, "auth.login")


def test_someone_already_logged_in_goes_on_to_that_page(test_client):
    test_client.post("/signup/", data=FORM)

    response = test_client.get(f"/signup/?next={TARGET}")

    assert response.status_code == 302
    assert response.headers["Location"] == TARGET


def test_someone_already_logged_in_is_not_sent_elsewhere(test_client):
    test_client.post("/signup/", data=FORM)

    response = test_client.get("/signup/?next=https://evil.example/")

    assert response.headers["Location"] == _landing(test_client)


def test_the_login_link_on_the_sign_up_page_keeps_it(test_client):
    html = test_client.get(f"/signup/?next={TARGET}").get_data(as_text=True)

    assert f'href="{_url(test_client, "auth.login", next=TARGET)}"' in html


def test_the_sign_up_link_on_the_login_page_keeps_it(test_client):
    html = test_client.get(f"/login?next={TARGET}").get_data(as_text=True)

    assert f'href="{_url(test_client, "signup.show_signup_form", next=TARGET)}"' in html


def test_the_sign_up_link_on_the_login_page_keeps_it_after_a_wrong_password(
    test_client,
):
    with test_client.application.app_context():
        db.session.add(
            User(email="grace@example.com", password="cobol-1959", active=True)
        )
        db.session.commit()

    html = test_client.post(
        "/login",
        data={"email": "grace@example.com", "password": "wrong", "next": TARGET},
    ).get_data(as_text=True)

    assert f'href="{_url(test_client, "signup.show_signup_form", next=TARGET)}"' in html


def test_the_sign_up_link_on_the_login_page_drops_an_unsafe_next(test_client):
    html = test_client.get("/login?next=https://evil.example/").get_data(as_text=True)

    assert f'href="{_url(test_client, "signup.show_signup_form")}"' in html
