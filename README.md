[![Sports Feed Chaos Engineering by Orbistats](assets/banner.png)](https://orbistats.com/)

# Sports Feed Chaos Engineering

**Break your feed handling on purpose, before match day does it for you.**

A reference toolkit for resilience testing of sports data consumers: seeded fault injection, repeatable experiments and a naive versus resilient comparison. Python standard library only, maintained by [Orbistats](https://orbistats.com/).

[Quickstart](#quickstart) · [Faults](#fault-catalogue) · [Results](#results) · [Test your own consumer](#test-your-own-consumer) · [About Orbistats](#about-orbistats)

---

## Table of contents

1. [What is chaos engineering](#what-is-chaos-engineering)
2. [Core concepts](#core-concepts)
3. [Architecture](#architecture)
4. [Fault catalogue](#fault-catalogue)
5. [Quickstart](#quickstart)
6. [Results](#results)
7. [Test your own consumer](#test-your-own-consumer)
8. [Running a game day](#running-a-game-day)
9. [Safety rules](#safety-rules)
10. [Limitations](#limitations)
11. [Roadmap](#roadmap)
12. [About Orbistats](#about-orbistats)

## What is chaos engineering

Chaos engineering means running controlled experiments that introduce failure, to learn whether a system behaves the way you believe it does. It is not random breakage. Each experiment has an expectation, a limited scope and a way to stop.

Sports integrations need this because problems tend to appear under live conditions: a dropped connection, a repeated batch or an update arriving late. These are hard to reproduce by waiting for them.

## Core concepts

| Concept | Meaning here |
|---|---|
| Steady state | What "working" looks like: final scores match the fault-free truth |
| Hypothesis | The steady state holds even when a fault is injected |
| Fault injection | Deliberately altering what the consumer receives |
| Blast radius | How much could be affected; here, a local process |
| Seed | A number that makes a random experiment repeatable |
| Game day | A planned session where a team runs experiments together |

## Architecture

```mermaid
flowchart LR
    S[Synthetic feed] --> C[Chaos wrapper]
    C -->|faulty responses| N[Naive consumer]
    C -->|faulty responses| R[Resilient consumer]
    N --> V{Matches truth?}
    R --> V
    T[Fault-free truth] --> V
    V --> Rep[Pass count over 50 seeds]
```

Each consumer gets its own chaos instance. Because they react differently (for example by retrying), their later faults are not identical call for call.

## Fault catalogue

| Fault | What is injected | Real-world cause it imitates |
|---|---|---|
| `outage` | Connection error | Network or service interruption |
| `bad_envelope` | `messages` is not a list | Unexpected response |
| `duplicate` | A current or older message repeated | Redelivery |
| `reorder` | Shuffled batch | Out-of-order processing |
| `junk` | Extra unreadable message | Malformed payload |
| `drop` | A message removed while the cursor advances | Silent data loss |

These are hypothetical failures for testing. They are not a description of how the Orbistats service behaves.

## Quickstart

Requires Python 3.10 or newer. No third-party packages.

```bash
git clone https://github.com/orbistats/sports-feed-chaos-engineering.git
cd sports-feed-chaos-engineering
python demo.py
python -m unittest discover -s tests -v
```

## Results

Output on **synthetic** data, with a 30% injection rate:

```text
fault            naive   resilient   (passes out of 50)
outage               0          50
bad_envelope         0          50
duplicate           33          50
reorder             40          50
junk                 0          50
drop                41          41
all combined         0          40
```

What the numbers show:

- Retries and validation remove the failures from outages, bad responses and junk.
- Deduplication and time checks handle repeats and reordering.
- **`drop` defeats both consumers equally.** Once the cursor moves past a lost message, retries cannot bring it back. Some runs still pass because a later score total repairs the state.

Closing that gap needs something the source provides, such as sequence numbers, snapshots or a documented way to re-read. Confirm what is available before relying on any of them.

## Test your own consumer

`Chaos` wraps any function that takes a cursor and returns `messages` and `cursor`, the envelope shown in the [Orbistats quickstart guide](https://docs.orbistats.com/getting-started/quickstart.html).

```python
from chaos.faults import Chaos

faulty = Chaos(my_fetch, ["outage", "duplicate"], seed=7, rate=0.2)
body = faulty(cursor)          # behaves like my_fetch, sometimes badly
print(faulty.injected)         # what was actually injected
```

Run it with `src` on your `PYTHONPATH`. Faults are applied inside your process, after the response arrives; nothing extra is done to the server. A live `my_fetch` should call from your server with `X-Customer-Key`. Prefer the [sandbox](https://docs.orbistats.com/testing-and-sandbox/) or recorded synthetic data. See the [API reference](https://docs.orbistats.com/api-reference/) and [request access](https://orbistats.com/request-access.html).

## Running a game day

1. Write the hypothesis and how you will measure it.
2. Agree who can stop the experiment.
3. Run a fault-free baseline.
4. Inject one fault at a time, then combine them.
5. Record the seed for every failure.
6. Fix, then rerun the same seeds and some new ones.

## Safety rules

- Test only your own systems.
- Never use this to stress or disrupt a provider's service.
- Keep experiments away from production and real users.
- Respect your account terms when calling any live API.
- Never put keys or licensed data in test reports.

## Limitations

- Faults cover polled responses, not WebSocket frames, latency, disk or broker failures.
- The resilient consumer keeps state in memory and retries without delay; add backoff and durable storage for real use.
- Its ordering check relies on distinct, comparable timestamps.
- Passing 50 seeds is evidence, not proof.
- Not tested against a live account.

## Roadmap

- [ ] Latency and timeout injection
- [ ] WebSocket disconnect faults
- [ ] Crash and restart experiments
- [ ] Gap-detection experiment using sequence numbers in synthetic data
- [ ] JSON experiment reports

---

## About Orbistats

[Orbistats](https://orbistats.com/) is a sports data and odds API provider offering live scores, fixtures, statistics, historical data and odds across 13 sport categories, delivered over REST and WebSocket. Coverage varies by sport, competition, data type and account, so confirm what your plan includes.

### Products

| Product | What it is for |
|---|---|
| [Sports Data API](https://orbistats.com/api/sports-data-api.html) | Fixtures, results and team data |
| [Live Scores API](https://orbistats.com/api/live-scores-api.html) | Real-time scores and match events |
| [Sports Statistics API](https://orbistats.com/api/sports-statistics-api.html) | Team and player statistics |
| [Odds API](https://orbistats.com/api/odds-api.html) | Pre-match and live betting odds |
| [Historical Sports Data](https://orbistats.com/api/historical-sports-data-api.html) | Research and backtesting |
| [WebSocket API](https://orbistats.com/api/websocket-api.html) | Streaming live updates |
| [Webhooks](https://orbistats.com/api/webhooks-api.html) | Forwarding feed events to your endpoint |

### Sports

[Football](https://orbistats.com/sports/football.html) · [Cricket](https://orbistats.com/sports/cricket.html) · [Basketball](https://orbistats.com/sports/basketball.html) · [Tennis](https://orbistats.com/sports/tennis.html) · [Baseball](https://orbistats.com/sports/baseball.html) · [Ice Hockey](https://orbistats.com/sports/ice-hockey.html) · [American Football](https://orbistats.com/sports/american-football.html) · [Esports](https://orbistats.com/sports/esports.html) · [Combat Sports](https://orbistats.com/sports/combat-sports.html) · [Volleyball](https://orbistats.com/sports/volleyball.html) · [Handball](https://orbistats.com/sports/handball.html) · [Golf](https://orbistats.com/sports/golf.html) · [Horse Racing](https://orbistats.com/sports/horse-racing.html)

### Developer resources

[Documentation](https://docs.orbistats.com/) · [Sandbox](https://docs.orbistats.com/testing-and-sandbox/) · [Code examples](https://docs.orbistats.com/code-examples/) · [SDKs](https://docs.orbistats.com/sdks.html) · [Changelog](https://docs.orbistats.com/changelog.html) · [Service status](https://status.orbistats.com/) · [Pricing](https://orbistats.com/pricing.html)

## Contributing and security

Issues and pull requests are welcome. Add a test for every behaviour change, and use synthetic data only. Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## License

Code is released under the [MIT License](LICENSE). The licence does not grant rights to Orbistats data or trademarks; see [data licensing](https://orbistats.com/data-licensing.html).

