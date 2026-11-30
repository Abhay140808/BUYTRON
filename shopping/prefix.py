"""Request-scoped prefix ingestion with ordered, idempotent event support."""


class PrefixManager:
    def __init__(self):
        self.reset()

    def reset(self):
        self.words = []
        self.version = 0
        self._seen = set()

    def push(self, word, event_id=None):
        if not isinstance(word, str) or not word:
            raise ValueError("Each prefix event must contain one non-empty word")
        if event_id is not None:
            if event_id in self._seen:
                return False
            self._seen.add(event_id)
        self.words.append(word)
        self.version += 1
        return True
