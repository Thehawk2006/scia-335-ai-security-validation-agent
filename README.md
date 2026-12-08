# SCIA-335 AI Security Validation Agent

This Stage 3 project uses a human-in-the-loop agent to validate security controls in the PHARMACY Windows domain. The host reviewer sends a requirement, available test IDs, and collected evidence to the OpenAI API. The VM collector checks the selected ID and machine, displays the fixed command, and requires the operator to type `YES` before execution. The operator reviews the evidence and makes the final decision.

# Stage 1, 2, & 3 Report Links:
- [Stage 3 – AI Security Validation](https://github.com/Thehawk2006/scia-335-ai-security-validation-agent/blob/reports/SCIA%20335%20Stage%203%20Report.pdf) — I used a human-in-the-loop Python agent to validate six controls and independently checked its findings against evidence from the lab.
- [Stage 2 – Windows Domain Hardening](https://github.com/Thehawk2006/scia-335-ai-security-validation-agent/blob/reports/SCIA%20335%20Final%20Project%20Stage%202%20Report.pdf) — I configured and tested controls for HTTPS, FTP over TLS, SMB signing, remote access, password policies, and software installation restrictions.
- [Stage 1 – Building the PHARMACY Lab](https://github.com/Thehawk2006/scia-335-ai-security-validation-agent/blob/reports/SCIA%20335%20Final%20Project%20Stage%201%20Report.pdf) — I built an isolated Windows domain, configured Active Directory, DNS, and DHCP, joined the Manager and Sales clients, and tested connectivity and network services.
## Where to start

Extract the ZIP before opening the scripts. You can review the saved run without an API key or a live VM.

| Folder | Contents |
| --- | --- |
| Programs | Working folders for Host, PHARM-DC1, and MGR-PC1. Scripts read and write JSON beside the script file. |
| Requests | Control requests and archived API inputs, grouped by machine. |
| Responses | AI assessments and test selections. Start in Host for the review history. |
| Results | Collected command output and manually recorded evidence. |
| Logs | Approval and execution records. Each line in a JSONL file is a separate record. |

The four evidence folders contain copies from Programs. Machine subfolders preserve the origin of files with the same name.

## Follow the saved C3 run

1. Open `Results/PHARM-DC1/c3_smb_server_signing_result.json`. The server reported that it requires SMB signing.
2. Open `Responses/Host/c3_response_1.json`. The reviewer identified the missing client evidence and selected `SMB_CLIENT_SIGNING`.
3. Open `Results/MGR-PC1/c3_smb_client_signing_result.json`. The client reported `RequireSecuritySignature = true`. Its approval and execution are recorded in `Logs/MGR-PC1/validation_log.jsonl`.
4. Open `Responses/Host/c3_response_2.json`. With both results available, the reviewer assessed C3 as passed. A null test ID means the reviewer requested no further test. The assessment and evidence determine the outcome.

## Running the main workflow

Use separate working copies for a new run so the submitted evidence stays intact. Start the copies with scripts and configuration and transfer the new round's files as described below. Existing result files affect round numbering, and the host reviewer stops if a response already exists for that round.

The host needs Python, the openai package (`python -m pip install openai`), API connectivity, and an `OPENAI_API_KEY` configured outside the project files. The Windows VM needs Python and the Windows tools used by its selected check.

| Step | Machine | C3 example |
| --- | --- | --- |
| Prepare | Lab VM | Run `python validation_agent.py C3 prepare` and copy `c3_request.json` to the host reviewer folder. |
| Review | Host | Run `python review_control.py C3`. Copy the numbered response to the VM designated for the selected test. |
| Collect | Selected VM | Run `python validation_agent.py C3 collect`, review the command, and type `YES` to approve. Copy the resulting evidence JSON back to the host. |
| Repeat | Host and selected VM | Run the host review again. If the next test runs on another VM, copy the earlier result files for that control and the new numbered response to that VM. The collector uses the number of completed results to locate its response. |

Run each command from its own script folder. The host performs the API call. The operator transfers JSON files between the host and isolated VMs.

## Control coverage

| Control | Evidence collected |
| --- | --- |
| C1 | HTTPS and plain HTTP responses from the pharmacy site |
| C2 | FTP TLS requirements on the control and data channels |
| C3 | Server and client SMB signing requirements |
| C4 | RDP configuration and a follow-up port test. This used the separate C4 scripts and an operator-run connection check. |
| C5 | The Manager test account's effective password and lockout policy |
| C6 | The operator attempted the Sales MSI installation and recorded the observed result for AI review. |
