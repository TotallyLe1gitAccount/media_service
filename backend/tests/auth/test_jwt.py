from datetime import datetime, timedelta, timezone

import pytest

from auth.security import decode_token, generate_access_token


@pytest.fixture
def token_data():
    return {"sub": "foo",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=10)}

def test_generate_token(token_data):
    res = generate_access_token(token_data)
    
    assert res

def test_generate_token_sets_new_exp(token_data):
    old_exp = token_data["exp"].timestamp()
    token = generate_access_token(token_data)
    res = decode_token(token)

    assert res["exp"] > old_exp   


def test_decode_token_returns_proper_sub(token_data):
    token = generate_access_token(token_data)
    res = decode_token(token)
    
    assert res['sub'] == token_data['sub']

def test_decode_invalid_token_returns_none():
    token = "foo"
    res = decode_token(token)

    assert res is None