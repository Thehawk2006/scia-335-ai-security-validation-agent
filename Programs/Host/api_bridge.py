import json
from getpass import getpass
from pathlib import Path

from openai import OpenAI

folder = Path(__file__).resolve().parent
request = json.loads((folder / "c4_request.json").read_text(encoding="utf-8-sig"))
allowed_ids = {test["id"] for test in request["available_tests"]}

client = OpenAI(api_key=getpass("Paste your replacement API key and press Enter: ").strip())

response = client.responses.create(
    model="gpt-4.1-mini",
    store=False,
    instructions=(
        "Select one test ID from available_tests. "
        "Return JSON with exactly two fields: test_id and reason."
    ),
    input=json.dumps(request),
    text={"format": {"type": "json_object"}},
)

selection = json.loads(response.output_text)
if selection.get("test_id") not in allowed_ids:
    raise ValueError("The API returned a test ID outside the C4 test list.")
if not isinstance(selection.get("reason"), str) or not selection["reason"].strip():
    raise ValueError("The API response is missing a reason.")

output = folder / "c4_response.json"
output.write_text(json.dumps(selection, indent=2), encoding="utf-8")

print("Selected test:", selection["test_id"])
print("Reason:", selection["reason"])
print("Saved:", output.name)

