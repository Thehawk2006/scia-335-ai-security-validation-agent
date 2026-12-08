import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

folder = Path(__file__).resolve().parent


def read_json(name):
    return json.loads((folder / name).read_text(encoding="utf-8-sig"))


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def log_event(event, **details):
    record = {
        "time_utc": datetime.now(timezone.utc).isoformat(),
        "event": event,
        **details,
    }
    with (folder / "validation_log.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(record) + "\n")


requirements = read_json("requirements.json")
library = read_json("approved_tests.json")

# Each test has fixed arguments. AI responses can select only a test ID.
site = "pharm-dc1.pharmacy.local/"
commands = {
    "HTTPS_PAGE": [
        "curl.exe", "--silent", "--show-error", "--max-time", "15",
        "--output", "NUL", "--write-out", "HTTP_STATUS=%{http_code}",
        "https://" + site,
    ],
    "HTTP_PAGE": [
        "curl.exe", "--silent", "--show-error", "--max-time", "15",
        "--include", "http://" + site,
    ],
     "FTP_TLS_POLICY": [
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        "Import-Module WebAdministration -ErrorAction Stop; "
        "$s = Get-Item 'IIS:\\Sites\\PharmacyFTP' -ErrorAction Stop; "
        "[pscustomobject]@{"
        "ControlChannel=[string]$s.ftpServer.security.ssl.controlChannelPolicy; "
        "DataChannel=[string]$s.ftpServer.security.ssl.dataChannelPolicy"
        "} | ConvertTo-Json -Compress",
    ],
    "SMB_SERVER_SIGNING": [
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        "Get-SmbServerConfiguration -ErrorAction Stop | "
        "Select-Object RequireSecuritySignature | ConvertTo-Json -Compress",
    ],
    "SMB_CLIENT_SIGNING": [
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        "Get-SmbClientConfiguration -ErrorAction Stop | "
        "Select-Object RequireSecuritySignature | ConvertTo-Json -Compress",
    ],
     "MANAGER_EFFECTIVE_POLICY": [
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        "$p = Get-ADUserResultantPasswordPolicy -Identity 'aslaybaugh' -ErrorAction Stop; "
        "if ($null -eq $p) { throw 'No resultant fine-grained policy returned.' }; "
        "[pscustomobject]@{"
        "Policy=$p.Name; MinLength=$p.MinPasswordLength; "
        "Complexity=$p.ComplexityEnabled; MinAgeDays=$p.MinPasswordAge.TotalDays; "
        "Threshold=$p.LockoutThreshold; DurationMinutes=$p.LockoutDuration.TotalMinutes; "
        "WindowMinutes=$p.LockoutObservationWindow.TotalMinutes"
        "} | ConvertTo-Json -Compress",
    ],
}

if len(sys.argv) != 3:
    raise SystemExit("Use: python validation_agent.py C1 prepare  OR  C1 collect")

control_id = sys.argv[1].upper()
action = sys.argv[2].lower()

if control_id not in requirements:
    raise SystemExit("Unknown control ID.")

control = requirements[control_id]
prefix = control_id.lower()
test_ids = control["test_ids"]

if any(test_id not in library or test_id not in commands for test_id in test_ids):
    raise SystemExit("This control does not yet have a complete fixed command list.")

if action == "prepare":
    request = {
        "control_id": control_id,
        "requirement": control["requirement"],
        "available_tests": [
            {"id": test_id, "purpose": library[test_id]["purpose"]}
            for test_id in test_ids
        ],
        "instruction": "Select the first test. Return JSON with test_id and reason.",
    }
    path = folder / f"{prefix}_request.json"
    save_json(path, request)
    print("Created:", path.name)

elif action == "collect":
    completed = [
        test_id for test_id in test_ids
        if (folder / f"{prefix}_{test_id.lower()}_result.json").exists()
    ]

    # Each reply corresponds to the exact number of results already collected.
    reply_name = f"{prefix}_response_{len(completed)}.json"
    reply = read_json(reply_name)
    if "test_id" not in reply:
        raise SystemExit("The API reply is missing test_id.")

    test_id = reply["test_id"]
    if test_id is None:
        print("AI assessment:", reply.get("assessment", ""))
        raise SystemExit("The AI requested no further test. Review the evidence.")

    if test_id not in test_ids or test_id in completed:
        raise SystemExit("The requested test is outside this control or already completed.")

    hostname = os.environ.get("COMPUTERNAME", "").upper()
    allowed_hosts = {
        "HTTPS_PAGE": {"MGR-PC1", "SALES-PC1"},
        "HTTP_PAGE": {"MGR-PC1", "SALES-PC1"},
        "FTP_TLS_POLICY": {"PHARM-DC1"},
        "SMB_SERVER_SIGNING": {"PHARM-DC1"},
        "SMB_CLIENT_SIGNING": {"MGR-PC1", "SALES-PC1"},
        "MANAGER_EFFECTIVE_POLICY": {"PHARM-DC1"}
    }
    if hostname not in allowed_hosts.get(test_id, set()):
        raise SystemExit(f"{test_id} cannot run on {hostname}.")
    print("AI selected:", test_id)
    print("Reason:", reply["reason"])
    print("Current machine:", hostname)
    print("Command:", subprocess.list2cmdline(commands[test_id]))

    approved = input("Type YES to run this test: ").strip() == "YES"
    log_event("approval", control=control_id, test=test_id,
              machine=hostname, approved=approved)
    if not approved:
        raise SystemExit("Denied. Test skipped.")

    try:
        result = subprocess.run(
            commands[test_id], capture_output=True, text=True,
            errors="replace", timeout=20, shell=False
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        log_event("execution_error", control=control_id, test=test_id,
                  machine=hostname, error=str(error))
        raise SystemExit(f"Could not complete the test: {error}")

    evidence = {
        "control_id": control_id,
        "test_id": test_id,
        "machine": hostname,
        "time_utc": datetime.now(timezone.utc).isoformat(),
        "exit_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }
    path = folder / f"{prefix}_{test_id.lower()}_result.json"
    save_json(path, evidence)
    log_event("execution", control=control_id, test=test_id,
              machine=hostname, exit_code=result.returncode, evidence=path.name)
    print("Saved:", path.name)
    print("Exit code:", result.returncode)
    print((result.stdout + result.stderr)[:1200])

else:
    raise SystemExit("Choose prepare or collect.")
