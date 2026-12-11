"""Startup advice about authentication."""

from __future__ import annotations


def test_no_key_warns_and_points_at_the_free_key_page(make_settings):
    warning = make_settings(api_key=None, email=None).auth_warning()
    assert warning is not None
    assert "https://openalex.org/settings/api" in warning


def test_an_email_alone_still_warns(make_settings):
    # OpenAlex's current pricing ties the larger daily budget to an API key,
    # not to a mailto address, so an email must not silence the advice.
    assert make_settings(api_key=None, email="a@example.com").auth_warning() is not None


def test_a_key_silences_the_warning(make_settings):
    assert make_settings(api_key="k" * 20).auth_warning() is None
