"""Schema transformation: legacy customer config -> new cloud schema."""
from datetime import datetime


def transform_record(legacy):
    """Convert one legacy config dict into the new schema.

    Raises KeyError if a required legacy field is missing, and ValueError
    if a value cannot be converted.
    """
    active = legacy["active"].strip().upper()
    if active not in ("Y", "N"):
        raise ValueError(f"unexpected 'active' value: {legacy['active']!r}")

    return {
        "customer_id": legacy["cust_id"].strip(),
        "name": legacy["cust_name"].strip(),
        "email": legacy["contact_email"].strip().lower(),
        "plan_tier": legacy["plan"].strip().lower(),
        "max_channels": int(legacy["max_channels"]),
        "region": legacy["region_code"].strip().upper(),
        "is_active": active == "Y",
        "created_at": datetime.strptime(legacy["created"], "%d/%m/%Y").date().isoformat(),
    }
