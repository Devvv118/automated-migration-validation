"""CLI: migrate legacy customer configs into the cloud API.

Usage:
    python migrate.py --source legacy_configs --api-url http://127.0.0.1:8000 --log migration.log

Log lines look like:
    2026-12-11 14:30:00,123 INFO OK C001
    2026-12-11 14:30:00,150 ERROR FAIL C002 <reason>
    2026-12-11 14:30:01,000 INFO SUMMARY total=50 ok=50 failed=0 elapsed=1.23s
"""
import argparse
import json
import logging
import sys
import time
from pathlib import Path

import requests

from transform import transform_record


def build_logger(log_path):
    logger = logging.getLogger("migrate")
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    file_handler = logging.FileHandler(log_path, mode="w")  # fresh log per run
    file_handler.setFormatter(fmt)
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    logger.addHandler(file_handler)
    logger.addHandler(console)
    return logger


def main(argv=None):
    parser = argparse.ArgumentParser(description="Migrate legacy customer configs to the cloud API.")
    parser.add_argument("--source", default="legacy_configs", help="folder of legacy JSON configs")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000", help="base URL of the cloud API")
    parser.add_argument("--log", default="migration.log", help="where to write the run log")
    parser.add_argument("--timeout", type=float, default=10.0, help="per-request timeout (seconds)")
    args = parser.parse_args(argv)

    logger = build_logger(args.log)
    files = sorted(Path(args.source).glob("*.json"))
    if not files:
        logger.error("FAIL no .json files found in %s", args.source)
        return 1

    endpoint = args.api_url.rstrip("/") + "/customers"
    ok = failed = 0
    start = time.perf_counter()

    with requests.Session() as http:
        for path in files:
            try:
                legacy = json.loads(path.read_text())
                record = transform_record(legacy)
                response = http.post(endpoint, json=record, timeout=args.timeout)
                response.raise_for_status()
                ok += 1
                logger.info("OK %s", record["customer_id"])
            except (json.JSONDecodeError, KeyError, ValueError, requests.RequestException) as exc:
                failed += 1
                logger.error("FAIL %s %s", path.stem, exc)

    elapsed = time.perf_counter() - start
    logger.info("SUMMARY total=%d ok=%d failed=%d elapsed=%.2fs", ok + failed, ok, failed, elapsed)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
