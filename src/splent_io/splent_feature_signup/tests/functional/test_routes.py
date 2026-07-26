"""
Functional tests for splent_feature_signup.

Functional tests use Flask's test client to exercise full HTTP
request/response cycles (GET, POST, redirects, rendered HTML).
"""


def test_signup_form_is_reachable(test_client):
    """The canonical route carries a trailing slash."""
    response = test_client.get("/signup/")
    assert response.status_code == 200


def test_signup_without_the_trailing_slash_redirects_to_the_form(test_client):
    """Werkzeug answers the slash-less form with a permanent redirect, so a
    bare /signup must still land on the form rather than dead-end."""
    response = test_client.get("/signup", follow_redirects=True)
    assert response.status_code == 200
    assert response.request.path == "/signup/"
