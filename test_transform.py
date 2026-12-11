import pytest

from transform import transform_record

LEGACY = {
    "cust_id": "C001",
    "cust_name": "  Blue Media  ",
    "contact_email": "OPS@BLUEMEDIA1.EXAMPLE.COM",
    "plan": "GOLD",
    "max_channels": "12",
    "region_code": "in",
    "active": "Y",
    "created": "04/03/2021",
}


def test_transform_maps_and_converts_fields():
    assert transform_record(LEGACY) == {
        "customer_id": "C001",
        "name": "Blue Media",
        "email": "ops@bluemedia1.example.com",
        "plan_tier": "gold",
        "max_channels": 12,
        "region": "IN",
        "is_active": True,
        "created_at": "2021-03-04",
    }


def test_inactive_flag():
    assert transform_record({**LEGACY, "active": "N"})["is_active"] is False


def test_missing_field_raises():
    broken = dict(LEGACY)
    del broken["cust_id"]
    with pytest.raises(KeyError):
        transform_record(broken)


def test_bad_active_value_raises():
    with pytest.raises(ValueError):
        transform_record({**LEGACY, "active": "maybe"})
