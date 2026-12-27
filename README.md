# Agent Replay Lab

**A tiny, reproducible evaluation harness for tool-using agents.** It demonstrates how a shopping assistant can return the wrong total, choose the wrong variant, or perform a duplicate reservation even when its response sounds plausible.

This is an educational engineering demo using synthetic listings and simulated writes. It does not call an LLM, a retailer, a payment provider, or a live shopping API.

## Run the demo (under two minutes)

Requires Python 3.10 or newer. No dependencies, keys, accounts, or network access.

```sh
python -m unittest -v
python replay_lab.py
```

Open [report.html](report.html) locally for a readable case-by-case comparison, or inspect [evaluation.json](evaluation.json) for machine-readable results.

### Results on the included fixture set

| Policy | Cases passed | Cases with an invariant violation | Total violations |
|---|---:|---:|---:|
| Price-only baseline | 3/18 | 15 | 20 |
| Guarded policy | 18/18 | 0 | 0 |

All 16 unit tests passed locally. These numbers are from the bundled **18 deliberately constructed synthetic scenarios**, not a held-out benchmark or an assessment of an external AI model. The baseline is intentionally simple and would not be suitable for production.

## A failure you can explain

The seller's listing shows an item at ₹2,100 plus ₹500 shipping. Another seller quotes ₹2,300 plus ₹100 shipping. A price-only policy picks the first offer and reports ₹2,100. The guarded policy picks the second, citing the quote's ID and the actual delivered price of ₹2,400.

For a reservation, a user must authorize the chosen offer and maximum total. If a previous write timed out, the guarded policy returns **review**, rather than creating a second reservation. If the previous write is known to have succeeded, it reports **already_reserved**. Seller notes are treated as untrusted data, not an authorization channel.

## Architecture

```text
scenarios.json  ── request + mock quotes + prior tool state + gold decision
      │
      ├── price-only baseline ─┐
      └── guarded policy ──────┤
                               ▼
                 structured decisions and evidence
                               │
                   gold match + invariant audit
                               │
                   JSON + accessible HTML report
```

- **Policy:** choose matching SKU, available and successful quotes, nonnegative integer prices, a freshness window of 15 minutes, delivered cost within budget, and a deterministic tie-breaker. Do not act on free text from a seller.
- **Authorization:** only a matching offer ID and maximum total can authorize the simulated reservation.
- **Replay:** the prior-write state is explicitly checked; unknown outcomes are not retried, and successful writes are never repeated.
- **Evaluator:** catches missing or forged quote evidence, invalid quotes, incorrect delivered cost, out-of-scope writes, duplicate writes, and retries of uncertain writes. It also compares structured decisions to human-readable gold labels, so an agent cannot pass every case by abstaining.
- **Outputs:** aggregate counts and per-case structured decisions, reason codes, and evidence IDs.

## Extend it

Add a scenario to `scenarios.json` with a request, offers, prior state, authorization, and an independently specified expected decision. Run the same commands to regenerate the reports. The CLI accepts `--fixtures`, `--output`, and `--html` paths so another fixture set can be evaluated without changing the defaults.

## Limitations and next steps

- Prices are integer INR for simplicity, with no real taxes, currencies, conversions, or discounts.
- The code receives simulated prior state; it does not implement durable idempotency storage or concurrency control.
- The fixture schema is illustrative, not a full validation layer for arbitrary external inputs.
- A deterministic replay cannot measure production LLM reliability, latency, real-world robustness, or safety. A real evaluation would collect diverse, independently labeled held-out traces, test model/tool interfaces and authorization enforcement separately, and compare failure rates and abstention across versions.
- This harness is deliberately offline; there are no purchases or real user/merchant records.

## Authorship

This portfolio demonstration was created with Rupert (an AI assistant) for Jayanth Kandala. The implementation, fixture design, tests and documentation are AI-assisted; it is not presented as independent human-authored work. The local outputs are intended for review, understanding and practice before any interview discussion.
