"""Secure authentication service using bcrypt password hashing."""

from __future__ import annotations

from dataclasses import dataclass

import bcrypt
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from database.schema import User, UserProfile
from src.database import DatabaseManager
from src.validation import validate_email, validate_password, validate_username


@dataclass
class AuthResult:
    """Structured outcome for register, login, and password update actions."""

    success: bool
    message: str
    user_id: int | None = None
    username: str | None = None
    email: str | None = None
    full_name: str | None = None


def hash_password(plain_password: str) -> str:
    """Hash a password securely with bcrypt and a random per-user salt."""
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a candidate password against a stored bcrypt hash."""
    if not plain_password or not stored_hash:
        return False
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), stored_hash.encode("utf-8"))
    except ValueError:
        return False


class AuthService:
    """Handles account registration, login, and secure password updates."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db = db_manager

    def register_user(
        self,
        username: str,
        email: str,
        password: str,
        full_name: str = "",
    ) -> AuthResult:
        """Create a new user account and empty skin profile safely."""
        ok_u, u_val = validate_username(username)
        if not ok_u:
            return AuthResult(success=False, message=u_val)

        ok_e, e_val = validate_email(email)
        if not ok_e:
            return AuthResult(success=False, message=e_val)

        ok_p, p_msg = validate_password(password)
        if not ok_p:
            return AuthResult(success=False, message=p_msg)

        pw_hash = hash_password(password)
        clean_name = (full_name or "").strip()[:120]

        with self.db.session_scope() as session:
            existing = session.scalar(
                select(User).where(or_(User.username == u_val, User.email == e_val))
            )
            if existing is not None:
                return AuthResult(
                    success=False,
                    message="An account with that username or email already exists.",
                )

            user = User(
                username=u_val,
                email=e_val,
                full_name=clean_name,
                password_hash=pw_hash,
            )
            session.add(user)
            session.flush()
            session.add(UserProfile(user_id=user.id))
            return AuthResult(
                success=True,
                message="Account created successfully.",
                user_id=user.id,
                username=user.username,
                email=user.email,
                full_name=user.full_name,
            )

    def authenticate_user(self, identifier: str, password: str) -> AuthResult:
        """Authenticate by username or email with constant generic failure message."""
        clean_id = (identifier or "").strip()
        if not clean_id or not password:
            return AuthResult(success=False, message="Please enter both username/email and password.")

        with self.db.session_scope() as session:
            user = session.scalar(
                select(User).where(
                    or_(User.username == clean_id, User.email == clean_id.lower())
                )
            )
            if user is None or not user.is_active or not verify_password(password, user.password_hash):
                return AuthResult(success=False, message="Invalid credentials. Please check your details and try again.")
            return AuthResult(
                success=True,
                message="Logged in successfully.",
                user_id=user.id,
                username=user.username,
                email=user.email,
                full_name=user.full_name,
            )

    def update_password(
        self,
        user_id: int,
        current_password: str,
        new_password: str,
    ) -> AuthResult:
        """Verify current password and update to a new hashed password for user_id."""
        ok_p, p_msg = validate_password(new_password)
        if not ok_p:
            return AuthResult(success=False, message=p_msg)

        with self.db.session_scope() as session:
            user = session.get(User, user_id)
            if user is None:
                return AuthResult(success=False, message="Account not found.")
            if not verify_password(current_password, user.password_hash):
                return AuthResult(success=False, message="Current password is incorrect.")
            user.password_hash = hash_password(new_password)
            return AuthResult(success=True, message="Password updated successfully.", user_id=user.id)
