"""Generate fake 'legacy' customer config files (one JSON file per customer).

Usage:
    python generate_legacy_data.py --out legacy_configs --count 50 --seed 42
"""
import argparse
import json
import random
from pathlib import Path

PREFIXES = ["Blue", "Northern", "Prime", "Orbit", "Vista", "Apex", "Nimbus", "Stellar", "Metro", "Zenith"]
SUFFIXES = ["Broadcast", "Media", "Networks", "Studios", "Television", "Streaming", "Channels", "Vision"]
REGIONS = ["IN", "US", "UK", "DE", "SG", "AU"]
PLANS = ["BASIC", "SILVER", "GOLD", "PLATINUM"]


def generate_configs(out_dir, count=50, seed=42):
    """Write `count` legacy-format config files into out_dir. Returns count."""
    rng = random.Random(seed)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    for i in range(1, count + 1):
        customer_id = f"C{i:03d}"
        name = f"{rng.choice(PREFIXES)} {rng.choice(SUFFIXES)}"
        slug = name.lower().replace(" ", "") + str(i)
        email = f"ops@{slug}.example.com"
        if rng.random() < 0.3:
            email = email.upper()  # legacy data is messy on purpose

        day = rng.randint(1, 28)
        month = rng.randint(1, 12)
        year = rng.randint(2018, 2024)

        config = {
            "cust_id": customer_id,
            "cust_name": f"  {name}  " if rng.random() < 0.2 else name,  # stray whitespace
            "contact_email": email,
            "plan": rng.choice(PLANS),
            "max_channels": str(rng.randint(1, 40)),  # legacy stores numbers as strings
            "region_code": rng.choice(REGIONS),
            "active": rng.choice(["Y", "Y", "Y", "N"]),
            "created": f"{day:02d}/{month:02d}/{year}",  # DD/MM/YYYY
        }
        (out / f"{customer_id}.json").write_text(json.dumps(config, indent=2))

    return count


def main():
    parser = argparse.ArgumentParser(description="Generate mock legacy customer configs.")
    parser.add_argument("--out", default="legacy_configs")
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    n = generate_configs(args.out, args.count, args.seed)
    print(f"Wrote {n} legacy config files to {args.out}/")


if __name__ == "__main__":
    main()
