import json
from pathlib import Path

project_folder = Path(__file__).resolve().parent

with (project_folder / "requirements.json").open(encoding="utf-8-sig") as file:
    requirements = json.load(file)

with (project_folder / "approved_tests.json").open(encoding="utf-8-sig") as file:
    tests = json.load(file)

control = requirements["C4"]
print(f"C4 - {control['name']}")
print(control["requirement"])

for test_id in control["test_ids"]:
    test = tests[test_id]
    print(f"\n{test_id} | Run on: {test['run_on']}")
    print(test["purpose"])
    print(test["command"])

request = {
    "control_id": "C4",
    "requirement": control["requirement"],
    "available_tests": [
        {"id": test_id, "purpose": tests[test_id]["purpose"]}
        for test_id in control["test_ids"]
    ],
    "instruction": (
        "Choose one available test for the initial check. "
        "Return a JSON object with test_id and reason."
    )
}

request_path = project_folder / "c4_request.json"
request_path.write_text(json.dumps(request, indent=2), encoding="utf-8")
print(f"\nRequest ready for review: {request_path.name}")

response_path = project_folder / "c4_followup_response.json"
selection = json.loads(response_path.read_text(encoding="utf-8-sig"))
test_id = selection["next_test_id"]

if test_id not in control["test_ids"] or test_id not in tests:
    raise SystemExit("The selected test is outside the C4 test library.")

test = tests[test_id]
print(f"\nAI selected: {test_id}")
print(f"Reason: {selection['reason']}")
print(f"Run on: {test['run_on']}")
print(f"Command: {test['command']}")

approved = input("Approve this test? Type YES to approve: ").strip() == "YES"

from datetime import datetime, timezone

decision = {
    "time_utc": datetime.now(timezone.utc).isoformat(),
    "control": "C4",
    "test_id": test_id,
    "run_on": test["run_on"],
    "approved": approved,
}
with (project_folder / "approval_log.jsonl").open("a", encoding="utf-8") as log:
    log.write(json.dumps(decision) + "\n")

print("Approval recorded. Test pending." if approved else "Denial recorded. Test skipped.")