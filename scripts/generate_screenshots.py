"""Generate deterministic synthetic error-dialog screenshots and gold evidence."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "screenshots"
GOLD = ROOT / "data" / "screenshot_gold.jsonl"
CASES = [
    ("login-invalid-session", "Your session has expired", "login"),
    ("login-sso-denied", "SSO access denied", "login"),
    ("billing-card-declined", "Card payment failed", "billing"),
    ("billing-invoice-pending", "Invoice is still processing", "billing"),
    ("export-failed", "Export could not be created", "exports"),
    ("export-permission", "You do not have export permission", "exports"),
    ("api-rate-limit", "Error 429: rate limit exceeded", "api"),
    ("api-key-invalid", "Invalid API key", "api"),
    ("roles-forbidden", "You cannot change this role", "user management"),
    ("notifications-disabled", "Notifications are disabled", "notifications"),
    ("integration-disconnected", "Integration disconnected", "integrations"),
    ("integration-auth", "Reconnect your calendar account", "integrations"),
]


def main() -> None:
    """Write the fixed synthetic corpus without changing frozen triage splits."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for case_id, message, area in CASES:
        path = OUTPUT / f"{case_id}.png"
        image = Image.new("RGB", (720, 360), "#f4f6fa")
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((80, 80, 640, 280), radius=12, fill="white", outline="#b5bdc9", width=3)
        draw.text((120, 120), "Nimbus error", fill="#202737")
        draw.text((120, 170), message, fill="#b42318")
        draw.text((120, 225), "Close", fill="#175cd3")
        image.save(path)
        rows.append({"id": case_id, "image_path": str(path.relative_to(ROOT)), "visible_error_text": message, "ui_area": area, "readable": True, "synthetic": True})
    GOLD.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


if __name__ == "__main__":
    main()
