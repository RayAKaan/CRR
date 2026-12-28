"""Short-lived second-factor continuations for the single-process synthetic deployment."""

from collections import OrderedDict
from dataclasses import dataclass, field
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from uuid import UUID

from crr.nazmak import Denied


@dataclass(frozen=True)
class Challenge:
    subject: str
    factor: str
    challenge: str
    token: str = field(repr=False)


class Challenges:
    def __init__(self):
        self.lock = Lock()
        self.pending = OrderedDict()

    def _expire(self):
        while self.pending and next(iter(self.pending.values()))[0] <= monotonic():
            self.pending.popitem(last=False)

    def begin(self, provider, subject, factor, token):
        try:
            factor = str(UUID(str(factor)))
            result = provider.call(f"factors/{factor}/challenge", {}, bearer=token)
            challenge = str(UUID(str(result.get("id"))))
        except ValueError as exc:
            raise Denied from exc
        key = token_urlsafe(32)
        with self.lock:
            self._expire()
            if len(self.pending) >= 256:
                self.pending.popitem(last=False)
            self.pending[key] = (monotonic() + 180, Challenge(subject, factor, challenge, token))
        return key

    def consume(self, key):
        with self.lock:
            self._expire()
            item = self.pending.pop(key, None)
        if not item:
            raise Denied
        return item[1]

    def verify(self, provider, key, code):
        flow = self.consume(key)
        data = provider.call(
            f"factors/{flow.factor}/verify",
            {"challenge_id": flow.challenge, "code": code},
            bearer=flow.token,
        )
        subject, lifetime, _ = provider.verified(data)
        if subject != flow.subject:
            raise Denied
        return subject, lifetime, data["access_token"]
