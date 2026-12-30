"""Synthetic feed, two consumers and a steady-state check."""
import json
from datetime import datetime, timedelta

from .faults import Chaos

FORMAT = "%d.%m.%Y, %H:%M:%S"


def synthetic_feed(count=60):
    start, totals, messages = datetime(2026, 12, 7, 21), {}, []
    for i in range(count):
        event = 9001 + i % 3
        totals[event] = totals.get(event, 0) + 1
        messages.append({
            "createdAt": (start + timedelta(seconds=i)).strftime(FORMAT),
            "data": {"orbistatsId": event, "dataType": "demo",
                     "score": {"totalHomeScore": totals[event], "totalAwayScore": 0}}})
    return messages


def source(messages, limit=5):
    def fetch(since):
        batch = messages[since:since + limit]
        return {"messages": batch, "cursor": since + len(batch)}
    return fetch


def truth(messages):
    return {m["data"]["orbistatsId"]: m["data"]["score"]["totalHomeScore"] for m in messages}


def naive(fetch, total):
    """No retries, validation or ordering checks."""
    state, cursor = {}, 0
    while cursor < total:
        body = fetch(cursor)
        for m in body["messages"]:
            state[m["data"]["orbistatsId"]] = m["data"]["score"]["totalHomeScore"]
        cursor = body["cursor"]
    return state


def resilient(fetch, total, max_retries=20):
    """Retries, validates, ignores repeats and late data, then advances the cursor."""
    state, times, seen, cursor, failures = {}, {}, set(), 0, 0
    while cursor < total:
        try:
            body = fetch(cursor)
            messages, next_cursor = body["messages"], body["cursor"]
            if not isinstance(messages, list):
                raise ValueError("bad envelope")
        except (ConnectionError, TimeoutError, KeyError, ValueError):
            failures += 1
            if failures > max_retries:
                raise RuntimeError("retry budget exhausted")
            continue  # a live client must back off here
        failures = 0
        for m in messages:
            try:
                event = m["data"]["orbistatsId"]
                at = datetime.strptime(m["createdAt"], FORMAT)
                score = m["data"]["score"]["totalHomeScore"]
                mark = json.dumps(m, sort_keys=True)
            except (KeyError, TypeError, ValueError):
                continue  # production code should quarantine this
            if mark in seen or (event in times and at < times[event]):
                continue
            seen.add(mark)
            state[event], times[event] = score, at
        cursor = next_cursor
    return state


def run(consumer, faults, seeds=range(50), rate=0.3):
    """Number of seeded runs whose final state matches the fault-free truth."""
    messages = synthetic_feed()
    passed = 0
    for seed in seeds:
        fetch = Chaos(source(messages), faults, seed, rate)
        try:
            passed += consumer(fetch, len(messages)) == truth(messages)
        except Exception:  # a crash is a failed experiment
            pass
    return passed
