# backend/tests/test_auth.py

from jose import jwt
from app.auth import create_access_token, SECRET_KEY, ALGORITHM

def test_create_access_token():
    """
    Tests if the access token is created with the correct data.
    """
    email = "test@example.com"
    data_to_encode = {"sub": email}

    # 1. Create the token
    token = create_access_token(data=data_to_encode)

    assert isinstance(token, str)

    # 2. Decode the token to verify its contents
    decoded_payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

    # 3. Assert that the decoded email matches the original email
    assert decoded_payload.get("sub") == email