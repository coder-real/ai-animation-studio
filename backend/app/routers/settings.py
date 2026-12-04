"""Non-secret application settings (whitelisted keys only)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..db import utcnow
from ..deps import get_bus, get_db, get_layout
from ..events import record_activity
from ..schemas import SettingUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])

DEFAULTS: dict[str, str] = {
    "studio.display_name": "AI Animation Studio",
    "ui.theme": "dark",
    "production.default_concurrency": "2",
}


def _validate(key: str, value: str | int | bool) -> str:
    if key == "studio.display_name":
        text = str(value).strip()
        if not 1 <= len(text) <= 120:
            raise HTTPException(status_code=422, detail="Display name must be 1–120 characters.")
        return text
    if key == "ui.theme":
        if value not in ("dark", "light"):
            raise HTTPException(status_code=422, detail="Theme must be 'dark' or 'light'.")
        return str(value)
    if key == "production.default_concurrency":
        try:
            number = int(value)
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail="Concurrency must be an integer 1–8.") from exc
        if not 1 <= number <= 8:
            raise HTTPException(status_code=422, detail="Concurrency must be between 1 and 8.")
        return str(number)
    raise HTTPException(status_code=404, detail=f"Setting '{key}' is not editable.")


@router.get("")
def get_settings_values(db=Depends(get_db)) -> dict[str, str]:
    values = dict(DEFAULTS)
    for row in db.execute("SELECT key, value FROM app_settings").fetchall():
        if row["key"] in DEFAULTS:
            values[row["key"]] = row["value"]
    return values


@router.put("/{key}")
def put_setting(
    key: str,
    payload: SettingUpdate,
    db=Depends(get_db),
    layout=Depends(get_layout),
    bus=Depends(get_bus),
) -> dict[str, str]:
    if key not in DEFAULTS:
        raise HTTPException(status_code=404, detail=f"Setting '{key}' is not editable.")
    value = _validate(key, payload.value)
    with db:
        db.execute(
            "INSERT INTO app_settings (key, value, updated_at) VALUES (?, ?, ?)"
            " ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
            (key, value, utcnow()),
        )
    record_activity(
        layout, bus,
        component="settings", event_type="setting_changed",
        message=f"Setting '{key}' updated.", details={"key": key},
    )
    return {key: value}
