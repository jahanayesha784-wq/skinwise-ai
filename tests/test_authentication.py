"""Authentication tests: signup, login, invalid password, duplicates, password update."""

from __future__ import annotations

from pathlib import Path

from database.init_db import init_and_seed_database
from database.schema import User
from src.authentication import AuthService


def _make_auth(tmp_path: Path) -> AuthService:
    db = init_and_seed_database(database_url=f"sqlite:///{(tmp_path / 'auth.db').as_posix()}")
    return AuthService(db)


def test_register_and_login_with_bcrypt_hash(tmp_path: Path) -> None:
    auth = _make_auth(tmp_path)
    reg = auth.register_user("aisha_khan", "Aisha@example.com", "SkinWise123", full_name="Aisha Khan")
    assert reg.success is True
    assert reg.user_id is not None

    # Confirm plain-text password is NOT stored in DB
    with auth.db.session_scope() as session:
        u = session.get(User, reg.user_id)
        assert u is not None
        assert u.password_hash != "SkinWise123"
        assert u.password_hash.startswith("$2b$")

    # Login by username and email
    login_u = auth.authenticate_user("aisha_khan", "SkinWise123")
    assert login_u.success is True
    login_e = auth.authenticate_user("aisha@example.com", "SkinWise123")
    assert login_e.success is True


def test_invalid_password_and_duplicate_account_rejected(tmp_path: Path) -> None:
    auth = _make_auth(tmp_path)
    auth.register_user("zainab_01", "zainab@example.com", "SecurePass9")

    dup_user = auth.register_user("zainab_01", "other@example.com", "SecurePass9")
    assert dup_user.success is False
    assert "already exists" in dup_user.message.lower()

    dup_email = auth.register_user("another_user", "ZAINAB@example.com", "SecurePass9")
    assert dup_email.success is False

    bad_pw = auth.authenticate_user("zainab_01", "WrongPass1")
    assert bad_pw.success is False
    assert "invalid credentials" in bad_pw.message.lower()


def test_weak_password_and_password_update(tmp_path: Path) -> None:
    auth = _make_auth(tmp_path)
    weak = auth.register_user("bilal_99", "bilal@example.com", "short")
    assert weak.success is False

    reg = auth.register_user("bilal_99", "bilal@example.com", "OldPass123")
    assert reg.success is True and reg.user_id is not None

    wrong_curr = auth.update_password(reg.user_id, "WrongOld1", "NewPass456")
    assert wrong_curr.success is False

    ok_upd = auth.update_password(reg.user_id, "OldPass123", "NewPass456")
    assert ok_upd.success is True
    assert auth.authenticate_user("bilal_99", "OldPass123").success is False
    assert auth.authenticate_user("bilal_99", "NewPass456").success is True
