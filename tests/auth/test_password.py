import pytest

from auth.security import hash_password, verify_password


def test_hash_password_not_equals_password():
    password = "foo"
    hashed = hash_password(password)
    assert hashed != password

@pytest.mark.parametrize(
        "plain_password, hashed_password, expected", [
        ("foo", hash_password("foo"), True),
        ("bar", hash_password("foo"), False),
        ("", hash_password(""), True)
    ],
        ids=[
        "valid_password",
        "wrong_password",
        "empty_password",
    ],)
def test_verify_password(plain_password, hashed_password, expected):
    res = verify_password(plain_password, hashed_password)
    assert res == expected