from copy import deepcopy
from threading import RLock


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, dict] = {}
        self._lock = RLock()

    def create(self, upload_id: str, session: dict) -> dict:
        with self._lock:
            stored = deepcopy(session)
            self._sessions[upload_id] = stored
            return deepcopy(stored)

    def get(self, upload_id: str) -> dict | None:
        with self._lock:
            session = self._sessions.get(upload_id)
            return deepcopy(session) if session else None

    def update(self, upload_id: str, session: dict) -> dict:
        with self._lock:
            if upload_id not in self._sessions:
                raise KeyError(upload_id)
            stored = deepcopy(session)
            self._sessions[upload_id] = stored
            return deepcopy(stored)

    def delete(self, upload_id: str) -> bool:
        with self._lock:
            return self._sessions.pop(upload_id, None) is not None


session_store = SessionStore()
