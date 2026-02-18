"""Query memory and session manager for chat context."""

from typing import Any, Dict, List


class QueryMemory:
    """Holds messages, schema cache, and query results for one session."""

    def __init__(self) -> None:
        self.messages: List[Dict] = []
        self.schema_cache: Dict[str, Any] = {}
        self.query_results: Dict[str, Any] = {}

    def add_message(self, message: Dict) -> None:
        self.messages.append(message)
        if len(self.messages) > 20:
            self.messages = self.messages[-20:]

    def get_context(self) -> List[Dict]:
        return self.messages

    def cache_schema(self, node_type: str, schema_info: Any) -> None:
        self.schema_cache[node_type] = schema_info

    def get_cached_schema(self, node_type: str) -> Any:
        return self.schema_cache.get(node_type)

    def store_query_result(self, query_id: str, result: Any) -> None:
        self.query_results[query_id] = result

    def get_query_result(self, query_id: str) -> Any:
        return self.query_results.get(query_id)

    def get_formatted_context(self) -> str:
        lines = []
        for msg in self.messages:
            if isinstance(msg, dict) and "role" in msg and "content" in msg:
                lines.append(f"{msg['role'].capitalize()}: {msg['content']}")
        return "\n\n".join(lines)


class SessionManager:
    """Maps session_id -> QueryMemory."""

    def __init__(self) -> None:
        self.sessions: Dict[str, QueryMemory] = {}

    def get_or_create_session(self, session_id: str) -> QueryMemory:
        if session_id not in self.sessions:
            self.sessions[session_id] = QueryMemory()
        return self.sessions[session_id]

    def delete_session(self, session_id: str) -> None:
        if session_id in self.sessions:
            del self.sessions[session_id]

    def get_all_session_ids(self) -> List[str]:
        return list(self.sessions.keys())


session_manager = SessionManager()
