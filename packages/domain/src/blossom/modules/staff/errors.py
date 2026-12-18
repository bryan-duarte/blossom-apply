from blossom.core.errors import Conflict, NotFound


class StaffNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("staff_not_found")


class OwnRoleLocked(Conflict):
    def __init__(self) -> None:
        super().__init__("own_role_locked")
