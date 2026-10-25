import pytest

from user_core.validation import is_username_allowed


@pytest.mark.parametrize("username", ["seed_alice", "WitzWurm", "Flachwitzfan"])
def test_harmless_usernames_are_allowed(username):
    assert is_username_allowed(username)


@pytest.mark.parametrize("username", ["Hitler", "hitler", "Rassenhygienne", "NSDAP"])
def test_blacklisted_terms_and_near_misses_are_rejected(username):
    assert not is_username_allowed(username)


def test_threshold_controls_how_close_a_near_miss_may_get():
    assert is_username_allowed("Hitlex", threshold=0.95)
    assert not is_username_allowed("Hitlex", threshold=0.8)
