import json
from getpass import getpass
from pathlib import Path

from openai import OpenAI

folder = Path(__file__).resolve().parent
result = json.loads(
    (folder / "c4_setting_result.json").read_text(encoding="utf-8-sig")
)

request = {
    "control_id": result["control_id"],
    "requirement": "LAB-SERVER must deny Remote Desktop connections.",
    "evidence": {
        "test_id": result["test_id"],
        "source": "LAB-SERVER",
        "setting": "fDenyTSConnections",
        "observed_value": result["value"],
        "execution": result["execution"],
    },
    "available_followup": {
        "test_id": "RDP_PORT",
        "purpose": "Check TCP port 3389 from the Windows 11 client."
    },
    "instruction": (
        "Explain what this evidence verifies and what remains unobserved. "
        "Decide whether the client check would add useful evidence. "
        "Return JSON with assessment, reason, and next_test_id. "
        "Use RDP_PORT or null for next_test_id."
    )
}

request_text = json.dumps(request, indent=2)
(folder / "c4_followup_request.json").write_text(request_text, encoding="utf-8")

client = OpenAI(api_key=getpass("Paste your API key and press Enter: ").strip())
response = client.responses.create(
    model="gpt-4.1-mini",
    store=False,
    input=request_text,
    text={"format": {"type": "json_object"}},
)

assessment = json.loads(response.output_text)
if "next_test_id" not in assessment or assessment["next_test_id"] not in (None, "RDP_PORT"):
    raise ValueError("The response did not contain a valid follow-up decision.")

reply_text = json.dumps(assessment, indent=2)
(folder / "c4_followup_response.json").write_text(reply_text, encoding="utf-8")
print(reply_text)