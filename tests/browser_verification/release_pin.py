"""This spec's approved explicit release pin for its real-browser acceptance tests."""

from typing import TypedDict


class ReleasePin(TypedDict):
    release_tag: str
    trusted_release_sha256: str
    trust_source: str


# explicit-tag-pin-amendment.md, "Acceptance pin rule for this spec". Moving this pin is a
# separate reviewed change that re-reviews both frozen visual profiles first.
PIN = ReleasePin(
    release_tag="v0.7.0",
    trusted_release_sha256="ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27",
    trust_source="approved browser-verification explicit-tag pin 2026-11-30",
)
