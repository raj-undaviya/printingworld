"""Use the shared pure Python scenario for Chrome tests. No Django or database."""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from common.demo.dashboard import dashboard
from common.demo.scenario import DAY, generate

q = json.load(sys.stdin)
result = dashboard(
    generate() if q["mode"] == "demo" else None,
    date.fromisoformat(q["start"]), date.fromisoformat(q["end"]),
    q["vertical"], q["channel"], q["compare"] == "true", today=DAY,
)
print(json.dumps(dict(result, demoAllowed=True, scope=q)))
