from app.auth import authenticate_local_user, verify_session_token
from app.config import get_settings


def test_authenticate_local_user_supports_non_ascii_password(monkeypatch, tmp_path):
    user_file = tmp_path / "app-user.json"
    username = "test-user@example.invalid"
    password = "test-password-\u00a3"
    user_file.write_text(f'{{"username":"{username}","password":"{password}"}}', encoding="utf-8")
    monkeypatch.setenv("APP_USER_FILE", str(user_file))
    monkeypatch.setenv("APP_SESSION_SECRET", "unit-test-secret")
    get_settings.cache_clear()
    try:
        token = authenticate_local_user(username, password)
        assert verify_session_token(token) == username
    finally:
        get_settings.cache_clear()