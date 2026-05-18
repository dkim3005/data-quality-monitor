"""
Data Quality Monitor — multi-source feed monitoring for investment systems.
FastAPI on port 15001.

Profiles inbound data feeds (pricing, FX, positions, index, ratings), runs
quality checks across five dimensions, and produces a per-feed scorecard plus
a consolidated exception list.
"""

from __future__ import annotations

import random
from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Data Quality Monitor", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Feed definitions ──────────────────────────────────────────────────────────

FEEDS = [
    {"id": "FEED-PX", "name": "Bloomberg Pricing", "source": "Bloomberg B-PIPE",
     "frequency": "Daily 16:30 ET", "record_label": "securities"},
    {"id": "FEED-FX", "name": "Reuters FX Rates", "source": "Refinitiv Elektron",
     "frequency": "Intraday 5-min", "record_label": "currency pairs"},
    {"id": "FEED-POS", "name": "Custodian Positions", "source": "RBC I&TS",
     "frequency": "Daily 07:00 ET", "record_label": "positions"},
    {"id": "FEED-IDX", "name": "Index Constituents", "source": "FTSE Russell",
     "frequency": "Monthly rebalance", "record_label": "constituents"},
    {"id": "FEED-RAT", "name": "Credit Ratings", "source": "S&P / Moody's",
     "frequency": "Event-driven", "record_label": "issuers"},
]

KEYS = {
    "FEED-PX": ["AAPL", "MSFT", "RY.TO", "TD.TO", "ENB.TO", "CNQ.TO",
                "SHOP.TO", "BCE.TO", "SU.TO", "CP.TO"],
    "FEED-FX": ["USD/CAD", "EUR/CAD", "GBP/CAD", "JPY/CAD", "USD/EUR",
                "AUD/CAD", "CHF/CAD"],
    "FEED-POS": ["PENSION-CORE / RY", "GLOBAL-EQUITY / AAPL",
                 "FIXED-INCOME-A / CAN-29", "GROWTH-MANDATE / MSFT",
                 "LIABILITY-HEDGE / ONT-34"],
    "FEED-IDX": ["S&P/TSX 60", "MSCI ACWI", "FTSE Canada Universe"],
    "FEED-RAT": ["Province of Ontario", "Enbridge Inc", "Bell Canada Inc",
                 "Rogers Communications", "Hydro One Ltd"],
}

# (dimension, check name, severity, detail) candidates per feed
DEFECTS = {
    "FEED-PX": [
        ("Timeliness", "Price staleness", "medium",
         "Closing price unchanged for 3 consecutive sessions"),
        ("Accuracy", "Price move outlier", "high",
         "Day-over-day move of 34% exceeds the 20% tolerance band"),
        ("Completeness", "Missing price", "high",
         "No closing price received in today's batch"),
        ("Validity", "Non-positive price", "critical",
         "Price field returned -1.00 — invalid value"),
    ],
    "FEED-FX": [
        ("Timeliness", "Rate latency", "high",
         "Last tick is 74 minutes old — exceeds 5-min refresh SLA"),
        ("Accuracy", "Cross-rate inconsistency", "medium",
         "Triangulated cross differs from quoted rate by 0.4%"),
        ("Completeness", "Missing pair", "medium",
         "No quote received for currency pair"),
    ],
    "FEED-POS": [
        ("Completeness", "Position not received", "high",
         "Custodian position absent from morning file"),
        ("Validity", "Negative quantity", "critical",
         "Position quantity returned negative for a long-only mandate"),
        ("Consistency", "Duplicate record", "medium",
         "Position reported twice with differing quantities"),
    ],
    "FEED-IDX": [
        ("Completeness", "Constituent gap", "high",
         "Index member count below prior rebalance by 4 names"),
        ("Timeliness", "Rebalance not applied", "medium",
         "Effective-dated rebalance not reflected after cutoff"),
    ],
    "FEED-RAT": [
        ("Timeliness", "Stale rating", "medium",
         "Issuer rating not refreshed in 210 days"),
        ("Completeness", "Missing rating", "high",
         "No rating on file for a held issuer"),
        ("Validity", "Unmapped rating code", "low",
         "Rating symbol does not map to the internal scale"),
    ],
}

PENALTY = {"critical": 14, "high": 8, "medium": 4, "low": 2}


def _profile_feed(feed: dict) -> dict:
    """Run quality checks for a single feed and return its scorecard."""
    seed = sum(ord(c) for c in feed["id"]) + 20260518
    rng = random.Random(seed)

    expected = rng.randint(30, 90)
    received = expected
    issues: list[dict] = []
    n = 1

    def add(dimension, check, severity, detail, key):
        nonlocal n
        issues.append({
            "id": f"DQ-{feed['id'].split('-')[1]}-{n:03d}",
            "feed_id": feed["id"],
            "feed_name": feed["name"],
            "dimension": dimension,
            "check": check,
            "severity": severity,
            "record_key": key,
            "detail": detail,
        })
        n += 1

    # batch-level completeness gap
    if rng.random() < 0.55:
        gap = rng.randint(1, 5)
        received -= gap
        add("Completeness", "Record count vs. expected",
            "high" if gap > 2 else "medium",
            f"{gap} expected {feed['record_label']} missing from batch",
            f"{feed['id']} batch")

    # record-level defects
    library = DEFECTS[feed["id"]]
    keys = KEYS[feed["id"]]
    for _ in range(rng.randint(0, 4)):
        dimension, check, severity, detail = rng.choice(library)
        add(dimension, check, severity, detail, rng.choice(keys))

    score = 100 - sum(PENALTY[i["severity"]] for i in issues)
    score = max(0, score)
    if score >= 90:
        status = "healthy"
    elif score >= 75:
        status = "watch"
    else:
        status = "degraded"

    return {
        **feed,
        "expected_records": expected,
        "received_records": received,
        "quality_score": score,
        "status": status,
        "issue_count": len(issues),
        "issues": issues,
    }


def run_all() -> dict:
    feeds = [_profile_feed(f) for f in FEEDS]
    all_issues: list[dict] = []
    for f in feeds:
        all_issues.extend(f["issues"])

    by_dimension: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    for i in all_issues:
        by_dimension[i["dimension"]] = by_dimension.get(i["dimension"], 0) + 1
        by_severity[i["severity"]] = by_severity.get(i["severity"], 0) + 1

    avg_score = round(sum(f["quality_score"] for f in feeds) / len(feeds), 1)
    return {
        "as_of": str(date.today()),
        "summary": {
            "feed_count": len(feeds),
            "avg_quality_score": avg_score,
            "total_issues": len(all_issues),
            "feeds_degraded": sum(1 for f in feeds if f["status"] == "degraded"),
            "by_dimension": by_dimension,
            "by_severity": by_severity,
        },
        "feeds": [{k: v for k, v in f.items() if k != "issues"} for f in feeds],
        "issues": sorted(all_issues,
                         key=lambda i: PENALTY[i["severity"]], reverse=True),
    }


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "data-quality-monitor"}


@app.get("/api/dashboard")
def dashboard():
    return run_all()


@app.get("/api/feed/{feed_id}")
def feed_detail(feed_id: str):
    feed = next((f for f in FEEDS if f["id"] == feed_id), None)
    if feed is None:
        raise HTTPException(status_code=404, detail=f"Feed {feed_id} not found")
    return _profile_feed(feed)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=15001, reload=False)
