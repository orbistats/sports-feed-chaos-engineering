"""Client-side, seeded fault injection around any fetch(since) function."""
import random

FAULTS = ("outage", "bad_envelope", "duplicate", "reorder", "junk", "drop")


class Chaos:
    def __init__(self, fetch, faults, seed=0, rate=0.3):
        unknown = set(faults) - set(FAULTS)
        if unknown:
            raise ValueError(f"unknown faults: {sorted(unknown)}")
        if not 0 <= rate <= 1:
            raise ValueError("rate must be between 0 and 1")
        self.fetch, self.faults, self.rate = fetch, set(faults), rate
        self.random = random.Random(seed)
        self.history = []
        self.injected = {name: 0 for name in FAULTS}

    def _hit(self, name):
        hit = name in self.faults and self.random.random() < self.rate
        self.injected[name] += hit
        return hit

    def __call__(self, since):
        if self._hit("outage"):
            raise ConnectionError("injected outage")
        body = self.fetch(since)
        messages = list(body["messages"])
        if self._hit("bad_envelope"):
            return {"messages": None}
        if messages and self._hit("drop"):
            messages.pop(self.random.randrange(len(messages)))
        if messages and self._hit("duplicate"):
            messages.append(self.random.choice(self.history + messages))
        if self._hit("reorder"):
            self.random.shuffle(messages)
        if self._hit("junk"):
            messages.insert(self.random.randrange(len(messages) + 1), {"data": None})
        self.history += body["messages"]
        return {**body, "messages": messages}
