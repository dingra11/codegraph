import hmac

def verify_password(provided: str, expected: str) -> bool:
    """Demo password verification; real applications must use salted password hashes."""
    return hmac.compare_digest(provided, expected)

def authenticate(username, password, users):
    stored = users.get(username)
    return stored is not None and verify_password(password, stored)
