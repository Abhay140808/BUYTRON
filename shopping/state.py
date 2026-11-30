"""Request-scoped, versioned intent state with explicit evidence provenance."""

from dataclasses import dataclass, field
from typing import Optional

from .correction_cues import cue_latch_signal, cue_release_signal
from .prefix import PrefixManager


@dataclass(frozen=True)
class SlotEvidence:
    value: object
    status: str
    strength: str
    provenance: str
    confidence: float
    source_prefix_version: int


@dataclass
class RequestState:
    prefix: PrefixManager = field(default_factory=PrefixManager)
    slots: dict = field(default_factory=dict)
    history: list = field(default_factory=list)
    intent: dict = field(default_factory=dict)
    alternatives: dict = field(default_factory=dict)
    soft_preferences: dict = field(default_factory=dict)
    repair_cue_active: bool = False
    repair_cue_started_at: Optional[int] = None
    repair_cue_snapshot: dict = field(default_factory=dict)
    repair_cue_intent_snapshot: dict = field(default_factory=dict)
    repair_cue_kind: Optional[str] = None

    @property
    def words(self):
        return self.prefix.words

    @property
    def prefix_version(self):
        return self.prefix.version

    @property
    def tokens_since_repair(self):
        """Tokens elapsed since the last user-initiated slot correction.

        A 'corrected' event is recorded in history only when the parser
        detects a repair marker in the recent word stream AND a slot value
        changed (provenance == 'corrected' in SlotEvidence).  Plain ADD or
        parser-internal REPLACE events do NOT set this flag.

        Returns 999 when no user correction has been observed in this
        request.  Returns 0 when the correction just happened.  Callers
        should block early commits while the value is below their guard
        threshold (typically 2–3 tokens after the correction landed).
        """
        last_corrected_version = None
        for entry in self.history:
            if entry.get("provenance") == "corrected":
                last_corrected_version = entry["version"]
        if last_corrected_version is None:
            return 999
        return self.prefix_version - last_corrected_version

    @property
    def correction_in_progress(self):
        """Whether a cue is latched or the parser has an unresolved correction."""
        return self.repair_cue_active or bool(self.intent.get("correction_pending", False))

    def observe(self, word, parser):
        self.prefix.push(word)
        previous = self.intent
        previous_filters = dict(previous.get("filters", {}))
        current = parser(self.words)
        confidence = current.get("confidence", 0.0)
        signal = cue_latch_signal(
            self.words, parser_pending=current.get("correction_pending", False))
        if signal and not self.repair_cue_active:
            self.repair_cue_active = True
            self.repair_cue_started_at = self.prefix_version
            self.repair_cue_snapshot = previous_filters
            self.repair_cue_intent_snapshot = dict(previous)
            self.repair_cue_intent_snapshot["filters"] = dict(previous_filters)
            self.repair_cue_kind = signal
            self.history.append({"version": self.prefix_version, "event": "CUE_LATCHED",
                                 "cue_kind": signal,
                                 "filters": dict(previous_filters)})
        corrected = self.repair_cue_active or signal is not None
        for name, value in current.get("filters", {}).items():
            old = self.slots.get(name)
            provenance = "corrected" if old and old.value != value and corrected else "explicit"
            evidence = SlotEvidence(value, "explicit", "hard", provenance,
                                    confidence, self.prefix_version)
            if old != evidence:
                event = "ADD"
                if old is not None:
                    event = "REPLACE"
                    if name == "max_price" and value < old.value:
                        event = "NARROW"
                self.slots[name] = evidence
                self.history.append({"version": self.prefix_version, "slot": name,
                                     "event": event,
                                     "value": value, "provenance": provenance})
        # Removed active filters represent retraction or unresolved ambiguity.
        for name in set(self.slots) - set(current.get("filters", {})):
            old = self.slots.pop(name)
            self.history.append({"version": self.prefix_version, "slot": name,
                                 "event": "NEGATE" if corrected else "RETRACT", "value": old.value,
                                 "provenance": "parser_resolution"})
        filters_after = dict(current.get("filters", {}))
        resolved_update = (
            self.repair_cue_active
            and self.repair_cue_started_at < self.prefix_version
            and filters_after != self.repair_cue_snapshot
            and not current.get("pending", False)
            and not current.get("ambiguous", False)
            and not current.get("correction_pending", False)
        )
        dismissed = (
            self.repair_cue_active
            and filters_after == self.repair_cue_snapshot
            and not current.get("ambiguous", False)
            and cue_release_signal(self.words)
        )
        if resolved_update or dismissed:
            self.repair_cue_active = False
            self.repair_cue_started_at = None
            self.repair_cue_snapshot = {}
            if dismissed:
                # The user explicitly kept the old choice. Restore its ready
                # parser state so a cleared cue does not leave stale low
                # confidence or correction words in the query.
                current["correction_pending"] = False
                current["pending"] = bool(
                    self.repair_cue_intent_snapshot.get("pending", False))
                current["ambiguous"] = bool(
                    self.repair_cue_intent_snapshot.get("ambiguous", False))
                for key in ("query", "confidence"):
                    if key in self.repair_cue_intent_snapshot:
                        current[key] = self.repair_cue_intent_snapshot[key]
            self.repair_cue_intent_snapshot = {}
            self.repair_cue_kind = None
            # A clear phrase explicitly closes the parser's open repair marker
            # when no slot changed; it does not override other pending causes.
            self.history.append({"version": self.prefix_version,
                                 "event": "CUE_DISMISSED" if dismissed else "CUE_RESOLVED",
                                 "filters": filters_after})
        self.intent = current
        self.alternatives = dict(current.get("alternatives", {}))
        self.soft_preferences = dict(current.get("soft_preferences", {}))
        for slot, values in self.alternatives.items():
            self.history.append({"version": self.prefix_version, "slot": slot,
                                 "event": "ALTERNATIVE", "values": list(values)})
        for slot, value in self.soft_preferences.items():
            self.history.append({"version": self.prefix_version, "slot": slot,
                                 "event": "PREFERENCE", "value": value})
        self.history.append({"version": self.prefix_version, "event": "PREFIX",
                             "pending": current.get("pending", False),
                             "ambiguous": current.get("ambiguous", False),
                             "correction_in_progress": self.correction_in_progress})
        return current, previous
