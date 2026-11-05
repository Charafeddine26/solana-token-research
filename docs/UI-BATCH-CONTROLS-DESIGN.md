# Proposed browser start and resume for population batches

Status: design for collection coordinator review. The current browser has no population start or resume routes. Use the existing authorized supervised Terminal workflow in [OWNER-GUIDE.md](OWNER-GUIDE.md). The practice page illustrates the screens with links and text only.

## What the operator sees

1. **Open the registered batch.** An approved, never-started registration can offer **Review first start**. A previously started batch can offer **Review resume** only when the backend has enough evidence to allow it. An active worker shows its last confirmed phase and any stop acknowledgement. If state is unknown, the page gives the reason and points to the original worker log and read-only status command. It does not offer a start or resume based on local lock inspection alone.
2. **Review the exact action.** Show batch ID, workspace name, registration version, original discovery mode, what work is eligible to run, and the credit, operation, storage, duration and restart limits. Show current reservations and remaining capacity in the same units. Separate estimated credits from provider billing. A first start uses an already approved registration and sets the original deadline once. A resume uses the original deadline, run mode and remaining allocation. Show the actual local deadline with UTC alongside. State why the run can end sooner. Never create a registration, extend limits or change modes from this screen.
3. **Explicitly confirm.** Example first-start label: **Confirm first start for batch-100-01**. Example resume label: **Confirm resume of batch-100-01 within its existing limits**. Keep cancel or return to review visible. An expired or stale review goes back to the same batch with a clear reason and requires a fresh confirmation. After submitting, show a pending receipt and prevent another submission from the page.
4. **Follow the request receipt.** A durable **Request accepted** means an owner claim was recorded. A separate **Worker active** state requires an identified worker and a fresh heartbeat. Show a rejected or failed launch with its exact reason, timestamps, any reservations incurred, and a link to the receipt and local log. On a lost response, look up the same request ID. Never silently issue a new start or resume.

Suggested resume messages:

- **Still running**. Inspect current progress or request an authorized stop.
- **Stop requested**. Wait for acknowledgement and the worker to release the workspace.
- **Original deadline passed**. This registration cannot resume.
- **Budget, storage or restart limit reached**. Review the saved evidence and terminal receipt.
- **Run mode or exit is unclear**. Inspect the original log. The browser cannot approve a resume.
- **Confirmed eligible**. Review the original allocation and remaining work before confirming.

## Backend contract for review

Route names below are illustrative. They are not implemented.

| Interface | Required behavior |
| --- | --- |
| Read-only review, e.g. `GET /api/operator/batches/{id}/preflight` | Take an explicit `action` of `start` or `resume`. Return a versioned view from the authoritative registration, authorization and ledger. Include `workspace_id`, `batch_id`, `registration_sha256`, `action`, current run ID/lease state, `run_mode`, `eligible`, structured reasons, approved maxima, actual reservations and exact operation use, remaining limits, storage/restart headroom, deadline and stop conditions. If review cannot attest exact inputs, mark the action blocked. The review itself must not open a worker, reserve credits or mutate the batch. |
| Confirmation, e.g. `POST /api/operator/batches/{id}/requests` | Require same-origin and local operator authorization with a confirmation token that binds the exact action, workspace, registration hash, reviewed ledger/state revision and expiry. Carry a stable request ID for idempotency. Require verifiable approval for that specific registration and allocation, then use the existing collector checks at dispatch. The coordinator must decide how to attest the owner's approval for browser actions. A click on a displayed budget or a CLI flag by itself is not authoritative approval evidence. Reject stale review, wrong scope, expired deadline, mismatched mode or exhausted caps before provider work. |
| Ownership and dispatch | Atomically claim workspace and batch ownership using the same collector lease as other entry points. Revalidate the review under the claim before starting. Preserve the original hard limits and definition hashes. A first start writes the deadline once. Resume must keep the persisted deadline, mode, ledger and restart limits. There must be no gap where browser acceptance and worker startup allow another start to win the shared lease. |
| Receipt, e.g. `GET /api/operator/requests/{request_id}` | Persist acceptance, rejection or failure and return the same result for a repeat with the same request ID and intent. Reject an ID reused for different intent. Record run ID, action, registration and approved allocation, phase/heartbeat, exit reason, stop request and acknowledgement, and any reservations. Distinguish confirmed worker start from accepted dispatch. The receipt must remain readable after browser or supervisor restart. |

The existing batch status has no authoritative worker identity, end receipt or original run mode, and the dashboard’s discovery operations are an upper bound. These cannot authorize a start or resume. Legacy registrations can keep their existing Terminal workflow and expose read-only status. Only a coordinator-reviewed backend should introduce browser mutation endpoints.

## Acceptance before rollout

Use isolated fixtures for a first start, valid resume, expired registration, ambiguous legacy state, stopped and still-running states, missing approval, modified limits, exhausted ceilings and mismatched definitions. Test concurrent submissions from two tabs and a Terminal worker, duplicate requests after a lost response, worker launch failure and backend restart after acceptance. Verify that only the approved exact action can acquire the lease, that reservations and the original deadline survive resume, and that rejected or repeated requests cannot trigger extra provider work. Run a view-only preview before enabling any controls in an integrated dashboard.
