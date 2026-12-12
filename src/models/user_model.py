from werkzeug.security import generate_password_hash, check_password_hash

from src.extensions import db
from src.models.db_schemes.user import User


class UserModel:

    @staticmethod
    def create(username: str, email: str, password: str) -> User:
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
        )

        db.session.add(user)
        db.session.flush()

        return user

    @staticmethod
    def get_by_id(user_id: int) -> User | None:
        return db.session.get(User, user_id)

    @staticmethod
    def get_by_username(username: str) -> User | None:
        return User.query.filter_by(username=username).first()

    @staticmethod
    def get_by_email(email: str) -> User | None:
        return User.query.filter_by(email=email).first()

    @staticmethod
    def check_password(user: User, password: str) -> bool:
        return check_password_hash(user.password_hash, password)

    @staticmethod
    def set_password(user: User, password: str) -> None:
        user.password_hash = generate_password_hash(password)
