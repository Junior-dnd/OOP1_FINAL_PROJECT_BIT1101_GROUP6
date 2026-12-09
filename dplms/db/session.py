"""Who is signed in right now (filled after a successful login)."""


class Session:
    user_id: int | None = None
    full_name: str = ""
    role_name: str = ""          # ADMIN / OFFICER / APPLICANT
    applicant_id: int | None = None

    @classmethod
    def start(cls, user: dict) -> None:
        cls.user_id = user["user_id"]
        cls.full_name = user["full_name"]
        cls.role_name = user["role_name"]
        cls.applicant_id = user.get("applicant_id")

    @classmethod
    def clear(cls) -> None:
        cls.user_id = None
        cls.full_name = ""
        cls.role_name = ""
        cls.applicant_id = None

    @classmethod
    def is_staff(cls) -> bool:
        return cls.role_name in ("ADMIN", "OFFICER")
