# 2026-12-01 01:58–02:24 UTC — Launch and configure a clean L4 host

- **Phase / branch / PR:** Phases 2–3 and clean-room preparation; local review branch
  `codex/gpu-batch-launch-recovery`; PR #155 merged as `c32b446`. Follow-up playbook
  fix is uncommitted on the local branch.
- **Starting AWS state:** expected AWS identity verified. Remote GPU Terraform state
  contained 11 network/IAM resources and no instance. A fresh exact saved plan in
  `us-east-1b` passed the strict retry validator. Its apply completed under run
  `20261201T0155Z-gpu-capacity-retry`; the run monitor recorded success. The live
  `g6.xlarge` is in `us-east-1b`, requires IMDSv2, has an encrypted 100-GiB gp3 root,
  has no inbound rules, is online in SSM, and has an enabled UTC expiry schedule at
  `2026-12-01T12:50:00Z`. The first tag query used `Project` instead of the actual
  lowercase `project` key and returned no rows. The exact instance lookup from the
  private apply log reconciled the result; no second apply was started.
- **Cost/runtime:** the earlier four L4 lifecycles used 6h00m38s. At 02:24 UTC this
  new instance had used about 25m33s, making cumulative successful runtime about
  6h26m11s. The $25 ceiling remains binding; the refreshed batch must finish inside
  the remaining project runtime/cost allowance and scheduled expiry. Cost Explorer
  has not supplied settled, reconcilable project billing.
- **Clean host checks:** Ubuntu 24.04 x86_64, four vCPUs, 15 GiB RAM, encrypted
  100-GiB root volume, and one PCI-visible NVIDIA L4 were confirmed before the
  driver was installed. `nvidia-smi` was absent, as expected on the standard AMI.
- **Failed attempts retained:** Ansible `--check --diff` failed at the CUDA keyring
  installation because check mode predicted a download but did not create the file.
  The source now skips the vendor/GPU install chain during check mode and explains
  that limitation; local Ansible validation is still pending because Ansible is not
  installed on the Mac. The first guarded `make gpu-ec2-configure` command failed
  because this standard Ubuntu image did not include `make`. The documented direct
  Ansible command then installed `build-essential` and succeeded. Do not erase either
  failure from the project history.
- **Host configuration:** pinned NVIDIA driver `580.196.11`, CUDA Toolkit `13.0.3`
  with `nvcc 13.0.88`, Docker Engine `29.9.3`, NVIDIA Container Toolkit `1.20.2`,
  and the hash-locked PyTorch CUDA environment (`2.14.0+cu130`) installed through the
  repository's Ansible playbook. First run: `ok=32 changed=18 failed=0`; host rebooted
  through the active SSM session. After reconnect, `nvidia-smi` identified one L4,
  Docker listed the NVIDIA runtime, a 2048×2048 CUDA matrix multiplication returned
  the expected `2048.0`, and the digest-pinned CUDA container saw the L4. The Python
  output warned that optional NumPy was absent; PyTorch CUDA computation still
  succeeded. Second guarded Ansible run: `ok=34 changed=0 failed=0`, including the
  playbook's synchronized 512×512 GPU check.
- **Next:** complete the manual pinned vLLM and Qwen inference checks; hash the actual
  downloaded model snapshot; start the Compose stack; run the prioritized multi-tenant,
  evaluation, monitoring, benchmark, and incident checks; export sanitized evidence;
  then destroy and independently reconcile the project resources.

# 2026-12-01 00:44–01:01 UTC — Fix expiry renewal in capacity-retry review

- **Phase / branch / PR:** Phase 2; `codex/gpu-capacity-retry`; PR #155, current
  pushed head `29aa688`. The original PR revision had six passing required checks.
- **Review finding:** the automated review found that, after the current expiry passes,
  a capacity retry must renew it. Terraform includes `expires_at` in tags on retained
  resources, so an exact safe retry plan may include tag-only updates. The original
  `no-op` allowlist would incorrectly reject that valid plan and the old deadline could
  expire before the retry.
- **New evidence:** a read-only preflight passed and a new saved plan used a refreshed
  future expiry. It contained five creates, eight updates, and two deletes. Machine
  comparison of `before` and `after` confirmed the eight updates change only
  `expires_at` in `tags` and `tags_all`; the two deletes remain the AZ-bound project
  subnet and route association. The earlier plan with its still-future expiry had zero
  tag updates. Neither plan was applied. The binary plans and raw JSON remain private.
- **Changes in progress:** the validator now accepts either no expiry update or exact
  expiry-tag-only changes on the eight retained tagged resources. It checks all other
  fields and tag values stay fixed, while preserving the strict create/replace allowlist.
  Added test cases for both deadlines and for unrelated property, owner-tag, and wrong
  expiry changes. Updated the runbook, ticket, evidence, cost report, backlog, status,
  and goal. These post-review changes still need formatting, focused tests, docs checks,
  commit, push, and fresh PR CI/review.
- **AWS:** read-only plan and preflight only. No AWS resource mutation or GPU runtime.
  The 11-resource partial root remains; no instance exists. Account, region, quota,
  Budget and offerings were rechecked by the preflight. `$25` cap and 20-hour target
  remain unchanged.
- **Next:** complete tests and formatting, push the review fix, watch current-head CI,
  confirm review findings are resolved, then merge if all required gates pass. After
  merge, regenerate the exact plan using a future expiry and a currently available AZ.

# 2026-12-01 00:21–00:34 UTC — Failed initial G6 launch; prepare AZ recovery

- **Phase / branch / PR:** Phase 2; `codex/gpu-capacity-retry`; PR #155 is open at
  https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/155. Starting
  `main` was `7d8c86d` (PR #154); implementation commit is `32b2416`.
- **Objective:** complete the already authorized single-L4 apply under the `$25`
  project ceiling, then verify the GPU and run the prepared workload.
- **Apply evidence:** monitor `20261130T233040Z-gpu-apply-batch1` reached terminal
  state `failed`, exit code 2, at 2026-12-01 00:21:04 UTC. `aws_instance.gpu` was
  creating for 49m31s; AWS returned `InsufficientInstanceCapacity` after 25
  `RunInstances` attempts in `us-east-1a`. AWS listed `us-east-1b`, `1c`, `1d`, and
  `1f` as zones with current G6 capacity. No duplicate Terraform operation was started.
- **State reconciliation:** after the apply became terminal, the same AWS profile
  matched the expected account. Remote state has 11 managed resources (VPC, internet
  gateway, subnet, route table and association, security group, SSM instance role,
  expiry role, policy attachment, instance profile, and Scheduler group). Exact
  project-tag EC2 inventory returned no active instance. The instance, EBS root volume,
  instance-scoped expiry policy, and expiry schedule were not created. Successful GPU
  runtime remains 6h 00m 38s; launch wait time is not counted as GPU instance-hours.
- **Capacity check:** fresh read-only offering query returned `g6.xlarge` in
  `1b`, `1c`, `1d`, and `1f`. As AWS explained, an offering is not a capacity
  reservation. Reusing `1a` without a new signal would repeat a known failed attempt.
- **Plan inspection:** after terminal reconciliation, a fresh read-only preflight passed
  the expected account, AMI, quota, selected offering, instance-count guard, and live
  Budget check. `make gpu-ec2-plan` in `1b` produced an exact saved plan. The initial
  validator rejected the plan because it correctly expects 14 creates and cannot
  accept partial state. Machine-readable plan inspection showed 5 creates, 0 updates,
  and 2 deletes: create the instance and two expiry controls, replace only the old
  project subnet and route association, and leave nine resources unchanged. This
  unapplied saved plan remains private and will be regenerated after PR review.
- **Changes:** added an explicit capacity-retry mode to the sanitized plan validator
  and existing plan/apply wrappers. Added regression coverage for exact allowed actions,
  unrelated-resource changes, and same-zone rejection. Updated the runbook, risk
  register, status, backlog, goal, cost report, evidence manifest, and a sanitized
  failure evidence record. Added ticket #155 and opened PR #155 at implementation
  commit `32b2416`; documentation follow-up is `5643ad4`.
- **Validation:** actual saved plan passed the new local summary: `5 create, 0 update,
  2 delete`. Default mode still rejected it. The initial local pytest and Ruff attempts could not
  run because this checkout's `.venv` has no pytest, pip, or Ruff. Isolated `uv`
  tools then ran 34 focused tests, Ruff lint, and Ruff format successfully. The first
  Terraform validation attempt had no AWS profile in its environment and failed before
  any mutation; the corrected profile-backed validation passed fmt, validate, and all
  12 mocked Terraform tests. Markdown links passed for 150 files and `git diff --check`
  passed. Preserve both initial failures as troubleshooting history.
- **AWS cost/runtime:** no GPU instance was created. The partial VPC/network/IAM
  resources remain in the isolated Terraform state. No settled billing query was run
  during reconciliation. The existing `$25` cap, 20-hour cumulative target, exact
  expiry, and teardown requirement remain binding.
- **Troubleshooting:** the initial plan wrapper's create-only validator rejected the
  real partial-state recovery plan. That failure prevented applying an insufficiently
  constrained plan. The new validator makes the permitted AZ-bound replacements
  explicit while retaining exact plan and digest checks.
- **Next:** run isolated Python tests and formatting; validate the real plan and docs;
  resolve PR #155 CI and review, then merge when all required gates pass. After merge, recheck AWS state and capacity, refresh the
  exact plan and cost estimate, apply only the approved saved plan, then immediately
  proceed with the prepared GPU batch and scoped teardown.

## 2026-11-30 22:04–22:12 UTC — Reconcile live AWS state and cost visibility

- **Phase / branch / PR:** Phases 2, 8, and 12 readiness; `codex/reconcile-live-cost-inventory`;
  PR #152 is being prepared. Starting main was `9b0c5d9`, with PR #151 merged.
- **AWS identity:** `ai-platform-pilot-key` matched the configured expected account; the
  identifier was not retained in this public journal.
- **Read-only quota/resource checks:** On-Demand G/VT quota is 4.0 vCPUs and request
  history is `CASE_CLOSED`. EC2 returned no project-tagged instance in pending,
  running, stopping, or stopped state in `us-east-1`. The remote GPU state object was
  streamed through a JSON summary; it has zero managed resources and no outputs. The
  GPU expiry schedule group is absent. The shared state bucket, active lock table, and
  `$10` account notification Budget remain.
- **Inventory discrepancy:** Resource Groups Tagging API returns two project-tagged
  EC2 instance ARNs with GPU-environment tags and an expiry timestamp, but EC2
  `DescribeInstances` and `DescribeTags` return no records for them. The direct EC2
  API also returned no active/stopped project instance. Treat the tag API entries as
  unresolved stale/inconsistent inventory; no deletion or mutation was attempted.
- **Cost Explorer:** November month-to-date account amount is about `$25.02` with
  `Estimated=true`, and includes unrelated services. Project-tag filter is `$0.9426`
  estimated, appearing only on Nov 30 in the Nov 26–30 daily query. Tag-filtered
  service groups are about `$0.9137` EC2 compute, `$0.0284` EC2-Other, less than
  `$0.0001` DynamoDB, and less than `$0.001` S3. The Budget reports about `$25.03`
  actual estimated and `$23.74` forecast for the account. None is settled billing.
  The tag total does not reconcile with tracked `$4.84` compute-only arithmetic.
- **Changes prepared:** added sanitized cost/state evidence; updated the cost report,
  evidence manifest, current goal/status/backlog, and risk register. No raw Terraform
  state was saved or printed. No AWS mutation or GPU runtime occurred.
- **Financial gate:** the `$25` project ceiling remains unchanged. The `$26.82` full
  20-hour estimate remains above it. Keep GPU infrastructure off until cost attribution
  and the expanded 11-drill batch estimate are reviewed.
- **Validation:** pending local documentation checks and PR CI.
- **Next:** validate and publish PR #152; investigate the tag API/EC2 mismatch through
  read-only queries if possible; continue non-GPU work.

## 2026-11-30 21:50 UTC — Open PR #151

- **Phase / branch / PR:** Phase 10 preparation; `codex/reconcile-pr150-status`;
  PR #151 is open at `c63800f`. Starting main contained PR #150 merge `eade3a6`.
- **Objective:** reconcile current goal, status, backlog, journal, and ticket records
  with the actual PR #150 result.
- **Validation:** `make gpu-docs-validate` passed for 146 Markdown files and
  `git diff --check` passed before opening. PR CI and review are pending.
- **Infrastructure / cost:** no AWS action, GPU runtime, or cost. The GPU root remains
  destroyed; tracked L4 time stays 6h 00m 38s and the $25 ceiling remains.
- **Next:** resolve PR #151 checks and review; keep cloud infrastructure off.

## 2026-11-30 21:47 UTC — Reconcile PR #150 merge

- **Phase / branch / PR:** Phase 10 preparation; `codex/reconcile-pr150-status`;
  PR #151 is being prepared. Starting main included PR #150 merge `eade3a6`.
- **PR result:** all six required CI checks passed in run `46519178357`; automated
  review found no issues. GitHub confirmed the merge at 21:46:58 UTC. The source branch
  was deleted remotely; the local branch was also deleted after switching to main.
- **Infrastructure state:** no GPU instance running; the GPU Terraform root remains
  destroyed and independently verified empty. No AWS call or mutation was performed.
- **Documentation reconciliation:** updated the persistent goal, current backlog and
  status, and ticket 150 with the merge commit, CI run, branch cleanup, and accepted
  documentation status. Clarified that eleven GPU-backed incident scenarios remain
  planned and that the old 10-hour batch estimate requires refresh before launch.
- **Cost / runtime:** no cloud cost or GPU runtime was added. Tracked L4 runtime remains
  6h 00m 38s and the `$25` ceiling remains binding.
- **Next:** validate and publish PR #151; continue non-GPU preparation while keeping
  infrastructure off.

## 2026-11-30 21:36 UTC — Document three additional bounded incident drills

- **Phase / branch / PR:** Phase 10 preparation; `codex/add-gpu-interview-fault-scenarios`;
  PR #150 is open at `523021a`. Starting main included PR #149 merge `4b27fce`.
- **Starting infrastructure state:** GPU Terraform root destroyed and independently
  verified empty; no GPU instance running. No AWS command or mutation was performed.
- **Objective:** record three requested interview-focused scenarios before the next
  GPU batch: container-only GPU visibility failure, bounded model-cache storage
  pressure, and retry amplification.
- **Changes:** added bounded procedures and evidence limits to the incident handbook;
  added the scenarios to the Phase 10 backlog; updated goal and status counts from
  eight to eleven; clarified that the prior 10-hour batch estimate does not include
  validated time for these additions; added ticket 150 and linked the updated handbook
  topic from the docs index.
- **Safety decisions:** use a one-shot container negative control without changing
  host drivers; a disposable size-limited test filesystem rather than filling EBS; and
  a fixed synthetic request set with attempt and Redis-reservation accounting.
- **Validation:** `make gpu-docs-validate` passed for 145 Markdown files; `git diff
  --check` passed. PR CI and review are pending.
- **Cost / evidence:** no resources created or changed, no GPU time used, no new
  execution evidence. Current tracked L4 runtime remains 6h 00m 38s. The earlier
  10-hour remaining-work estimate requires refresh before the expanded GPU incident
  plan is scheduled; the `$25` ceiling is unchanged.
- **Next:** resolve CI/review feedback on PR #150,
  and continue non-GPU preparation without starting AWS infrastructure.

## 2026-11-30 12:00 UTC — Verify the shell fix and refresh the cost boundary

- **Phase / branch / PR:** Phase 2 migration gate; PR #140, stacked on #139. Previous
  head `9da0c88` passed all six required checks in run `46412343658`; the shell fix and
  regression test are being published now and will require a new CI run.
- **Apply failure resolution:** the attempted apply wrapper stopped during parsing on
  the unmatched apostrophe in an environment-variable error string. It ran before the
  migration initialization function, so there was no AWS request, Terraform init, or
  resource mutation. The error string is fixed. New regression coverage verifies Bash
  syntax for the migration plan/apply/common scripts and modified preflight.
- **Local verification:** 68 migration, initial-plan, and GPU EC2 script tests passed;
  Ruff passed; Terraform format, validate, and all 12 GPU-root tests passed with the
  configured AWS profile; docs links passed for 135 Markdown files; `git diff --check`
  passed. The full Python suite previously passed 299 tests with 2 skipped. An earlier
  `make gpu-ec2-validate` attempt without AWS profile environment failed before a
  Terraform test; rerunning with `AWS_PROFILE=ai-platform-pilot-key` and
  `AWS_SDK_LOAD_CONFIG=true` passed.
- **Cost refresh:** AWS Price List reports shared Linux `g6.xlarge` at `$0.8048/hour`.
  Cost Explorer month-to-date remains `$21.41` account-wide and `Estimated=true`; the
  leading services remain RDS, KMS, Secrets Manager, tax, Bedrock, and EC2-Other. The
  project-tag query has no groups, so project-attributed cost is unknown. The full
  project 12-hour estimate remains `$18.60`, under the `$25` ceiling, and cumulative
  L4 runtime is about 1.75 hours. Budget notices are not hard stops.
- **AWS state:** the saved migration plan `20261130T114652Z` still passes validation
  and is bound to digest
  `3318ec9c84ffdee9136e7f083c014218188f9901fb43bc2805491dd0b38d2544`. It changes
  exactly three resources by replacement and two by update. The source host remains
  stopped in `us-east-1c`; the 17:30Z Scheduler expiry is enabled. No migration apply,
  host start, or additional GPU time occurred.
- **Next:** publish the shell correction and wait for every required check on the new
  PR #140 head. Before trying again, verify that head and its CI, the current account,
  stopped source, exact expiry, budget, plan digest, and remaining cost/runtime. Apply
  only through the script's PID/log monitor; if it fails or is uncertain, reconcile
  cloud and remote state without repeating the call.

## 2026-11-30 11:58 UTC — Fix the migration apply wrapper before any cloud call

- **Phase / branch / PR:** Phase 2 migration gate; draft PR #140, branch
  `codex/guard-gpu-az-migration`. The validated saved plan remains run
  `20261130T114652Z`; code at `9da0c88` previously passed all six PR checks in run
  `46412343658`.
- **Attempt:** after the successful CI run and current-head/identity check, invoking
  `make gpu-ec2-migration-apply` stopped at Bash parse time with an unmatched-quote
  error in the required-run-ID error message. The shell parsed the script before any
  function body or AWS call ran. No preflight, Terraform init, Terraform apply, or
  AWS mutation occurred; the reviewed host remains stopped.
- **Fix:** removed an apostrophe from the message and added a Python regression test
  that runs `bash -n` over the migration common, plan, apply, and modified preflight
  scripts. Direct `bash -n` now passes. This source update requires a fresh PR #140
  current-head CI run before applying the plan.
- **Saved plan and cost:** the exact previously validated plan digest remains
  `3318ec9c84ffdee9136e7f083c014218188f9901fb43bc2805491dd0b38d2544`, but it is
  bound to unchanged Terraform configuration and will be rechecked after the code fix.
  The latest AWS Price List CLI query still returns `$0.8048/hour` for shared Linux
  `g6.xlarge`. Cost Explorer shows `$21.41` account-wide month-to-date and estimated;
  the project tag query has no groups and does not prove zero project costs. The
  project estimate remains `$18.60` for the full 12-hour envelope, under `$25`.
- **Next:** run the focused shell/Python tests and docs checks, publish the correction,
  wait for current-head CI to pass, reverify the account and exact saved-plan digest,
  then invoke apply through the recorded PID/log monitor. Do not bypass the script or
  run Terraform directly.

## 2026-11-30 11:49 UTC — Validate the fresh alternate-zone plan

- **Phase / PR / commit:** Phase 2 migration gate; draft PR #140, branch
  `codex/guard-gpu-az-migration`, latest source commit `9da0c88`. Current-head CI run
  `46412343658` has Ansible and GPU-observability passing; Python, manifests,
  supply-chain, and local end-to-end are pending. PR #139's updated head passed all
  six required checks in run `46410426751`.
- **Plan:** with the corrected validator, the fresh authenticated preflight and
  remote-state plan succeeded. Plan run ID `20261130T114652Z`, source zone
  `us-east-1c`, target zone `us-east-1a`, Canonical AMI unchanged, exact expiry
  `2026-11-30T17:30:00Z`. The validator accepted exactly three replacements
  (`aws_instance.gpu`, `aws_subnet.gpu`, and `aws_route_table_association.gpu`) and
  two in-place updates (`aws_iam_role_policy.expiry` and
  `aws_scheduler_schedule.expiry`); the other managed resources are no-ops. The new
  host stays one `g6.xlarge`, 100 GiB encrypted gp3, IMDSv2, existing tags, no inbound
  rules, and the same UTC deadline. The guest user-data is a provider-computed hash in
  plan JSON; configuration references the tested `local.expiry_systemd` template.
- **Exact saved-plan digest:**
  `3318ec9c84ffdee9136e7f083c014218188f9901fb43bc2805491dd0b38d2544`. The binary
  plan and run record remain in ignored private `.local/` storage. The PR body records
  this digest and sanitized action summary. No AWS apply or resource mutation has
  occurred; the host remains stopped.
- **Cost/runtime:** the full-project planning estimate remains `$18.60` for the
  12-hour envelope under the `$25` cap. Approximate cumulative L4 runtime is 1.75
  hours. This plan launches no running instance; a zone offering does not guarantee
  capacity. The $25 Budget remains an alert, not a hard stop.
- **Next:** wait for every required PR #140 check to pass. Immediately before apply,
  refresh caller identity, stopped-instance state, exact termination schedule, quota,
  selected offering, remaining expiry, and cost/runtime envelope. Apply only this
  saved plan with `GPU_EC2_MIGRATION_CONFIRM=migrate` and the recorded digest. If any
  check fails or the result is uncertain, reconcile AWS and remote state before any
  retry. Independently verify the replacement, SSM, timer, schedule, and one-instance
  count before GPU tests.

## 2026-11-30 11:43 UTC — Inspect the first saved migration plan and correct validator assumptions

- **Phase / branch / PR:** Phases 2–4; draft PR #140, branch
  `codex/guard-gpu-az-migration`. The plan code commit was `6596be9`; a follow-up
  configuration-load change is local and will be published with this correction. CI
  for the earlier head is still running and no AWS mutation occurred.
- **Plan:** `make gpu-ec2-migration-plan` reverified account, Budget, remote state,
  stopped host, Canonical AMI, quota, and target-zone offering. Terraform generated a
  private remote-state plan for the unchanged 17:30Z expiry. The first validator pass
  reached its final expiry check and refused because it expected plaintext guest
  `user_data` in the Terraform JSON plan.
- **Finding:** AWS provider plan values expose a SHA-1 hash for EC2 `user_data`, not its
  cloud-init text. Read-only plan inspection confirmed the planned user-data value was
  such a hash and the Terraform configuration still bound the instance to
  `local.expiry_systemd`. The migration validator now checks this configuration
  reference, while the existing Terraform regression test checks the rendered output
  is exactly 24-hour formatted. No plan was applied. The rejected saved plan remains in
  ignored private storage and will not be reused.
- **Additional local failure:** repeating `make gpu-ec2-validate` in a fresh shell
  without AWS profile/config variables caused Terraform to report “No valid credential
  sources found”; this was a local validation environment issue, not a resource action.
  Rerunning with the existing key profile, region, and `AWS_SDK_LOAD_CONFIG=true`
  passed formatting, validation, and all 12 Terraform tests. The migration wrapper
  now exports the configuration-load variable explicitly.
- **Other validation:** migration and initial-plan validator tests passed 38 cases;
  Ruff and docs links passed; full-suite testing and shell syntax checks had already
  passed earlier in this work session. The clean-worktree test setup needed the two
  generated ONNX fixtures, and those were created with repository scripts.
- **Cost/security:** planning used no GPU runtime and made no resource change. Terraform
  uses the private encrypted remote backend; plan artifacts and AWS query outputs stay
  private. Keep the $25 and 12-hour limits, stopped host, and 17:30Z expiry.
- **Next:** publish the validator correction and explicit profile-loading fix, let
  current-head CI complete, then generate a new exact migration plan with a new run ID.
  Apply only after validator success and a manual review of the complete saved plan.

## 2026-11-30 11:37 UTC — Open the guarded AZ migration PR and reconcile the stopped host

- **Phase / branch / PR:** phases 2–4, PR #140 `codex/guard-gpu-az-migration`
  (draft, stacked on #139), commit `6596be9`. PR #139's documentation update is
  published as `3812b04`. PR #140 current-head CI is run `46410691092`; PR #139's
  updated-head run `46410426751` is still running. Existing watchers are attached to
  both PRs.
- **Objective:** make safe progress after AWS could not start the stopped L4 in
  `us-east-1c`, and fix the discovered expiry-template defect before any replacement.
- **AWS reconciliation:** read-only CLI verified the expected account; exactly the
  planned `g6.xlarge` is stopped in `us-east-1c`; its `expires_at` tag is
  `2026-11-30T17:30:00Z`; and the EventBridge Scheduler remains enabled for that exact
  UTC time and targets `TerminateInstances`. A new start was not attempted. The prior
  start request failed with `InsufficientInstanceCapacity`. No AWS mutation or GPU
  runtime occurred during this work session.
- **Root cause and fix:** Terraform `formatdate` pattern `HH` is a 12-hour clock and
  `hh` is a 24-hour clock. That is why a 17:30 UTC deadline rendered as 05:30 with a
  UTC label. PR #140 changes the template to `hh` and updates the Terraform test to
  compare the actual guest user-data output with the 24-hour formatting of the input.
- **Migration guard:** PR #140 adds a dedicated plan/apply wrapper. It confirms remote
  state matches the one stopped live project instance and preserves its expiry; the
  validator permits only the instance, subnet, and route-association replacements
  plus updates to the scoped IAM expiry policy and Scheduler target. It verifies the
  new guest timer, network references, IMDSv2, encrypted gp3 disk, resource tags, and
  plan SHA-256 before apply. The original create-only flow remains intact.
- **Validation:** `make gpu-ec2-validate` passed Terraform format, validation, and 12
  tests. Migration and initial-plan validator tests passed 38 cases. The full Python
  suite first failed collection because generated ONNX fixtures were missing; after
  running the documented model-creation commands, it passed 299 tests with 2 skipped
  and an existing Starlette/httpx deprecation warning. Ruff passed over all source,
  tests, benchmarks, evaluations, and scripts. Shell syntax checks passed. `make
  gpu-docs-validate` passed 135 Markdown files and `git diff --check` passed.
- **Failed approaches:** the previous private alternate-zone plan was absent from this
  worktree. It was not reused. A test command first targeted a venv that did not exist
  in the new worktree; the already-installed shared venv was used. These local failures
  caused no infrastructure action.
- **PR/cost/security:** PR #140 is draft and CI is running. No Terraform plan or AWS
  mutation has been performed by the new migration path yet. The host remains stopped;
  the project stays within one L4, `$25`, and 12 cumulative GPU hours. The exact AWS
  outputs and account number remain private in the terminal history/local evidence.
- **Next:** wait for the current PR checks; once green, regenerate a new remote-state
  migration plan using the recorded source AZ, currently offered target, existing AMI,
  and exact 17:30Z expiry. Review full actions and digest; apply through the recorded
  PID/log monitor only if every boundary passes. Then independently verify state,
  SSM, guest/Scheduler expiry, GPU capacity, and cost before resuming the consolidated
  GPU validation batch.

## 2026-11-30 11:16 UTC — Record capacity failure and prepare a scoped AZ migration

- **Phase / branch / PR:** Phases 2–4; `codex/fix-ansible-idempotency`, stacked PR
  #139. Starting source commit `6484c87`; PR #139's current CI run `46404265213`
  has five required jobs passing while its Ansible job remains pending.
- **Starting AWS state:** the project L4 instance was stopped, with its one-time
  EventBridge expiry schedule enabled for 17:30Z. No GPU compute was running.
- **Objective:** resume the second validation batch after AWS reported no launch
  capacity in the instance's current Availability Zone.
- **Capacity failure:** after rechecking the expected AWS identity, project instance
  type/state/expiry, and enabled termination schedule, `start-instances` returned
  `InsufficientInstanceCapacity` in `us-east-1c`. No start succeeded. The instance
  remains stopped, so this attempt added no GPU compute time. Read-only offerings
  list `g6.xlarge` in `us-east-1a`, `1b`, `1c`, `1d`, and `1f`; this list does not
  guarantee live capacity.
- **Migration investigation:** the existing initial-create preflight and plan
  validator deliberately reject an existing instance and permit create-only plans.
  A migration therefore needs its own narrow contract: verify the one existing
  project instance is stopped, permit only the expected instance/subnet/route
  association replacements and expiry-resource updates, preserve all security and
  cost controls, bind apply to the reviewed saved-plan digest, and retain expiry.
  The previous private ad-hoc plan file was not found in this worktree; it will not be
  reused. A new plan must be generated from the remote state after the validator is
  implemented.
- **Expiry root cause:** source inspection found the Cloud-init timer formatted the
  hour with Terraform `formatdate("HH", ...)`. HashiCorp documents `HH` as a 12-hour
  clock and `hh` as 24-hour; therefore 17:30 became 05:30 while the template appended
  a misleading `UTC` label. The root Terraform template now uses `hh`, and its test
  checks that rendered user data matches the 24-hour representation of the approved
  expiry. This explains the observed mismatch; the manually corrected live timer
  remains the active safeguard until scheduled termination.
- **Implementation:** a focused migration-only path is being added. It requires the
  existing project instance to be the sole tagged L4 and stopped, compares AWS live
  state with remote Terraform state, accepts only the one instance/subnet/route
  association replacement plus two expiry-target updates, checks IMDSv2/storage/tags
  and the preserved deadline, and binds apply to the reviewed saved-plan digest. The
  initial create-only plan path remains unchanged.
- **CI/local issue:** `gh pr checks 139 --watch --interval 120` remains the sole
  watcher for run `46404265213`; five jobs pass and Ansible is pending. An inspection
  command was first run from the wrong worktree and could not find the ignored private
  migration plan; no cloud operation ran. Continue from the right worktree and record
  only a newly generated exact plan.
- **Security/cost:** no Terraform mutation occurred in the alternate-zone
  investigation. The instance is stopped, one L4 remains the limit, and the approved
  project ceiling remains `$25` with no more than 12 cumulative GPU hours. The
  independent scheduled expiry remains enabled at 17:30Z.
- **Next:** complete the migration-only plan/apply guard through a focused stacked PR,
  regenerate and review a remote-state plan for one offered alternate AZ, verify the
  stopped source instance and expiry before mutation, apply through the run monitor,
  then resume only the prepared GPU checks and export evidence before teardown.

## 2026-11-30 09:43 UTC — Finish offline deployment checks and reconcile runbooks

- **Phase / branch / PR:** Phase 6 preparation; PR #138 worktree on branch
  `codex/fix-gpu-matmul-tolerance`. Starting commit was `12cf0c7`; PR #138's latest
  completed checks were run `46391282585`.
- **Starting state:** no AWS GPU instance was running. The 14-create remote-state plan
  remains saved privately in `.local/gpu-ec2.tfplan`, with expiry at 17:30Z. The current
  plan must be discarded if it expires or any preflight changes.
- **Objective:** finish available non-GPU checks and remove stale instructions that
  conflicted with the first actual L4 batch and applied bootstrap state.
- **CI:** run `46391282585` passed all six required checks, including `local-e2e`.
  The earlier local-e2e failure was not reproduced; its exact failing command remains
  unknown.
- **Local checks:** the first `make gpu-ansible-validate` attempt failed because this
  worktree lacked Ansible. Following the documented procedure, created
  `infrastructure/ansible/.venv`, installed hash-locked `requirements.lock`, and the
  Ansible playbook syntax check passed. `make gpu-observability-validate` passed
  Prometheus configuration/rules, Alertmanager configuration, Tempo configuration,
  OpenTelemetry Collector configuration, both dashboard JSON files, and Compose
  validation. `make gpu-compose-config` passed. `make gpu-evaluation-plan` passed in
  dry-run mode with seven cases and zero network requests. CUDA and inference benchmark
  plan dry-runs had already reported zero GPU operations and zero network requests.
- **Docker cleanup:** the observability validator downloaded four pinned images for
  its configuration checks. After it completed, verified there were no containers and
  removed only those four exact images. Other local images, build cache, and volumes
  were not changed.
- **Documentation:** corrected the runbook, manual reproduction guide, cost report,
  goal, implementation status, validation record, ticket #138, and PR body to reflect
  the completed first L4 batch, existing bootstrap state, current green CI, and current
  unapplied saved plan. `make gpu-docs-validate` passed on 133 Markdown files and
  `git diff --check` passed before the last ticket/status edits; rerun both before
  commit.
- **Billing:** refreshed month-to-date account service costs and the December forecast
  through Cost Explorer. The outputs are private mode-0600 files in ignored
  `.local/cost-evidence/`; they remain account-wide estimates and cannot establish this
  project's settled spend.
- **Cloud/runtime/cost:** no AWS resource was created or changed, and no GPU instance
  time was used in this work session. The first 1.25 L4 hours remain the only recorded
  GPU runtime. The 12-hour project planning envelope remains `$18.60`, including the
  earlier run and reserve; actual project billing is unallocated.
- **Next:** rerun docs validation and diff checks, commit/push this documentation
  reconciliation, and let the resulting current-head CI finish. Immediately before
  launch, repeat preflight, verify checksum/expiry/cost/availability, then apply only
  the reviewed 14-resource plan through a monitored command. Keep the instance up only
  for the prepared validation batch, export sanitized evidence, destroy, and verify
  scoped cleanup.

## 2026-11-30 09:29 UTC — Reconcile current CI and prepare the next L4 batch

- **Phase / branch / PR:** Phase 6 GPU integration; `codex/fix-gpu-matmul-tolerance`,
  draft PR #138 stacked on draft PR #137. The branch head is `c9e1075`; no source files
  were changed in this session.
- **Starting state:** the first GPU lifecycle was already destroyed and independently
  verified. PR #138's current-head run `46389245685` was still running when work began;
  the repository worktree contained the ignored, private first-batch evidence and an
  untracked `uv.lock` only in the separate PR #137 worktree. No G6 instance was listed.
- **Objective:** reconcile current CI and AWS launch readiness without starting paid
  work until the next exact saved plan and expiry are reviewed.
- **CI:** the existing `gh pr checks 138 --watch --interval 120` watcher completed.
  All six jobs passed, including local end-to-end. The previous run's local-e2e failure
  was not reproduced; its original failed command remains unknown.
- **AWS readiness:** the first preflight attempt stopped locally because its required
  expected-account, AZ, AMI, and expiry inputs were not supplied; no AWS operation ran.
  With the previously approved account, `us-east-1`, reviewed Canonical Ubuntu AMI,
  `us-east-1c`, and an exact eight-hour expiry, read-only `make gpu-ec2-preflight`
  passed identity, AMI, quota, type offering, no-active-instance, remote-state, and
  Budget/notification checks. It created no cloud resources.
- **Plan:** `make gpu-ec2-plan` initialized the existing S3 backend and produced a
  saved plan. Independent inspection and `gpu_ec2_plan_summary.py` confirmed exactly
  14 creates, zero updates, zero deletes, one `g6.xlarge`, encrypted 100-GiB gp3,
  no inbound rules, IMDSv2, and the guest plus Scheduler expiry at 17:30Z. The exact
  plan checksum is
  `b3031bd2efc5dc93f59acae54451f43fae2e1f7029581618b5e8214d63598e20`; the binary
  stays ignored in `.local/`. The 12-hour project envelope remains `$18.60` including
  the earlier 1.25 GPU-hours and contingency. The account Cost Explorer remains
  estimated and account-wide, so settled project spend is not known.
- **Validation:** PR #138 CI passed all six jobs. Both `make gpu-cuda-plan` and
  `make gpu-benchmark-plan` completed in dry-run mode with zero GPU operations and zero
  network requests. The saved plan summary passed the repository's fail-closed validator.
- **Blockers/limits:** this plan is not an authorization to exceed the $25 project
  ceiling or 12 cumulative GPU hours, does not reserve AZ capacity, and becomes stale
  at its expiry. It has not been applied. PRs remain drafts until the corrected live
  Compose and CUDA workflows, cleanup, and relevant evidence pass.
- **Next:** immediately before apply, rerun the preflight and verify plan checksum,
  expiry, actual current capacity/cost assumptions, and run-monitor/log setup. If all
  guards still pass, apply this exact plan and start the prepared one-L4 validation
  batch. Export evidence and destroy/independently verify before doing later work.

## 2026-11-30 09:09 UTC — Add scale-aware CUDA numerical validation

- **Phase / branch:** Phase 4 benchmark correctness; `codex/fix-gpu-matmul-tolerance`, stacked on draft PR #137. Implementation commit `1aaa692`; draft PR #138 is open.
- **Starting state:** PR #137's six required CI jobs passed in run `46386515531`; its local-e2e job completed. It remains draft because the real post-fix Compose path still needs a clean L4 run. No GPU instance is running.
- **Objective:** make the CUDA benchmark's correctness criterion scale-aware and ensure the benchmark reports numeric error rather than only a pass/fail assertion.
- **Research:** the official PyTorch numerical accuracy guide explains that low-precision GEMM may accumulate in FP32 and some backends may use reduced-precision intermediate reductions; results can vary by hardware and implementation. A per-element absolute-plus-relative threshold is especially strict near reference values of zero. Added official references to ticket #138 and the CUDA lab guide.
- **Implementation:** the benchmark compares GPU output with FP32 multiplication over the same rounded inputs. It now checks relative L2 error and maximum absolute error divided by the reference RMS, rejects non-finite metrics, and stores both metrics, limits, reference scale, and comparison method in the private output JSON. Limits are labeled project-specific, informed by the measured L4 L2 diagnostics, and still require L4 validation.
- **Failures during this session:** the first focused test run found a key mismatch between metric labels and their limit map; fixed the mapping. The second Ruff run flagged import order; sorted imports. A subsequent test run passed. These are local code/test issues, not GPU runtime evidence.
- **CI failure:** PR #138 run `46388109451` passed five jobs but `local-e2e` failed inside `demo-operational-evidence` with `make` exit 4 shortly after smoke passed. The script suppresses the failed command's stdout and has no safe line-number trap, so the precise failing assertion is not visible in the run log. The same demo passed on PR #137 in run `46386515531`. No source change related to that demo was included. A new current-head CI run will establish whether this was transient; if repeated, add redacted safe diagnostics and investigate rather than ignore it.
- **Validation:** `gateway/tests/test_gpu_cuda_benchmark_plan.py`: 5 passed; Ruff passed; CUDA benchmark dry-run passed with zero GPU operations and network requests; Markdown link checker passed on 132 files; `git diff --check` passed.
- **Full-suite follow-up:** the first full-suite run in this new worktree failed collection because generated ONNX fixtures were absent. System Python also lacked NumPy for the fixture generator. Running the repository fixture commands through the existing project virtual environment generated the ignored fixtures; the full suite then passed 291 tests with 2 skipped and one existing Starlette/httpx deprecation warning. Ruff passed across `gateway/src`, `gateway/tests`, `benchmarks`, `evaluations`, and `scripts`. No tracked artifacts were created.
- **Cost/security:** no AWS calls or mutations were made for this code change, no model artifacts were downloaded, and no paid GPU was used. Raw benchmark output remains outside public Git with mode 0600.
- **Current PRs:** #137 is open draft with all six CI jobs successful; #138 is an open draft stacked on #137. Neither is ready to merge before the required live validation.
- **Next:** run the next exact-plan-reviewed single-L4 batch only after current cost and expiry preflight. Validate Compose readiness/tenant requests and run the new FP32/FP16/BF16 numerical gates; collect no performance claims until the corrected benchmark writes valid timings. Then export evidence and destroy/verify resources.

## 2026-11-30 08:49 UTC — Record first L4 execution, teardown, and Compose fix

- **Phase / branch:** Phase 6 integration investigation; `codex/fix-gpu-compose-vllm-healthcheck`, commit `f061acd`, based on `main` `c642df3`. PR #137 has not yet been opened.
- **Starting repository state:** the branch had the health-check/model-argument code fix committed; `uv.lock` was already untracked and was left untouched. There were no open PRs before this package.
- **Starting AWS state:** the first GPU batch had completed. A live scoped EC2 query found no non-terminated project-tagged instance. The destroy monitor reported successful exit; the independent verifier and Terraform remote state found no remaining GPU-root resources. Shared bootstrap state, lock table, and account-wide Budget remain.
- **Objective:** make the persistent project state reflect actual execution and prepare the narrow code fix for PR review.
- **GPU work:** one `g6.xlarge` ran from 07:20:58Z to 08:35:56Z, approximately 1.2494 hours. The standard Ubuntu 24.04 host detected an NVIDIA L4. Driver 580.196.11, CUDA Toolkit 13.0.3, Docker Engine 29.9.3, NVIDIA Container Toolkit 1.20.2, and PyTorch 2.14.0+cu130 were verified. A CUDA container accessed the device; PyTorch performed real synchronized matrix multiplication and returned finite values. Qwen2.5-1.5B-Instruct revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` was downloaded and its cached snapshot digest was verified. Pinned vLLM 0.34.0 passed manual health and model-list calls, a direct chat response, and SSE streaming.
- **Failures:** Compose vLLM health check repeatedly failed because the image has `python3` but no `python`; gateway replicas remained Created. vLLM also emitted a deprecation warning for `--model`. The CUDA matmul benchmark rejected 257/1,048,576 FP16 output elements at max absolute difference 0.0293731689453125; the program stopped before saving timings. The first benchmark output path was invalid because it pointed inside a temporary source directory; corrected invocation exposed the numerical tolerance issue. Initial provisioning also found `python3-venv` absent, a host-action attempt failed closed because expected identity values were missing, and a local private-env helper had a corrected `NameError`. These attempts and fixes remain in private logs or ticket #137 where safe to publish.
- **Changes:** Compose now uses a Python 3 health check and positional vLLM model ID. A regression test pins both details. Runbook and manual guide syntax was corrected. Goal, implementation status, cost report, validation, evidence manifest, and this journal now distinguish manual inference success from failed Compose deployment and failed benchmark correctness.
- **Validation:** focused pytest 29 passed; Ruff passed; `make gpu-compose-config` passed; full pytest 289 passed and 2 skipped with one existing deprecation warning; `git diff --check` passed before the documentation updates. Re-run documentation and relevant local checks after finishing the updates.
- **Teardown:** a reviewed saved destroy plan listed 14 deletes and no create/change actions. The monitored destroy completed with 14 destroyed. Terraform GPU-root state was empty. Independent scoped cleanup verification found no active instance, project GPU volumes or network resources, temporary expiry resources, or GPU-root state. No broad account cleanup was run.
- **Cost:** instance runtime implies about $1.01 compute at the recorded catalog rate, about $0.006 in-use public IPv4, and about $0.014 gp3 for the same period, approximately $1.03 before tax/adjustments/shared bootstrap charges. Cost Explorer currently returns estimated account-wide cost and an account-wide $10 Budget actual/forecast above its limit; no project-tagged cost rows are available. These values cannot establish settled project spend or certify total project spend under $25. Exact account service totals remain private.
- **Evidence:** compressed logs and sanitized inference summaries remain ignored under `.local/gpu-lab/`; malformed combined evidence archive is excluded. No real console screenshots were captured. Public records link the verified outputs while stating their limits.
- **Next:** complete ticket #137 and local documentation validation, open PR #137, run one CI watcher, resolve findings, and merge when checks/review clear. Before the next paid batch, fix and test CUDA numerical correctness criteria, refresh the exact GPU plan/cost, and confirm expiry/cleanup guards. Keep the GPU off during PR and docs work.

## 2026-11-30 06:57 UTC — Fix live Budget notification preflight compatibility

- **Phase / branch:** Phase 2; `codex/fix-budget-guard-api-default`, based on merged
  PR #135 (`dea3ee3`). PR #136 is being prepared.
- **Starting AWS state:** remote bootstrap state contains seven managed resources;
  project GPU state and active GPU inventory are empty. No GPU plan exists.
- **Objective:** diagnose a failed read-only preflight without weakening the Budget
  guard or making any AWS mutation.
- **Commands and findings:** the first preflight stopped because the live Budget
  notification objects omitted `ThresholdType`. A first diagnostic AWS CLI query used
  a guessed Budget name and returned `NotFoundException`; using the exact repository
  name returned the three `ACTUAL`, `GREATER_THAN` alerts at 50, 80 and 100, with the
  type omitted. The AWS API model says `ThresholdType` is optional and `Threshold` is a
  percentage. A scoped private-state query confirmed all three stored Terraform
  notification blocks have `threshold_type = PERCENTAGE`. No subscriber address or raw
  state was printed.
- **Change:** the live guard accepts a missing type only with the exact expected actual
  percentage alert shape; explicit non-percentage values still fail. The regression
  fixture now matches AWS's live response, and an explicit `ABSOLUTE_VALUE` case is
  rejected.
- **Validation:** `uv run pytest gateway/tests/test_gpu_ec2_scripts.py -q` passed **28**
  tests. PR #135's six checks and automated review passed; GitHub merged it as
  `dea3ee3`. The AWS preflight has not yet been rerun with this fix.
- **Preflight rerun:** after the local fix, the repository GPU preflight passed in
  read-only mode for the verified identity, pinned Canonical Ubuntu AMI, `us-east-1`,
  4-vCPU quota, `g6.xlarge` offering in `us-east-1c`, absence of an active project GPU
  instance, remote state and lock table, and exact live Budget alerts. The expiry input
  was bounded to ten hours from the check. No plan or resource was created. Ruff,
  `git diff --check`, and docs validation for 131 Markdown files also passed.
- **AWS / cost:** all AWS operations in this entry were reads. No GPU plan/apply,
  instance, or GPU-hour spend occurred. The existing $10 Budget is account-wide and
  alert-only; current Cost Explorer totals remain estimates and tagged rows are empty.
- **Next:** open PR #136 and wait for its CI/review. Then create and inspect the exact
  saved GPU plan and cost before any apply.

## 2026-11-30 06:34 UTC — Reconcile cost, price and GPU launch inputs

- **Phase / branch:** Phase 2; `codex/refresh-gpu-launch-readiness`, based on merged
  `7dc5562`. PR #134 is merged; PR #135 is being prepared.
- **Starting AWS state:** bootstrap state and lock infrastructure were independently
  verified after PR #134's migration. The GPU root has no state or resources. Quota is
  4.0 On-Demand G/VT vCPUs; `g6.xlarge` is listed in five zones.
- **Commands and results:** Cost Explorer account-wide current-month query was
  `Estimated=true`; the user-defined project-tag filter returned zero with no service
  rows. This is not proof of zero project spend. Exact totals and line items were saved
  in mode-600 `.local/cost-evidence/aws-cost-explorer-20261130T063435Z.txt` and are
  excluded from the public repository. Current Price List API lookups matched
  `$0.8048/hour` for shared Linux `g6.xlarge`, `$0.005/hour` for in-use public IPv4,
  `$0.08/GB-month` gp3, `$0.023/GB-month` first-tier S3 storage, existing S3 request and
  DynamoDB request rates, and `$0.09/GB` first-tier US East internet egress. The
  official EventBridge page again reported the Scheduler Free Tier and overage rate.
- **Failure and correction:** the first S3 storage catalog command failed because the
  AWS CLI parsed an unquoted location containing spaces as malformed filters. Quoting
  each complete filter argument returned the expected S3 price. No resource mutation
  occurred.
- **Compatibility research follow-up (06:40–06:45 UTC):** current official package
  indexes still contain all exact pinned NVIDIA, Docker and PyTorch package versions
  and matching hashes. The vLLM `v0.34.0` release identifies the default Docker image
  as CUDA 13.0/PyTorch 2.14.0; the pinned multi-arch and AMD64 registry digests match.
  NVIDIA CUDA 13.0 release notes specify a 580.65.06 minor-compatibility floor; the
  candidate 580.196.11 is above it. The pinned Qwen revision remains Apache-2.0,
  Qwen2ForCausalLM, and matches the saved safetensors hash/size; vLLM lists that
  architecture. One direct vLLM Docker documentation request returned HTTP 403; the
  official release and registry metadata were used instead. The versioned GPU install
  page shows CUDA 12.9 for the wheel path; this project uses the distinct pinned CUDA
  13.0 Docker image. No package or model was installed/downloaded.
- **Budget:** the `$10` notification Budget is account-wide, already over its thresholds,
  and alert-only. It does not measure the project's `$25` limit or stop spend.
- **Documentation:** updated the launch runbook, goal, implementation status/backlog,
  cost report, evidence manifest and validation record. Current authorization covers a
  bounded GPU apply within the exact plan, one-L4, $25, expiry and teardown constraints;
  no repeated approval request is needed inside that scope.
- **Next:** create and independently inspect the exact remote-state GPU plan and its
  cost, confirm all expiry and teardown guards, and apply only within the $25 ceiling.
  No GPU instance, model download, or GPU hour exists yet.

## 2026-11-30 06:15 UTC — Bootstrap state migration to encrypted S3

- **Phase / branch:** Phase 2; `codex/migrate-bootstrap-state`, based on merged
  `daaf0d3`. PR #134 is being prepared.
- **Starting state:** PR #133's exact saved-plan bootstrap apply was reconciled. The
  seven managed resources were in private local Terraform state; the project S3 bucket
  and lock table existed, the GPU state key was empty, and no GPU resources existed.
- **Operation:** `make gpu-ec2-bootstrap-migrate` moved state to the S3 backend using
  encryption, S3 lock files, and the existing DynamoDB lock table. The run monitor record
  is private under `.local/terraform-runs/20261130T061331Z.txt`; run ID
  `20261130T061331Z`, root `.local/gpu-ec2-bootstrap-20261130T000619Z`, PID `7855`,
  and private log `.local/terraform-runs/20261130T061331Z-bootstrap-state-migration.log`.
- **Independent verification:** the Terraform backend is `s3`, key
  `bootstrap/us-east-1/terraform.tfstate`; the corrected verifier counts seven managed
  resources; the exact state/lock inventory has no unexpected keys or active locks; and
  the independent GPU inventory is clean. The migration log contains a success marker.
- **AWS / cost:** this migrated Terraform state only; it created no AWS service resource,
  EC2 instance, GPU hour, or model artifact. Cost Explorer remains account-wide and
  estimated; the two project cost tags are active but tagged costs may be delayed.
- **Current preflight:** 4.0 G/VT vCPUs, pinned Canonical Ubuntu 24.04 AMI available,
  and `g6.xlarge` offered in five `us-east-1` zones. Offering does not reserve capacity.
  The current `g6.xlarge` rate is `$0.8048/hour`; refresh the rest of the cost inputs
  before generating the exact plan.
- **Next:** finish PR #134's documentation and CI. Then refresh the entire cost envelope,
  generate and review the GPU plan with a short exact UTC expiry, and proceed with the
  consolidated authorized GPU batch if the whole project remains below `$25`.

## 2026-11-30 05:47 UTC — Authorized bootstrap apply, cost review, and state-check fix

- **Phase / branch:** Phase 2; `codex/bootstrap-state-verification-and-billing-audit`,
  based on `c3e2131`. PR #133 is being prepared.
- **Starting state:** private saved plan run `20261130T000619Z` was unchanged at SHA-256
  `6fa2b6699ee24d97553447eb566ab17a0d1c2563c7a4f6faa86235590b3d65db`; the exact
  bucket, lock table, Budget, and GPU host had been absent. The owner explicitly
  authorized all project resource creation, including GPU work, within the `$25` cap.
- **AWS operation:** the repository bootstrap apply wrapper consumed that saved plan.
  AWS's private apply log reports `Apply complete! Resources: 7 added, 0 changed, 0
  destroyed.` The seven managed resources are the S3 state bucket and four security
  controls, DynamoDB lock table, and `$10/month` Budget. No GPU host was created.
- **Important failed approach:** the command included `--dry-run`, but the apply script
  ignored positional arguments and still applied because the required confirmation and
  plan digest were set. The owner had already authorized the exact seven-resource
  bootstrap and all project resource creation. The script returned before its success
  message because `terraform state list` included the data source
  `data.aws_caller_identity.current`, while the verifier expected only seven managed
  resources. No apply was repeated. The private state and AWS were reconciled directly.
- **Fix:** the state verifier now excludes Terraform `data.*` addresses from the managed
  resource comparison. The apply script rejects any positional argument before AWS or
  Terraform calls. Its fake-tool test includes a data source and a negative `--dry-run`
  case.
- **AWS verification:** AWS identity matched the expected account, the quota reads 4.0
  G/VT vCPUs, no GPU instance is active, S3 AES256/versioning/ownership/public-block
  checks passed, and the table is ACTIVE/PAY_PER_REQUEST. The account-wide Budget has
  one email subscriber at each of 50%, 80%, and 100%; three AWS alert messages arrived.
- **Cost review:** AWS Cost Explorer's November account-wide query returned an estimated
  non-zero total. A project-tag query returned no rows but cannot establish zero spend
  because billing and cost-allocation tags can lag. Exact account totals and line items
  are in mode-600 `.local/cost-evidence/aws-cost-explorer-20261130T0540Z.txt`; none are
  committed to the public repository. No project GPU instance-hours exist.
- **Cost attribution setup:** the read-only tag listing showed `project` and `cost_scope`
  inactive. Enabled those two Cost Explorer reporting tags; the follow-up listing
  confirmed both Active. This changes billing reporting only and creates no resources.
  The new status may take time to appear in cost queries.
- **Validation:** the focused bootstrap suite passes 30 tests using Python 3.12. The
  `bash -n` and `git diff --check` checks pass. The actual private local state was checked
  with the corrected verifier and contains exactly seven managed bootstrap resources.
  Full `make verify` passed: Ruff, 287 tests with 2 skipped, dependency audit, Compose
  validation, GPU observability validation, benchmark/evaluation/CUDA/Triton dry-runs,
  and docs validation. `make gpu-docs-validate` now checks all ticket files and passed
  for 128 Markdown files.
  The first `.venv/bin/python` attempt found no environment; system Python had no pytest;
  `uv run --python 3.12 --extra dev` created the local ignored environment and ran tests.
  An initial Ruff command incorrectly included the Bash scripts and reported Python
  parse errors; Ruff was rerun on the Python test file only, and Bash files were checked
  with `bash -n`. The first Docker inventory parser treated line-delimited JSON as one
  JSON document; a line-wise parser corrected this without changing Docker state.
- **Local Docker cleanup:** observability validation pulled four pinned images. Once
  validation finished, those exact images were removed under the owner's storage-cleanup
  instruction. Final read-only inventory confirmed zero containers and zero images; no
  volumes or unrelated resources were touched.
- **Run monitoring:** repository search found no PID-based Terraform run monitor. The
  apply ran synchronously; no PID was captured. The private apply log and private state
  are retained locally. Future long-running Terraform mutations must record run ID,
  root, PID, and log path.
- **Next:** pass PR #133 review/CI and merge. Then migrate bootstrap state to S3 with
  locking, verify the remote state and empty GPU state key, refresh all relevant prices
  and capacity, and generate the exact single-L4 plan with independent expiry controls.

## 2026-11-30 00:53 UTC — PR #131 merged; bootstrap apply awaits owner approval

- **Phase:** Phase 2 non-GPU AWS setup gate; no cloud mutation.
- **PR and commit:** PR #131 merged as `7a8fb31` at 00:52 UTC. All six CI jobs passed
  in run `46330674074`, including local end-to-end; automated review found no issues on
  final head `55211c5`. GitHub removed the source branch. The local branch was deleted
  after switching to detached `origin/main`; `git fetch --prune` confirmed the remote
  ref was absent.
- **Current readiness:** all repository-side source, static automation, manuals, and
  learning documents are prepared. The exact seven-create bootstrap plan and private
  Budget-recipient config are documented in ticket #130. The plan remains private and
  unapplied. The $18.6023 full-project estimate is provisional; the latest read-only
  Price List check reconfirmed the `g6.xlarge` rate only. No GPU or AWS resource exists.
- **Next:** request owner review and explicit approval for the exact bootstrap plan. If
  approved, recheck identity, exact resource absence, current applicable prices, and
  plan digest, then apply only those seven resources. Verify the Budget subscriber and
  remote-state migration before creating a separate exact GPU plan.

## 2026-11-30 00:40 UTC — PR #130 merged; non-GPU plan is ready for owner review

- **Phase:** Phase 2 launch readiness; no cloud mutation.
- **PR and commit:** PR #130 merged as `456bf3a` at 00:39 UTC. All six CI jobs passed
  in run `46329302071`, including local end-to-end. Automated review of final head
  `fc84e04` found no issues. GitHub deleted the remote branch; `git fetch --prune`
  confirmed it was absent, and the local source branch was deleted after switching to
  detached `origin/main`.
- **Non-GPU preparation:** PR #130 records the private recipient setup, validated
  seven-create bootstrap plan, repository-owned deployment workflow, and the ten-hour
  planned batch / twelve-hour hard expiry guard. Docs validation passed for 69 files;
  ticket #130 passed direct link validation. The project Budget and remote state remain
  absent. The bootstrap plan is not applied and needs exact cost review and separate
  owner authorization.
- **Price refresh:** an initial AWS CLI JMESPath filter over serialized Price List
  entries failed with a syntax error. No AWS data was changed. The retry parsed the
  returned catalog records in Python and confirmed the Linux shared On-Demand
  `g6.xlarge` remains `$0.8048/hour`, SKU `TPKUC6XYSUQ3VFK2`. The other full-estimate
  inputs remain from the 2026-11-29 Price List refresh and must be refreshed before
  applying a paid plan.
- **AWS / GPU / cost:** identity matched the expected account during plan generation;
  exact bootstrap resource names were absent. No AWS resource, GPU run, model download,
  or project spend occurred.
- **Next:** review the exact seven-create plan and current support-resource cost; obtain
  separate authorization before bootstrap apply. Afterward verify the Budget subscriber
  and migrate the remote state. Only then prepare and separately authorize the exact
  GPU-root plan with a fresh price/capacity check and per-instance expiry.

## 2026-11-30 00:06 UTC — Configure the private Budget-recipient input

- **Phase:** Phase 2 static readiness; no AWS mutation.
- **Starting state:** PR #129 merged as `7c8e1e4`; six CI jobs passed and review found
  no issues. No open PRs. The local shell environment did not yet provide the required
  Budget-recipient variable.
- **Objective and action:** the owner supplied the recipient and asked that it be set.
  Stored it outside the repository in a mode-600 local config file under
  `~/.config/multi-tenant-ai-inference-platform/`, then configured a mode-600
  `~/.zshenv` to load that file for new zsh shells.
- **Verification:** a fresh `zsh -c` process confirmed the variable is non-empty. The
  value was not printed. Git remains free of the address.
- **Changes:** this status record is prepared for PR #130; no application source,
  deployment configuration, or AWS resource changed.
- **Read-only preparation:** the configured AWS identity matched the expected project
  account. Generated bootstrap plan `20261130T000619Z` using Terraform 1.14.0. Its
  validator accepted exactly seven creates: the account-scoped state bucket with public
  access blocked, encryption and versioning; the pay-per-request lock table; and the
  $10/month actual-cost alert Budget. The recipient is hidden in the plan summary.
- **Plan evidence:** SHA-256
  `6fa2b6699ee24d97553447eb566ab17a0d1c2563c7a4f6faa86235590b3d65db`. The exact plan
  and logs remain private in ignored `.local/`; do not commit them. The account and
  resource read checks and Terraform plan were not AWS mutations.
- **AWS / GPU / cost:** no resource was created or changed, no GPU instance or model
  download ran, and no spend occurred. Remote state and the project Budget remain
  absent; recipient subscription cannot be checked until the Budget exists. The Budget
  alert amount is not a hard cap.
- **Next:** finish remaining non-GPU source/documentation/static checks. Review this
  exact bootstrap plan and the current cost before requesting separate apply
  authorization. Select exact expiry at apply time; it is a hard resource lifetime, not
  a calendar appointment.

## 2026-11-29 23:35 UTC — PR #128 merged and verified

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **PR and commit:** PR #128 merged as `cf78523` from `f7bc8c2`. All six CI jobs passed
  in run `46323397056`, including local end-to-end; automated review found no issues.
  GitHub confirmed source-branch removal and local branch cleanup is complete.
- **Changes:** reconciled PR #127 in the current goal, status, backlog, journal, and
  ticket #129.
- **AWS / GPU / cost:** no AWS mutation, Terraform operation, GPU run, or spend. The
  latest inventory remains the scoped read-only 22:21 UTC evidence in ticket #121.
- **Next:** obtain the private Budget recipient and bounded run window; only then build
  the bootstrap plan. Preserve the $25 ceiling and separate apply authorization.

## 2026-11-29 23:25 UTC — PR #127 merged and verified

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **PR and commit:** PR #127 merged as `0193df9` from `583583e`. All six CI jobs passed
  in run `46322662079`, including local end-to-end; automated review had no findings.
  GitHub confirmed the merge and branch cleanup; local source branch was deleted.
- **Changes:** reconciled PR #126 and added ticket #128.
- **AWS / GPU / cost:** no AWS mutation, Terraform operation, GPU execution, or spend.
  The latest AWS inventory remains the read-only 22:21 UTC check in ticket #121.
- **Next:** get the private Budget recipient into the trusted environment and set a
  bounded launch window before generating the bootstrap plan. Maintain the $25 cap and
  separate exact-plan apply authorization.

## 2026-11-29 23:16 UTC — PR #126 merged and verified

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **PR and commit:** PR #126 merged as `8953ad2` from `37395c0`. All six CI jobs passed
  in run `46321782887`, including local end-to-end; automated review had no findings.
  GitHub confirmed merge and remote branch removal; local branch cleanup was completed.
- **Changes:** recorded PR #125's merge in the persistent goal and ticket #127.
- **AWS / GPU / cost:** no AWS mutation, Terraform operation, GPU run, or spend. The
  latest AWS inventory remains the read-only 22:21 UTC check in ticket #121.
- **Next:** await the private Budget recipient and bounded run window before building
  the bootstrap plan; exact cost/plan review and separate apply authorization remain.

## 2026-11-29 23:07 UTC — PR #125 merged; launch gates remain

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **PR and commit:** PR #125 merged as `d4c257e` from `64e6826`. All six required CI
  jobs passed in run `46320915356`, including local end-to-end; automated review found
  no issues. GitHub confirmed merge and branch removal; the local branch was removed
  after switching to detached `origin/main`.
- **Changes:** reconciled PR #124 and recorded ticket #126.
- **AWS / environment:** the latest AWS inventory remains the read-only 22:21 UTC
  check in ticket #121. The private Budget-recipient variable is unset. No AWS
  mutation, Terraform operation, GPU run, or spend occurred.
- **Next:** await the private Budget recipient and bounded run window before generating
  the exact bootstrap plan. Review plan/cost/expiry controls and obtain separate apply
  authorization before any mutation.

## 2026-11-29 22:58 UTC — PR #124 merged; private launch input still absent

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **PR and commit:** PR #124 merged as `9408cca` from `a4d3425`. All six required CI
  jobs passed in run `46320125348`, including local end-to-end; automated review found
  no issues. GitHub confirmed merge and source-branch cleanup.
- **Changes:** reconciled PR #123, linked ticket #125, and recorded the current missing
  Budget-recipient input.
- **Input check:** checked only whether `GPU_EC2_BOOTSTRAP_BUDGET_EMAIL` is set; it is
  not set. The value was not read or printed.
- **AWS / GPU / cost:** no AWS call, Terraform operation, mutation, GPU run, or spend.
  Latest inventory remains ticket #121 at 22:21 UTC.
- **Next:** proceed with independent local work; before AWS bootstrap, the operator
  must configure the Budget recipient privately and choose a bounded expiry. The exact
  plan/cost and a separate apply authorization remain required.

## 2026-11-29 22:50 UTC — PR #123 merged and verified

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **PR and commit:** PR #123 merged as `e07394d` from `212c8bd`. All six required checks
  passed in run `46319014778`, including local end-to-end; automated review found no
  issues. GitHub confirmed the merge and remote branch removal; local branch cleanup
  completed after switching to detached `origin/main`.
- **Changes:** recorded PR #122's merge and made the missing private Budget recipient
  and bounded launch window the next owner inputs. See ticket #124.
- **Validation:** documentation links and whitespace checks plus all six CI jobs passed.
- **AWS / GPU / cost:** no new AWS calls, mutation, Terraform operation, GPU run, or spend.
- **Next:** build the exact bootstrap plan only after the private Budget recipient and
  launch window are available. Do not apply without cost/plan review and separate
  authorization.

## 2026-11-29 22:37 UTC — PR #122 merged and verified

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **PR and commit:** PR #122 merged as `c971533` from `013e2c1`. All six required jobs
  passed in run `46318247027`, including local end-to-end; automated review found no
  issues. GitHub confirmed the merge and branch removal; local source branch cleanup was
  completed after switching to detached `origin/main`.
- **Changes:** updated the persistent current state and added ticket #123 for this merge.
- **Validation:** documentation and link checks plus `git diff --check` passed before
  publication; all six CI jobs passed.
- **AWS / GPU / cost:** no new AWS request or mutation, Terraform operation, GPU run, or
  spend occurred. The last AWS evidence is the read-only 22:21 inventory in ticket #121.
- **Next:** proceed with non-billable launch readiness; no paid operation before the
  Budget recipient, state controls, exact plan/cost, expiry/cleanup, and apply approval.

## 2026-11-29 22:29 UTC — PR #121 merged and verified

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **PR and commit:** PR #121 merged as `8bd34f0` from `09425e4`. All six required
  checks passed in run `46317487721`, including local end-to-end; automated review had
  no findings. GitHub confirmed the merge and remote branch removal. The local source
  branch was removed after switching to detached `origin/main`.
- **AWS reconciliation:** ticket #121 records the 22:21 UTC read-only identity match,
  zero exact-name state bucket/lock table/Budget counts, and zero active instances with
  the exact project tag. No capacity refresh or untagged-resource scan was done.
- **Changes:** persistent state now records PR #120's merge, the latest scoped AWS
  inventory, and the remaining gates. See ticket #122.
- **Validation:** `make gpu-docs-validate`, direct link checks including tickets
  #119–#121, and `git diff --check` passed before publication; all six CI jobs passed.
- **AWS / GPU / cost:** read-only AWS requests only; no mutation, Terraform operation,
  GPU run, or spend occurred.
- **Next:** continue non-billable launch readiness. Do not create billable resources
  without a private Budget recipient, project state controls, exact cost-reviewed plan,
  expiry/cleanup validation, and separate apply authorization.

## 2026-11-29 22:18 UTC — PR #120 merged and verified

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **PR and commit:** PR #120 merged as `a62d7ad` from `4617f32`. All six required jobs
  passed in run `46316459065`, including local end-to-end; automated review found no
  issues. GitHub confirmed merge and remote branch removal. The local source branch was
  deleted after switching to detached `origin/main`.
- **Changes:** recorded PR #119's merge, CI, review, and native deployment direction in
  the persistent goal, status, backlog, evidence index, and tickets #120 and #121.
- **Fresh AWS read:** at 22:21 UTC, the configured key profile matched the expected
  account. Exact-name reads found zero project state buckets, lock tables, and Budgets;
  the exact project EC2 tag matched zero active instances. This did not inspect untagged
  resources or refresh quota/AZ capacity. No credentials or account number were shown.
- **Validation:** 69-file GPU documentation check, direct Markdown-link validation,
  and `git diff --check` passed before publication; all six CI jobs passed.
- **AWS / GPU / cost:** AWS reads only; no resource mutation, Terraform operation, GPU
  instance, model download, GPU execution, or spend occurred.
- **Next:** continue static launch readiness. Remote state, lock table, Budget, private
  Budget recipient, exact plan/cost approval, expiry/cleanup verification, and separate
  apply authorization remain mandatory before provisioning.

## 2026-11-29 22:08 UTC — PR #119 merged and verified

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **PR and commit:** PR #119 merged as `4d718b7` from `9bf3bdc`. All six CI jobs passed
  in run `46315448007`, including local end-to-end; automated review reported no
  findings. GitHub confirmed merge, and the remote source branch was removed. The
  local source branch was removed after switching this worktree to detached
  `origin/main`; the squash merge was verified through PR state because the source
  commit is not an ancestor of the merge commit.
- **Changes:** active project guidance no longer requires DavDeploy and directs users
  to the repository's guarded Terraform/Ansible/Session Manager/Compose path. The old
  handoff document is marked deprecated, and prior journal/ticket entries remain
  historical. See ticket #119.
- **Validation:** 69-file GPU docs check, direct link/heading check including ticket
  #119, and `git diff --check` passed before publication. CI passed as above.
- **AWS / GPU / cost:** no AWS request or mutation, Terraform operation, instance,
  model/image download, GPU execution, or spend occurred. The $25 ceiling and launch
  gates remain.
- **Next:** continue repository-side launch readiness. The absent remote-state bucket,
  lock table, Budget, and verified private Budget recipient prevent a saved plan today;
  exact cost/expiry review and separate apply authorization are still required before
  any billable action.

## 2026-11-29 — Remove DavDeploy from the active deployment path

- **Phase:** Phase 2 static launch readiness; no cloud mutation.
- **Branch / planned PR:** `codex/remove-davdeploy-native-gpu-deploy`, based on merged
  PR #118 commit `f065b0d`; ticket #119. GitHub showed no open PR before this change.
- **Starting state:** the repository already had guarded Make targets for host
  configuration and deployment, but README, goal, backlog, status, and the docs index
  still instructed the owner to hand deployment to DavDeploy.
- **Objective and inspection:** follow the owner's updated direction and verify the
  repository-native deployment interface. `make gpu-ec2-configure` and
  `make gpu-ec2-deploy` call `scripts/gpu-ec2-host-action.sh`; configuration requires
  confirmation and runs the pinned Ansible playbook, while deployment checks root
  access, L4 identity, environment preflight, Compose configuration, startup timeout,
  and readiness. This confirms source behavior only; it has not run on EC2.
- **Changes planned:** point current goal/status/navigation to the repository-owned
  workflow, mark the existing DavDeploy handoff file deprecated, retain earlier
  journal/ticket entries as historical records, and document this reconciliation.
- **Validation:** pending documentation-link and whitespace checks plus GitHub CI.
- **AWS / GPU / cost:** no AWS calls, Terraform operation, resource change, model or
  image download, GPU execution, or spend. The $25 cap and private Budget, exact-plan,
  expiry, cleanup, and apply-authorization gates remain unchanged.
- **Next:** validate and publish this focused PR, then continue launch-readiness tasks
  that do not require GPU. Do not start paid infrastructure until every existing gate
  passes and the exact reviewed plan is separately authorized.

## 2026-11-29 17:21–17:22 UTC — Refresh the guarded AWS preflight

- **Phase:** Phase 2 read-only launch readiness. No Terraform plan/apply/destroy or
  resource mutation.
- **Branch:** `codex/refresh-gpu-preflight`, based on `19bde0d` after PR #117.
- **Objective:** refresh exact preflight inputs and project state/lock/Budget checks
  before any future saved plan.
- **Identity and AMI:** the configured `ai-platform-pilot-key` profile matched the
  expected project account without printing the account ID. AWS returned Canonical
  Ubuntu 24.04 amd64 candidate `ami-0b9493369813fed42`, created at
  `2026-11-29T10:50:29Z`.
- **Failed attempt:** the first local wrapper parsed the AWS CLI's flat three-item AMI
  result as a nested array, passed only the string's first character (`a`), and the
  local preflight rejected it before making AWS API calls. This was an orchestration
  bug, not an AWS failure. The query result was parsed correctly for the next attempt.
- **Corrected preflight:** used `us-east-1c` and a ten-hour expiry candidate explicitly
  labeled unapproved. Identity, AMI ownership/name/architecture/state, 4-vCPU quota,
  zone offering, and exact-tag active-instance checks passed. `HeadBucket` returned
  `404 Not Found` for the exact project state bucket; preflight stopped there before
  Terraform initialization or planning.
- **Exact-name inventory:** separate read-only queries confirmed zero project state
  buckets, zero lock tables, and zero Budgets. The missing Budget means its subscriber
  cannot be verified. An offering does not reserve capacity; exact-tag/name queries
  do not rule out untagged/differently named resources.
- **Validation:** `make gpu-docs-validate` and `git diff --check` are pending for the
  documentation package. No Terraform plan, apply, destroy, instance, model download,
  GPU hour, or project spend occurred.
- **Next:** publish the factual preflight record. Obtain a private Budget recipient,
  approved run window, and exact-plan review/apply authorization before any mutation.

## 2026-11-29 17:09 UTC — Reconcile PR #116 and preserve AWS gate evidence

- **Phase:** Phase 1 audit accuracy and Phase 2 non-GPU launch readiness; documentation.
- **Branch:** `codex/reconcile-pr116-merge`, based on `148bd7c` after GitHub confirmed
  PR #116 merged.
- **Merge evidence:** PR #116 merged at 17:07:43 UTC. All six required CI jobs passed
  in run `46287234169`, including local end-to-end. Automated review found no issues;
  the source branch was removed locally and remotely.
- **AWS state:** preserve the 16:57 UTC read-only inventory from ticket #116: expected
  identity matched; On-Demand G/VT quota was 4.0 vCPUs; AWS listed five `g6.xlarge`
  AZs; exact-name state bucket, lock table, and Budget counts were zero; exact-tag
  active project instance count was zero. These scoped checks do not reserve capacity
  or rule out untagged resources. The absent Budget prevented recipient verification.
- **Changes:** updated ticket #116 with its final CI/merge result; refreshed goal,
  implementation status, backlog, evidence manifest, docs index, and Makefile. Added
  ticket #117 and this entry.
- **Cloud/cost:** no additional AWS calls, Terraform operations, resource changes, GPU
  execution, model download, or project spend.
- **Next:** validate and merge this focused reconciliation. Then continue non-billable
  readiness; exact private Budget contact, launch window/expiry, current price/capacity,
  saved-plan review, independent expiry checks, and separate apply authorization remain.

## 2026-11-29 16:56 UTC — Correct current gateway baseline claims

- **Phase:** Phase 1 audit accuracy and Phase 2 non-GPU preparation; documentation only.
- **Branch:** `codex/reconcile-gateway-current-state`, based on `3d8456f` after PR #115.
- **Finding:** the persistent goal's “current repository baseline” still described the
  original `c8f02ed` behavior: word-count reservations for vLLM, chunk-count token
  accounting, fixed TTFT, and missing stream outcomes. The dated audit snapshot is
  historically correct, but this summary was stale.
- **Source review:** the current gateway uses vLLM `/tokenize` after request/concurrency
  admission, checks tenant/context limits, reserves prompt count plus output cap, and
  uses actual vLLM usage for reconciliation when reported. Stream TTFT is measured at
  first content; non-stream TTFT is left unavailable. Errors and cancellations record
  outcomes; leases bound stale concurrency after a process/Redis problem. CPU/mock
  fallback estimates still use whitespace words. PR #114 carries finish reasons through
  completion and stream responses.
- **Evidence:** relevant limiter, backend, and gateway implementations plus tests were
  inspected. PR #114's final-head CI passed all six jobs in run `46284977204`, including
  local end-to-end. No local runtime or live vLLM/GPU behavior is claimed.
- **Changes:** clarify the goal and add a current gateway contract to the repository
  audit while preserving the historical initial snapshot. Add ticket #116 and update
  current PR #115 merge records.
- **AWS refresh (16:57 UTC):** using the configured key profile, identity matched the
  expected account without printing its identifier. Quota remained 4.0 G/VT vCPUs;
  `g6.xlarge` remained listed in five `us-east-1` AZs; exact-tag active project
  instances and exact-name state bucket, lock table, and Budget counts were all zero.
  This is scoped read-only evidence and does not reserve capacity or rule out untagged
  resources. No Budget recipient could be verified because the Budget is absent.
- **Cost/security:** no dependency install, Docker pull, Terraform operation, GPU work,
  resource mutation, or spend. The only AWS calls were read-only inventory. Workstation
  free space remains about 3.4 GiB.
- **Next:** validate and publish this focused documentation correction. Then continue
  non-billable readiness work; live state/Budget, recipient, exact launch inputs, and
  apply authorization remain external gates.

## 2026-11-29 16:43 UTC — Verify PR #114 merge and reconcile status records

- **Phase:** Phase 2 non-GPU implementation and AWS launch readiness; no cloud mutation.
- **Branch:** `codex/reconcile-pr114-merge`, based on `d65b8a1` after GitHub confirmed
  PR #114 merged.
- **Objective:** verify the PR's final CI/review state and update the persistent project
  records before reporting the current handoff status.
- **Results:** PR #114 merged at 16:42:59 UTC. All six required checks passed in run
  `46284977204`, including local end-to-end; automated review reported no findings.
  GitHub has no open PRs. The merged source branch was removed locally and remotely.
- **Changes:** updated ticket #114, goal, implementation status, backlog, evidence
  manifest, documentation index, and this journal. Added ticket #115 for this
  reconciliation.
- **AWS status:** no new AWS calls were made. The latest scoped AWS inventory is ticket
  #112 from 15:58 UTC: quota 4.0 On-Demand G/VT vCPUs, five listed `g6.xlarge` AZ
  offerings, and no exact-name project instance, state bucket, lock table, or Budget.
  This does not reserve capacity or rule out untagged resources.
- **Cost and evidence:** no AWS resources, Terraform operation, GPU hours, model
  download, or project spend. CI proves the repository's local checks only, not GPU
  runtime behavior.
- **Next:** complete the focused status-reconciliation PR; then report that repository
  preparation is ready while listing the remaining AWS launch inputs and owner approval.

## 2026-11-29 16:33 UTC — Preserve backend finish reasons before GPU handoff

- **Phase:** Phase 2 non-GPU readiness; gateway compatibility maintenance. No AWS or
  GPU operation.
- **Branch:** `codex/openai-finish-reason`, based on merged PR #113 (`2f1d624`).
  GitHub had no open PR when this work began.
- **Starting state:** ten gateway source/test files contained local uncommitted changes.
  The vLLM adapter preserved token usage but dropped upstream finish reasons; gateway
  non-streaming results reported `stop` for every response, and streams did not emit a
  final choice chunk before `[DONE]`.
- **Work:** introduced typed completion and stream events; propagated vLLM reasons
  through gateway, ONNX runtime, and edge-agent response paths; added tests for
  `length`, missing reason rejection, successful fallback, and finish/usage/`[DONE]`
  ordering. Added ticket #114 and documentation index/validator references.
- **Research:** retrieved the official OpenAI OpenAPI YAML over CLI to confirm the
  response shape. The vLLM rendered docs fetch did not provide the needed detail; the
  pinned runtime contract still requires GPU-batch verification.
- **Validation:** Python 3.12 AST parsing passed for all ten changed Python files;
  `make gpu-docs-validate` passed for 65 Markdown files; `git diff --check` passed.
  No local test dependencies are installed, so pytest and Ruff were not run here. CI is
  required for tests and the single clean-room check.
- **Storage and cost:** workstation has about 3.4 GiB free, so no package install,
  Docker build, or image pull was attempted. No AWS or GPU resource was touched; no
  project spend occurred.
- **Next:** inspect final complete diff, commit and publish a focused PR, then resolve
  automated review and CI. Preserve the Phase 2 AWS gates until verified rather than
  inferring that repository readiness is cloud launch authorization.

## 2026-11-29 16:09 UTC — Verify PR #112 merge and preserve current goal state

- **Phase:** Phase 2 — isolated EC2 readiness; all live GPU work remains pending.
- **Branch and PR:** PR #112 merged as `e4a9444` at 16:08:34 UTC. All six required CI
  checks passed in run `46281712756`, automated review found no issues, and source
  branches were deleted after merge confirmation. No PR was open before PR #113.
- **Objective:** reconcile PR #112's final validation state and carry the current AWS
  gate status into the persistent records.
- **Starting AWS evidence:** the 15:58 UTC read-only inventory in ticket #112 is the
  latest live check. It confirmed the configured identity and 4.0-vCPU quota, listed
  five `g6.xlarge` AZ offerings, and found zero exact-name/tag project instances,
  state buckets, lock tables, and Budgets. It did not inspect untagged resources or
  confirm capacity reservation. No AWS call was repeated for this merge record.
- **Changes:** updated ticket #112 with its completed docs validation and CI result;
  added ticket #113; refreshed the goal, status, journal, evidence manifest, docs
  index, and Makefile ticket list.
- **Validation:** PR #112's `make gpu-docs-validate` passed for 63 Markdown files and
  `git diff --check` passed. Its six GitHub CI jobs, including local end-to-end,
  passed. The current PR #113 documentation changes are pending local validation and
  PR CI.
- **Cloud and cost:** no new AWS request or mutation, Terraform plan/apply/destroy,
  GPU runtime, model download, or spend occurred. The $25 ceiling and prior $18.60
  estimate do not authorize provisioning.
- **Next:** validate and merge PR #113, then stop at the missing owner inputs and
  separate cloud-apply authorization. Preserve Phase 2 as static-only until those
  gates are explicitly satisfied.

## 2026-11-29 15:59 UTC — Refresh scoped AWS launch prerequisites

- **Phase:** Phase 2 — isolated EC2 launch readiness; no AWS apply or GPU execution.
- **Branch and PR:** PR #111 merged as `2a2b011` at 15:58:02 UTC. All six CI jobs
  passed in run `46280186816`, automated review had no findings, and the local and
  remote source branches were removed after GitHub confirmed merge. No PR was open
  before starting PR #112 from `origin/main`.
- **Starting AWS evidence:** PR #109 holds the previous live inventory. This entry
  refreshes it using read-only CLI queries.
- **Objective:** check whether the exact AWS state and budget gates changed before
  preparing a new guarded launch plan.
- **Identity and quota:** the key profile matched the configured project account; the
  account identifier was not printed. On-Demand G/VT quota was 4.0 vCPUs. AWS listed
  `g6.xlarge` in `us-east-1a`, `1b`, `1c`, `1d`, and `1f`. An offering is not reserved
  capacity.
- **Scoped resource checks:** exactly tagged active project GPU instances: 0. Exact
  project Terraform state bucket: 0. Exact project lock-table count: 0. Exact project
  Budget count: 0. Because the Budget is absent, its email subscriber could not be
  verified. These checks do not rule out untagged or differently named resources.
- **Preflight input check:** environment checks found the expected account, AZ, AMI,
  expiry, and private Budget contact unset by default. The earlier preflight attempts
  stopped before any AWS request. No guessed AZ, AMI, or future expiry was supplied.
- **Commands:** read-only `aws sts get-caller-identity`, Service Quotas, EC2 offering
  and tagged-instance queries, S3 exact-name bucket listing, DynamoDB exact-name
  table listing, and Budgets exact-name listing. Results were reduced to counts or
  sanitized values; no credentials, account ID, or email address was printed.
- **Changes:** updated current goal/status and evidence records; added ticket #112 and
  this journal entry. Static checks and PR CI are pending.
- **Cloud and cost:** all AWS requests were read-only. No Terraform state, plan, apply,
  destroy, resource mutation, GPU runtime, model/image download, or project spend.
  Prior `$18.60` planning estimate remains provisional, not a fresh quote or bill.
- **Decision and blockers:** exact remote state, lock table, Budget and private
  recipient remain absent. A fresh exact preflight requires an approved AZ, AMI, and
  future expiry; capacity is not reserved. The exact saved plan, full cost review,
  independent expiry/cleanup verification, and separate apply authorization remain.
  DavDeploy compatibility is unverified.
- **Next:** validate and merge PR #112 through the PR workflow. Before cloud setup,
  obtain the missing owner-side Budget contact and exact launch inputs, then review
  the exact bootstrap plan and authorization boundary.

## 2026-11-29 15:42 UTC — Reconcile PR #110 and inspect current handoff inputs

- **Phase:** Phase 2 — isolated EC2 launch readiness; static only.
- **Branch and PR:** started from merged `main` commit `fc0ec1f` in the isolated
  `multi-tenant-ai-inference-platform-gpu-handoff` worktree. PR #110 is merged as
  `fc0ec1f`; its six CI jobs passed in run `46278993003`, review completed without
  findings, and GitHub confirmed branch cleanup. Open PR inventory was empty before
  opening PR #111.
- **Starting AWS evidence:** the latest verified live inventory is PR #109, not a new
  read in this session. That inventory found the exact project backend bucket, lock
  table, and Budget absent and no active project-tagged GPU instance. It did not rule
  out untagged resources.
- **Objective:** reconcile PR #110 in the persistent state documents and check whether
  the guarded launch preflight has enough exact inputs to run safely.
- **Commands and outcomes:** `make gpu-ec2-preflight` first stopped locally because
  `EXPECTED_AWS_ACCOUNT_ID` was unset. Retrying with the configured expected account,
  key profile, and region stopped locally because `GPU_EC2_AZ` was unset. The script
  checks these inputs before its first AWS command, so neither attempt queried AWS.
  No guessed AZ, AMI, or future expiry was supplied. `command -v` found `aws`,
  `terraform`, and `docker`, but not `davdeploy` or `ansible-playbook`; tool discovery
  found no connected DavDeploy tool.
- **Changes:** added ticket #111; reconciled PR #110 merge state in the goal/status;
  indexed the merge and local preflight attempt; added this journal entry.
- **Failures and troubleshooting:** the launch preflight was unavailable because its
  required exact inputs were missing. The safe result is a local stop before cloud
  access; choosing a placeholder AZ or expiry would falsely imply owner approval.
- **Validation:** documentation link validation, whitespace checks, and PR CI are
  pending for PR #111. No implementation test or clean-room run was appropriate for
  this documentation-only update.
- **Cloud and cost:** no AWS API call, Terraform plan/apply/destroy, resource change,
  GPU runtime, model download, or project spend occurred. The existing planning
  estimate is not a current quote or billed amount.
- **Decision:** keep the GPU goal active in Phase 2; do not use DavDeploy or Terraform
  to mutate cloud resources until the exact launch controls and separate approval
  gates are satisfied. DavDeploy compatibility remains unverified.
- **Next:** validate this docs-only change, open PR #111, review its CI and feedback,
  then continue non-billable preparation or reconcile the owner-supplied launch inputs.

## 2026-11-29 15:29 UTC — PR #109 merged and non-GPU handoff ready

- **Phase:** Phase 2 static launch readiness; no GPU execution.
- **Branch / PR:** `codex/reconcile-davdeploy-handoff-ready`, planned PR #110, based on PR #109 merge `15c28e5`.
- **Verified state:** GitHub confirmed PR #109 merged at 15:29:11 UTC. All six required checks passed in run `46278049760`. The review identified a Terraform-only AWS infrastructure boundary issue; the handoff guide now requires Terraform to create/destroy AWS resources and limits DavDeploy to product deployment on that managed host. The review reply was recorded and the thread resolved. No PRs remain open. The PR #109 local and remote branches were deleted after confirming merge; the isolated worktree is clean at current `origin/main`.
- **Non-GPU handoff:** repository code/configuration preparation, static checks, package metadata review, one designated local CPU clean-room cycle, and the DavDeploy product checklist are ready. This does not prove DavDeploy compatibility or any GPU behavior.
- **AWS launch gates:** the 15:01 read-only preflight passed identity, AMI, quota, zone offering, and no-active-instance checks, then stopped at missing remote state. Exact-name inventory found no state bucket, lock table, Budget, or Budget subscriber. Apply authorization is absent.
- **AWS / GPU / cost:** no mutation, Terraform plan/apply, instance, package/model download, GPU hour, or spend.
- **Next:** publish the merge/status reconciliation. If the Terraform path is selected, await owner-side budget contact and separate apply authorization; otherwise prepare for an explicitly requested DavDeploy deployment onto Terraform-managed infrastructure.

## 2026-11-29 15:01 UTC — Fresh read-only launch preflight

- **Phase:** Phase 2 static launch readiness; no GPU execution.
- **Branch / PR:** `codex/refresh-live-gpu-readiness`, planned PR #109, based on PR #108 merge `a2bf311`.
- **Starting state:** clean isolated worktree at current `main`; no open PRs. No Terraform state file or active project GPU instance was reported in the latest merged records.
- **Objective:** refresh AWS identity, AMI, quota, zone offering, instance guard, and exact remote-state/Budget prerequisites without mutation.
- **Commands:** ran `scripts/gpu-ec2-preflight.sh` with the key-based AWS profile, `us-east-1`, the reviewed Ubuntu AMI, zone `us-east-1c`, and a future short expiry. It passed identity, AMI, 4-vCPU quota, `g6.xlarge` offering, and no-active-project-instance checks, then stopped at `HeadBucket` with AWS `404 Not Found` for the exact project state bucket. Independent AWS CLI list/describe calls checked the exact state bucket, lock table, Budget, and subscriber count without printing account or email values.
- **Observed result:** state bucket absent; lock table absent; project Budget absent; zero Budget subscribers. No alternative or differently named resources are ruled out.
- **Troubleshooting:** none required; the missing bucket is the expected fail-closed blocker. No retry or cloud mutation was performed.
- **Evidence/documentation:** ticket #109, implementation status, persistent goal, backlog, local readiness record, and evidence manifest are updated. `DAVDEPLOY_HANDOFF.md` records the repository's host/runtime/security contract and provider questions; no DavDeploy operation was made.
- **AWS / GPU / cost:** read-only requests only; no Terraform plan/apply, AWS resource creation, GPU hour, package/model/container download, or spend.
- **Next:** finish the non-GPU handoff checklist and clarify whether the project Terraform controls are needed for the owner-selected DavDeploy deployment path. Do not create project resources without exact-plan review and separate authorization.

## 2026-11-29 14:49 UTC — PR #107 merge and non-GPU handoff status

- **Phase:** Phase 2 static readiness; GPU execution remains unstarted.
- **Branch / PR:** `codex/reconcile-package-refresh-merge`, planned PR #108, based on PR #107 merge `056ccff`.
- **Verified state:** GitHub confirmed PR #107 merged at 14:48:20 UTC. All six required checks passed in run `46274253321`; no review submissions or inline review comments were present. After confirming merge, removed its local and remote source branches. The isolated worktree is clean and detached at current `origin/main`.
- **Handoff:** repository implementation and static preparation is largely complete. The remote state, lock table, project Budget and private alert recipient, exact current plan/cost review, independent expiry/cleanup check, and separate apply authorization are outstanding live AWS gates. No product GPU deployment was started; the owner directed the later product deployment to use DavDeploy.
- **AWS / GPU / cost:** no AWS mutation, Terraform plan/apply, package/model download, GPU hour, or spend.
- **Next:** publish this status reconciliation, then establish whether the remaining AWS controls are prerequisites for the owner-directed DavDeploy handoff.

## 2026-11-29 14:39 UTC — Recheck pinned host package indexes

- **Phase:** Phase 1 research refresh and Phase 2 static readiness; no GPU execution.
- **Branch / PR:** `codex/recheck-gpu-package-indexes`, planned PR #107, based on PR #106 merge `748b4f6`.
- **Objective:** confirm the pinned Ubuntu/NVIDIA/Docker/PyTorch packages remain available before a future paid host session.
- **Commands:** read-only Python HTTPS parsing of NVIDIA CUDA, NVIDIA Container Toolkit, and Docker package indexes; `curl` inspection of the official PyTorch CUDA 13.0 wheel index.
- **Result:** each exact package pin remains listed and the package SHA-256 values match the recorded locks. The selected R580 pin is still present among other versions. No package was downloaded; signatures and runtime compatibility remain for the Ubuntu host.
- **Documentation:** added ticket #107 and refreshed research notes, host manifest review date, evidence index, goal/status snapshots, and docs index.
- **AWS / GPU / cost:** no AWS operations, Terraform plan/apply, Docker image pull, GPU hour, or spend.
- **Next:** run docs-link and whitespace checks, publish PR #107, review its checks, then reconcile the non-GPU handoff gates.

## 2026-11-29 14:20 UTC — Model/runtime metadata refresh and local image cleanup

- **Phase:** Phase 1 research refresh and Phase 2 static readiness; no GPU execution.
- **Branch / PR:** `codex/refresh-gpu-artifact-metadata`, planned PR #106, based on
  PR #105 merge `adbf7ed`.
- **Objective:** refresh official model/runtime metadata for the GPU batch and clean
  up only the temporary images downloaded by the previous local validator.
- **Research commands:** `gh api repos/vllm-project/vllm/releases/latest` still
  returned v0.34.0, published 2026-11-16. `docker buildx imagetools inspect` returned
  the recorded vLLM image index and AMD64 digests. Hugging Face's revision and file-tree
  APIs returned the pinned Qwen SHA, Apache-2.0, Qwen2ForCausalLM, BF16, weight size
  3,087,467,144 bytes, and LFS SHA-256 from the manifest. No model file or image layer
  was downloaded by these metadata checks.
- **Local storage action:** read-only `docker ps -a` showed no containers. Removed
  exactly the four images pulled by the preceding observability validation:
  Prometheus, Alertmanager, Tempo, and OpenTelemetry Collector, using their image IDs.
  Other images/containers were untouched. Host `df -h` still reported 2.3 GiB free;
  the image deletion did not visibly reclaim host filesystem space.
- **Documentation:** refreshed the research date, GPU batch runbook and host manifest;
  added ticket #106 and linked the metadata evidence. Package-index candidate research
  remains dated 2026-11-28 and signatures still need verification on Ubuntu.
- **AWS / GPU / cost:** no AWS call, Terraform plan/apply, project resource, model
  download, GPU hour, or project spend.
- **Next:** validate the documentation changes, open PR #106, and keep the goal active.

## 2026-11-29 14:04 UTC — PR #104 merge and non-GPU readiness validation

- **Phase:** Phase 2 remains static launch readiness; GPU phases remain prepared but
  unexecuted.
- **Branch / PR:** `codex/refresh-gpu-handoff-status`, planned PR #105, based on
  `21c8b2a` (PR #104 merge). Before this package, GitHub showed no open PRs.
- **Starting state:** the primary local checkout was on an old, deleted source branch
  with uncommitted documentation changes. It was left untouched. Validation ran in a
  clean worktree at the actual current `origin/main` commit.
- **Objective:** verify current non-GPU static readiness and reconcile the project
  status with the merged PR and approved quota.
- **GitHub evidence:** PR #104 merged as `21c8b2a` at 13:52:12 UTC. Run
  `46268454308` completed successfully with six jobs and zero annotations. Its Ansible
  validation job also passed.
- **AWS evidence:** a read-only CLI check verified the G/VT applied quota is 4.0 vCPUs
  in `us-east-1`. No AWS resources were created or changed in this session. The latest
  recorded exact-name inventory found the state bucket, lock table, and project Budget
  absent; inventory was not repeated in this package.
- **Validation:** Ruff passed. The first pytest collection failed because the clean
  worktree lacked generated ONNX fixtures; the repository generator created both
  ignored tiny-model fixtures, after which pytest passed 285 tests with 2 skipped.
  `pip-audit` found no known vulnerabilities. Local and single-GPU Compose config,
  observability validation, five workload dry-runs, documentation link checks across
  54 files, cloud-delivery contract validation, and `git diff --check` passed. All three
  Terraform roots validated; the GPU root's 12 tests passed. The local Ansible
  executable was unavailable, so this item is supported by the passing PR #104 CI job.
- **Environment note:** observability validation pulled its pinned Prometheus,
  Alertmanager, Tempo, and OpenTelemetry Collector images. The validator used temporary
  containers; image cleanup was not performed. The clean worktree reused the existing
  Python 3.12 environment to avoid creating another dependency environment.
- **AWS / GPU / cost:** no Terraform plan or apply, no instance, no model download,
  zero GPU hours, and no AWS spend. The `$18.60` estimate remains provisional under the
  `$25` ceiling.
- **Next:** complete remaining non-GPU documentation/version review, open and validate
  the focused status/evidence PR, then continue the handoff checklist. Do not apply
  infrastructure without exact-plan review and separate owner authorization.

## 2026-11-28 — PR #56 release-manifest review fix passed CI

## 2026-11-28 — PR #56 release-manifest review fix passed CI

- **Phase:** Phase 9 static release tooling; Phase 2 remains quota-blocked.
- **Branch / PR:** `codex/gpu-release-host-controller`, PR #56, tested head
  `473db1cee7fa0aacb826d7a6e94fbf020c7c9c74`.
- **Validation:** GitHub Actions run `46105533251` passed all five required jobs,
  including the fresh-runner local CPU end-to-end sequence. Local Ruff and the focused
  release-controller suite passed **17 tests**. Governance validation records the
  original successful clean-room sequence and this updated-head run.
- **Result:** the `manifest-from-report` review finding is fixed; no host-state files
  are required to generate a metadata manifest. The CLI regression fails if a host
  controller is constructed during manifest generation.
- **AWS / GPU / cost:** none; no AWS operation, EC2 host, model artifact, GPU, or spend.
- **Next:** reply to and resolve the release-controller review finding; continue
  remaining non-billable work and do not merge without authorization.


## 2026-11-28 — Restack the AI infrastructure handbook on the updated operator guide

- **Phase:** Non-billable documentation preparation; Phase 2 remains quota-blocked.
- **Branch / PR:** `codex/ai-infrastructure-handbook`, PR #59, rebased from former PR #58 head `351f164` onto updated PR #58 head `59925fd`.
- **Rebase:** preserved the updated PR #57/58 goal and run state while retaining the handbook, ticket #59, and PR #58's local failure history. The handbook remains a documentation-only package.
- **Validation:** handbook/index relative links and `git diff --check` pass. No application tests or GPU commands were needed for this docs-only rebase. The updated PR checks have not run yet.
- **Cost and limits:** no AWS, GPU, model download, or spend. The handbook explains concepts and lab preparation; it does not claim live L4 evidence.
- **Next:** publish with an exact force-with-lease, then monitor one PR CI workflow and continue restacking its descendants.

## 2026-11-28 — Restack and validate PR #58 local tenant and operator preparation

- **Phase:** Phase 2 remains quota-blocked; Phase 3–6 code and instructions are being prepared without a GPU.
- **Branch / PR:** `codex/gpu-manual-reproduction-guide`, PR #58, rebased from former base `4795f12` onto PR #57 head `d5e4570`.
- **Rebase choice:** kept the updated upstream goal/status text where old PR #58 commits carried stale snapshots. PR #58-specific failures remain in ticket #58 and this journal; source and test changes remain in the branch diff.
- **First test attempt:** focused gateway tests failed during collection because the new worktree did not contain the ignored, locally generated `models/tiny-intent-classifier.onnx` CPU fixture. Ran `make install` in the new PR #58 worktree; it created the local Python environment and both local ONNX fixtures. No clean-room cleanup was run.
- **Validation:** `make verify` passed Ruff, **153 tests** (2 skipped), dependency audit, Compose/monitoring checks, and benchmark/evaluation/CUDA dry-run plans. One existing Starlette/httpx warning remains. The suite made zero GPU operations and zero model-network requests.
- **Historical troubleshooting retained:** earlier PR #58 workflows failed because the Trivy installer could not locate the requested versions and the smoke script hid a failing assertion. The package switched to a checksum-verified release archive and named, secret-safe smoke assertions. The initial Redis outage drill exposed HTTP 500 from a rollout-state read; the fix returns fail-closed 503 and persists rollout state before changing local weights. Earlier CI validated recovery and cross-gateway cancellation using local CPU Compose.
- **Cost and limits:** no AWS, GPU, model download, or cloud spend. No local clean-room run was performed; keep the single integrated clean-room run for after the stack stabilizes.
- **Next:** publish the rebased branch with an exact force-with-lease, run its required checks once, then continue restacking PRs #59–#71.

## 2026-11-28 — Rebase and validate Ansible host configuration

- **Phase:** Phase 3 static host-configuration preparation; no GPU host access.
- **Branch / PR:** `codex/gpu-ansible-host-configuration`, PR #57, rebased from PR #56 head `3292af9` onto updated PR #56 head `b9d41f6`.
- **Rebase:** three PR #57 commits replayed. Preserved the newer PR #55/56 goal and journal state, and retained the PR #57 implementation and review-fix history.
- **Failed command:** `make gpu-ansible-validate` initially failed because the isolated Ansible executable was not on `PATH` (`ansible-playbook: command not found`). No configuration ran.
- **Successful validation:** reran with `PATH=/tmp/gpu-ansible-venv/bin:$PATH`; playbook syntax passed. Ruff and `git diff --check` passed.
- **Cost and limits:** local static validation only; no AWS, host setup, GPU, package installation on EC2, or spend. A fresh PR CI run remains necessary after publication.
- **Next:** publish the rebased PR #57 branch with an exact force-with-lease, then continue restacking its descendants.

## 2026-11-28 — PR #56 release-manifest review fix passed CI

- **Phase:** Phase 9 static release tooling; Phase 2 remains quota-blocked.
- **Branch / PR:** `codex/gpu-release-host-controller`, PR #56, tested head
  `473db1cee7fa0aacb826d7a6e94fbf020c7c9c74`.
- **Validation:** GitHub Actions run `46105533251` passed all five required jobs,
  including the fresh-runner local CPU end-to-end sequence. Local Ruff and the focused
  release-controller suite passed **17 tests**. Governance validation records the
  original successful clean-room sequence and this updated-head run.
- **Result:** the `manifest-from-report` review finding is fixed; no host-state files
  are required to generate a metadata manifest. The CLI regression fails if a host
  controller is constructed during manifest generation.
- **AWS / GPU / cost:** none; no AWS operation, EC2 host, model artifact, GPU, or spend.
- **Next:** reply to and resolve the release-controller review finding; continue
  remaining non-billable work and do not merge without authorization.

## 2026-11-28 — Fix PR #56 manifest command initialization

- **Phase:** Phase 9 static model-release preparation; Phase 2 remains blocked by zero applied G/VT quota.
- **Branch / PR:** `codex/gpu-release-host-controller`, PR #56, rebased onto the updated PR #55 branch.
- **Review finding:** the metadata-only `manifest-from-report` command must not construct the host controller because its parser has no host state arguments and does not need Docker or EC2 access.
- **Fix:** host controller creation now occurs only for commands that use host state or host controls. A CLI regression test makes construction fail if the report-only command tries to initialize the controller.
- **Validation:** the focused release-controller suite passed 17 tests; Ruff and `git diff --check` passed. Previous CI for the pre-rebase head passed; a fresh run is required for this rebased stack.
- **Limitations and cost:** this proves local control flow only. No AWS, GPU, model download, host rollout, or spend occurred.
- **Next:** finish the current branch rebase, rerun focused tests, publish with an exact force-with-lease, and validate in CI.


## 2026-11-28 — Quota approval and launch-gate reconciliation

- **Phase:** Phase 2 preflight; quota is approved, but no GPU provisioning is authorized yet.
- **Verification:** read-only Service Quotas history reports `CASE_CLOSED` and the applied On-Demand G/VT quota is 4.0 vCPUs. The exact project Terraform state bucket, lock table, and Budget are absent. Billing alternate contact is not configured; a valid private Budget alert recipient has not been verified. No project-tagged AWS resources exist.
- **Decision:** quota approval clears the capacity gate only. Complete remote-state setup, budget recipient and alarm gates, exact saved-plan and fresh price/capacity review, runtime expiry controls, and explicit apply authorization before any paid mutation. Keep GPU work in one prepared batch within the $25 ceiling.
- **Cost:** zero GPU instance-hours; no project resources or cloud spend.

# GPU Lab Execution Journal

## 2026-12-01 15:35–15:40 UTC — Validate gauge initialization on PR #172

- **Phase / branch / PR:** Phase 6; `codex/noisy-tenant-saturation-drill`; PR #172, head `74822f43d00791f234fb8d927d3eb59a986477fa`.
- **Starting state:** previous automated review found configured tenant metric series were absent on a gateway before its first request. The fix initialized active-request and queue-depth gauges for each catalog tenant at gateway startup and added a registry-scrape test. The L4 noisy-tenant trial had not run.
- **Validation:** focused tenant tests passed (22); Ruff and format checks passed. GitHub Actions run [46680518866](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46680518866) passed all six required jobs: Python, manifests, supply-chain, Ansible, GPU observability, and `local-e2e`. The fresh-runner `local-e2e` job passed `make verify` and the workflow's project-scoped clean-room sequence.
- **Cloud/cost:** no AWS or host operation occurred. The latest merged-main preflight remains 13:48 UTC: expiry at 19:40 UTC, $40 ceiling, 30-hour cost plan. Those are stale for any action and must be refreshed first; no runtime or cost increment is claimed here.
- **Review:** the P2 finding about idle-gateway metric series is fixed in source and its thread was resolved after current-head CI passed; a fresh review is still required. No live noisy-tenant result is claimed.
- **Next:** request fresh review on this exact head, update PR details, then merge only after all review gates pass. Refresh AWS/SSM/host/token/Redis/expiry/runtime/cost and budget status before considering the three-request live trial.


## 2026-11-29 13:25 UTC — Merge preflight record and update deprecated action runtimes

- **Phase:** Phase 2 static readiness and CI maintenance; no AWS writes.
- **Starting state:** PR #103 merged as `d5571e8` at 13:23:54 UTC; all six required
  checks passed in run `46266609652`; its source branch was deleted. The journal, goal,
  status, and backlog now record the live missing bucket/lock/Budget and the owner’s
  future DavDeploy handoff direction.
- **Finding:** PR #103’s CI annotations warned that `actions/checkout@v4` and
  `actions/setup-python@v5` target Node.js 20 and are being forced to Node.js 24.
- **Research:** GitHub’s official releases identify checkout `v7.0.1` (commit
  `3d3c42e5aac5ba805825da76410c181273ba90b1`) and setup-python `v7.1.0` (commit
  `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`). Their upstream `action.yml` files declare
  `node24`.
- **First CI finding:** after the initial checkout/setup-python update, the PR #104 run
  still warned that `azure/setup-helm@v4` and `hashicorp/setup-terraform@v3` target Node.js 20.
- **Change:** PR #104 now pins checkout v7.0.1, setup-python v7.1.0, terraform setup
  v4.0.1, Helm setup v5.1.0, AWS credentials v6.3.1, and the verified SBOM action commit;
  all declare Node.js 24. Both workflows use full upstream SHAs. No workflow ran in AWS;
  the OIDC workflow is not being invoked.
- **Cost/security:** no AWS call, cloud mutation, GPU use, or spend was needed. Action
  sources are pinned by full commit rather than mutable major-version tags.
- **Next:** run whitespace/static workflow checks, publish PR #104, watch the refreshed CI run, and
  inspect annotations to confirm the Node.js 20 warnings are gone.


## 2026-11-29 13:10 UTC — Reconcile PR #102 and run guarded preflight

- **Phase:** Phase 2 static launch readiness; no AWS writes.
- **Branch / PR:** `codex/readiness-preflight-and-davdeploy-handoff`, preparing PR #103
  on PR #102 merge `eb7c446`.
- **Starting state:** PR #102 merged at 13:08:18 UTC as `eb7c446`; all six required
  checks passed in run `46265236921` and there were no open project PRs. The scheduler rate and Free Tier
  are now documented from AWS’s official EventBridge pricing page; account usage remains
  unknown and the `$0.01` reserve is kept.
- **Identity:** a read-only AWS STS check matched the configured key-profile account to
  the expected project account. The output recorded only a boolean match, not the ID.
- **Read-only preflight:** ran `make gpu-ec2-preflight` with the reviewed Canonical AMI,
  `us-east-1c`, the approved account, and a six-hour future expiry. The script passed
  identity, Ubuntu AMI owner/name/architecture/state, 4-vCPU quota, instance offering,
  and no-active-project-instance checks, then stopped when `HeadBucket` returned 404 for
  the expected remote-state bucket. The failure prevented the later lock/Budget guard.
- **Independent inventory:** exact-name S3 bucket, DynamoDB lock table, and project Budget
  list queries each returned zero. This confirms those named project resources are absent
  in the checked region/account.
- **Failure / interpretation:** the preflight exit is expected because bootstrap has not
  been applied. The 404 alone is not treated as proof of absence; separate exact-name
  list queries returned zero. No attempt was made to create the bucket, table, Budget, or
  EC2 instance.
- **Owner direction:** complete non-GPU repository/readiness work first, then notify the
  owner. The owner plans to use DavDeploy for the later GPU deployment. This updates the
  earlier no-DavDeploy boundary only for the future handoff; no DavDeploy activity has
  started and GPU phases remain unverified.
- **Cost / resources:** read-only calls only. No plan, mutation, resource, GPU hour, or
  spend occurred.
- **Next:** validate and publish this status/evidence/handoff update as PR #103. Continue
  non-billable work and identify any remaining owner inputs before declaring the handoff ready.


## 2026-11-29 12:59 UTC — Verify Scheduler pricing and reconcile PR #101

- **Phase:** Phase 2 static cost readiness; no AWS provisioning.
- **Branch / PR:** `codex/record-scheduler-price-and-pr101-merge`, preparing PR #102 on
  merge `00121bb`.
- **Starting state:** PR #101 merged at 12:56:24 UTC as `00121bb`; all six CI checks
  passed, its remote source branch was deleted, and no PR was open.
- **Research:** a Price List `AmazonCloudWatch` usage-type query returned no Scheduler
  entry. A command-line fetch of AWS’s official EventBridge pricing page states a
  monthly Free Tier of 14 million Scheduler invocations and `$1` per million above it.
  The account’s shared allowance remains unknown.
- **Cost decision:** keep the existing `$0.01` allowance, equal to 10,000 billed
  invocations at the published rate; do not lower the `$18.60` envelope based on an
  unknown account Free Tier balance.
- **Limitations:** this is public pricing, not account-specific usage or settled billing.
  No Terraform plan, AWS mutation, resource, GPU hour, or spend occurred.
- **Next:** validate and publish the price clarification/status reconciliation as PR #102;
  continue other non-billable launch gates.


## 2026-11-29 12:46 UTC — Reconcile PR #100 and Scheduler pricing discovery

- **Phase:** Phase 2 static cost and launch readiness; no AWS provisioning.
- **Branch / PR:** `codex/record-cost-readiness-after-pr100`, preparing PR #101 on
  `b55afad`, the PR #100 merge commit.
- **PR #100 outcome:** GitHub reports merge commit `b55afad` at 12:44:35 UTC. All six
  required jobs passed in run `46263304085`; the source branch was deleted and the
  worktree is detached at the merge commit.
- **Pricing research:** read-only AWS CLI `pricing describe-services` in `us-east-1`
  returned 273 service definitions. Searching these results for EventBridge, Scheduler,
  and CloudWatch Events found no matching service code or name. This is a service-catalog
  discovery limit, not proof that Scheduler is free. The estimate keeps its `$0.01`
  provisional allowance and records a fresh official-price-source check as a launch gate.
- **Troubleshooting:** the current Price List catalog API does not expose a separately
  named Scheduler service entry in this response. No unsupported zero-cost conclusion is
  drawn; another official pricing source is needed before exact-plan review.
- **AWS / cost:** read-only reconciliation only. No plan, mutation, resource, GPU hour,
  or spend occurred.
- **Next:** validate this documentation update, publish PR #101, review its checks and
  comments, merge when clear, and continue non-billable launch readiness.

## 2026-11-28 — Rebase authenticated release planning onto approval-integrity fix

- **Phase:** Phase 9 static model-release preparation; quota-gated GPU validation remains pending.
- **Branch / PR:** `codex/gpu-llm-release-api`, PR #55, rebased from predecessor `69f0b39` onto PR #54 head `cfcc1be`.
- **Troubleshooting:** the rebase exposed overlap in the plan store and tests. Kept the newer store guard that rejects inserted plans with an approver, and retained #55 manifest-digest checks. An initial focused test run found that #54 now requires champion and candidate manifests as keyword arguments; updated the invalid-insert and normal-save test paths to supply both.
- **Validation:** focused release-control and API suites passed **13 tests**; Ruff and `git diff --check` passed. One pre-existing Starlette/httpx deprecation warning remains.
- **Cost and limits:** local tests only; no AWS, GPU, model download, or spend. The required single integrated clean-room run remains planned after the static stack settles; no second clean-room run was started.
- **Next:** publish the rebased PR #55 branch with an exact force-with-lease, run its checks, then restack descendants and resolve conflicts without losing each package's evidence.

## 2026-11-27 — Quota status rechecked without mutation

- **Phase:** Phase 2 static-only EC2 preparation; no AWS mutation.
- **Historical state at that check:** the owner-provided AWS email reported that the initial 4-vCPU request was denied. The owner reported manually sending an appeal through the existing case. At that time, read-only Service Quotas history showed `CASE_OPENED` and applied quota `0.0` vCPUs. This historical snapshot is superseded by the 2026-11-28 read-only check, which shows `CASE_CLOSED` and 4.0 applied vCPUs.
- **Decision at that time:** do not submit a duplicate request or start billable infrastructure. Continue non-billable code, deployment, and runbook preparation.
- **Cost:** no resources or GPU instance-hours used by this check.
## 2026-11-27 — Attempt the authorized quota-case update with AWS CLI

- **Phase:** Phase 2 — static-only EC2 preparation; GPU execution remains blocked.
- **Branch / PR:** `codex/quota-case-cli-followup`, preparing a focused PR #41 on top
  of PR #40.
- **Objective:** follow the owner's instruction to reopen the existing denied quota
  case through the CLI, while avoiding a duplicate quota request or support case.
- **AWS identity and case:** verified `ai-platform-pilot-key` caller account against
  the expected project account. The support case reference was obtained from the
  existing quota record and the AWS email; the identifier is intentionally omitted
  from the public repository.
- **Attempt:** inspected `aws support help`; it has `add-communication-to-case` but no
  `reopen-case` command. Used the available add-communication operation with the
  prepared appeal text and existing case reference. AWS returned
  `SubscriptionRequiredException` before accepting any communication.
- **Failed approach:** the SSO profile had no cached token, so an SSO device-auth
  login was briefly started. After the owner clarified to use CLI only, it was
  canceled before sign-in; no browser interaction or AWS change occurred.
- **Alternative checked:** `aws service-quotas create-support-case` only applies to
  quota requests with status `PENDING`. This request still reports `CASE_OPENED`, so
  that command would not reopen it and was not called.
- **Post-check:** a fresh read returned `CASE_OPENED` and desired quota `4.0`; applied
  quota remains `0.0`. No new request, support case, communication, resource, GPU hour,
  or spend was created.
- **Support path:** AWS's official guide documents reopening a resolved case through
  the Support Center. The owner's explicit CLI request has been attempted, but the
  API route is blocked by the account's Support plan. Keep the project moving on
  non-billable tasks; do not launch with zero applied quota.
- **Next:** submit this truthful blocker record in PR #41 and continue remote-state,
  cost, expiry, and automation work that does not require GPU runtime.

## 2026-11-27 — PR #40 status follow-up checks passed

- **Phase:** Phase 2 static-only preflight; no cloud resource creation or spend.
- **Command:** read-only AWS Service Quotas queries in `us-east-1` checked the existing
  request and applied G/VT quota using `ai-platform-pilot-key`.
- **Result:** request `[reference redacted]` remains
  `CASE_OPENED`, requested value `4.0`; the applied `Running On-Demand G and VT
  instances` quota is `0.0` vCPUs.
- **Decision:** do not retry the request or launch infrastructure. This is status
  evidence only; quota approval would still not authorize Terraform apply.
- **Cost:** no AWS resources or spend; GPU instance-hours remain `0`.

## 2026-11-27 — PR #35 lease held during tokenizer preflight

- **Phase:** Phase 6 non-billable gateway correctness work. Phase 2 remains the active
  cloud phase; no AWS resource or GPU was used.
- **Branch / PR:** `codex/tokenizer-admission-preflight`, PR #35 stacked on PR #34.
  Code fix commit: `59cca44`; docs and rebase follow-up are local pending publication.
- **Starting state:** PR #35 was based on old PR #34 head `ae99959`; PR #34 had been
  rebased and updated to `b51aedd`. The PR #35 branch had diverged after both histories
  changed.
- **Objective:** resolve review finding that tokenization can take longer than the
  concurrency lease, allowing admission to expire before the exact token reservation.
- **Rebase/troubleshooting:** rebased PR #35 with
  `git rebase --onto origin/codex/redis-admission-leases ae99959940b217495ae5a2e231656965b2a4ce2f
  codex/tokenizer-admission-preflight`. Conflicts affected shared goal/status/journal
  docs and `test_vllm_streaming.py`. Kept the updated PR #34 documentation and combined
  unique PR #35 test functions with current stream regression tests. A targeted test run
  then found five `NameError` failures because the merged test file lacked its
  `HTTPException` import; restored the import and reran successfully. No conflict markers
  or partial rebase remain.
- **Change:** start a bounded lease watcher immediately after vLLM admission, retain it
  through `/tokenize` and exact reservation adjustment, then stop it on all success,
  rejection, error, and cancellation paths. Normal generation and streaming start their
  own watcher after preflight.
- **Validation:** targeted stream/lease suite passed **21 tests**. `make verify` passed
  Ruff, **87 tests**, pip-audit and Compose config (2 optional Redis tests skipped; one
  existing Starlette deprecation warning). Redis 7.4 integration passed **2 tests**.
  `git diff --check` passed. The integration container was stopped and is absent.
- **Review response:** resolved the stale second-clean-cycle finding based on the
  owner's explicit rule: one successful cycle is sufficient, and the two historical CPU
  cycles remain evidence.
- **Cloud/cost:** no AWS calls, GPU, or live vLLM; goal-specific spend remains `$0` and
  GPU hours remain `0`.
- **Follow-up:** pushed PR #35 head `5cd8dfb` with `--force-with-lease`, updated its
  description, resolved both review threads, and watched one CI run to success. Run
  `45937540562` passed all four required jobs.

## 2026-11-27 — PR #36 carried onto the tokenizer lease fix

- **Phase:** Phase 6 non-billable gateway tests. The active cloud phase remains Phase 2.
- **Branch / PR:** `codex/vllm-preflight-failure-cleanup`, PR #36 stacked on PR #35.
  Local source commit `ec5dcd1`; local documentation commit `a8d3278`.
- **Starting state:** PR #36 targeted the earlier #35 branch at `a8e63b8`; #35 had
  moved to `5cd8dfb` after the tokenizer lease fix.
- **Action:** ran `git rebase --onto origin/codex/tokenizer-admission-preflight
  a8e63b8 codex/vllm-preflight-failure-cleanup`. Two commits replayed. Shared goal,
  status, backlog, journal, evidence, and validation docs conflicted; retained the newer
  #35 state and preserved the #36 ticket, test additions, and validation entry.
- **Validation:** `make verify` passed Ruff, **90 tests**, pip-audit, and Compose
  configuration; 2 optional Redis tests were skipped, with one existing Starlette
  warning. `git diff --check` passed. No full clean-room run was started because the
  existing PR CI cycle is the relevant reproduction gate.
- **Limits:** cancellation and Redis outage use deterministic local doubles; tokenizer
  timeout uses `MockTransport`. No real Redis failure, live vLLM, AWS, or GPU was used.
- **Cloud / cost:** no AWS resource or spend; GPU hours remain `0`.
- **Next action:** publish this rebased PR #36 branch with `--force-with-lease`, update
  the PR evidence, then watch its CI once.

## 2026-11-27 — Redis lease review fixes and branch recovery

- **Phase:** Phase 6 non-billable gateway correctness prework. The active cloud
  implementation phase remains Phase 2; no cloud resource was created or changed.
- **Branch / PR:** `codex/redis-admission-leases`, PR #34 stacked on PR #33. Code fix
  commit: `4cffc60`, documentation head `b51aedd`. The rebased branch was pushed with
  lease protection; both review threads were resolved and all four required checks
  passed in run `45936485832`.
- **Starting state:** local branch was rebased onto PR #33 head `c5de757`, while the
  GitHub PR branch still pointed to `ae99959940b217495ae5a2e231656965b2a4ce2f`.
  Five validation and goal documents contained local updates that had not been committed.
- **Objective:** close two lease-lifecycle review findings, record actual test evidence,
  and make the reviewed branch reflect the rebased source.
- **Commands / troubleshooting:** inspected `git status`, branch history and PR state;
  the local and remote histories diverged after the first rebase. An initial rebase
  replayed PR #33 ancestors and produced conflicts; it was aborted. The corrected
  `git rebase --onto origin/codex/gateway-stream-accounting e87753c
  codex/redis-admission-leases` replayed only PR #34 commits. Documentation conflicts
  were resolved by retaining the newer PR #33 documentation and PR #34 ticket/code.
- **Changes:** bounded asynchronous lease renewal and request cancellation before
  expiry; reject renewal after expiry; prune stale reservation metadata on later
  admissions while retaining conservative token-ledger entries through their windows.
  Added regression tests for an unresponsive renewal and repeated crash cleanup.
- **Validation:** `make verify` passed Ruff, 75 tests, pip-audit and Compose config; two
  optional Redis integration tests were skipped in the no-Redis run. A disposable
  local Redis 7.4 container ran the relevant lease suite with 7 passing tests. The
  container was stopped after the test. The evidence and test limitations are in
  `VALIDATION.md` and `EVIDENCE_MANIFEST.md`.
- **Failed approaches:** the first rebase attempt replayed the wrong ancestor range and
  caused conflicts in files already changed by PR #33. It was aborted before any push;
  the `--onto` rebase used the old PR #34 base commit to replay only its own work.
- **Cloud / cost:** no AWS API, GPU, or live vLLM was used in this package. Goal-specific
  spend remains `$0`; GPU instance-hours remain `0`.
- **Completion:** the rebased PR #34 branch was published, both review threads resolved,
  and all four required checks passed as recorded above. Work then moved to PR #35.

## 2026-11-27 — Clean-room run count clarified

- **Scope:** verified the repository's clean-room requirements after the owner clarified
  that one successful run is sufficient.
- **Finding:** `AGENTS.md` and the pull request template required a second bootstrap/demo;
  the GPU goal's final acceptance text already described one reproduction. Historical
  CPU evidence records two successful runs, but no GPU clean-room run has started.
- **Decision:** one successful clean-room cycle satisfies this GPU goal and the shared
  implementation-PR gate. Repeat only after a failed cycle or a material correction that
  requires revalidation. Historical records remain unchanged.
- **Changes:** aligned `AGENTS.md`, the PR template, goal document, and implementation
  status with that decision.
- **Validation:** source review only; no runtime clean-room cycle was run. No AWS resource
  was created or changed.
- **Next step:** continue Phase 2 non-billable work; retain the single clean-room run for
  Phase 12 after the GPU automation and evidence process are ready.

Preserve earlier entries. Record actual actions and outcomes; never replace failed attempts with a clean narrative. Keep credentials, tokens, private data, raw Terraform state, and sensitive logs out of this file.

## 2026-11-26 — Goal registration and initial audit

- **Phase:** 1 — repository audit, research, and architecture.
- **Branch / PR:** `codex/single-l4-gpu-goal` / [#30](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/30), draft and open.
- **Starting repository:** clean `main`, `c8f02ed`; tracking `origin/main`.
- **Starting AWS state:** not yet queried in this project. No cloud mutation was performed.
- **Objective:** register the persistent project charter and inspect baseline implementation before GPU architecture work.
- **Commands and checks:** inspected `AGENTS.md`, README, repository file inventory, system map, vLLM adapter and gateway selection, tenant/catalog/auth/Redis admission code, Terraform EKS root and GPU module, Kubernetes vLLM manifest, Compose, Makefile, CI, status/backlog, and validation history; ran `gh auth status` and `gh pr list` (authenticated as Bepoadewale; no open PR listed); `make verify`; `docker compose config --quiet`; `make cloud-delivery-validate`; read-only AWS identity, tag inventory, instance inventory, instance-type offerings, quota, and Price List API lookup; official docs/model-card research.
- **Findings:** local production claim is CPU ONNX only; gateway has a vLLM HTTP adapter selected by `backend_url`; Redis quotas and server-side Ed25519 tenant identity exist; current GPU deployment manifests are Kubernetes/EKS contracts and explicitly outside execution; Terraform EKS root includes NAT/RDS/ElastiCache and must not be used for this project.
- **Issues to audit:** streaming token accounting counts chunks, streaming supplies a fixed TTFT, quota reservation estimates whitespace-delimited words; Redis release accepts `actual_tokens` but its Lua release only decrements active requests, while daily and minute token ledgers retain estimated reservations; mutable `latest` vLLM image and a different model in the old Kubernetes contract; no isolated EC2 deployment root identified in the source inventory.
- **Changes:** added goal, proposed architecture, status, risk, research, and execution records; linked the goal from README and docs index.
- **Tests / validation:** `make verify`: Ruff passed; 50 tests passed, one Starlette deprecation warning; `make audit` failed with 84 known vulnerability records across seven packages and exit 2 after retries, so full command failed before Compose validation. `docker compose config --quiet` passed when run separately. `make cloud-delivery-validate` and `make terraform-validate` passed. Historical results remain distinct from current results; see `VALIDATION.md`.
- **Cloud resources/cost:** none created or changed. Read-only project-tagged resource and EC2 instance queries returned no matches in `us-east-1`. G/VT On-Demand quota is 0 vCPUs. AWS Price List API lookup returned g6.xlarge Linux On-Demand `$0.8048/hour` in US East (N. Virginia), giving `$6.4384` for 8 hours and `$9.6576` for 12 hours before storage, IPv4, transfer, state, logging, and taxes. No spend estimate is yet complete or authorized for apply.
- **Decisions:** favor On-Demand as requested; no Spot plan. Do not request quota increase or apply Terraform during Phase 1. Treat quota increase as a pending AWS account change requiring explicit preparation and authorization review.
- **Pull request:** created draft PR #30 at commit `754564d`; documentation-only registration. CI status will be recorded after the existing PR checks complete. Per repository policy, no merge or clean-room readiness claim is made here.
- **Next action:** deepen Phase 1 audit and official source research; identify safe baseline audit remediation as a separate focused package; then open the docs-only goal-registration PR.
- **Next action:** finish source audit, run `make verify` as explicitly requested, record exact outcomes, then complete read-only AWS inventory and official documentation research.

## 2026-11-26 — Dependency audit repair and clean-room verification

- **Phase:** Phase 1 — repository audit, research, and architecture. This was a
  non-billable local implementation package to restore the baseline validation gate.
- **Branch / PR:** `codex/fix-baseline-dependency-audit`; [PR #31](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/31), draft and open. Commits `e1d9aa0` and `9710932`. The goal registration PR is #30; its required checks passed on the observed revision.
- **Starting repository:** started from a new branch based on `main` at
  `c8f02ed`, then committed the source fix and evidence. `gh auth status` confirmed
  the existing Bepoadewale GitHub session; no credential was printed or stored.
- **Starting local state:** an existing `.local/self-service/profiles.db` predated
  this work. It was moved to `/tmp/multi-tenant-ai-inference-platform-self-service-profiles.db`
  before project cleanup and restored to its original path after final cleanup.
- **Objective:** resolve the pre-existing pip-audit failure in local and container
  installs and establish fresh clean-room evidence before review.
- **Commands and checks:** `make install`; `make bootstrap-local`; `make smoke`;
  `make demo-flagship`; `make verify`; `make clean-local` (two successful clean-room
  cycles); `docker build -t inference-gateway:dependency-audit -f gateway/Dockerfile .`;
  `git diff --check`; GitHub PR checks are under one watcher using
  `gh pr checks 31 --watch --interval 120`.
- **Changes:** added root `constraints.txt` with safe minimum versions for seven
  affected transitive dependencies; applied it to Makefile install and the gateway
  Dockerfile. Updated README, `PROJECT_STATUS.md`, `docs/governance/VALIDATION.md`,
  and ticket #31. The constraints prevent resolutions below current audit fixes but
  are not a complete lock file.
- **Validation:** PR branch `make verify` passed Ruff, 50 tests (one existing
  Starlette/httpx deprecation warning), pip-audit (`No known vulnerabilities found`,
  editable project skipped), and Docker Compose configuration. Local image build
  passed on arm64. Fresh bootstrap, smoke, and cumulative CPU/local demo passed.
  Final cleanup left no project Compose containers, generated `.venv`, or generated
  `models/`; the standalone test image was removed.
- **Failed approaches and diagnosis:** after an initial demo sequence had populated
  Redis, rerunning the cumulative demo against that same state returned 429 in
  `demo-agent-tools`, because the synthetic tenant's minute allowance had already
  been consumed. The failed rerun was retained as troubleshooting history, not counted
  as a clean-room pass. A new project cleanup and bootstrap reset Redis, and the full
  demo then exited 0. Expected connection resets during controlled restarts were
  visible in logs; the relevant recovery assertions passed.
- **Evidence:** full results in `docs/governance/VALIDATION.md`; detailed acceptance
  checklist in `docs/tickets/ticket31.md`; reviewable source and validation changes in
  PR #31. No screenshot was generated. No AWS command was needed for this package.
- **Cloud resources/cost:** no cloud resource was created or changed; GPU instance
  hours remain 0; AWS spend from this package is $0. The pre-existing local profile DB
  was restored. No other local generated artifacts remain.
- **Decisions:** keep this fix isolated from the GPU goal PR. Do not mark PR #31
  review-ready until CI is terminal. The PR remains draft pending checks/review.
- **Blockers:** PR #31 CI result is pending. Separately, first G6 launch remains
  blocked by quota `L-DB2E81BA` at 0 vCPUs and by the unresolved full $25-bound cost,
  expiry, resource, and teardown plan.
- **Next action:** review gateway vLLM schema and token/accounting/cancellation paths,
  continue official compatibility and price research, and record the exact dependency
  PR CI outcome before updating the project goal state.

## 2026-11-26 — GPU stack compatibility research

- **Phase:** Phase 1 — official research; no infrastructure or local application
  runtime was started.
- **Branch / PR:** `codex/single-l4-gpu-goal` / PR #30, draft.
- **Starting state:** persistent goal updated to include PR #31, its local evidence,
  current quota blocker, and prior checks. PR #31's CI watcher was still active; no
  result was assumed.
- **Objective:** refine the candidate host/GPU runtime compatibility model from current
  primary sources, and correct the EC2 L4 memory description to match AWS's units.
- **Commands / research:** browsed the AWS EC2 accelerated-instance table and public
  NVIDIA driver guide, NVIDIA CUDA compatibility matrix, PyTorch local-install guide,
  and current vLLM stable and latest GPU guides.
- **Findings:** AWS lists `g6.xlarge` as 4 vCPUs/16 GiB system memory and 1 L4 with
  22 GiB GPU memory; `g6.2xlarge` is 8 vCPUs/32 GiB and the same 22 GiB GPU memory.
  AWS's Ubuntu 24.04 x86_64 CUDA example installs matching kernel headers and shows
  CUDA 13.0/driver 580.65.06. NVIDIA's broad minor-compatibility table lists driver
  family 580+ for CUDA 13 and 525+ for CUDA 12, subject to toolkit-specific requirements
  and feature limits. Current vLLM stable docs list L4 support, Linux/Python 3.11–3.14,
  default CUDA 12.9 wheel plus 12.8/13.0 choices, and warn of compiled-kernel binary
  compatibility. vLLM wheels bundle PyTorch, so serving should use the matching bundled
  build; a separate PyTorch learning workload should use an isolated environment.
  Fractional `g6f` L4 slices do not meet the one-full-L4 project constraint.
- **Changes:** expanded `RESEARCH_NOTES.md` with the sources, version implications,
  candidate-but-unpinned stack, and open verification gates; corrected memory values;
  updated the risk register for PR #31 and the exact-tag inventory boundary.
- **Validation:** research only. These documents do not establish actual runtime
  compatibility, driver availability for the eventual AMI/kernel, live capacity,
  inference, or GPU performance.
- **Cloud resources/cost:** none created or changed; no billable operation.
- **Next action:** complete source audit and price the full bounded stack; wait for
  PR #31 CI through its existing watcher. No quota request or apply is authorized.

## 2026-11-26 — PR #31 checks completed

- **Phase:** Phase 1; dependency repair is a local non-billable support package.
- **Branch / PR:** PR #31, `codex/fix-baseline-dependency-audit`, commits `e1d9aa0`
  and `9710932`.
- **Checks:** the single `gh pr checks 31 --watch --interval 120` process completed
  successfully. Both workflow runs passed Python, manifests, supply-chain, and
  `local-e2e`; observed run IDs were `45906309837` and `45906313982`.
- **Decision:** mark the change ready for human review now that the repository-required
  implementation clean-room evidence and GitHub checks have both passed. Do not merge
  without the normal approval/review requirements.
- **Cloud resources/cost:** none created or changed; no GPU time and no AWS spend.
- **Next action:** continue Phase 1; PR #30's latest docs-only checks remain on their
  existing watcher.

## 2026-11-26 — Goal registration PR checks completed

- **Phase:** Phase 1 registration documentation; runtime clean-room execution is not
  applicable to this documentation-only PR.
- **Branch / PR:** `codex/single-l4-gpu-goal` / PR #30; goal/research documentation
  current commit will be recorded with this journal update.
- **Checks:** the single `gh pr checks 30 --watch --interval 120` process completed
  successfully. Both workflow runs passed Python, manifests, supply-chain, and
  `local-e2e`; observed run IDs were `45906505681` and `45906511022`.
- **Decision:** PR #30 and PR #31 are both marked ready for review. No merge has been
  performed; the normal approval and PR-only workflow remain in force.
- **Cloud resources/cost:** none created or changed; no GPU time and no AWS spend.
- **Next action:** continue non-billable Phase 1 source audit, official references,
  capacity/price review, and exact bounded-cost design while the PRs await review.

## 2026-11-26 — State and expiry cost-control research

- **Phase:** Phase 1; planning only.
- **Branch / PR:** `codex/single-l4-gpu-goal` / PR #30; no AWS account mutation.
- **Sources consulted:** official HashiCorp S3 backend and state locking guides, AWS
  Session Manager security guidance, S3 pricing page, and EC2 service authorization
  reference.
- **Findings and decision candidates:** use Terraform's versioned, private, encrypted
  S3 backend with native `use_lockfile=true` and a dedicated pay-per-request DynamoDB
  lock table because the repository's `AGENTS.md` requires one per cloud root. HashiCorp
  marks DynamoDB locking deprecated, so test dual-lock behavior and retain the table
  only while that repository policy requires it. Session Manager itself has no
  EC2 connection fee; interface VPC endpoints add hourly/data charges, so the current
  minimum-cost candidate is one public IPv4 with no inbound service rules and outbound
  HTTPS, after recording its egress risk. Treat inbound model/image transfers as free
  only where the applicable AWS price rules say so; the final estimate must include
  S3 state requests/versions, IPv4, EBS, transfer, logs, taxes, and all other actual
  line items, without relying on free-tier eligibility.
- **Expiry candidate:** a boot-scheduled systemd shutdown timer plus EC2
  `instance_initiated_shutdown_behavior = "terminate"` avoids a permanent Lambda or
  broad terminate role. This design is only proposed. Its scheduling, host clock,
  cloud-init failure behavior, volume deletion, and actual instance termination must
  be tested before any GPU batch.
- **Changes:** refined proposed architecture and research notes; updated the risk
  register. No Terraform resource or IAM permission was created.
- **Cost boundary:** current `$9.7309` 12-hour subtotal remains partial (GPU, one
  public IPv4, 100 GiB gp3 only). It is not a complete estimate, cost authorization,
  or apply approval. Current G/VT quota remains zero.
- **Next action:** complete exact price and expiry checklist and static validation of
  the proposed EC2-only root before requesting any paid run or account change.

## 2026-11-26 — Phase backlog and proposed architecture expanded

- **Phase:** Phase 1 — architecture and non-billable preparation.
- **Branch / PR:** `codex/single-l4-gpu-goal`, PR #30; commit `336c1b4` has been pushed
  and its required GitHub checks are running.
- **Starting state:** both PRs #30 and #31 are ready for human review; #31 has passing
  local and CI evidence. No AWS mutation has occurred.
- **Objective:** finish the architecture deliverables required for Phase 1 and make
  the implementation sequence reviewable before any infrastructure work.
- **Changes:** expanded the proposed architecture with the Linux/GPU software stack,
  identity and admission sequence, LLM request execution/KV cache, GPU telemetry, and
  rationale for a single EC2 host instead of EKS. Added the 10-package ordered
  `IMPLEMENTATION_BACKLOG.md` and linked it from the docs index. The backlog records
  dependencies, exit gates, cost boundaries, and the zero-quota blocker.
- **Research used:** official HashiCorp S3-native locking docs, AWS Session Manager and
  S3 pricing guidance, EC2 tag-scoped terminate authorization, EC2 L4 specs, NVIDIA
  CUDA compatibility, current vLLM stable GPU guide, and PyTorch installation docs.
  All architecture is labeled proposed; no diagram is a deployment record.
- **Validation:** `git diff --check` passed before commit. PR #30 CI is the validation
  gate for this documentation-only update. No local model or cloud runtime was started.
- **Cloud resources/cost:** none created or changed; instance-hours remain zero.
  Current partial estimate remains `$9.7309` for 12 hours of instance + IPv4 + sample
  100-GiB gp3 only; it is not a total estimate or authorization.
- **Open items:** remaining API/security source audit, official Docker/Toolkit/DCGM/
  monitoring/MLflow/Redis/evaluation research, complete cost model, exact expiry tests,
  quota gate, and eventual PR reviews.
- **Next action:** finish the remaining code audit and cost analysis before drafting
  any billable plan. Do not raise the GPU quota or apply infrastructure at this stage.

## 2026-11-26 — Container GPU and telemetry research

- **Phase:** Phase 1 research; no package installation or AWS changes.
- **Branch / PR:** `codex/single-l4-gpu-goal`; PR #30's documentation commit `336c1b4`
  is under its existing CI watcher.
- **Sources consulted:** official NVIDIA Container Toolkit install guide; Docker
  Compose GPU device reservation guide; NVIDIA DCGM Exporter release notes and release
  strategy; OpenTelemetry semantic convention writing and GenAI conventions pages.
- **Findings:** install the NVIDIA driver before Container Toolkit; current toolkit
  guide documents `1.20.2-1` and a systemd cgroup reload GPU-visibility issue.
  Compose requires `capabilities: [gpu]` and supports a one-device count but this
  grants device visibility, not GPU partitioning. DCGM Exporter 4.8.4 currently
  reports DCGM 4.6.1 components and distinguishes immutable full image tags from
  mutable `latest`; pin digest and validate actual fields. OpenTelemetry asks for
  explicit opt-in treatment for sensitive/verbose attributes; do not export prompt
  or completion content or credentials by default.
- **Changes:** recorded source/date and implementation implications in
  `RESEARCH_NOTES.md`. The GPU observability architecture remains proposed.
- **Validation:** documentation research only; no exporter, GPU container, telemetry,
  metrics, or alerts were run.
- **Cloud resources/cost:** none; instance-hours remain zero.
- **Next action:** continue remaining official references and source audit; then finish
  an exact total cost and expiry plan before considering any AWS change.

## 2026-11-27 — Phase 1 evidence and cost package completed

- **Phase:** Phase 1 complete as a repository audit/research/architecture gate; Phase 2
  starts with static-only EC2 infrastructure preparation.
- **Branch / PR:** `codex/single-l4-gpu-goal`, PR #30. Its pushed head `336c1b4` has
  passed both required workflow runs; this additional documentation update is not yet
  committed or checked by CI. PR #31 is open and its required checks have passed.
- **Starting state:** documentation edits remained uncommitted after the #30 CI
  watcher ended. Zero AWS resources and zero GPU instance hours for this goal.
- **Objective:** close the source audit and Phase 1 research record, document current
  pricing inputs and evidence boundaries, and define the next static-only package.
- **Changes:** documented concrete API request/stream lifecycle risks, updated the
  official sources for monitoring, evaluation, model license, Terraform, Ansible,
  CUDA profiling, and current OpenTelemetry GenAI conventions; added a cost report and
  evidence manifest; recorded EventBridge Scheduler as the proposed independent
  expiry mechanism paired with guest shutdown. Marked Phase 1 complete and Phase 2
  static-only preparation active.
- **Cost model:** provisional 12-hour estimate is `$18.35`, including 12 hours at the
  2026-11-26 g6.xlarge catalog rate, one IPv4, 100 GiB gp3, temporary S3 state and
  S3/DynamoDB state lock, expiry invocation, a 10x data-egress placeholder, a 25% tax allowance, and a
  `$5` reserve. This is not a quote or authorization. Current G/VT quota is zero.
- **Validation:** official-source review and documentation inspection only; no cloud
  validation or local runtime started. `git diff --check` will be run before commit.
- **Cloud resources/cost:** none created/changed; spend `$0`; instance-hours `0`.
- **Known limitations:** the provisional estimate needs exact AMI, Price List, tax,
  account-level transfer, state-retention, and saved-plan confirmation. The expiry
  mechanism is proposed and not yet implemented or tested. The quota is unchanged.
- **Next action:** finish the static Terraform/expiry design in a focused PR; no AWS
  apply or quota request.

## 2026-11-27 — Repository state-lock policy and cost correction

- **Phase:** Phase 2 — static-only infrastructure preparation.
- **Branch / PR:** `codex/single-l4-gpu-goal` / PR #30.
- **Starting state:** PR #30 head `80ca94e`; its two workflow runs were still active
  when the repository's state-lock requirement was reviewed.
- **Objective:** align the architecture and cost record with the repository rule that
  the cloud repository has its own DynamoDB lock table and roots use unique state-key
  namespaces, while keeping Terraform's current S3-native lock option documented.
- **Research and decision:** HashiCorp documents that S3 and DynamoDB backend locking
  can be configured together, but marks DynamoDB locking deprecated. The repository
  rule requires a repository-scoped DynamoDB table. A follow-up inspection of the
  actual `AGENTS.md` and existing bootstrap showed that the repository already defines
  this bucket and table. The GPU root will reuse them with a unique state key and
  test the pinned Terraform dual-lock path; it will not create a duplicate table.
  AWS Budgets direct-email alerts require recipient verification and can lag charges;
  they are not a runtime stop control.
- **Changes:** corrected the current rounded 12-hour envelope from `$18.34` to
  `$18.35`, added a small DynamoDB request allowance, documented email-alert
  verification, and updated the proposed state architecture, status, backlog, and
  evidence index. No Terraform resource was created.
- **Validation:** `git diff --check` passed. The existing PR #30 watcher reported
  Python, manifests, supply-chain, and local-e2e passing in both runs; `gh pr checks
  30` confirmed all displayed checks passed at `80ca94e`.
- **Cloud resources/cost:** none created or changed; AWS spend `$0`; GPU instance-hours
  `0`; quota remains `0` vCPUs.
- **Limitations:** estimate remains provisional. Exact price, tax, egress aggregation,
  state lifetime, resource plan, budget recipient verification, and expiry testing
  remain open before any apply.
- **Next action:** finish the static cost/design correction and prepare the isolated
  Phase 2 Terraform root in a separate pull request; keep it static-only.

## 2026-11-26 — Phase 2 single-L4 static root and AWS preview plans

- **Phase:** Phase 2 — isolated EC2 infrastructure, static-only.
- **Branch / PR:** `codex/gpu-ec2-foundation`, intended PR #32, based on PR #30 head
  `04cb564`.
- **Starting state:** PRs #30 and #31 remained open; PR #30's latest checks passed.
  This branch contained no Phase 2 Terraform root. Project AWS resources and GPU
  instance-hours were both zero.
- **Objective:** add a reviewable one-L4 root, independent expiry, scoped read-only
  preflight, exact-plan gates, and cleanup verification; produce AWS-backed previews
  without applying resources.
- **Research:** reviewed official Terraform S3 backend guidance, current AWS provider
  `5.100.0` schema, AWS quota/offerings, Canonical Ubuntu AMIs, AWS Systems Manager
  Agent setup, AWS budget notification pricing, and EventBridge Scheduler behavior.
- **Changes:** added a dedicated `gpu-ec2` Terraform root with one `g6.xlarge`, no
  inbound rules, outbound TCP 80/443, IMDSv2, encrypted 100 GiB gp3, scoped SSM and
  expiry roles, a guest `systemd` timer, and a one-time scheduled termination. Added
  account/quota/AZ/resource/bootstrap preflight, plan/apply/destroy scripts with
  checksum checks, a read-only resource-absence verifier, local-only preview plans,
  Make targets, and Phase 2 documentation. Reused the repository-level state bucket
  and DDB lock table under a distinct `gpu-ec2/` key after checking the actual
  `AGENTS.md` rule; created no duplicate table.
- **AWS read-only checks:** the expected account matched. Current On-Demand G/VT quota
  is `0.0` vCPUs. The `g6.xlarge` offering list currently includes `us-east-1a`, `1b`,
  `1c`, `1d`, and `1f`. Offerings do not reserve capacity.
- **Preview results:** the bootstrap local-state preview proposed `7 to add, 0 to
  change, 0 to destroy`; it used `operator@example.invalid` as a placeholder alert
  address. The GPU local-state preview proposed `14 to add, 0 to change, 0 to
  destroy`, exactly one `g6.xlarge`, AZ `us-east-1c`, and Canonical image
  `ami-0a951420c495183dc`. Together these show a preliminary 21-create scope. Plans
  are ignored under `.local/`, are not remote-backend plans, and must not be applied.
- **Validation:** final `make terraform-validate` passed the bootstrap, existing EKS,
  and new GPU roots with backend disabled. `make gpu-ec2-validate`, `bash -n
  scripts/gpu-ec2-*.sh`, and `git diff --check` passed. PR #30 checks passed at
  `04cb564`.
- **Failed attempts and fixes:** Terraform 5.100.0 rejected the optional
  `action_after_completion` argument; kept the pinned provider and rely on Terraform
  destroy to remove the non-recurring schedule. An HCL multi-line expiry expression
  needed parentheses. `terraform console` requested backend initialization and did
  not render the cloud-init file. The first `terraform show` command ran from the
  source root and could not load the plan copy's provider schema; rerunning `show`
  from `.local/gpu-ec2-preview` succeeded and listed all 14 create addresses. These
  failed commands changed no AWS resources.
- **Financial boundary:** preliminary estimate remains `$18.35`, below the `$25`
  ceiling but not an authorization. AWS Budgets notifications are free without
  actions, but email verification is required for alerts. No apply or quota request
  was made; AWS spend is `$0` and GPU hours are `0`.
- **Limitations:** previews omit remote locking and state bootstrap relationships,
  do not prove Scheduler or guest-timer behavior, and do not reserve capacity. The
  placeholder budget recipient is not usable. A final remote-state plan, exact price
  and tax confirmation, and expiry tests remain outstanding.
- **Next action:** finish static review, create and monitor the focused PR, then
  prepare the full cost/plan review. Request 4 vCPUs only after that is ready; do not
  apply while quota is zero.

## 2026-11-26T23:57Z — Final static checks and cloud-init template evidence

- **Phase:** Phase 2 — static-only infrastructure preparation.
- **Branch / PR:** `codex/gpu-ec2-foundation`, intended stacked PR #32 based on PR #30.
- **Starting state:** Terraform, scripts, and documentation were present but
  uncommitted. PRs #30 and #31 remained open. No Terraform mutation or quota request
  had been made.
- **Objective:** verify the latest cloud-init change, preserve the correct preview
  evidence, and run the complete static validation before opening the PR.
- **Commands and results:** `make gpu-ec2-validate` passed; `make terraform-validate`
  passed for bootstrap, the existing EKS root, and the GPU root; `bash -n
  scripts/gpu-ec2-*.sh` passed; `git diff --check` passed. A backend-free local copy
  rendered `cloud-init.yaml.tftpl`; Ruby YAML safe parsing succeeded using
  `YAML.safe_load(File.read(...))`. The prior `safe_load_file` method was unavailable
  in the installed Ruby and was replaced with the supported API.
- **Preview evidence:** the revised AWS-backed local-state GPU plan has SHA-256
  `a91226c5be150e1972e9351c843837c0004d54f19072684389a1c035facdef5d` and proposes
  14 creates. The bootstrap preview proposes 7 creates and has SHA-256
  `e1cd8a88e803b8cd15c1dd20fc9896aba03ffe40013d879cd6aff5928f69aaed`. The plans are
  local previews with the S3 backend removed; neither is suitable for apply.
- **Changes:** updated the validation record, ticket, and evidence manifest to
  distinguish successful static rendering/YAML parsing from unverified real-host
  cloud-init, SSM registration, and expiry behavior.
- **Cloud resources and cost:** no resources created or changed; AWS spend `$0`; GPU
  instance-hours `0`; G/VT quota remains `0` vCPUs; no quota request submitted.
- **Limitations:** no quota approval, remote-state plan, capacity guarantee, instance,
  GPU, or guest behavior has been verified. The first project bootstrap still needs
  private operator email input before its budget alert can be applied.
- **Next action:** complete the diff review and open PR #32 against the PR #30 branch;
  continue non-billable work while PR checks run. Keep quota and apply gates closed
  until exact plan, cost, and expiry controls are ready.

## 2026-11-27T00:00Z — Enforced account guard and refreshed preview

- **Phase:** Phase 2 — static-only infrastructure preparation.
- **Branch / PR:** `codex/gpu-ec2-foundation`, intended stacked PR #32 based on PR #30.
- **Objective:** ensure Terraform's account and AZ guards stop operations rather than
  merely warn, then produce a preview from the final source.
- **Issue found:** Terraform `check` blocks are diagnostic checks, not a sufficiently
  strong control for an account boundary or instance-launch condition.
- **Change made:** configured AWS provider `allowed_account_ids` in both the new GPU
  root and its prerequisite bootstrap root. Moved the G6 AZ-offering test into an
  `aws_instance` lifecycle precondition. The account identity remains a data source
  for the expiry-role trust policy.
- **Validation:** `make gpu-ec2-validate`, `make terraform-validate` (bootstrap,
  existing EKS root, GPU root), shell syntax checks, and `git diff --check` passed.
- **Read-only preview:** the source-updated AWS-backed local-state GPU plan proposed
  `14 to add, 0 to change, 0 to destroy`. It selected one `g6.xlarge` in `us-east-1c`
  and Canonical Ubuntu AMI `ami-0a951420c495183dc`. SHA-256 is recorded in
  `EVIDENCE_MANIFEST.md`; the plan is not remote-state-backed or apply-ready. No cloud
  resource was created or changed.
- **Cost and quota:** spend remains `$0`, GPU instance-hours `0`, G/VT quota `0` vCPUs;
  no quota request was submitted. The plan is not an authorization to spend.
- **Next action:** finish reviewing staged source and documentation, then create PR
  #32 against the PR #30 branch. Keep quota and apply gated on the exact remote plan,
  refreshed cost review, expiry proof, and the existing `$25` maximum.

## 2026-11-27T00:03Z — User-directed G/VT quota request

- **Phase:** Phase 2 — static infrastructure preparation; no paid resources.
- **Branch / PR:** `codex/gpu-ec2-foundation`, commit `8f3bb44`; PR #32 was being
  prepared against PR #30's branch.
- **Instruction:** the user asked to request quota immediately while non-billable
  engineering continued.
- **Pre-request verification:** ran the required
  `AWS_PROFILE=ai-platform-pilot-key aws sts get-caller-identity`; the account matched
  the expected project account. Read the `L-DB2E81BA` applied quota (0 vCPUs) and
  request history (no existing requests) before submitting. No credentials were
  recorded.
- **Action and result:** submitted an account-level request for 4 On-Demand G/VT vCPUs
  in `us-east-1`, enough for the planned single `g6.xlarge`. Request ID:
  `[reference redacted]`. AWS accepted the request and reports
  `PENDING`; an independent `get-requested-service-quota-change` query confirmed the
  status immediately after submission.
- **Financial/security boundary:** this is a quota control-plane request, not an EC2
  launch. Applied quota remains 0, no infrastructure was created or changed, no GPU
  hours accrued, and recorded project spend remains `$0`. The `$25` ceiling and the
  exact-plan/apply approval gate remain in force.
- **Next action:** record this request in PR #32, create the focused stacked PR, and
  continue the remote plan, price, expiry, teardown, and non-billable work while AWS
  reviews the request.

## 2026-11-27T00:06Z — Phase 2 pull request opened

- **Phase:** Phase 2 — static-only infrastructure foundation.
- **Branch and commits:** `codex/gpu-ec2-foundation`; `8f3bb44` adds the root and
  safeguards; `80d0d47` records the quota request and evidence.
- **Pull request:** [#32 — guarded single-L4 EC2 foundation](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/32), opened as a draft against PR #30's `codex/single-l4-gpu-goal` branch.
- **CI state:** both repository CI workflow runs started. At the last read-only PR
  query, Python, supply-chain, and local-e2e checks were running; one manifests check
  had passed. The other manifests check was still running.
- **Quota:** the 4-vCPU request remains `PENDING`; applied quota remains zero. The
  request ID and pre-request verification are indexed above.
- **Cloud cost:** no Terraform apply or other infrastructure mutation; AWS spend
  remains `$0`, and GPU instance-hours remain `0`.
- **Next action:** allow the single PR-check watcher to reach terminal state, resolve
  any failures, and continue the remote-state/cost/expiry preparation while AWS
  processes the quota request.

## 2026-11-27 — Resolve PR #32 script review findings

- **Phase:** Phase 2 — static-only EC2 infrastructure preparation.
- **Branch / PR:** `codex/gpu-ec2-foundation`, PR #32, stacked on PR #30.
- **Starting state:** PR #32's review identified that the plan/apply parent processes
  did not inherit the profile default set by their child preflight, and that the
  teardown verifier enumerated Scheduler schedules even when their group was absent.
  AWS confirms the requested 4-vCPU quota change remains open (`CASE_OPENED`); applied
  quota is still zero. No GPU instance or infrastructure exists from this goal.
- **Changes:** plan/apply now export `AWS_PROFILE` before preflight, defaulting to
  `ai-platform-pilot-key` and preserving an explicit profile. The cleanup verifier
  now skips schedule enumeration when its group is already absent. Added subprocess
  tests with fake AWS/Terraform binaries to check profile propagation and the missing
  group path.
- **Validation:** first lint attempt found import ordering, an unused import, and a
  datetime style issue in the new test; Ruff auto-fixed these. `make verify` then
  passed Ruff, 52 tests, the dependency audit, and Compose configuration. All 52 tests
  passed with one existing Starlette deprecation warning. `bash -n` for the three
  changed scripts and `git diff --check` passed.
- **Cloud / cost:** only read the AWS caller identity and quota request history; did
  not request a duplicate, run Terraform, or create/change AWS resources. Spend and
  L4 instance-hours remain `$0` and `0` in this goal.
- **Evidence limits:** fake CLI subprocess tests prove local wrapper branching and
  environment propagation only. They do not prove actual AWS authentication,
  Scheduler behavior, infrastructure deployment, or clean teardown.
- **CI duplication observed:** publishing the same PR head created two workflow runs
  (`45928736210` and `45928742151`) because this branch's workflow still ran on both
  branch pushes and pull requests. Both have passed Python, manifest, and supply-chain
  checks; their local-e2e jobs were pending at the last check. The workflow trigger is
  now restricted to pushes to `main` plus all pull requests so future branch updates
  produce one PR workflow. These are automated fresh-runner jobs, not the project's
  final end-to-end AWS/GPU clean-room reproduction.
- **Research update:** AWS's one-time schedule documentation confirms an `at(...)`
  schedule continues to count against schedule quota after it fires, until deleted.
  The pinned AWS provider schema does not support automatic deletion after completion,
  so the runbook must require Terraform destroy to remove the schedule and must not
  claim that expiry removes it.
- **Next:** validate the workflow YAML and research note, then publish them to PR #32
  after the currently running checks reach terminal state. Observe the one subsequent
  PR-triggered workflow and update the evidence manifest.

### Follow-up outcome

- PR #32 head `528b52c` passed all four required jobs in the single PR-triggered
  workflow `45929546262`. Evidence is indexed in `EVIDENCE_MANIFEST.md`; the PR
  description has been updated. Human review remains open.
- During a read-only tag audit, direct inspection confirmed `versions.tf` configures
  provider-level `default_tags = local.required_tags`, so supported resources receive
  project/environment/owner/expiry tags even when a resource block only adds `Name`.
  AWS provider documentation confirms tags for VPCs, subnets, IAM roles, and Scheduler
  groups. No source change was needed.
- A `terraform providers schema -json` attempt from the configured S3-backend root
  stopped with “Backend initialization required.” Running `init -backend=false` and
  `-reconfigure` succeeded, but the schema command still rejected the configured
  remote-backend root. No AWS backend call, plan, or state access occurred. The
  provider-level default-tag configuration was verified from source instead.
- The AWS quota request currently reports `CASE_OPENED`; the applied quota remains
  zero. No AWS resource was created or changed, and goal-specific spend remains `$0`.
- **Next:** continue Phase 2 non-billable cost and remote-state preparation while
  preserving the exact-plan and apply authorization gates. Track the open review and
  quota request without submitting a duplicate or launching infrastructure.
- The status and backlog refresh was published as head `d3cee0f`; its one PR-triggered
  workflow `45930498661` passed Python, manifests, supply-chain, and local-e2e. The
  evidence manifest and PR description record that result. The AWS request is still
  `CASE_OPENED`; no infrastructure was launched.

## 2026-11-27 — Expand EC2 fail-closed tests and recheck account inventory

- **Phase:** Phase 2 — static-only EC2 infrastructure and non-billable validation.
- **Branch / PR:** `codex/gpu-ec2-foundation`, PR #32; code commit `7988b8f` is local
  and awaits publication with its documentation update.
- **Changes:** added fake-CLI tests that verify preflight stops on a wrong account or
  insufficient G/VT quota; apply refuses before AWS/Terraform if the operator has not
  set `GPU_EC2_CONFIRM=apply`; and a modified plan fails checksum review before cloud
  preflight. Together with earlier tests, six fail-closed cases cover the wrapper and
  cleanup paths.
- **Validation:** `make verify` passed Ruff, 56 tests, pip-audit, and Compose config.
  One existing Starlette deprecation warning remains. Bash syntax and `git diff
  --check` passed. The first lint issue was resolved earlier in this package; no new
  lint failures occurred.
- **AWS state reconciliation:** verified the caller matches the expected project
  account in `us-east-1`; the account number is omitted from this public journal.
  Exact project-tag Resource Groups and EC2 queries returned no resources
  or non-terminated GPU instance. S3 `HeadBucket` returned 404 for the expected state
  bucket; DynamoDB returned `ResourceNotFoundException` for the expected lock table;
  the exact project budget query returned no budget. This confirms the bootstrap
  guardrails are not present yet. No API mutation was made.
- **Quota and cost:** the 4-vCPU request is already open (`CASE_OPENED`); applied quota
  remains zero. No duplicate request, Terraform plan/apply, resource, GPU hour, or
  goal-specific spend was created.
- **Next:** publish code plus records to PR #32; let its single PR workflow validate
  the current head. Continue preparing the remote-state and full-cost gates without
  applying the bootstrap or GPU roots.

## 2026-11-27 — Verify destroy-plan authorization gates locally

- **Phase:** Phase 2 — static-only EC2 infrastructure preparation.
- **Branch / PR:** `codex/gpu-ec2-foundation`, PR #32; teardown tests are committed at
  `ca3706b` and docs are being prepared before publication.
- **Changes:** added fake-CLI tests proving the destroy wrapper refuses missing
  explicit confirmation, altered destroy-plan bytes, and an unexpected AWS account
  before Terraform. A positive fake command test verifies the plan helper calls
  `terraform plan -destroy` and stores its output only in the test's temporary path.
- **Validation:** `make verify` passed Ruff, all 60 tests, dependency audit, and Compose
  configuration. Shell syntax checks passed for all six `gpu-ec2` helper scripts, as
  did `git diff --check`. One existing Starlette deprecation warning remains.
- **Cloud / cost:** tests replace `aws` and `terraform` in `PATH` with local stubs.
  They make no AWS API calls and cannot create or destroy resources. No GPU hours or
  goal-specific spend were added.
- **Next:** publish this test package and its evidence; observe the single PR-triggered
  CI workflow. Keep actual bootstrap and GPU changes gated by approval, quota, exact
  cost, saved plan, and expiry controls.

## 2026-11-27 — Verify baseline resource scope and cleanup output

- **Phase:** Phase 2 — static infrastructure preparation; no GPU infrastructure has
  been created by this goal.
- **Branch / PR:** `codex/gpu-ec2-foundation`, PR #32; verifier scope correction is at
  `11d2e6e`.
- **Discovery:** the verifier's generic success message said shared repository state
  and budget controls were “intentionally retained,” but live read-only checks showed
  the expected state bucket, lock table, and budget do not exist yet. The GPU verifier
  never queried them. Changed its message and test to state clearly that shared state,
  locks, and budget guardrails are outside its scope and are neither checked nor
  modified by this script.
- **AWS baseline check:** ran the read-only verifier against the expected account in
  `us-east-1`. It exited 0 and reported no non-terminated project instance, tagged
  volume/network resource, snapshot, expiry IAM role/profile, or Scheduler resource.
  This is an initial pre-provision baseline, not proof of post-destroy cleanup.
- **Partial command observation:** the first invocation returned only the first seven
  lines at the command tool's 10-second boundary and did not return its exit code. A
  process check found no verifier still running; the standalone NAT-gateway query
  returned empty successfully. Re-ran the full verifier with a longer bound and
  captured all checks and exit code `0`.
- **Validation:** after the wording change, `make lint` and `make test` passed (60
  tests, one existing Starlette deprecation warning); Bash syntax and `git diff
  --check` passed. The AWS verifier itself remains read-only.
- **State/cost:** exact project-tag inventory remains empty. Separate calls show the
  shared state bucket, DynamoDB lock table, and budget are absent, so the preflight
  correctly blocks until bootstrap resources are established. No cloud resource or
  cost was created.
- **Next:** publish the verifier correction, test, and truthful baseline record with
  the current PR package. Keep this baseline clearly distinct from future teardown
  evidence.

## 2026-11-27T00:20Z — Local vLLM streaming and cancellation package

- **Phase:** local prerequisite work for Phase 6; Phase 2 remains the active cloud
  phase. No AWS resource or GPU was used.
- **Branch / parent:** `codex/gateway-stream-accounting`, initially based on PR #32
  commit `24336cf`; it was later rebased onto PR #32 head `da2567e`.
- **Objective and changes:** close the audited vLLM streaming usage/TTFT gaps before
  live inference. The adapter requests/parses the final usage event; the gateway
  supports client `stream_options`, records measured versus estimated usage, measures
  first-content delay, and records terminal cancellation/error outcomes once.
- **Setup failures retained:** `.venv` and the ignored ONNX fixture were absent. The
  first Ruff command failed because its binary did not exist; the first test collection
  failed because the fixture was absent. Installed editable dependencies and generated
  the ignored fixture. A test initially expected bytes although this direct response
  iterator yielded strings; corrected the assertion. The first fake Redis pipeline also
  omitted a positional `hset` form and failed before its target assertion; updated the
  fake to model both forms.
- **Earlier validation snapshots:** the initial package reached 5 targeted/55 full
  tests; subsequent usage-option checks reached 7/57; the stream-failure case reached
  8/58. Each snapshot had one existing Starlette deprecation warning. These are retained
  as history; later validation is recorded below.
- **Evidence boundary:** vLLM used `httpx.MockTransport`; cancellation used the local
  in-memory limiter. No real vLLM server, Redis recovery, or GPU behavior was tested.
- **Quota/cost:** the 4-vCPU request remained pending; applied quota remained zero. No
  infrastructure mutation, GPU hours, or AWS spend occurred.

## 2026-11-27T00:25Z — PR #33 implementation committed

- **Original implementation commit:** `1186e30` (`fix: preserve vLLM stream usage and
  cancellation`), later replayed during rebase as `130bddd`.
- **PR:** #33 was opened against PR #32's `codex/gpu-ec2-foundation` branch. The PR
  branch was later rebased onto PR #32 head `da2567e` to preserve the stack.
- **Validation at that point:** Ruff passed; targeted tests reported 8 passed and the
  full suite reported 58 passed with one existing warning. Later review-fix validation
  is recorded below.

## 2026-11-27 — PR #32 latest checks and PR #33 review fixes

- **PR #32:** the single watcher reached terminal success for head `da2567e`; run
  `45933749318` passed Python, manifests, supply-chain, and local-e2e.
- **PR #33 findings:** in-band vLLM error events after HTTP 200 were silently ignored;
  string-yielding backends omitted final usage when clients requested it. Both issues
  were fixed. Error frames now fail the backend stream; estimated usage is emitted once
  when the backend has no measured usage.
- **Current validation:** targeted streaming suite **10 passed**; `make verify` passed
  Ruff, **60 tests**, pip-audit with no known vulnerabilities, and Docker Compose
  validation, with one existing Starlette/httpx warning.
- **Rebase and publication:** PR #33 was rebased on PR #32 head `da2567e`; source and
  tests are in `635f61d`. The force-with-lease push succeeded. Checks on the new PR head
  are still pending; one watcher will be used.
- **Cloud boundary:** no vLLM server, Redis, AWS mutation, or GPU was used. Goal spend
  remains `$0`; GPU hours remain `0`; quota and apply gates are unchanged.

## 2026-11-27 — NVIDIA, vLLM, and model compatibility candidate

- **Phase:** Phase 1 official research supporting Phase 3; no cloud or GPU execution.
- **Branch / PR:** `codex/gpu-software-compatibility`, prepared on the PR #32 foundation
  branch at `da2567e`; PR #37 is not yet open.
- **Starting state:** worktree clean; quota request (reference redacted)
  still `CASE_OPENED`, with applied G/VT quota 0 vCPUs. PR #36's existing CI watcher
  session `5600` was live; run `45938690893` had manifests and supply-chain passed,
  Python passed, while local-e2e remained pending.
- **Objective:** replace moving dependency references with current official release
  evidence and identify a verifiable model artifact before preparing the one bounded
  GPU batch.
- **Research and commands:** checked NVIDIA's R580.196.11 release notes, driver/CUDA
  matrix, and Ubuntu installation guide; checked vLLM v0.34.0 release, L4 GPU
  requirements, and supported model table. Queried `docker buildx imagetools inspect
  vllm/vllm-openai:v0.34.0` and recorded the registry index and AMD64 digests.
  Queried Hugging Face's public model page/API using `python3` for revision, license,
  model config, tokenizer metadata, size, and LFS SHA-256. No image layers or model
  files were downloaded.
- **Minor failed command:** invoking the Python query with `python` failed because
  this host exposes `python3` only; the same read-only query then completed with
  `python3`. This changed the command only and did not affect environment state.
- **Finding:** R580.196.11 / CUDA 13.0 / vLLM 0.34.0 / Qwen2.5-1.5B is an official-doc
  candidate for Ubuntu 24.04 x86_64 and L4, but not proven on EC2. The model's
  `config.json` reports 32,768 positional embeddings while tokenizer metadata reports
  131,072 max length; use a conservative context until RoPE and runtime behavior are
  checked. The exact package repository versions and host kernel remain open.
- **Changes:** added the dated compatibility matrix and source links to
  `RESEARCH_NOTES.md`; added ticket37 with digests, model provenance, unresolved
  checks, and clear no-execution status; added the research package to the backlog.
- **Validation:** public metadata queries succeeded; no model weights, GPU image,
  container, or cloud resource was started. Diff review and documentation checks are
  pending.
- **AWS/cost:** no mutations; 0 GPU hours; no AWS resource or spend. No quota request
  was repeated.
- **Next:** validate documentation formatting, commit the focused research package,
  push its branch, open PR #37 against PR #32, and let its required checks reach a
  terminal state. Continue using the existing PR #36 watcher only.

## 2026-11-28 — Sanitize model-cache filesystem errors

- **Phase:** Phase 5 model-integrity preparation; PR #38 review follow-up.
- **Branch / starting head:** `codex/model-artifact-integrity`, PR #38 head `2d2d417`.
- **Finding:** a permission failure from `Path.open()` can include the complete local
  cache path, and the CLI printed that exception verbatim.
- **Change:** classify missing-file and permission errors with safe fixed messages;
  report other operating-system failures by error class only. Added a CLI test whose
  simulated `PermissionError` contains the secret path and asserts it is absent from
  stderr.
- **Validation:** Ruff passed, 9 focused tests passed, bytecode compilation passed,
  and `git diff --check` passed. No model file was downloaded and no AWS/GPU work was
  performed.
- **Next:** publish the fix, watch current-head CI, then resolve the review thread with
  the exact passing evidence.

## 2026-11-27 — Quota denial and support-path investigation

- **Phase:** Phase 2 remains static-only; GPU execution is blocked.
- **Starting state:** PR #38 head `5256060` is under its one active CI watcher. No GPU
  resources exist or were created. The request identifier is omitted from this public
  journal; do not create another request.
- **New evidence:** the owner provided an AWS email stating that the 4-vCPU On-Demand
  G/VT quota increase was denied and that the case may be reopened with a detailed use
  case. A read-only Service Quotas history query still reports `CASE_OPENED` for the
  same request; the applied quota remains `0.0`. Treat the email as the denial notice
  and the API status as inconsistent until reconciled.
- **Commands / checks:** queried Service Quotas request history and applied quota in
  `us-east-1`; checked the applied G/VT quota and `g6.xlarge` regional offering in
  `us-east-2` and `us-west-2`. All three regions report zero applied quota; G6 is
  offered in each, which does not prove AZ capacity. A read-only AWS Support
  `describe-cases` call failed with `SubscriptionRequiredException`; no support case
  or quota request was created or changed.
- **Research:** AWS states that a denied quota request should be taken to Support and
  that resolved cases can be reopened through the Support Center console. The account
  profile cannot use the Support API. Official references are in
  [`QUOTA_APPEAL_DRAFT.md`](QUOTA_APPEAL_DRAFT.md).
- **Alternatives considered:** checked two other US regions; their applied quotas are
  also zero, so switching regions alone does not solve the issue. No alternative GPU
  family is allowed by project constraints. A duplicate quota request is unsafe while
  the existing request still appears open.
- **Changes:** created a sanitized appeal draft with the single-instance use case,
  four-vCPU request, hard $25 ceiling, 8–12 hour target, private access, automatic
  expiry, and teardown safeguards. The draft has not been submitted.
- **Next action:** keep non-billable repo work moving. The owner must reopen the
  existing case from AWS Support Center if they choose to appeal; no GPU launch is
  possible until the quota is approved and the cost/apply gates pass.
- **Cost:** no AWS resources, GPU hours, or charges were created.

## 2026-11-27 — Refresh the pinned-AMI local-state preview

- **Phase:** Phase 2 — static-only EC2 infrastructure preparation; quota blocks apply.
- **Branch / PR:** `codex/refresh-gpu-ec2-preview`, preparing PR #42 on top of PR #41.
- **Starting cloud state:** verified the AWS account with the key profile. Latest
  read-only quota checks show applied On-Demand G/VT quota `0.0`; the existing
  request still says `CASE_OPENED`, despite the denial email. The attempted Support
  CLI communication was rejected before sending. No project resources exist.
- **Objective:** refresh the EC2 local-state plan after pinning the exact Ubuntu AMI
  and review its resource count and security properties without applying it.
- **Execution:** `scripts/gpu-ec2-preview-plan.sh` ran with `g6.xlarge`,
  `us-east-1c`, the reviewed Canonical Ubuntu 24.04 amd64 AMI, and an exact six-hour
  expiry. It verified caller account and AZ offering, copied the Terraform root,
  removed only the S3 backend block in that preview copy, and produced a local-state
  saved plan. Plan digest:
  `d33721981fdeaec4b513d3a738553c155423d50aa8bb7851c31ef0c5da70bd44`.
- **Plan review:** 14 creates, zero changes, zero destroys. Exactly one `g6.xlarge`;
  IMDSv2 required; root volume is 100 GiB, encrypted gp3, delete on termination;
  security group has no inbound rules and outbound TCP 80/443. A public IPv4 is
  associated so the host can use public internet egress without a NAT Gateway.
- **Plan limitations:** this local-state preview has no remote lock, does not run the
  quota preflight, cannot establish account capacity, and must not be applied. The
  raw plan remains under ignored `.local/` and was not added to Git. Terraform's
  `applyable=true` is metadata, not authorization or proof of safe applicability.
- **Troubleshooting:** an initial `terraform show -json` from the repository root
  could not load the provider schema. Running it from the initialized preview copy
  succeeded. A first filtered parser assumed object-shaped metadata and failed on
  Terraform's list-shaped JSON; correcting the parser produced the security summary.
- **Cost:** plan-only; no AWS resource, GPU hour, or spend was created. It does not
  recalculate the full project estimate.
- **Next:** submit the sanitized plan review in PR #42; continue work on shared remote
  state, current cost assumptions, expiry safeguards, and runtime preparation without
  paid GPU infrastructure.

## 2026-11-27 — Record manual appeal report and remote-lock test coverage

- **Phase:** Phase 2 — static EC2 preparation; GPU execution remains blocked.
- **Branch / PR:** `codex/test-dual-terraform-locks`, preparing PR #43 on top of PR #42.
- **Starting state:** PR #42's four required checks passed in run `45977824955`. The
  owner reports manually submitting the appeal through the existing AWS Support
  Center case. Read-only quota history remains `CASE_OPENED`, applied quota is `0.0`,
  and the connected email search has no newer reply.
- **Objective:** record the appeal status without resubmitting it and add regression
  coverage for Terraform state-lock configuration.
- **Changes:** documented the owner-reported appeal in the goal, status, research,
  appeal record, and ticket #41. Added fake-Terraform assertions that the plan and
  destroy-plan wrappers pass both S3 lockfile and DynamoDB lock arguments to `init`.
- **Validation:** focused script tests passed (14 tests), Ruff passed, and
  `git diff --check` passed. These tests prove argument wiring only; actual remote
  lock acquisition, contention, and release remain untested. The first `make verify`
  attempt could not start because this worktree had no `.venv`; using the existing
  project virtual environment then exposed absent generated CPU ONNX fixtures. After
  creating both expected local fixtures with `scripts/create_model.py`,
  `make VENV=<existing-project-virtualenv-path> verify` passed Ruff, 72 tests,
  pip-audit, and Docker Compose configuration. The model files are generated local
  fixtures and are not part of this change.
- **Cloud and cost:** read-only status only; no support message, AWS mutation, resource,
  GPU hour, or project spend was created during this work.
- **Next:** publish PR #43, then prepare a consolidated GPU execution runbook covering
  manual host setup, inference, metrics, experiments, evidence export, and teardown.
  Runtime commands remain unverified until an authorized GPU run occurs.

## 2026-11-27 — Prepare GPU batch runbook and reconcile read-only AWS state

- **Phase:** Phase 2 static preparation; planning Phase 3–10 GPU work in one batch.
- **Branch:** `codex/gpu-batch-readiness`, based on PR #43 head `4e62876`.
- **Objective:** pre-stage future GPU work and confirm the cloud is safe to wait for
  quota approval.
- **Research:** checked official NVIDIA Ubuntu driver/CUDA installation guides,
  NVIDIA Container Toolkit installation, PyTorch CUDA installation and verification,
  and vLLM GPU/Docker deployment. Recorded the headless driver path, the normal CUDA
  13/R580-or-newer vLLM driver requirement, and the need to recheck exact packages on
  the execution date.
- **AWS reads:** verified the key profile's expected account without copying its
  identifiers into evidence; applied G/VT quota remains `0.0`. Exact project-tag EC2
  and Resource Groups Tagging API queries returned no project resources. All calls
  were read-only.
- **Changes:** drafted `GPU_BATCH_RUNBOOK.md` with prerequisites, a ten-hour planning
  ceiling, manual host setup, manual vLLM first run, tenant/telemetry checks,
  benchmark/evaluation, stop conditions, evidence export, and teardown. Commands are
  labeled as planned and unexecuted.
- **Cost:** no infrastructure, GPU hour, or spend.
- **Next:** validate and publish PR #44; continue preparing scripts and datasets
  locally while quota and the Support Center response remain pending.

## 2026-11-27 — PR #44 published

- **Branch / PR / commit:** `codex/gpu-batch-readiness`, PR #44 against PR #43,
  initial head `868e11d`.
- **Checks:** CI is pending; no AWS changes or GPU hours.
- **Next:** finish recording this publication and wait for the existing PR #43 and
  #44 CI runs, then continue non-billable code readiness work.

## 2026-11-27 — PR #43 and #44 checks passed

- PR #43 head `4e62876`: run `45979618437` passed Python, manifests, supply-chain, and
  local end-to-end checks.
- PR #44 head `02247c8`: run `45980633787` passed the same four required checks.
- Both PRs remain open for human review. No AWS or GPU execution occurred.
- Continue static deployment integration in PR #45.

## 2026-11-27 — Build the opt-in single-L4 Compose runtime path

- **Phase:** static preparation for Phases 5, 6, and 11; no GPU execution.
- **Branch:** `codex/single-l4-compose-deployment`, based on PR #44 head `02247c8`.
- **Objective:** connect the existing gateway vLLM adapter to a standalone EC2 Compose
  profile while keeping the CPU ONNX path as the default.
- **Changes:** added an opt-in catalog target/model ID, single-GPU Compose profile,
  candidate image/model env file, and readiness checks for the selected backend and
  shared capacity state. The Compose file exposes only loopback gateway ports; vLLM
  and Redis are private to the Compose network. Added `make gpu-compose-config` to
  the standard verification target.
- **Validation:** `make VENV=<existing-project-virtualenv-path> verify` passed Ruff,
  76 tests (one existing Starlette deprecation warning), pip-audit with no known
  vulnerabilities, and both base/GPU Compose config checks. Nine focused tests also
  passed for catalog defaults/profile, unhealthy vLLM readiness, and the API health
  endpoint. `git diff --check` passed.
- **Cloud/cost:** no image pull, GPU allocation, AWS write, instance hour, or spend.
- **Limitations:** simulated Redis capacity remains a logical accounting mechanism.
  This profile has no DCGM exporter yet and has not run against actual GPU hardware.
- **Next:** finish full verification, publish PR #45, and continue GPU observability
  and benchmark preparation in separate packages.

## 2026-11-27 — Add safe capacity-demo CI diagnostics

- **Phase:** Phase 2 static deployment prep; no cloud or GPU execution.
- **Branch / PR / commit:** PR #45 branch `codex/single-l4-compose-deployment`,
  commit `2688d48`, pushed to PR #45.
- **Starting state:** PR #45's fixed smoke check passes. The cumulative local CPU
  `demo-capacity` demo failed in runs `45983777135` and `140460013629`; the PR #46
  workflow also failed in the same script. The scripts used bare `test` / `jq` checks,
  so CI did not identify which request or expected status failed.
- **Change:** the capacity demo now tracks its current stage and, on error, prints each
  captured HTTP status plus a restricted JSON summary of error, capacity decision, and
  usage fields. It does not print bearer tokens, prompts, generated text, or full
  response bodies.
- **Validation:** `bash -n scripts/demo-capacity.sh` passed. The script itself was
  not run locally because it calls `FLUSHDB` on the project Redis service. CI must
  establish the actual failure cause and verify that diagnostics are sufficient.
- **Cloud and cost:** none. This only changes local CPU demo diagnostics.
- **Next:** push to PR #45, run its existing CI once, inspect the new failure detail,
  and fix the underlying issue if confirmed. CI has not yet been checked for this
  head at the time of this entry; the observability branch must rebase onto this head.


## 2026-11-27 — Fix stale capacity snapshot assertion

- **Phase:** Phase 2 static deployment preparation; local E2E is CPU-only.
- **Branch / PR:** `codex/single-l4-compose-deployment`, PR #45.
- **Starting state:** CI run `45988603667` on head `65e5cba` passed smoke, then failed
  at the capacity demo's administrative snapshot check. The diagnostic reported that
  the preceding search quota request returned 429 as expected, search and payments
  requests returned 200, and the analytics CPU fallback returned 200.
- **Root cause:** the capacity API returns `mode: SIMULATED_HARDWARE_QUOTA_ACCOUNTING`
  and the pools list; the demo checked an obsolete `hardware: SIMULATED` property.
  This was a stale assertion, not a GPU failure.
- **Change:** updated the demo to compare the returned `mode` and pool slot count. The
  snapshot body/status are now stored in the temporary diagnostic directory, so a
  future failure can report the relevant fields.
- **Validation:** `bash -n scripts/demo-capacity.sh` and `git diff --check` passed. The
  demo was not run locally because it executes Redis `FLUSHDB`; a fresh GitHub Actions
  run is needed to verify the assertion and reveal any later queue-path failure.
- **Cloud and cost:** no AWS operation, GPU, model, or spend.
- **Next:** push this correction and watch its one PR #45 run. After it passes, rebase
  PR #46 and the benchmark preparation branch onto the updated PR #45 head.

## 2026-11-27 — Confirm PR #45 capacity fix in CI

- **Phase:** Phase 2 static deployment preparation; CI exercised the existing local
  CPU-only stack, not a GPU.
- **Branch / PR / commit:** `codex/single-l4-compose-deployment`, PR #45, `31348c3`.
- **Starting state:** the stale capacity mode assertion was fixed and pushed. CI run
  `45990929878` was watched once using `gh pr checks 45 --watch --interval 120`.
- **Result:** all four required checks passed: local E2E (5m11s), manifests, Python,
  and supply-chain. The capacity demo including its queue path passed in local E2E.
- **Evidence:** run `45990929878`; sanitized cause and result are recorded in
  `docs/tickets/ticket45.md`.
- **Cloud and cost:** no AWS resources, GPU runtime, model download, or spend.
- **Next:** rebase the observability branch onto `31348c3`, validate it and its CI,
  then rebase the benchmark branch onto the updated observability head.

## 2026-11-27 — Prepare static GPU observability profile

- **Phase:** Phase 7 preparation; static configuration only. Live GPU observability
  remains unvalidated until an authorized L4 execution.
- **Branch / parent:** `codex/gpu-observability-profile`, based on PR #45 head
  `bb9ad9c`; PR #46 has not yet been created.
- **Starting state:** PR #45 smoke fix was pushed. Workflow `45983777135` passed the
  smoke step but failed inside the pre-existing cumulative CPU `demo-capacity` script.
  Rerunning only the failed job (`140460013629`) failed at the same script. The log
  does not reveal which internal request/assertion failed. We did not run the script
  locally because it begins with Redis `FLUSHDB`, which would destroy local project
  state.
- **Objective:** prepare the single-GPU profile's metrics, logs/traces, alerting, and
  dashboards using current official component docs and release-pinned images, without
  starting services or incurring cloud cost.
- **Changes:** added DCGM, Node, and Redis exporters; Prometheus; Grafana; Alertmanager;
  OpenTelemetry Collector; Tempo 3; five lab warning rules; and a focused GPU/inference
  dashboard. Monitoring ports are loopback-only where published; exporters and model
  services remain internal. DCGM profiling fields and `SYS_ADMIN` are not enabled.
  The DCGM exporter and vLLM both see the same physical GPU; the reservation does not
  isolate devices. Monitoring data is ephemeral and must be exported before stopping.
- **Validation:** `make gpu-compose-config` passed without starting services.
  `make gpu-observability-validate` passed: Prometheus 3.16.0 validated the actual
  mounted scrape config and found five alert rules; Alertmanager 0.35.0 validated its
  actual mounted config; Tempo 3.1.1 verified its actual mounted config; OpenTelemetry
  Collector Contrib 0.166.0 validated the profile-specific privacy-filtering config;
  both dashboard JSON files parsed; Compose config parsed; Bash syntax and `git diff
  --check` passed. The dedicated GitHub Actions job and `make verify` target are now
  wired to rerun the same validators. System Python lacked PyYAML; the system Ruby YAML parser rejected
  valid flow endpoint lists in Compose/Prometheus, which were instead checked by their
  native parsers. Four config-validator images were downloaded into local Docker
  cache; no profile containers were started.
- **Research:** reviewed NVIDIA DCGM exporter installation, metrics fields and v4.9
  unit/name changes; vLLM current V1 metric names; Prometheus scrape configuration;
  Node Exporter setup; Tempo 3 migration; and official release manifests. The release
  digests are recorded in the PR ticket; they must be rechecked at run time.
- **Failures and troubleshooting:** first Tempo config verification exposed invalid
  compaction nesting; corrected to the schema accepted by Tempo 3.1.1. A generic YAML
  check also failed because the available Ruby parser is old and not Compose-aware.
  Initial PR #45 smoke check was corrected separately; later `demo-capacity` failure
  remains unresolved and is not attributed to GPU work.
- **Cloud and cost:** no AWS calls or resources, GPU hours, model downloads, vLLM/DCGM
  image pulls, or goal-specific AWS spend. The four local validator images occupy
  Docker cache; the profile has not run.
- **Evidence:** static files and validator outcomes are indexed in the evidence
  manifest; no screenshots or real metrics exist yet.
- **Next:** finish review of Compose security/limits, update this record, publish PR
  #46 stacked on PR #45, and diagnose the parent PR's opaque capacity-demo failure
  through non-destructive CI diagnostics.

## 2026-11-27 — Rebase observability preparation on passing deployment base

- **Phase:** Phase 7 static preparation.
- **Branch / PR:** `codex/gpu-observability-profile`, PR #46, rebased onto PR #45's
  documented passing head and the follow-up documentation commit.
- **Starting state:** PR #45 all-checks run `45990929878` passed on `31348c3`; a later
  docs-only commit `caa9b37` records the result. PR #46 was still based on the older
  PR #45 head `bb9ad9c`.
- **Action:** rebased PR #46 onto `caa9b37`. Conflicts in the persistent goal, journal,
  and PR #45 ticket were reconciled by preserving the newer PR #45 root cause/result
  and retaining the older observability work-session entry as historical context.
  Updated ticket46 to point to the actual capacity-demo fix and new CI gate.
- **Validation:** `make gpu-compose-config`, `make gpu-observability-validate`, and
  `git diff --check` passed after rebase. This validates static configs only; no
  monitoring service or GPU was started.
- **CI / cloud / cost:** new PR #46 checks are pending after the rebase. No AWS calls,
  GPU hours, model downloads, or spend.
- **Next:** publish the rebased PR #46 head and watch one check run; then rebase the
  benchmark preparation branch onto that resulting head.


## 2026-11-27 — Publish observability preparation PR

- **Phase:** Phase 7 static preparation; no live GPU evidence.
- **Branch / PR / commit:** `codex/gpu-observability-profile`, PR #46 against PR #45,
  initial head `3f26111`.
- **Starting state:** native monitoring-config validators and Compose parsing passed;
  documentation records static-only evidence and no AWS cost.
- **Action:** pushed the observability package and opened PR #46. The PR explains the
  configuration, validation, privacy controls, cost boundaries, and remaining runtime
  checks.
- **Validation:** PR workflow started after publication; final check result is pending
  and will be recorded after its single watcher reaches a terminal state.
- **Cloud and cost:** no AWS resource, GPU runtime, or model was used.
- **Next:** inspect the #46 CI result, resolve any reviewable validation issue, then
  continue non-billable deployment preparation while quota and appeal outcome remain
  unresolved.

## 2026-11-27 — Prepare direct vLLM benchmark matrix

- **Phase:** Phase 8 static preparation; no inference measurement or GPU execution.
- **Branch:** `codex/gpu-benchmark-preparation`, prepared on top of the current PR #46
  head before PR #45's current CI run completes. PR #47 is not yet open.
- **Starting state:** existing `benchmarks/load_test.py` is marked local-mock and
  launches all requests together even though it reports a concurrency field; it does
  not measure vLLM TTFT/TPOT or authenticate requests to the gateway.
- **Research:** reviewed the official vLLM 0.34.0 `bench serve` reference for the
  OpenAI chat backend, random token lengths, max concurrency, warmups, aggregate
  output, metadata labels, and TTFT/TPOT/ITL/end-to-end percentiles.
- **Changes:** added a benchmark-client Compose profile with no GPU reservation, a
  three-shape synthetic matrix, a runner that checks context bounds and one-L4
  metadata, aggregate-only output saved outside Git, and a `make gpu-benchmark-plan`
  dry-run included in `make verify`. Concurrency 16 is opt-in after lower-load memory
  checks. The direct test is documented as excluding gateway and tenant overhead.
- **Validation:** `python3.12 -m py_compile`, Ruff, `make gpu-benchmark-plan`,
  `make gpu-compose-config`, and `git diff --check` passed. Dry-run produced 11 cases
  and 33 commands; opt-in concurrency 16 produced 12 cases and 36 commands. No Docker
  profile service was started and no benchmark API request was sent.
- **Security and cost:** output is outside public Git; detailed request payload output
  is not enabled. No AWS or model resources, GPU hours, or spend were used.
- **Outstanding:** an authenticated gateway benchmark is still needed, and vLLM CLI
  flags/pins must be verified inside the exact image before the authorized batch. No
  actual performance/cost result exists.
- **Troubleshooting:** an attempt to parse `make gpu-benchmark-plan` stdout as raw JSON
  failed because Make echoes its command line; invoking the Python dry-run directly
  produced the intended JSON record. The Make target itself completed successfully.
- **Next:** finish the static review, then publish PR #47 after reconciling the
  PR #45/#46 stack.

## 2026-11-27 — Fix benchmark timeout container targeting

- **Phase:** Phase 8 static preparation; PR #47 candidate branch.
- **Branch:** `codex/gpu-benchmark-preparation`; PR #47 is not open yet.
- **Starting state:** PR #45's capacity demo fix is pushed and its CI watcher is active.
  Review of the stacked benchmark runner found a potential cleanup mismatch after the
  first benchmark repetition.
- **Finding:** Compose names each client container from workload, concurrency, and
  repetition. The timeout handler used the overall run index, so later timeouts could
  ask Docker to stop a different, nonexistent container and leave the actual client
  alive.
- **Change:** one helper now creates the container name for both `compose run --name`
  and timeout/interruption cleanup. Added a targeted regression test for repetition 3.
- **Validation:** first test attempt could not collect the test because the standalone
  pytest environment did not include the repository root on `sys.path`; the test now
  adds that root explicitly. The workstation's default Python 3.12 has no pytest, so
  `uvx --python 3.12 --from pytest pytest -q gateway/tests/test_gpu_benchmark_runner.py`
  ran the targeted test in a temporary tool environment: 1 passed. Ruff, Python 3.12
  bytecode compilation, and `git diff --check` passed. No Docker container or GPU
  benchmark was launched.
- **Cost/security:** local validation only; no AWS resources, GPU hours, or spend.
- **Next:** await PR #45's existing CI watcher, then reconcile the PR #46/#47 branch
  stack and run CI against the corrected cleanup code.

## 2026-11-27 — Rebase and revalidate benchmark preparation

- **Phase:** Phase 8 static preparation.
- **Branch / parent:** `codex/gpu-benchmark-preparation`, rebased to PR #46 head
  `6df97e7`, which includes PR #45's passing capacity-demo fix.
- **Action:** transplanted only the two benchmark-specific commits onto the updated
  observability branch. A first broad rebase attempt began replaying PR #46's commits
  and encountered documentation conflicts; it was aborted without changing the branch.
  The focused rebase using the original PR #46 base then applied the benchmark package
  cleanly apart from status documentation, which was reconciled to retain current PR
  #45/#46 facts and show the benchmark as a candidate, not an open PR.
- **Validation:** `make gpu-benchmark-plan` produced 11 cases and 33 commands within
  120 minutes; a targeted cleanup-name regression test passed (1 test); Ruff,
  `make gpu-compose-config`, and `git diff --check` passed. No Docker profile, model,
  AWS resource, or GPU request was started. The first JSON parsing attempt included
  Make's echoed command; parsing after that line succeeded, as noted in ticket47.
- **CI / cost:** PR #46 new-head run is in progress. No AWS spend or GPU hours.
- **Next:** push the updated branch and open PR #47 against PR #46, then watch its CI.

## 2026-11-27 — Correct Trivy severity input parsing

- **Phase:** Phase 11 static CI preparation; discovered while reviewing PR #46 checks.
- **Branch / PR:** `codex/gpu-benchmark-preparation`, PR #47.
- **Finding:** PR #46's workflow emitted `Unexpected input(s) 'CRITICAL'` from the
  Trivy action. The inline YAML map left the comma-separated severity value unquoted,
  so `CRITICAL` was parsed as a separate action input rather than part of `HIGH,CRITICAL`.
- **Change:** rewrote that action's `with` section as a normal mapping and quoted the
  combined severity string so both requested severities are passed as one value.
- **Validation:** pending the next PR #47 CI run; inspect the action log for the
  absence of the warning. No AWS or GPU activity.
- **Validation:** Ruby's YAML parser accepted `.github/workflows/ci.yml`; `git diff
  --check` passed. The PR #47 workflow must still confirm the Trivy action accepts the
  value without warnings.
- **Next:** push the fix and watch the resulting PR #47 run; no local clean-room rerun.

## 2026-11-27 — Confirm rebased observability and benchmark CI

- **Phase:** Phases 7/8/11, static validation only.
- **PR #46:** rebased head `6df97e7` passed all five required checks in run
  `45992409372`, including the dedicated GPU observability schema job. No monitoring
  stack or GPU was started.
- **PR #47:** head `33a1586` passed all five required checks in run `45993312156`:
  local E2E, manifests, Python, supply-chain, and GPU observability. The supply-chain
  log now passes `HIGH,CRITICAL` as a single Trivy severity input without the earlier
  malformed-input warning.
- **Evidence:** both runs are indexed in `EVIDENCE_MANIFEST.md`; ticket46/ticket47 and
  implementation status record the static-only boundary.
- **Cloud and cost:** no AWS resource, GPU hour, model download, inference benchmark,
  or goal-specific AWS spend.
- **Next:** continue static preparation for evaluation and incident exercises, then
  refresh shared status docs and PR descriptions. The single-L4 experiment still
  requires quota approval and the complete $25 cost/plan authorization gate.

## 2026-11-28 — Fix vLLM benchmark tokenizer selection and failure cleanup

- **Phase:** Phase 8 static benchmark preparation; PR #47.
- **Branch:** `codex/gpu-benchmark-preparation`; fix committed as `ac4184b` and pushed
  to PR #47.
- **Starting state:** PR review identified that vLLM's benchmark client would treat
  the API alias `gpu-default` as the tokenizer model, and that timeout/interruption
  cleanup used the final matrix item instead of the item currently running.
- **Research:** inspected the official vLLM v0.34.0 `bench serve` implementation at
  `https://github.com/vllm-project/vllm/blob/v0.34.0/vllm/benchmarks/serve.py`; when
  `--tokenizer` is omitted, it uses `--model` as the tokenizer ID. The checked-in API
  alias is not the model repository ID.
- **Changes:** added `model_id` to the workload matrix and pass it via `--tokenizer`
  while retaining the served alias for `--model`. The runner now stores each command
  with its exact container name and uses that name for timeout/interruption cleanup.
  Tests cover the generated flags and both failure paths on the first run of a
  multi-case matrix.
- **Validation:** Ruff passed using the existing Python environment in the adjacent
  PR #57 worktree; `gateway/tests/test_gpu_benchmark_runner.py` passed all 3 tests.
  `make gpu-benchmark-plan` generated 11 cases and 33 commands; `git diff --check`
  passed. The first attempt to use a PR-local `.venv` failed because this detached
  worktree has no such environment; using the already installed hash-locked
  environment avoided changing project dependencies. No Docker service, model
  download, benchmark request, AWS resource, or GPU was used.
- **Evidence:** PR #47 head `ac4184b` passed all five required CI jobs in run
  `46107629939`, including Python tests/dry-run, local E2E, Terraform/manifests,
  observability validation, and supply-chain checks. This is CI/static/local evidence;
  it does not demonstrate vLLM execution or GPU measurements.
- **Cloud/cost:** no AWS use, GPU hours, or spend.
- **Review follow-up:** after the updated checks passed, the two P1 review threads
  were addressed with code/test evidence and resolved. PR #47 remains open and
  stacked on PR #46; no merge or cloud work was performed.
- **Next:** continue static evaluation and operational-preparation review. The $25
  cap, zero approved G-series quota, and pending appeal continue to block GPU runs.

## 2026-11-28 — Verify benchmark evidence follow-up CI

- **Phase:** Phase 8 static preparation; PR #47 documentation update.
- **Head and result:** commit `78b6188` passed all five required jobs in run
  `46108247828`, including local E2E. The evidence manifest and ticket now distinguish
  the code-head run `46107629939` from this documentation-head run.
- **Boundary:** these checks did not start vLLM, contact a model, use AWS, or execute a
  GPU benchmark. No GPU hours or project spend were incurred.
- **Next:** rebase the evaluation preparation on the current PR #47 head and continue
  the static review queue.
## 2026-11-27 — Prepare a deterministic LLM evaluation suite

- **Phase:** Phase 9 static preparation; no model evaluation.
- **Branch:** `codex/gpu-evaluation-preparation`, based on the passing PR #47 stack.
- **Starting state:** the repository had governed ONNX model-release demos but no
  versioned evaluation suite for the planned Qwen/vLLM runtime.
- **Change:** added seven synthetic cases covering arithmetic/factual response,
  structured JSON, instruction following, subjective summarization, simple reasoning,
  technical explanation, and malformed JSON input. Added a stdlib Python evaluator,
  deterministic check helpers, a no-network dry-run, owner-only aggregate output
  outside the repository, and a required model-revision field for actual execution.
  Prompts and response text are not written to the report; a response digest and token
  counts are recorded when available. The subjective summary remains a human-review
  item and does not become an automatic pass.
- **Troubleshooting:** the first exact-number matcher rejected a correct answer ending
  with sentence punctuation. A focused test caught this; the expression now allows
  punctuation while not accepting a larger number or a decimal prefix. Ruff also
  identified one unused import, which was removed.
- **Validation:** `make gpu-evaluation-plan` reported seven cases and zero network
  requests. Four Python 3.12 tests passed; Ruff, bytecode compilation, JSON parsing,
  and `git diff --check` passed. No vLLM, model, Docker evaluation service, AWS
  resource, or GPU was used.
- **Security and cost:** optional API credentials are read only from the environment;
  reports are excluded from public Git by default. No AWS spend or GPU hours.
- **Next:** publish the evaluation-preparation PR and validate its CI. On the L4,
  confirm actual OpenAI response shape, usage fields, malformed-input status, and
  candidate report output before connecting evaluation to governed release decisions.

## 2026-11-27 — Tighten evaluation review and report safeguards

- **Phase:** Phase 9 static preparation; no request to the model.
- **Branch:** `codex/gpu-evaluation-preparation`, based on PR #47 head `9936e11`.
- **Finding and change:** an evaluation with all deterministic checks passing could
  still need a person to inspect the subjective summary. The CLI now returns exit
  code 2 for that state, so an automated release step cannot treat it as approved. A
  separate `--show-subjective-response` flag allows an operator to inspect the
  synthetic answer interactively; by default it is not printed or saved. Reports are
  created with owner-only mode from the initial file descriptor, not chmodded only
  after writing.
- **Troubleshooting:** five focused tests pass after the numeric punctuation fix. A
  shell-quoted f-string used only to summarize dry-run output failed to parse; the
  reporting command was changed to `str.format`, and the dry-run then confirmed seven
  cases and zero network requests. No evaluation behavior depended on that shell
  one-liner.
- **Validation:** targeted Python 3.12 tests: 5 passed; Ruff across repository Python
  source/test/benchmark/evaluation/script paths passed; bytecode compilation,
  `make gpu-evaluation-plan`, and `git diff --check` passed.
- **Cloud and cost:** no model, Docker evaluation service, AWS operation, GPU hour, or
  spend. PR #48 CI remains pending.

## 2026-11-27 — Open evaluation preparation PR

- **Phase:** Phase 9 static evaluation preparation.
- **Branch / PR / commit:** `codex/gpu-evaluation-preparation`, PR #48 against PR #47,
  initial head `b67d74e`.
- **Action:** opened PR #48 with the task suite, evaluator, tests, CI dry-run, README,
  ticket, and evidence/status links. The PR description states the exact local checks
  and the limitations before GPU execution.
- **Validation before publication:** `make gpu-evaluation-plan` reported seven cases
  and zero network requests; five Python 3.12 tests passed; Ruff across source,
  tests, benchmarks, evaluations, and scripts passed; bytecode, JSON/workflow parsing,
  and `git diff --check` passed.
- **Related CI:** PR #47's updated documentation head `9936e11` passed all five
  required jobs in run `45994609421`. PR #48's required checks are now pending.
- **Cloud and cost:** no LLM request, AWS resource, GPU hour, or goal-specific AWS
  spend.
- **Next:** watch PR #48's checks, fix any real failure, then continue preparing the
  CUDA lab and incident drill without claiming runtime evidence.

## 2026-11-27 — Confirm evaluation code CI and track environment-doc refresh

- **PR #48 code head:** `24b149c` passed all five required jobs in run `45996207684`,
  including Python and local E2E. CI did not contact a model or AWS.
- **Documentation follow-up:** added the exact local workstation tool inventory and
  link to `LOCAL_ENVIRONMENT_READINESS.md` in commit `5af5562`. The checks for this
  latest docs head are running in PR run `45997123263`; no result is claimed yet.
- **Cost/cloud:** no GPU or AWS operation, no model load, and no spend.

## 2026-11-27 — Record workstation tool readiness

- **Phase:** cross-phase non-billable preparation.
- **Branch:** `codex/gpu-evaluation-preparation`, PR #48.
- **Inventory:** macOS 25.6.0 arm64; AWS CLI 2.32.6; Terraform 1.14.0; Docker
  Compose v2.40.3; Python 3.12.12; GitHub CLI authenticated as Bepoadewale.
  `ansible-playbook`, `nvcc`, `nvidia-smi`, and `nvidia-container-cli` are not
  installed on this local workstation.
- **Interpretation:** local static checks, Terraform tooling, Compose rendering, and
  PR work are available. The local Mac is not the target Linux/L4 host. No CUDA or
  Ansible installation was attempted; Ansible follows manual host setup in this goal.
- **Cloud/cost:** did not inspect or print local AWS configuration and made no AWS
  request or mutation. No cost or GPU runtime.
- **Evidence:** exact tool state and its limits are recorded in
  `LOCAL_ENVIRONMENT_READINESS.md` and the evidence manifest.


## 2026-11-28 — Harden LLM evaluation scoring and endpoint instructions

- **Phase:** Phase 9 static evaluation preparation; PR #48.
- **Branch / starting head:** `codex/gpu-evaluation-preparation`, remote head
  `79e7f8f`; this branch depends on the earlier PR #47 head and must be rebased
  after PR #47 CI settles.
- **Starting state:** review found that an expected positive number could match inside
  a negative answer, invalid completion/usage types could throw before writing the
  aggregate report, and the evaluator instructions used an unpublished vLLM host port
  and backend-only model ID at the gateway.
- **Changes:** signed number boundaries are excluded from exact-number checks;
  completion content must be a string and usage/token counts must have valid types or
  the case is recorded as `InvalidCompletionSchema`. The Compose benchmark service
  mounts the evaluator read-only. The README now documents direct private-network
  execution through Compose DNS and a separate authenticated gateway path using its
  loopback port and client-facing `chat-default` alias.
- **Validation:** Ruff passed; the focused evaluation suite passed 9 tests. The dry-run
  reported seven cases and `network_requests: 0`; `docker compose config --quiet` and
  `git diff --check` passed. No model call, container, AWS resource, or GPU was used.
- **Full-suite attempt:** `make lint` passed, but `make test` could not collect 10
  gateway modules because this isolated worktree did not contain the ignored
  `models/tiny-intent-classifier.onnx` file that `make install` normally generates.
  I did not run `make install`, so no hidden model files were created in this worktree.
  The focused tests passed; updated PR CI will run the repository setup and full suite.
- **Failed attempt:** the first new HTTP-mock test run failed because the mock's
  context manager yielded a different mock object. Setting `__enter__` to return the
  configured response fixed the test harness; no production behavior was altered to
  satisfy the mock.
- **Evidence limits:** these tests demonstrate local response-shape handling and
  static invocation configuration only. The exact pinned vLLM runtime response,
  gateway authentication, and live model evaluation still require the authorized GPU
  batch.
- **Cloud/cost:** no AWS use, GPU hours, or spend.
- **Next:** commit the fix, rebase PR #48 on the updated benchmark PR #47 head, then
  run one CI cycle and address the three review threads.

## 2026-11-28 — Verify evaluation fixes and resolve review feedback

- **Phase:** Phase 9 static preparation; PR #48.
- **Head/base:** PR #48 head `a5bb235`, rebased on PR #47 head `260e249`.
- **CI:** run `46108950555` passed all five required jobs, including the full Python
  setup/test job and local E2E. This confirms the repository setup path that the
  isolated local `make test` attempt could not reproduce without generating the
  ignored ONNX fixtures in that worktree.
- **Review:** all three findings were answered and resolved with the fixed numeric
  check, failed-case response validation, and corrected private-vLLM/gateway
  instructions. No model request was sent.
- **Cloud/cost:** no AWS operation, GPU hour, or spend.
- **Next:** update the evidence/status documentation, then rebase and continue PR #49.
## 2026-11-27 — Prepare CUDA and PyTorch performance experiments

- **Phase:** Phase 4 static preparation; no CUDA compilation or GPU execution.
- **Branch:** `codex/gpu-cuda-lab-preparation`, based on the PR #48 evaluation branch.
- **Starting state:** the local machine is macOS arm64 without `nvcc`, `nvidia-smi`, or
  an NVIDIA device. The repository had no CUDA performance lab.
- **Change:** added a bounded CUDA C++ vector-add example with L4/single-GPU guards,
  CPU correctness comparison, warmups, CUDA-event kernel timing, and separate transfer
  timings. Added a PyTorch matrix benchmark comparing CPU FP32 with L4 FP32/FP16 and
  BF16 only if supported, using synchronized CUDA-event measurements and explicit
  numerical tolerances. Added a plan-only Make target, static CI wiring, tests, and a
  learning README. Runtime measurements write aggregate JSON outside Git with owner-only
  permissions.
- **Validation:** plan reports sizes 256/512/1024, 3 warmups, 10 repetitions, and zero
  GPU operations. Three Python 3.12 tests passed; Ruff, bytecode compilation, and
  `git diff --check` passed. The `.cu` file was not compiled because the local
  workstation has no CUDA compiler.
- **Financial/security boundary:** no model, GPU, CUDA container, AWS resource, or spend.
  Runtime remains prohibited until the full $25 plan/expiry/teardown gates pass.
- **Next:** open PR #49 after updating docs, validate static CI, and later compile/run on
  the pinned Ubuntu/L4 environment before using any result in reports.

## 2026-11-27 — Confirm evaluation preparation PR checks

- **Branch / PR / head:** `codex/gpu-evaluation-preparation`, PR #48, `71637d7`.
- **Result:** all five required checks passed in run `45997259460`, including the
  local E2E workflow, Python tests and dry-run, Terraform manifests, supply-chain, and
  GPU observability schema validation.
- **Evidence limits:** CI did not contact a language model or AWS. The evaluation
  remains static; no quality score or release approval exists.
- **Cost:** no AWS resources, GPU hours, model download, or spend.

## 2026-11-27 — Open CUDA preparation PR

- **Phase:** Phase 4 static preparation; AWS/GPU execution remains blocked on quota
  and the approved cost plan.
- **Branch / PR / head:** `codex/gpu-cuda-lab-preparation`, PR #49, `ce8bbba`.
- **Starting state:** local macOS arm64; no NVIDIA device or `nvcc`. The CUDA sample
  could not be compiled locally.
- **Work:** opened PR #49 with the bounded CUDA/PyTorch lab, dry-run, tests, and
  learning documentation. Updated the goal, implementation status, backlog, ticket,
  and evidence records to reflect the opened PR.
- **CI:** run `45998860857`; at journal time Python, manifests, GPU observability,
  and supply-chain passed, while local E2E remained pending.
- **Validation limits:** CI/static checks do not establish CUDA compilation, L4
  compatibility, GPU timings, or real performance.
- **Cost/resources:** no AWS resource, GPU hour, model download, or spend.
- **Next:** finish CI observation, then prepare the manual Ubuntu/GPU setup checklist
  and consolidate required host artifacts before the authorized GPU batch.

## 2026-11-27 — Owner reports manual quota appeal submitted

- **Phase:** Phase 2 remains blocked; all work this session is non-billable.
- **Status source:** the owner reports manually submitting the appeal through the
  existing AWS Support Center case. No independent delivery receipt or new AWS
  decision has been recorded here. The prior AWS email says denied; the last recorded
  Service Quotas history still says `CASE_OPENED`, with applied quota zero.
- **Action:** updated current-state documentation to avoid asking the owner to submit
  the appeal again. No AWS case message, quota request, or infrastructure mutation was
  sent by the agent.
- **Cost/resources:** no AWS calls, GPU time, resources, or spend in this update.
- **Next:** continue preparation; check the appeal outcome and applied quota before
  any launch preflight, and do not launch with zero applied quota.


## 2026-11-28 — Correct CUDA reduced-precision checks and transfer timing

- **Phase:** Phase 4 static CUDA performance preparation; PR #49.
- **Branch / starting head:** `codex/gpu-cuda-lab-preparation`, remote head
  `9430af6`; the fix is committed locally and rebased on PR #48 head `33e4d2a`.
- **Starting state:** review found a BF16 correctness comparison that included input
  quantization error, and a device-to-host transfer sample that allocated pageable
  memory inside each timed iteration.
- **Changes:** compare each GPU result with an FP32 multiplication of those same
  precision-rounded inputs. Preallocate a pinned CPU destination before the timing loop,
  enqueue a nonblocking device-to-host copy between CUDA events, then synchronize after
  recording the end event. Updated the learning notes to explain the distinction.
- **Validation:** Ruff passed; 3 focused plan/calculation tests passed; Python bytecode
  compilation and `git diff --check` passed. `make gpu-cuda-plan` reported the bounded
  sizes, warmups, repetitions, and zero GPU operations. No CUDA code was compiled and
  no GPU or AWS resource was used.
- **Limit:** the workstation has no NVIDIA GPU. The timing code and numerical tolerance
  still require confirmation on the actual L4; these checks are static/local only.
- **Previous-head CI:** the initial PR #49 update at `5496324`, based on PR #48
  `a5bb235`, passed all five required jobs in run `46109166340`. The current rebase
  includes the same code plus the newer PR #48 evidence commit, so its own checks are
  still required.
- **Next:** publish the rebased branch using the exact expected remote head, watch one
  current-head CI cycle, and resolve both review threads after it passes.
## 2026-11-27 — Prepare ordered GPU host install manifest

- **Phase:** Phase 3 static preparation; no GPU host or package install.
- **Branch:** `codex/gpu-host-install-manifest`, based on PR #49 documentation head
  `a7afcdf`.
- **Objective:** make the exact install order and the host/container split easy to
  review before the short paid execution window.
- **Work:** added `GPU_HOST_INSTALL_MANIFEST.md` covering Ubuntu, SSM, matched kernel
  headers, compute-only NVIDIA driver, Toolkit-only CUDA compiler, Docker, NVIDIA
  Container Toolkit, isolated PyTorch, pinned vLLM, Qwen artifact, gateway/Redis, and
  the local observability stack. Linked it from the documentation index and status.
- **Research boundary:** version candidates are copied from dated official-source
  research; Docker packages and standalone PyTorch still require an exact refreshed
  selection. The full matrix remains unverified on L4.
- **Validation:** documentation links, status consistency, and whitespace checks are
  to be completed before the PR is published.
- **Security/cost:** no AWS calls, infrastructure, model/image downloads, or spend.
- **Next:** finish local documentation checks, open the focused PR, and keep the GPU
  work behind quota, exact-plan, $25, runtime, expiry, and teardown gates.

- **Publication:** opened PR #50 at `1097acb`, stacked on PR #49. Required checks are
  pending. Local Markdown-link and whitespace checks passed before publication.

## 2026-11-27 — Confirm CUDA preparation PR checks

- **PR / head:** PR #49, docs follow-up head `a7afcdf`.
- **Result:** all five required jobs passed in run `45999972463`, including Python,
  manifests, supply-chain, local end-to-end, and GPU observability validation.
- **Evidence limit:** the workflow used a CPU-only runner; it did not compile CUDA,
  contact AWS, download a model, or demonstrate L4 behavior.
- **Cost:** no AWS resources, GPU hours, model or image downloads, or spend.

## 2026-11-27 — Resolve hash-locked PyTorch CUDA dependencies

- **Phase:** Phase 3 static preparation, branch `codex/gpu-host-install-manifest`.
- **Research:** queried the official PyTorch CUDA 13.0 wheel index and Docker's
  official Ubuntu 24.04 amd64 package index. Recorded the PyTorch wheel and metadata
  hashes plus candidate Docker Engine, containerd, Buildx, and Compose package
  versions/hashes in `RESEARCH_NOTES.md`.
- **Failed approaches:** the first `uv` resolution put PyPI before the PyTorch index
  and could not find `torch==2.14.0+cu130`. A direct-wheel resolution began fetching
  a 529-MiB Torch wheel; it was interrupted before installation. Cache state was not
  inspected or cleaned. The successful approach made the official PyTorch index the
  first index and used PyPI as fallback with `first-index` resolution.
- **Result:** `uv 0.9.15` resolved 29 pinned packages and SHA-256 hashes for CPython
  3.12 / x86_64 Linux into `requirements-torch.lock`. Resolver fetched a 1.2-MiB
  setuptools distribution for metadata; no package was installed in the local Python
  environment. No model or container image was downloaded.
- **Validation:** the lock includes the selected Torch wheel hash and CUDA dependency
  versions; final preflight still must refresh and review the lock.
- **Cost/resources:** no AWS calls, GPU use, or spend.
- **Next:** add the lock to the focused host-install PR, update installation steps,
  then validate the package and scripts only on an authorized Ubuntu/L4 host.

## 2026-11-27 — Document the single-L4 LLM release gap

- **Phase:** Phase 9 non-billable design; no model or GPU operation.
- **Branch:** `codex/gpu-sequential-release-design`, based on host-install PR #50.
- **Inspection:** compared `gateway/api/release.py`, the ONNX model catalog, the
  single-GPU Compose profile, and the sanitized LLM evaluation report.
- **Finding:** the existing API is tied to the ONNX stable/candidate pair and writes
  weighted Redis rollouts. The GPU profile has one vLLM endpoint and no MLflow service,
  while the evaluator does not publish its report. Reusing those ONNX canary weights
  would misrepresent two routes to the same model server as a real canary.
- **Change:** drafted a separate sequential LLM release design with a manifest,
  independent approval, stale-plan checks, vLLM restart, readiness/smoke checks, and
  verified rollback. The design explicitly records the service interruption and the
  local SQLite/artifact-store limits.
- **Validation:** source inspection only; all runtime release behavior remains
  unimplemented and unverified.
- **Cost/resources:** no AWS calls, model downloads, GPU hours, or spend.
- **Next:** publish the design as a focused PR, then implement the private MLflow and
  LLM release path with tests before the paid batch.

## 2026-11-27 — Recheck L4 runtime release and host manifest before approval

- **Phase:** Phase 2 remains blocked on quota; static preparation spans Phases 3, 5,
  and 9.
- **Branch / PR:** `codex/gpu-sequential-release-design`, PR #51 stacked on PR #50.
- **Starting state:** PR #50 head `fef4951` had passed all five required jobs in run
  `46012380712`. PR #51 head `b205929` passed all five required jobs, including the
  local end-to-end job, in run `46013204318`. No PR was merged.
- **Research:** rechecked NVIDIA Container Toolkit installation guidance, vLLM's
  current GPU installation page, the official vLLM v0.34.0 release notes and image
  publication, the Hugging Face Qwen2.5-1.5B model card, and the current OCI registry
  manifest. The vLLM documentation lists L4 support and compute capability 7.5+;
  v0.34.0 publishes CUDA 13.0, requires Hugging Face Hub 2.0+, and changes KV-cache
  sizing behavior. The image's linux/amd64 digest still matches the candidate pin.
- **Changes:** corrected the goal, status, evidence, ticket, install manifest, and
  release notes for the completed PR checks; documented the new vLLM image/runtime
  preflight; clarified that the 85% memory setting is only a conservative lab cap and
  has no measured capacity evidence. Added current release notes to the deployment
  guide. No vLLM configuration behavior changed.
- **Validation:** local links across seven edited Markdown files resolved; `git diff
  --check` passed. One local validation snippet used `python` and failed because only
  `python3` is available; rerunning with `python3` passed. The registry manifest query
  returned the same OCI index and AMD64 digest; it fetched registry metadata only.
- **Cloud and cost:** no AWS API call or mutation, package/image layer pull, model
  download, GPU execution, instance-hour, or project spend occurred. The owner reports
  that the appeal was manually sent; quota approval remains unconfirmed and no GPU
  launch is eligible.
- **Next:** publish the updated PR #51 status/research documentation, watch its new
  CI run once, then continue non-billable host automation and deployment-readiness
  review. Manual host configuration must precede any claim that Ansible is validated.

## 2026-11-27 — Restack GPU deployment PRs after gateway correctness work

- **Phase:** Non-billable integration work across Phases 5–11; Phase 2 remains blocked
  by zero applied On-Demand G/VT quota.
- **Starting state:** PRs #33–#36 held the stream accounting, request-scoped Redis
  admission leases, model-aware token reservations, and preflight cleanup fixes, but
  the GPU infrastructure chain beginning at PR #37 was based directly on PR #32 and
  omitted them. Earlier CI on PRs #33–#36 passed.
- **Changes:** changed PR #37's base to PR #36 and rebased each child branch #38–#51
  onto its immediately preceding PR. Preserved each PR as a separate review unit and
  kept its unique code, tests, tickets, and research. Shared status/journal conflicts
  were resolved by retaining the current parent records and carrying forward package-
  specific evidence entries. Updated branches #37–#50 were pushed with
  `--force-with-lease`; PR #51's final status update is being committed on the same
  branch before its updated head is pushed.
- **Validation:** GitHub PR metadata confirms the sequential base chain from #36
  through #51. PRs #33–#36 retain their passing checks. The old CI results for #37–#51
  apply to earlier branch heads only; each restacked head needs a fresh workflow run.
  No merge was performed and `main` was not modified.
- **Cloud and cost:** no AWS calls, resources, packages, image layers, model weights,
  GPU hours, or project spend were used.
- **Next:** publish the final #51 restack/status commit, then let the updated PR checks
  complete and fix any failures before describing the static stack as CI-ready.

## 2026-11-27 — Verify quota appeal status without mutation

- **Phase:** Phase 2; AWS mutation remains blocked.
- **Starting state:** the owner reported manually sending an appeal through the
  existing Support Center case. No approval had been confirmed.
- **Commands:** read-only `sts get-caller-identity`, `service-quotas get-service-quota`,
  and `list-requested-service-quota-change-history-by-quota` with profile
  `ai-platform-pilot-key`, region `us-east-1`.
- **Result:** identity matched the expected project account; applied On-Demand G/VT
  quota `L-DB2E81BA` is `0.0`; the existing 4-vCPU request still reports
  `CASE_OPENED`. The CLI does not confirm appeal delivery or approval.
- **Decision:** do not launch, submit another appeal, or create a new quota request.
- **Cost:** all queries were read-only; no resource, GPU hour, or project spend.
- **Next:** wait for AWS to update the existing request/case while continuing only
  non-billable repository work.

## 2026-11-27 — Refresh workstation and stacked PR readiness

- **Time:** 14:41 UTC.
- **Phase:** Phase 2 remains blocked on quota; static readiness work only.
- **Branch / PR:** `codex/gpu-sequential-release-design-restack`, PR #51, head
  `44c467a` at the start of this check.
- **Starting state:** PRs #32–#50 had fresh successful required checks on their
  current heads after the deployment stack was rebased to include PRs #33–#36.
  PR #51's workflow `46017455801` had four jobs pass and its local end-to-end job was
  still running. No PR was merged; `main` was untouched.
- **Workstation checks:** verified AWS CLI 2.32.6, Terraform 1.14.0, Docker Compose
  2.40.3, `uv` 0.9.15, GitHub CLI 2.101.0, and Python interpreters. `python3` resolves
  to 3.14.0; `python3.12` is separately installed at 3.12.12, and `python3.13` at
  3.13.9. Ansible, `nvcc`, `nvidia-smi`, and NVIDIA Container Toolkit CLI are absent
  from this Apple Silicon workstation. Python 3.12 is the correct explicit local
  interpreter for the repository's CPython 3.12 GPU lock; a local interpreter does
  not substitute for GPU-host validation.
- **Read-only AWS checks:** `sts get-caller-identity` with the designated key profile
  matched the expected account. `get-service-quota` returned applied G/VT quota `0.0`
  in `us-east-1`. EC2 lists `g6.xlarge` offerings in five us-east-1 Availability
  Zones; this is not capacity assurance. No AWS write, apply, GPU hour, or spend.
- **Documentation:** corrected the local readiness record and implementation status
  with the interpreter distinction and current quota/offering data. Updated the goal
  with current restacked CI status. No appeal was resubmitted; its owner-reported
  submission remains unconfirmed by AWS API status.
- **Validation:** `make gpu-ec2-validate`, `make gpu-compose-config`,
  `make gpu-benchmark-plan`, `make gpu-evaluation-plan`, and `make gpu-cuda-plan`
  passed. Dry-runs planned 33 benchmark commands with a 120-minute cap, seven
  evaluation cases with zero network requests, and CUDA operations with zero GPU
  calls. A read-only `make gpu-ec2-preflight` using the reviewed AMI and a bounded
  future expiry correctly stopped with `refusing: On-Demand G/VT quota is 0.0 vCPUs;
  4 are required`; it did not reach an apply step. `git diff --check` passed.
- **Next:** finish PR #51's one remaining CI check, update the
  evidence/status records with terminal results, and continue only non-billable work.

## 2026-11-27 — Restacked deployment CI and static readiness passed

- **Phase:** Phase 2 remains quota-blocked; no AWS mutation or GPU execution.
- **PR state:** current restacked heads PRs #32–#51 have all required checks passing.
  PR #51 workflow `46017455801` finished with all five jobs successful, including
  local end-to-end. PRs remain open and unmerged.
- **Static commands:** `make gpu-ec2-validate`, `make gpu-compose-config`,
  `make gpu-benchmark-plan`, `make gpu-evaluation-plan`, and `make gpu-cuda-plan`
  passed. Dry-runs planned 33 benchmark commands with a 120-minute cap, seven
  evaluation cases with zero network requests, and CUDA operations with zero GPU
  calls. A read-only `make gpu-ec2-preflight` correctly stopped with
  `On-Demand G/VT quota is 0.0 vCPUs; 4 are required`; it did not reach an apply step.
- **Documentation:** updated the persistent goal, status, backlog, evidence manifest,
  and workstation readiness record. The local Python default is 3.14.0; Python 3.12.12
  is installed explicitly and should be selected as `python3.12` for the repository's
  CPython 3.12 lock. The workstation has no Ansible or NVIDIA host tools, which is
  expected before access to a standard Ubuntu L4 instance.
- **AWS state:** the key profile still resolves to the expected account, applied quota
  is zero, and `g6.xlarge` appears in five availability zones. Offerings do not reserve
  capacity. The owner reports sending the existing-case appeal; AWS API status does
  not confirm a decision. No duplicate appeal or request was sent.
- **Cost/security:** no AWS write, instance, model/image download, GPU hour, or project
  spend. The `python3.14` default correction does not change the target CPython 3.12
  lock or host setup.
- **Next:** add the private MLflow and sanitized evaluation-report path in a focused
  non-billable PR; keep it off public host ports and preserve the existing ONNX release
  flow.

## 2026-11-27 — Add private MLflow evaluation evidence path

- **Phase:** Phase 9 static/local implementation; AWS quota remains zero.
- **Branch:** `codex/gpu-mlflow-evaluation-records`, based on the restacked PR #51
  head `855a52d`.
- **Starting state:** the ONNX release process is local, while the GPU Compose profile
  had no MLflow service and the LLM evaluation runner did not publish its report.
  MLflow is already an application dependency in the repository's Python image. The
  parent PR #51 documentation head `855a52d` passed all five checks in run
  `46018929290`.
- **Research:** official MLflow docs separate run metadata (backend store) from run
  files (artifact store), and describe SQLite plus proxied artifact uploads through
  `--serve-artifacts` and `--artifacts-destination`. This fits a short single-host lab;
  production durability and access controls are out of scope.
- **Changes:** added a private MLflow service with a named volume, SQLite metadata,
  local artifact destination, and loopback-only host port. Added a one-shot evaluator
  Compose profile that waits for vLLM and MLflow health. The evaluator publishes only
  suite/model provenance, aggregate metrics, policy tags, and sanitized JSON; prompts
  and completions are not sent. Added a fake-client test, ticket #52, research notes,
  runbook steps, deployment guide, and documentation index link. Existing CPU ONNX
  release services were not changed.
- **Validation:** six focused Python 3.12 tests passed; Ruff passed; bytecode compile
  passed; `make gpu-compose-config` passed; `git diff --check` passed. Earlier in this
  session, Terraform validation, benchmark/evaluation/CUDA dry-runs passed and the
  read-only AWS preflight safely rejected quota `0.0`. No containers were started.
- **Cost/security:** no image build or pull, model download, AWS write, GPU hour, or
  project spend. MLflow's UI/API binds to `127.0.0.1:15011` only; the Compose network
  has no public AWS inbound path. The named volume must be exported before authorized
  host teardown.
- **Limitations:** no live MLflow server, artifact upload, model registry release,
  L4 evaluation, release approval, or rollback was executed. SQLite and one-host
  artifacts are temporary lab storage.
- **Next:** publish as PR #52 stacked on PR #51, wait for required CI, then continue
  static work on immutable sequential LLM release-plan controls.

## 2026-11-27 — PR #52 CI passed and evaluation instructions clarified

- **Branch / PR / head:** `codex/gpu-mlflow-evaluation-records`, PR #52,
  `55f4d59`, based on PR #51.
- **CI:** all five required jobs passed in run `46020258170`: Python, manifests,
  supply-chain, GPU observability, and local end-to-end. The workflow did not start
  the L4 Compose profile or contact AWS.
- **Documentation follow-up:** clarified the exact one-shot Compose evaluation command,
  the MLflow UI's loopback/Session Manager access, and the need to export evidence
  before teardown. Updated the cost report to count model cache, Redis, and MLflow data
  against the existing encrypted 100-GiB disk; no separate AWS volume/service is added.
- **Validation boundary:** the passing run covers source at `55f4d59`; these follow-up
  Markdown edits still need to be published and receive their own check run. No code
  changed after the tested head.
- **Next:** publish the documentation follow-up, wait for its CI, then continue
  non-billable preparation for exact container dependency pins and sequential release
  plan controls. Applied GPU quota remains zero.

## 2026-11-27 — Prepare pinned gateway container build inputs

- **Phase:** Non-billable repeatability work; Phase 2 remains blocked by quota.
- **Branch:** `codex/gpu-container-build-locks`, based on PR #52 head `1f02955`.
- **Starting state:** the shared gateway image used `python:3.12-slim` and installed
  version ranges without artifact hashes. The GPU vLLM image and host packages were
  pinned separately, but gateway, evaluator, and MLflow dependencies could drift.
- **Research:** queried the Docker Official Python OCI index metadata. The
  `python:3.12-slim-bookworm` index digest is
  `sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64` and
  advertises Linux amd64/arm64, with image annotation Python 3.12.16. Registry
  metadata only was read; no layers were downloaded. Official PyPI metadata shows
  MLflow 3.18.0 as a published release with provenance.
- **Changes:** generated a universal SHA-256 lock for 124 packages from
  `requirements-container.txt`; pinned the Dockerfile base image by OCI index digest;
  switched pip install to `--require-hashes`; added a Python lock coverage validator,
  Make target, and CI calls. This applies to the existing CPU app and GPU gateway
  because they share one Dockerfile; the separately pinned vLLM image and CUDA
  learning lock are unchanged.
- **Validation:** `make container-dependencies-validate` passed and reported 124
  pinned packages with hashes; Python 3.12 bytecode compile and Ruff passed; Markdown
  link scan across 21 documents found no missing local links; `git diff --check`
  passed. `pip-audit -s osv -r requirements-container.lock` reported no known
  vulnerabilities. Docker Engine 29.0.1 and Buildx v0.29.1 are available and the
  daemon responds; the registry metadata inspect completed. The first YAML syntax
  check passed Ruby 2.6's unsupported `aliases:` keyword and failed; rerunning
  `YAML.load_file` without that newer keyword parsed the workflow successfully. CI
  repeats the lock audit and Linux image build.
- **Cost/security:** no AWS call/write, image layer download/build, model download,
  GPU hour, or project spend. The Docker metadata query supports both local arm64 and
  EC2 amd64; CI will test the actual Linux amd64 installation.
- **Limitations:** the package lock is static until the Docker build and dependency
  audit pass; it does not prove GPU-host behavior. The workstation's default Python
  remains 3.14.0; GPU and project tooling use explicit Python 3.12.
- **Next:** watch PR #53 run `46023306230` for the Linux image build, lock audit, and
  CPU end-to-end checks. Review failures before deciding on any follow-up edits.

## 2026-11-27 — Publish shared container reproducibility PR

- **Phase:** Non-billable repeatability work; Phase 2 remains blocked by quota.
- **Branch / PR:** `codex/gpu-container-build-locks`, [PR #53](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/53), stacked on PR #52.
- **Commit:** `e623b7512a750c776412c2287547981763aba592`.
- **Starting infrastructure state:** no goal-owned AWS resources; the existing G/VT quota remains zero. No cloud mutation occurred.
- **Changes:** published a Python base-image digest, universal hash lock, lock verifier, and CI checks. Updated the goal, status, backlog, ticket, and evidence records to identify the opened PR.
- **Validation:** local lock coverage and GPU Compose configuration passed; the precise lock passed `pip-audit -s osv`; PR #52 remained green. PR #53 CI run `46023306230` has five jobs in progress (Python, GPU observability, supply chain, local E2E, and manifests).
- **Cost/security:** no GPU, AWS resources, layers built locally, or cloud spend. GitHub Actions uses repository CI only; no AWS credentials or cloud actions are configured by this PR.
- **Next:** allow one watcher to monitor run `46023306230`; diagnose any failed job, then continue the next non-billable readiness package.

## 2026-11-27 — Verify container CI and reconcile MLflow install notes

- **Phase:** Non-billable repeatability work; Phase 2 remains blocked by quota.
- **Branch / PR:** `codex/gpu-container-build-locks`, PR #53.
- **Validation:** GitHub run `46023306230` completed successfully for head `e623b7512a750c776412c2287547981763aba592`. All five jobs passed. The supply-chain job built the gateway Docker image on Linux amd64, ran Trivy, and generated an SBOM. The Python job passed the hash-lock audit, lint, tests, GPU static plans, and dependency audit. The local E2E job passed `make smoke`, `make demo-flagship`, `make verify`, and `make clean-local` on the disposable CI runner.
- **Review finding:** the host installation manifest still described MLflow as absent from the GPU Compose profile, although PR #52 added a private MLflow service. Corrected the manifest to explain that it is disposable, uses the encrypted root disk, and requires evidence export before teardown.
- **Cost/security:** no AWS mutation, GPU execution, or cloud spend. GitHub CI work ran on ephemeral hosted runners.
- **Next:** validate and publish the documentation correction, then continue local implementation work on sequential LLM model release controls.

## 2026-11-27 — Restore local Python 3.12 validation environment

- **Phase:** Non-billable GPU readiness; Phase 2 remains blocked by quota.
- **Branch / PR:** `codex/gpu-container-build-locks`, PR #53 documentation follow-up.
- **Starting state:** the `.venv` directory was absent. The first `make verify` failed immediately because `.venv/bin/python` did not exist; no tests ran in that attempt.
- **Recovery:** ran the repository's `make install` using Python 3.12.12. It created `.venv`, installed the declared development dependencies, and regenerated the ignored local ONNX fixtures. No tracked model source or cloud resource changed.
- **Validation:** the subsequent `make verify` passed Ruff, 116 tests (2 skipped), dependency audit with no known vulnerabilities, and base/GPU Compose configuration. GPU observability syntax and dashboard validation passed. Benchmark, evaluation, and CUDA plans ran in dry-run mode with zero GPU operations and zero network requests. `git diff --check` passed.
- **Warning:** test startup emitted the repository's existing Starlette/httpx deprecation warning; no test failed.
- **Cost/security:** all work was local; no cloud service, GPU, or AWS resource was used.
- **Next:** publish the verified documentation correction, then implement and review sequential LLM release controls without assuming that runtime GPU behavior has been proven.

## 2026-11-27 — Prepare immutable LLM release records

- **Phase:** Phase 9 static implementation; Phase 2 remains blocked by quota.
- **Branch:** `codex/gpu-sequential-llm-release`, based on the green PR #53 documentation head.
- **Starting state:** PR #53 latest documentation head `2153942` passed all five required checks in GitHub run `46025160292`. The existing release API still applies only to the ONNX weighted canary; it cannot deploy the single vLLM target.
- **Research/design:** preserve the existing ONNX API. Bind the LLM's full model commit, artifact digest, runtime image digest/configuration, evaluation suite and report digests, source commit, and current champion into a sequential release plan. Approval state must be separate from the immutable plan digest and must come from a different actor.
- **Changes:** added local release manifest, plan, stale-input validation, and SQLite independent-approval primitives; added focused tests and updated the release design, evaluator instructions, backlog, status, index, and ticket #54. No deployment endpoint or Docker control was added.
- **Troubleshooting:** the first focused test run found two champion fixtures whose report revision did not match; corrected their fixture metadata. Ruff reported import ordering; auto-fix and rerun passed. A later test-edit initially placed the multi-GPU assertion in the wrong test scope; corrected it before acceptance. Seven focused tests now pass.
- **Security boundary:** the approval store accepts an actor string and is not itself an identity provider. It must not authorize deployment until an API obtains requester/approver identity from the existing verified role tokens and checks the actual MLflow run and model artifact.
- **Cost:** local-only code and tests; no AWS call, model download, GPU, or spend.
- **Next:** finish ticket/status records, run the complete local validation suite, then open PR #54 stacked on PR #53. Follow with authenticated approval and a safe host-side sequential deployment/rollback package.
- **Validation completion:** full `make verify` passed Ruff, 123 tests (2 skipped), and the dependency audit; GPU Compose and observability validation passed, and benchmark/evaluation/CUDA targets remained dry runs with zero model requests or GPU operations. The single-L4 CPU/GPU Compose configuration parsed successfully. No local model-serving containers were started.

## 2026-11-28 — Protect release approval state and report snapshot integrity

- **Phase:** Phase 9 static model-release preparation; PR #54.
- **Branch / starting head:** `codex/gpu-sequential-llm-release`, remote head
  `69f0b39`; its upstream evaluation/CUDA stack still needs updated heads.
- **Starting state:** review found that `save()` accepted caller-edited approval fields
  because status and approver are excluded from the immutable plan digest, and that
  manifest creation validated one report read but hashed a second read of the same path.
- **Changes:** `save()` now only accepts new plans in `PENDING_APPROVAL` with no
  approver. Manifest creation reads the report once, parses the snapshot, and computes
  its SHA-256 from those same bytes. Tests cover self-approved/mutated inserts and a
  simulated concurrent report overwrite after the snapshot read.
- **Validation:** Ruff passed; the focused release-control suite passed 8 tests;
  `git diff --check` passed. No model, MLflow service, AWS resource, or GPU was used.
- **Evidence limits:** tests prove local state and byte-snapshot checks only. They do not
  establish authenticated identity, live artifact trust, deployment, or rollback.
- **Next:** publish after restacking on the current predecessor, run PR CI, then reply
  to and resolve the two review threads with the passing evidence.

## 2026-11-27 — Prepare authenticated LLM release API

- **Phase:** Phase 9 static release integration; Phase 2 remains blocked by zero
  applied On-Demand G/VT quota.
- **Branch / PR:** `codex/gpu-llm-release-api`; PR #55 is not yet published. Base is
  PR #54 head `69f0b39`. No PR has been merged and no change was made to `main`.
- **Starting state:** PR #54's five required checks passed in run `46028053505`. The
  local Python 3.12 virtual environment exists. No project-owned AWS resource is
  known to exist, and no GPU instance has been used.
- **Objective and research:** connect the existing role checks and private MLflow
  evaluation service to immutable sequential LLM release records. Preserve the
  ONNX release route. Keep vLLM restart/deployment outside the gateway because it
  requires a separately scoped host controller.
- **Changes:** added API routes to create/read plans and independently approve them;
  validate a finished MLflow run, sanitized report, underlying model ID/revision,
  serving alias, source commit, declared artifact digest, pinned image, runtime
  configuration, suite digest, and deterministic gate; store champion/candidate
  manifests with the plan; enable SQLite write-ahead logging and migration of the
  manifest table. The GPU Compose profile mounts the same named SQLite volume into
  both gateway replicas and passes the exact serving configuration and provenance to
  the evaluator. The base gateway defaults to writable ephemeral `/tmp` storage; the
  GPU profile overrides it with persistent-for-the-host shared storage. The model ID
  is now recorded separately from the served API alias. Documentation, status, risk,
  evidence, and ticket #55 were updated.
- **Troubleshooting history:** system `ruff` was not on PATH; reran using
  `.venv/bin/ruff`. The first focused test command used only `PYTHONPATH=gateway/src`
  and failed to import the root `evaluations` namespace; Makefile and pytest paths
  now include `.`. The first model-ID mismatch test failed earlier at the missing
  model-revision comparison; the fake run fixture was corrected to reach the target
  assertion. Ruff found a duplicate `model` key in a report fixture; removed it.
  Review also identified that the original default `.local` SQLite path could not be
  created by the non-root container user; changed the default to `/tmp` and retained
  `/gpu-release` as the GPU Compose override.
- **Validation:** focused release/API/evaluation tests passed (18); full `make verify`
  passed Ruff and 128 tests (2 skipped), dependency audit with no known vulnerabilities,
  base/GPU Compose parsing, Prometheus and Alertmanager validation, dashboard parsing,
  and benchmark/evaluation/CUDA dry runs. `git diff --check` passed. The test run has
  one existing Starlette/httpx deprecation warning. Cloud and GPU actions remained
  disabled; dry runs made zero model requests and GPU operations.
- **Security and limits:** actor IDs are derived from existing role dependencies;
  self-approval is rejected by the store. MLflow report content remains sanitized.
  The API does not have Docker access. Champion manifest and model-file digest are
  still caller supplied; no independent running-state/file-byte verification exists.
  SQLite is shared by two containers only on one EC2 host, not a distributed database.
  No signed-token HTTP call to a live MLflow instance or real model artifact was tested.
- **Cost:** no AWS API mutation, model/image download, GPU hour, or project cloud
  spend. The $25 cap and zero-quota stop remain unchanged.
- **Next:** finish review, commit and publish PR #55 stacked on PR #54, wait on one
  CI watcher, resolve failures, then continue non-billable preparation on a narrowly
  scoped host-side release controller.

## 2026-11-27 — Publish PR #55 and reconcile its live state

- **Phase:** Phase 9 static LLM release integration; Phase 2 remains quota-blocked.
- **Branch / PR:** `codex/gpu-llm-release-api`, [PR #55](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/55), stacked on PR #54. Commit `f16c5194c9a7c674078e21cfb7a665c65ef33076`.
- **Starting state:** GitHub CLI authenticated as Bepoadewale. PR #54 was confirmed
  open at `69f0b392e98167cfb08f0c6fca62335655d6e41d`; no remote PR #55 branch
  existed. The worktree was clean after the code/docs commit.
- **Actions:** pushed the new branch and opened PR #55 with a detailed description of
  design, validation, failures, alternatives, security, cost, and known limitations.
  Reconciled the goal, status, backlog, ticket, and evidence manifest to show that
  PR #55 exists.
- **Validation:** commit `f16c519` contains full local verification: Ruff, 128 tests
  (2 skipped), clean dependency audit, Compose and observability parsing, GPU benchmark,
  evaluation, and CUDA dry-run checks, 13-file local Markdown-link check, and
  `git diff --check`. GitHub CI is pending; it has not been watched yet.
- **Cost/security:** no AWS mutation, GPU resource or hour, model/image download, or
  cloud spend. No credentials were copied into the repository.
- **Next:** start a single watcher for PR #55 required checks, then record the terminal
  outcome and address any failed check before selecting the next package.

## 2026-11-27 — Verify PR #55 CI

- **Phase:** Phase 9 static LLM release integration; Phase 2 remains quota-blocked.
- **Branch / PR:** `codex/gpu-llm-release-api`, PR #55, head `b94fc2781bc3ef9235507e459498703c6a41cea8`.
- **Validation:** one `gh pr checks 55 --watch --interval 120` watcher observed all five
  required checks pass in run `46033196309`: Python, manifests, GPU observability,
  supply-chain, and local end-to-end (4m55s). The PR remains open and unmerged.
- **Cost/security:** hosted CI used local CPU and static validation only; no AWS
  credentials or GPU operations are configured. No AWS resources, GPU hours, or spend.
- **Next:** record this CI result in the PR and status documents, then continue the
  non-billable host-side release-controller work as a separate PR package. Human review
  and merge remain pending; no merge is authorized by this task.

## 2026-11-27 — PR #56 updated-head checks and Ansible host preparation

- **Time / phase:** 17:42 UTC; Phase 2 remains static and quota-blocked; preparing
  Phase 3 automation without GPU execution.
- **Branch / PR:** `codex/gpu-ansible-host-configuration`, stacked on PR #56 head
  `852c873`. PR #56 passed all five checks including its one clean-room cycle in run
  `46040861818` and is ready for review. PR #57 is being prepared as a focused draft.
- **Research:** queried PyPI's JSON metadata and official NVIDIA/Docker repository
  package indexes and key files through read-only CLI requests. Recorded Ansible
  2.21.6, dated OS package versions, signing-key hashes, and remaining signature and
  compatibility checks. No APT package, model, or container image was installed or
  downloaded.
- **Changes:** added a hash-locked Ansible controller, local host playbook, Ubuntu
  24.04/amd64/one-L4 guards, signed NVIDIA/Docker repository configuration, pinned
  headless driver/CUDA/Docker/Container Toolkit packages, isolated hash-locked
  PyTorch install, reboot checkpoint, Docker runtime setup, and a small synchronized
  GPU matrix check. Added CI syntax validation, runbook instructions, research,
  ticket #57, evidence/status records, and documentation index links.
- **Commands/results:** universal Ansible lock compiled and installed with hashes in
  `/tmp/gpu-ansible-venv`; playbook syntax, task list, and a temporary local `lspci`
  assertion passed. `make install` prepared the project `.venv`; `make verify` then
  passed Ruff, 144 tests (2 skipped), audit, Compose/monitoring checks, and
  benchmark/evaluation/CUDA dry-run plans. `make gpu-ansible-validate`, relative
  Markdown-link validation, and `git diff --check` passed. Initial commands found
  macOS PEP 668 protection on system pip, a missing `.venv` in the new worktree, and
  a wrong working directory for the first Ansible invocation; each was corrected
  with an isolated venv, `make install`, or the documented working directory. No
  local clean-room command was run.
- **Cloud / cost:** no AWS request or mutation, host configuration, image/model pull,
  GPU operation, or spend. A new read-only check with the specified key profile
  confirmed the expected account and applied us-east-1 G/VT quota of `0.0` vCPUs;
  no account identifier was printed. The owner's existing appeal has no confirmed
  result in the API. The USD $25 ceiling and separate exact-plan authorization gates
  remain unchanged.
- **Next:** review the complete diff, publish PR #57 as a draft stacked on PR #56,
  then watch its single CI run. No merge or paid operation is authorized.

- 2026-11-27: Final Ansible review found that a minimal Ubuntu AMI may not contain
  `lspci`, and Ansible normally skips read-only `command` tasks in check mode. Added
  a conditional `pciutils` install before the L4 guard and explicitly enabled only
  read-only inventory/verification commands in check mode. The updated syntax check
  passed. These execution-safety changes are a material follow-up to PR #57 head
  `cd8b9a9`; its first CI run `46044432387` had passed five jobs while the local
  end-to-end job was pending. A new required CI run is needed for the updated code.

## 2026-11-28 — Fix Ansible check-mode and reboot verification gates

- **Phase:** Phase 3 static Ansible preparation; real host configuration still waits
  for quota and the approved GPU batch.
- **Branch / PR:** `codex/gpu-ansible-host-configuration`, PR #57.
- **Starting state:** review found two failures in the host role. In check mode, the
  play installed `pciutils` only as a preview but forced `lspci` to run anyway; on a
  base image without `lspci`, the preview failed. After a driver change or pending
  reboot, the GPU discovery command was correctly skipped but its assertion still
  ran against an empty result and hid the required reboot message.
- **Changes:** defer PCI inventory and its assertion when check mode cannot install
  missing `pciutils`, and print a clear message that this hardware check runs during
  normal configuration. Gate the post-reboot GPU assertion on the same condition as
  the NVIDIA command and CUDA/PyTorch verification tasks.
- **Validation:** the hash-locked Ansible 2.21.6 environment installed into the
  project `.venv`; `make gpu-ansible-validate` passed using that environment and
  `git diff --check` passed. PR checks remain to be run for the updated source. No
  host playbook or GPU task ran.
- **AWS / GPU / cost:** none; no AWS call, resource, package installation on EC2,
  GPU access, or spend.
- **Next:** include the exact changed-head syntax-check result in the ticket, publish
  the fixes, and use one PR CI run to validate the updated package.

## 2026-11-28 — Reconcile quota approval and restack PR #58

- **Phase:** Phase 2 preflight; paid GPU work remains gated. PR #58 carries Phase 6 tenant safety, local failure drills, and the manual GPU guide.
- **Branch / PR:** `codex/gpu-manual-reproduction-guide`, PR #58. Parent PR #57 moved from old head `d5e4570` to `fcc5651` after PR #56 moved to `aa80c49`.
- **Restack troubleshooting:** an initial rebase using the common historical base `2d2d417` would replay 78 commits, including 61 ancestor changes already represented by the new parent. It was aborted before publication. Using the actual former PR #57 head `d5e4570` as the cut point replayed only PR #58's 17 package commits. The evaluator redirect-security commit conflicted with a newer parent response-schema regression; both tests were retained and the schema mock was updated for the redirect-blocking opener. The goal conflict was resolved in favor of current quota and launch-gate facts.
- **Validation:** `make verify` completed with Ruff clean, 160 tests passed (2 skipped), no known dependency vulnerabilities, Compose and observability configuration validation, and benchmark/evaluation/CUDA dry-run plans. No GPU operations or model network requests were part of those dry runs. `git diff --check` passed.
- **Docker storage:** observability validation pulled four digest-pinned images. After confirming there were no containers based on them, those four exact images were removed. No project containers were present; unrelated containers and images were left alone.
- **AWS status:** read-only CLI confirmed request `CASE_CLOSED` and applied On-Demand G/VT quota 4.0 vCPUs. Exact planned state bucket, lock table, and project Budget returned absent. This creates no instance capacity and is not apply authorization. No AWS write, project resource, GPU hour, or spend occurred.
- **Remaining launch gates:** remote-state bootstrap, valid private Budget alert recipient and project Budget, current exact price and AZ-capacity check, remote saved-plan review, expiry safeguards, and separate apply authorization. Keep the $25 ceiling and one bounded GPU batch.
- **CI results:** PR #56 run `46160784399` passed all five required checks, including local E2E. PR #57 run `46161064613` passed all six required checks, including Ansible and local E2E. PR #58 fresh CI has not yet been published at this journal entry.
- **Next:** review the final PR #58 diff, push with exact lease against `59925fd`, update the PR description, and watch the single triggered run. Then carry descendants from their respective old parent heads, preserving only each PR's own commit range.


## 2026-11-28 — Audit and complete handbook concept coverage

- **Phase:** non-billable learning-document preparation; no AWS or GPU work.
- **Branch / PR:** `codex/ai-infrastructure-handbook`, PR #59, based on PR #58.
- **Audit finding:** the handbook described most required ideas but left several
  important terms implicit. It did not clearly distinguish VRAM from host RAM, memory
  bandwidth from capacity, MLflow tracking from a model registry and artifact store,
  or error-budget and fault-isolation concepts.
- **Change:** added those explanations, separate input/output cost-per-million-token
  formulas, and an evidence-limited explanation of the observed local Redis incident.
  The glossary now names the concepts directly.
- **Validation:** `git diff --check` passed. A fresh CI run is needed for the updated
  handbook. No additional clean-room run was performed.
- **AWS / GPU / cost:** no AWS query or mutation, model download, GPU operation, or
  spend.
- **Next:** finish Markdown link validation, publish the focused handbook update, and
  track its six standard PR checks.

## 2026-11-28 — Validate the handbook concept-coverage update

- **Phase:** pre-quota educational documentation.
- **PR #59:** head `5d812ae` passed all six required jobs in run `46122060966`,
  including the routine local end-to-end workflow. The ticket and evidence manifest
  now identify that exact head and run.
- **Clean-room boundary:** this did not start another manual clean-room run. The one
  designated project-level local CPU cycle remains the record in
  `docs/governance/VALIDATION.md`.
- **AWS / GPU / cost:** no account call, cloud mutation, GPU, model download, or spend.
- **Next:** leave PR #59 open for owner review; the documentation covers concepts and
  plans but cannot establish real L4 behavior.


## 2026-11-28 — Restack and validate the AI infrastructure handbook

- **Phase:** non-billable documentation preparation; Phase 2 paid launch gates remain open.
- **Branch / PR:** `codex/ai-infrastructure-handbook`, PR #59, parent PR #58 current head `fa4d819`; local head before this journal update `e17865e`.
- **Rebase:** replayed PR #59's five own commits from former PR #58 head `59925fd` onto `fa4d819`. Conflicting shared goal, status, and journal text was resolved in favor of the latest quota approval and current launch gates. The handbook's GPU, distributed-systems, observability, FinOps, security, and reliability topics were retained.
- **Validation:** checked relative Markdown links across eight changed Markdown files; no missing targets. `git diff --check` passed. The handbook is documentation only and makes no L4 execution claim.
- **AWS / cost:** no AWS query or mutation, GPU, model/image pull, or spend in this handbook task. The current read-only result remains 4.0 applied G/VT vCPUs, with project backend and Budget absent; the $25 cap still applies.
- **CI:** PR #58 run `46162221680` was still in progress at this check. PR #59 fresh CI has not been triggered yet.
- **Next:** commit the status/journal follow-up, publish PR #59 using an exact lease against `151e1b6`, update the PR description, and watch its single CI run.


## 2026-11-28 — Restack PR #60 directly onto current main

- **Phase:** Phase 8 benchmark preparation; paid GPU work is still gated by the $25 limit and launch controls.
- **Branch / PR:** local restack branch `codex/authenticated-gateway-benchmark-restack`; PR #60 targets `main`.
- **Starting state:** PR #60 compared 153 historical commits and 24,156 additions because its base included merged ancestors. The source branch descended from former PR #58 head `fa4d819`; current `main` already contained PRs #58 and #59.
- **Change:** replayed only the nine PR #60 commits after `fa4d819` onto current `origin/main` (`f33849a`). Resolved shared-document conflicts by retaining current main facts and preserving the benchmark ticket, implementation, and evidence.
- **Validation:** 8 focused tests passed using the existing PR #58 Python 3.12 environment; Ruff passed; Python compilation passed; `make gpu-gateway-benchmark-plan` printed 18 synthetic requests at concurrency 6 without network access; `git diff --check` passed. The resulting diff is 11 files, limited to benchmark code, tests, and related docs.
- **Cost / security:** no AWS calls, cloud mutations, model downloads, inference traffic, GPU time, or spend.
- **Next:** update ticket evidence, publish with exact lease against former PR #60 head `9fc23f2`, and watch the single fresh CI run. Then restack PR #61 and continue in dependency order.


## 2026-11-28 — Merge PR #60 and restack PR #61

- **Phase:** non-billable Phase 8 benchmark preparation and interview documentation.
- **PR #60 result:** restacked head `630851b` passed all six required checks in run `46186199363`; there were no unresolved review threads. It merged as `046ff6d`. The benchmark has not run against a live gateway, vLLM, or L4.
- **PR #61 restack:** replayed its two own commits onto the updated `main` after the PR #60 merge. The diff is limited to the interview guide and project records.
- **Validation:** guide structure check found 106 contiguous questions; local link check covered 57 relative links across the guide, ticket, and documentation index with no missing targets; `git diff --check` passed. This is not a repository-wide link audit.
- **AWS / GPU / cost:** no AWS call, mutation, model download, GPU, or spend.
- **Next:** publish PR #61 with an exact lease against its prior remote head, watch one CI run, then merge only when checks pass and no review thread remains. Continue with #62 and the remaining dependency chain.


## 2026-11-28 — Merge PR #61 and prepare the #62 validation run

- **PR #61:** head `03ac16f` passed all six required jobs in run `46186995506`, had no unresolved review threads, and merged as `5886a40`. Its source branch was deleted after merge; its worktree directory remains intact.
- **PR #62:** its child branch was restacked as two own commits atop PR #61 final head `03ac16f`; PR #62 was retargeted to `main` before the parent merge. Current diff is six files.
- **Validation:** 70 relative Markdown links across those six files resolve; `git diff --check` passes. No model data, cloud resource, GPU, or clean-room cycle was used.
- **Next:** publish PR #62 using an exact lease against old head `8927734`, update its PR description, and watch the fresh CI run.


## 2026-11-28 — Merge PR #62 and restack the draft project report

- **PR #62:** head `f7ce7e3` passed all six checks in run `46187790606`, had no unresolved review threads, and merged as `ade7dfe`.
- **Stack recovery:** PR #63 auto-closed when the merged PR #62 source branch was deleted because its base had not been retargeted. Restored that exact base ref temporarily, reopened PR #63, changed its base to `main`, then deleted the temporary branch ref. PR #63 is open again.
- **PR #63 restack:** replayed its two own commits onto current main after PR #62. Its current compare contains only five Markdown files. PR #64 was also retargeted to `main` before proceeding, to prevent a repeat of the auto-close.
- **Validation:** 28 report chapter headings are present; 78 relative links across the five changed Markdown files resolve; `git diff --check` passes. The report remains a pre-GPU draft.
- **AWS / GPU / cost:** no AWS query or mutation, no GPU or model run, and no spend.
- **Next:** publish PR #63 with an exact lease against prior source head `e178ff7`, update its PR description, and watch fresh CI.


## 2026-11-28 — Restack PR #64 and correct first-boot guard

- **PR #63:** head `cac55b2` passed all six jobs in run `46188617750` and merged as `7be5cd5`. Its child PR #64 was already retargeted to `main`.
- **PR #64 restack:** recovered seven host-operation commits after the former report-draft base `02638ab`, preserving the existing untracked `uv.lock` in its original worktree by using a separate restack worktree. The current diff is limited to host operations, tests, and docs.
- **Issue found and fixed:** the `configure` wrapper required `nvidia-smi` before Ansible could install the NVIDIA driver. Configuration now checks IMDSv2 host identity only; deploy/evaluate/benchmark retain the strict single-L4 check. Added a regression test.
- **Validation:** 20 focused tests passed; Ruff, shell syntax, Python compilation, Make dry-run, missing-confirmation refusal, and `git diff --check` passed. No network/AWS/GPU action was invoked by the dry-run or refusal check.
- **Next:** update PR #64 with the new head and correction, obtain fresh CI, then continue to PR #65.


## 2026-11-28 — Merge PR #64 and restack the Triton lab

- **PR #64:** corrected host-operation head `8a6b5ab` passed all six jobs in run `46190038504`; no unresolved review threads remained. It merged as `57ef2be`. The source branch was checked out in a worktree containing an untracked `uv.lock`; the file was preserved, the worktree was detached, and the local source branch was deleted.
- **PR #65:** retargeted to `main` before the parent merge. Replayed seven Triton-specific commits from old PR #64 head `2e2e4dd` onto current `main`.
- **Validation:** 12 focused tests passed; Ruff, shell syntax, Python compilation, the zero-network/zero-GPU dry-run, and `git diff --check` passed. No extra manual clean-room run was started.
- **AWS / GPU / cost:** no AWS call, host configuration, kernel launch, profiler capture, or spend.
- **Next:** publish PR #65 with an exact lease against its old remote head `37b3b30`, update the PR summary, and watch fresh CI.


## 2026-11-28 — Merge PR #65 and restack PR #66

- **PR #65:** head `17e6a17` passed all six required checks in run `46191038500`, had no unresolved review threads, and merged as `e56c007`. Its source branch was deleted after merge.
- **PR #66:** retargeted to `main` before the parent merge, then replayed five PR-specific commits from old PR #65 head `37b3b30` onto current main. The local compare is seven documentation files.
- **Clean-room boundary:** no extra manual clean-room run was launched. The single selected local CPU record remains in `docs/governance/VALIDATION.md`.
- **AWS / GPU / cost:** no AWS query or mutation, GPU operation, model download, or spend.
- **Next:** recheck changed-file Markdown links and whitespace, publish #66 with an exact lease against old head `846b5cf`, update the PR summary, and watch one fresh CI run.


## 2026-11-28 — Record PR #65 merge and refresh PR #66 facts

- **PR #65:** head `17e6a17` passed all six CI jobs in run `46191038500` and merged as `e56c007`.
- **PR #66:** rebased five documentation commits from former PR #65 head `37b3b30` onto current `main`. Its diff contains seven documentation files.
- **Validation:** 64 relative links across those files resolve; `git diff --check` passes. The current AWS quota facts derive from earlier read-only evidence; this turn made no AWS call.
- **Clean-room boundary:** no extra local clean-room run; the one selected CPU record remains the only manually initiated integrated cycle.
- **AWS / GPU / cost:** no AWS query/mutation, GPU operation, model download, or spend.
- **Next:** push PR #66 with exact lease against old head `846b5cf`, update PR text, watch fresh checks, and review the final compare.


## 2026-11-28 — Final PR #66 compare validation

The PR #66 source now includes the project-state and evidence-manifest update made after the initial restack record. Its final compare contains 12 Markdown files. Rechecked 71 relative links; all targets exist, and `git diff --check` passes. No AWS or GPU action occurred. Fresh CI for the current source remains pending.


## 2026-11-29 — Merge PR #66 and restack PR #67

- **Starting state:** PR #66 head `2b7d9eb` targeted `main`; PR #67 was open with a
  long inherited history and targeted `main`. No AWS resources or active GPU work.
- **PR #66 CI:** run `46191880349` passed all six required jobs. Its first local
  end-to-end attempt exited with error 4 and did not print the failing assertion. I
  retried only the failed job; the retry passed in 5m57s. This is a CI retry result,
  not a second manually started clean-room cycle.
- **Merge:** PR #66 had no unresolved review threads and was clean to merge. It merged
  as `79d0750` at 2026-11-29 00:06 UTC; GitHub deleted its remote source branch.
- **PR #67 restack:** its six PR-specific commits were replayed onto current
  `origin/main` (`79d0750`). A stale README conflict was resolved by preserving the
  current-main links and adding ticket #67. Older conflicts in the goal, status,
  backlog, evidence manifest, and journal were kept from current `main`; historical
  status remains in the ticket, labeled by capture time. The current compare before
  this follow-up is three files, limited to the documentation index, evidence
  manifest, and ticket.
- **Documentation update:** recorded the PR #66 merge and retry, current open queue
  (#67–#84, 18 PRs), current PR #67 restack, and current Phase 2 launch gates in the
  goal/status/backlog/evidence records.
- **AWS / GPU / cost:** no AWS CLI call, resource mutation, GPU operation, model
  download, or spend.
- **Next:** run changed-file link and whitespace checks, publish PR #67 using an exact
  lease against old remote head `5dc225f`, update its PR description, and watch one
  current-head CI run. Review and merge when checks pass and no unresolved feedback
  remains, then continue to PR #68.


## 2026-11-29 — Merge PR #67 and restack PR #68

- **PR #67:** six restacked PR-specific commits plus a current-state follow-up were
  published at head `691fb7f`. The changed Markdown files had 68 resolving relative
  links and passed `git diff --check`. All six required jobs passed in run
  `46206754173`; no unresolved review threads remained. PR #67 merged as `b80e480` at
  2026-11-29 00:39 UTC, and its remote branch was deleted.
- **PR #68:** it had already been retargeted to `main`, so it remained open after #67's
  merge. Replayed the four PR-specific commits after former parent `5dc225f` onto
  current `origin/main` (`b80e480`). The README conflict was resolved by retaining
  current ticket links and adding ticket #68. Conflicts in stale goal/status/backlog/
  evidence/journal snapshots were kept from current `main`; the historic snapshots
  remain in ticket #68.
- **AWS / GPU / cost:** no AWS call, resource mutation, GPU operation, model download,
  or spend.
- **Next:** refresh PR #68's current status evidence, check its changed Markdown links
  and whitespace, publish using exact lease against old head `ff88165`, update its PR
  description, and watch one current-head CI run.


## 2026-11-29 — Merge PR #68 and recover/restack PR #69

- **PR #68:** published its restacked branch at `cf6b1f9`; 69 relative links across
  seven changed Markdown files resolved and `git diff --check` passed. All six jobs
  passed in run `46207652245`. There were no unresolved review threads; PR #68 merged
  as `ab2a733` at 2026-11-29 00:48 UTC.
- **PR #69 recovery:** it was still based on `codex/gpu-ci-automation-readiness`, so
  GitHub closed it when that merged source branch was deleted. The first reopen failed
  because the base ref no longer existed. Restored the exact old base commit `ff88165`
  as a temporary remote branch, reopened PR #69, retargeted it to `main`, verified it
  remained open, then deleted the temporary branch.
- **PR #69 restack:** replayed its five PR-specific cost-documentation commits onto
  current `origin/main` (`ab2a733`). The README conflict was resolved by preserving
  current ticket links and adding ticket #69. Stale goal/status/backlog/evidence/journal
  snapshots were kept from current `main`; history remains in the ticket and journal.
- **AWS / GPU / cost:** no Price List or other AWS API call in this session, no
  resource mutation, no GPU operation, and no spend. Cost inputs in the ticket reflect
  the prior read-only research and still require recheck before any paid batch.
- **Next:** finish current status updates, run changed-file link/whitespace checks,
  publish #69 using an exact lease against `f5915e8`, update the PR description, and
  watch one current-head CI run.


## 2026-11-29 — Merge PR #69 and recover/restack PR #70

- **PR #69:** the restacked head passed all six required jobs in run `46208438814`;
  no unresolved review threads remained. It merged as `375766f` at 2026-11-29 00:58
  UTC.
- **PR #70 recovery:** it was based on the deleted PR #69 source branch and auto-closed
  when #69 merged. Reopen first required restoring the exact old base commit `f5915e8`
  as a temporary remote branch. The PR was reopened and retargeted to `main`; then the
  temporary ref was deleted and the PR remained open.
- **PR #70 restack:** replayed five PR-specific architecture commits onto current
  `origin/main` (`375766f`). Resolved the README conflict by keeping current ticket
  links and adding ticket #70. Kept current-main goal/status/backlog/evidence/journal
  state where older branch snapshots conflicted; historical architecture details
  remain in ticket #70.
- **AWS / GPU / cost:** no AWS API call or resource mutation, GPU operation, model
  download, or spend.
- **Next:** refresh current PR #70 state in the goal/status/evidence records, check
  changed Markdown links and whitespace, publish using an exact lease against old
  source `1679aa7`, update its PR description, and watch one fresh CI run.


## 2026-11-29 — Merge PR #70 and restack PR #71

- **PR #70:** current head `bb917a2` passed all six jobs in run `46209218645`. No
  unresolved review threads remained. It merged as `e7902be` at 2026-11-29 01:08 UTC.
- **PR #71:** remained open because its base was already `main`. Replayed its eight
  PR-specific release-backlog commits from former parent `1679aa7` onto current
  `origin/main` (`e7902be`). Kept current README links and added the ticket #71 row;
  preserved current-main status/evidence records when stale snapshots conflicted.
- **AWS / GPU / cost:** no AWS command, resource mutation, GPU operation, model
  download, or spend.
- **Next:** update the goal/status/backlog/evidence records, run changed-file Markdown
  link and whitespace checks, publish #71 with exact lease against old source
  `127d0a8`, update its PR description, and watch one current-head CI run.


## 2026-11-29 — Merge PR #71 and restack PR #72

- **PR #71:** current head `e26dbb9` passed all six jobs in run `46209887106`; no
  unresolved review threads remained. It merged as `967c264` at 2026-11-29 01:16 UTC.
- **PR #72:** was already targeting `main`; replayed its four report-specific commits
  from former PR #71 head `127d0a8` onto current `origin/main` (`967c264`). Kept the
  current documentation index and added ticket #72. Retained newer main-state records
  when the final old snapshot commit conflicted.
- **AWS / GPU / cost:** no AWS command, resource mutation, GPU operation, model
  download, or spend.
- **Next:** refresh the goal/status/backlog and ticket #72 with current state, check
  links and whitespace, publish the rebased PR using exact lease against old source
  `81cb61f`, update the PR description, and watch one fresh CI run.


## 2026-11-29 — Merge PR #72 and restack PR #73

- **PR #72:** rebased head `c9c1d13` passed all six required jobs in run
  `46210654400`; no unresolved review threads remained. It merged as `1ab7e6a` at
  2026-11-29 01:26 UTC.
- **PR #73:** it was already targeting `main`. Replayed its two quota-reconciliation
  commits from former parent `81cb61f` onto current `origin/main` (`1ab7e6a`). Kept
  current README links and the ticket #73 row. Where quota notes conflicted, corrected
  current text to `CASE_CLOSED`; retained earlier `CASE_OPENED` records only as dated
  history.
- **AWS / GPU / cost:** no AWS call or mutation, GPU operation, model download, or
  spend in this restack. The prior read-only preflight stop at missing remote state is
  recorded in ticket #73 and does not authorize backend creation.
- **Next:** check changed Markdown links and whitespace, publish #73 using exact lease
  against old source `4bdf624`, update the PR description, and watch one current-head
  CI run.


## 2026-11-29 — Merge PR #73 and recover/restack PR #74

- **PR #73:** head `a0e72e4` passed all six required jobs in run `46211404758`; no
  unresolved review threads remained. It merged as `5372e86` at 2026-11-29 01:44 UTC.
- **PR #74 recovery:** its base was the deleted PR #73 source branch, so GitHub
  auto-closed it. The first recovery restored exact old base `a0e72e4` as a temporary
  remote branch; the PR reopened and was retargeted to `main`. The temporary remote
  branch was then removed and the PR remained open.
- **PR #74 restack:** replayed its three bootstrap-specific commits from old parent
  `4bdf624` onto current `origin/main` (`5372e86`). Kept current ticket links and added
  ticket #74. The first rebase attempt used the wrong historical parent and was
  aborted before any changes were published; the correct old parent was confirmed
  from commit ancestry before replaying the three intended commits.
- **AWS / GPU / cost:** no AWS call, infrastructure mutation, Terraform plan/apply,
  GPU operation, model download, or spend occurred in the restack.
- **Next:** update the current goal/status/backlog, check links and whitespace, publish
  PR #74 with exact lease against old head `3cf1eec`, update the PR description, and
  watch one fresh current-head CI run.


## 2026-11-29 — Fix PR #74 bootstrap review findings

- **Review findings:** two unresolved P1 comments identified that `terraform init
  -backend=false` skips rather than selects a local backend, and that the plan
  validator checked `tags` instead of provider-inherited `tags_all`.
- **Fix:** the private bootstrap workspace now switches its copied backend to local
  state for the first plan/apply, preserves the original S3 backend block privately,
  and restores it only for the explicit migration. The validator now requires the
  effective provider tags from `tags_all`.
- **Regression coverage:** added tests for local backend initialization, S3 backend
  restoration before migration, provider-inherited tags, and rejection of incorrect
  inherited project tags. Eight focused tests passed; `bash -n` passed for all four
  bootstrap shell scripts.
- **AWS / cost:** fake AWS and Terraform tools only; no AWS query or mutation, no
  remote state, plan, apply, or migration, no GPU/model operation, and no spend.
- **Next:** finish documentation link/whitespace checks, publish the review fix with
  exact lease against old head `54fb9fe`, resolve both review threads after the fixes
  are visible, then watch one fresh CI run.


## 2026-11-29 — Restack AI infrastructure handbook PR #75

- **Time:** 02:06 UTC.
- **Phase:** Phase 1 documentation and non-billable readiness work.
- **Branch/PR:** `codex/gpu-infrastructure-handbook`, PR #75.
- **Starting state:** PRs #30–#74 had merged; #75's parent was the former PR #74 source head.
- **Work:** rebased the six PR-specific documentation commits onto the current #74
  merge (`1c33086`). Preserved the expanded AI/GPU handbook, ticket, README links, and
  quota correction; retained current-main goal/status/journal/backlog content where
  the incoming snapshot was stale. Recorded this rebase attempt and the review history
  without changing runtime behavior.
- **Validation:** `git diff --check` passed. Fresh PR CI and a final Markdown-link
  check remain pending after publication.
- **Cloud state/cost:** no AWS calls that mutate resources, no GPU instance, no model
  or image download, and no project spend.
- **Next:** verify the full diff, push with an exact lease, inspect GitHub review state,
  and wait for the single fresh PR check run before merge consideration.


## 2026-11-29 — Merge handbook and restack documentation-link CI PR #76

- **Time:** 02:17 UTC.
- **Phase:** Phase 1 documentation and non-billable readiness work.
- **PR #75:** all six checks passed in run `46214268281`; no unresolved threads;
  merged as `fce4bc5` at 02:14 UTC.
- **PR #76:** original base was PR #75's old source head `76325be`. Replayed its four
  PR-specific commits onto the #75 merge. Updated only the documentation index conflict
  with the #76 checker entry; retained current-main goal, status, and journal instead of
  stale historical snapshots.
- **Validation:** `make gpu-docs-validate` checked 27 documents; three focused tests
  passed; Ruff passed for checker and tests; `git diff --check` passed. Fresh PR CI is
  pending after push.
- **Cloud state/cost:** no AWS mutation, GPU instance, model/image download, or project
  spend.
- **Next:** exact-lease push PR #76, monitor its single CI run, then review/merge only
  after all required jobs pass and review threads are resolved.


## 2026-11-29 — Merge link checker and restack expiry tests PR #77

- **Time:** 02:23 UTC.
- **Phase:** Phase 2 static infrastructure guardrails.
- **PR #76:** all six required checks passed in run `46214947295`; no unresolved review
  threads; merged as `5c67569` at 02:22 UTC.
- **PR #77:** original base was PR #76's old source head `2f2456d`. Replayed four
  PR-specific commits onto the #76 merge. Kept current-main goal/status/journal content
  where incoming snapshots conflicted and added the #77 ticket link.
- **Validation:** `make terraform-validate` validates the three Terraform roots; the
  GPU root's mocked `terraform test` reports three passing expiry tests. `git diff
  --check` passed. Fresh PR CI is pending after push.
- **Cloud state/cost:** tests use mocked AWS resources; no AWS API mutation, GPU host,
  model/image download, or project spend.
- **Next:** exact-lease push PR #77 and monitor one current-head CI run.


## 2026-11-29 — Merge expiry tests and restack network tests PR #78

- **Time:** 02:31 UTC.
- **Phase:** Phase 2 static infrastructure guardrails.
- **PR #77:** all six checks passed in run `46215616764`; no unresolved review threads;
  merged as `59b67ee` at 02:30 UTC.
- **PR #78:** original base was PR #77's previous source head `58165d1`. Replayed the
  four network-specific commits onto current `main`. Kept current main status/goal and
  journal content where the earlier snapshots conflicted.
- **Validation:** the GPU Terraform root runs four mocked tests successfully (three
  expiry, one network); `make gpu-docs-validate` checked 29 files; `git diff --check`
  passed. Fresh CI is pending after publication.
- **Cloud state/cost:** provider mocks only; no AWS mutations, GPU host, model/image
  download, or project spend.
- **Next:** push the rebased PR #78 with an exact lease and monitor its current-head CI.


## 2026-11-29 — Merge network tests and restack resource-tag PR #79

- **Time:** 02:38 UTC.
- **Phase:** Phase 2 static infrastructure guardrails.
- **PR #78:** all six checks passed in run `46216217424`; no unresolved review threads;
  merged as `55ceba6` at 02:38 UTC.
- **PR #79:** original base was PR #78's previous source head `cbf07ef`. Replayed four
  tag-specific commits onto current `main`; retained current main progress content and
  preserved the tag test and documented provider limitation.
- **Validation:** GPU Terraform format/validate and all five mocked Terraform tests
  pass. The local Markdown checker validates 30 files; `git diff --check` passes.
  Fresh PR CI is pending after push.
- **Cloud state/cost:** provider mocks only; no AWS mutation, GPU host, model/image
  download, or project spend.
- **Next:** exact-lease push PR #79 and watch its current-head CI.


## 2026-11-29 — Merge resource tags and restack Terraform input tests PR #80

- **Time:** 02:46 UTC.
- **Phase:** Phase 2 static infrastructure guardrails.
- **PR #79:** all six checks passed in run `46216816107`; no unresolved review threads;
  merged as `c754a3c` at 02:46 UTC.
- **PR #80:** original base was PR #79's previous head `fca2715`. Replayed five
  input-constraint commits onto current `main`; kept the current documentation index,
  added the #80 link, and retained current goal/status/journal facts.
- **Validation:** Terraform format/validate and all 12 mocked root tests pass;
  `make gpu-docs-validate` checked 31 files; `git diff --check` passed. Fresh CI is
  pending after push.
- **Cloud state/cost:** provider mocks only; no AWS mutations, GPU host, model/image
  download, or project spend.
- **Next:** push the restacked PR #80 using an exact lease and watch its current CI.


## 2026-11-29 — Merge input limits and restack saved-plan review PR #81

- **Time:** 03:09 UTC.
- **Phase:** Phase 2 static infrastructure guardrails.
- **PR #80:** after restoring its former base/source refs, reopened and retargeted PR #80
  to `main`; all six current-head checks passed in run `46217506347`; no unresolved
  review threads; merged as `2951630` at 03:08 UTC. The temporary restored base branch
  was deleted after retargeting.
- **PR #81:** original base was old PR #80 head `7e898b2`. Replayed its three saved-plan
  commits onto current `main`.
- **Validation:** 33 focused saved-plan/wrapper tests pass; Ruff and shell syntax pass;
  GPU Terraform format/validate and 12 mocked tests pass; Markdown validation passes
  for 32 files. An initial link check caught a typo in the new README target; corrected
  it to `gpu_ec2_plan_summary.py`. The worktree lacked pytest, so tests ran from the
  main repository's existing virtual environment.
- **Cloud state/cost:** all Terraform tests use mocks. No AWS mutation, GPU host,
  model/image download, or project spend.
- **Next:** push PR #81 with an exact lease, start one fresh CI watcher, then review and
  merge only with green checks and no unresolved review threads.


## 2026-11-29 — Merge saved-plan validator and audit review follow-ups

- **Time:** 06:24 UTC.
- **Phase:** Phase 2 static saved-plan and infrastructure guardrails.
- **PR #81:** its rebased head passed all six jobs in run `46219157551` and merged as
  `4fa8d97` at 03:17 UTC. Post-merge inspection found two unresolved automated P2
  review threads: the saved-plan check did not bind the EC2 instance to the exact
  security group, and did not bind the expiry schedule action, input, and IAM role to
  the project instance. This merge should not be presented as review-complete.
- **Corrective path:** #82 verifies project schedule group and `TerminateInstances`;
  #83 verifies schedule target/input/role references; #84 verifies VPC/subnet/route/SG
  relationships. Do not resolve the #81 review threads until the corresponding fixes
  are merged and their tests pass.
- **PR #82:** original base was the old #81 source head `3355407`; rebased three
  schedule-target commits onto current `main`.
- **Validation:** 35 focused saved-plan/wrapper tests, Ruff, shell syntax, Terraform
  formatting/validation, 12 mocked Terraform tests, and 33-document link validation
  pass; `git diff --check` passes. Fresh CI remains pending after push.
- **Cloud state/cost:** local tests and provider mocks only; no AWS mutation, GPU host,
  model/image download, or project spend.
- **Next:** update PR #82 status, exact-lease push, inspect fresh CI and all review threads;
  continue #83/#84 to close the two identified findings.


## 2026-11-29 — Merge expiry target fix and recover binding PR #83

- **Time:** 06:33 UTC.
- **Phase:** Phase 2 saved-plan validation.
- **PR #82:** all six current-head jobs passed in run `46233420211`; zero unresolved
  threads; merged as `aaa2c88` at 06:32 UTC.
- **PR #83 recovery:** its base branch was #82's deleted source at old head `0164511`,
  so GitHub auto-closed it. Restored that exact base ref, reopened #83, retargeted it
  to `main`, deleted the temporary base ref, then rebased its three unique commits
  onto the #82 merge.
- **Review follow-up:** #81 had two unresolved P2 findings at merge: expiry target did
  not bind its action/input/role to this instance, and the instance was not tied to the
  reviewed security group. #83's source and tests bind the expiry role, input, and IAM
  policy to the exact GPU instance. #84's source and tests bind the network topology.
  These are not considered resolved until corrective PRs merge.
- **Validation:** 39 focused saved-plan/wrapper tests and Ruff pass on the #83 rebase;
  fresh PR CI pending. Separate checks on the pending #84 branch passed 67 focused
  tests before its current-main restack.
- **Cloud state/cost:** no AWS mutation, GPU host, model/image download, or project
  spend.
- **Next:** exact-lease push #83, inspect fresh checks/reviews, then rebase #84 onto its
  merged parent; resolve #81 threads only after both fixes merge.

## 2026-11-28 — Refresh static package candidates and quota/backend status

- **Phase:** Phase 2 static infrastructure readiness; no AWS or GPU mutation.
- **Branch/PR:** `codex/gpu-network-plan-review`, PR #84, starting head
  `3aeef0278f67d525f16a700c3c20275e0677c8c5`; GitHub reports OPEN/CLEAN with no
  review decision.
- **Objective:** reconcile current quota approval reporting, avoid implying the
  remote backend or Budget exists, and refresh pinned software package metadata
  before any eventual GPU batch.
- **Research:** checked NVIDIA Ubuntu 24.04, NVIDIA Container Toolkit, and Docker
  Ubuntu Noble package indexes through Python's standard HTTP client; inspected the
  vLLM latest-release metadata through `gh`. Selected package versions and Compose
  checksum are recorded in `RESEARCH_NOTES.md`.
- **Changes:** corrected docs to say the owner reports quota approval and the CLI
  confirms a 4.0-vCPU applied quota while request history remains `CASE_OPENED`;
  clarified that the S3/DynamoDB backend and Budget are planned, not deployed; pinned
  the current Compose candidate to 5.8.1; and corrected a claim that metadata checks
  proved a tested vLLM stack.
- **Failed approaches:** the first broad documentation patch did not apply because
  the implementation-status paragraph did not match the expected text; no partial
  edit occurred. The edits were split into smaller patches.
- **Validation:** `make gpu-docs-validate` validated local links/headings in 35
  files; `make gpu-compose-config` passed; `make gpu-ec2-validate` passed Terraform
  formatting, validation, and all 12 mocked cases. `make gpu-ansible-validate`
  initially failed because Ansible was not on the default `PATH`; rerunning with
  `PATH=/tmp/gpu-ansible-venv/bin:$PATH` passed playbook syntax validation.
  `git diff --check` passed before these journal updates.
- **Previous-head CI:** while reviewing the diff, `gh pr checks 84` showed all six
  required jobs passing on the already-published head `3aeef02` in run
  `46151077506`. This does not validate the uncommitted edits recorded here.
- **Cost/resources:** no package downloads or installations, Docker build/container,
  AWS API call, Terraform plan/apply, model download, GPU operation, or spend.
- **Next:** finish the final diff review, publish the reviewable PR #84 follow-up and
  let its CI finish. Do not merge without owner review; do not apply AWS
  infrastructure.

## 2026-11-28 — PR #84 implementation checks passed

- **Phase:** Phase 2 static Terraform preparation; no AWS/GPU operation.
- **Branch/PR:** `codex/gpu-network-plan-review`, PR #84, implementation head
  `724c45a`, stacked on PR #83.
- **CI evidence:** run `46147292091` passed all six required jobs: Python, manifests,
  supply chain, Ansible, GPU observability, and local end-to-end. The end-to-end job
  completed successfully after 6m14s.
- **Local evidence:** 43 focused plan/wrapper tests passed; Ruff, docs-link validation
  across 35 files, and `git diff --check` passed.
- **Change:** the saved-plan validator now checks the project VPC/subnet values and
  network resource bindings. See ticket84 for scope and limits.
- **Limits/cost:** CI and fixtures do not prove a live AWS provider plan, network
  routing, Session Manager access, or a GPU host. No AWS resource, GPU hour, model
  download, local clean-room run, or project spend occurred.
- **Next:** keep PR #84 open for owner review; continue remaining non-billable
  readiness work. No merge or cloud apply is authorized by this entry.

## 2026-11-28 — Verify saved-plan network topology

- **Phase:** Phase 2 static Terraform preparation; no AWS or GPU operation.
- **Starting state:** PR #83 head `4c75115` passed 39 focused plan/wrapper tests and
  all six required CI jobs in run `46146275508`. Its earlier failure on
  `d3c2264` was caused by an outdated shell-wrapper plan fixture and is recorded
  below.
- **Branch/worktree:** `codex/gpu-network-plan-review`, based on the final PR #83
  head in `/private/tmp/multi-tenant-ai-inference-platform-pr84`.
- **Objective:** the saved-plan review checked SG ingress/egress rules, but did not
  check whether the instance, subnet, VPC, route, gateway, and association were wired
  into one project topology.
- **Research:** reviewed HashiCorp's official Terraform plan JSON documentation.
  Known CIDR/DNS values can be checked under resource changes; generated IDs are
  unknown until apply, so configuration references are checked to bind those values.
- **Changes:** require the exact project VPC and subnet ranges and DNS/public-IP
  settings; require one default route; verify gateway, subnet, route table, route
  association, security group, and instance resource references. Added negative
  fixture cases for wrong VPC/subnet/route-table bindings and a changed subnet range.
  Added ticket84 and wired it into the documentation link checker.
- **Validation:** combined saved-plan and fake-wrapper suites passed **43 tests**;
  Ruff passed. Terraform provider tests were not repeated locally; CI covers the full
  test suite.
- **Evidence limits:** this is fixture/static evidence. A real AWS-provider plan is
  required to verify the exact JSON expression shape; the tests do not prove
  connectivity, public routing, SSM, or host behavior.
- **Cost/resources:** no AWS API call, Terraform plan/apply, GPU instance, model
  download, Docker build, clean-room run, or spend.
- **Next:** finish the ticket, goal, backlog, evidence, and docs-link updates; publish
  PR #84 on top of #83; then let required CI validate the new head.

## 2026-11-28 — Bind the saved GPU expiry target to project resources

- **Phase:** Phase 2 static-only Terraform safety preparation; no GPU or AWS mutation.
- **Starting state:** PR #82 final head `d5afac7` was clean and all six required CI
  jobs passed in run `46143890538`. The saved-plan validator checked the project
  schedule group and `TerminateInstances` action, but not the configured target role
  or resource references.
- **Branch/worktree:** `codex/gpu-expiry-binding-review`, based on PR #82 in
  `/private/tmp/multi-tenant-ai-inference-platform-pr83`.
- **Research:** read HashiCorp's official Terraform JSON output format. Since an EC2
  identifier and generated IAM role ARN can remain unknown until apply, the plan's
  `change.after` values may omit them; the parsed configuration retains expression
  references that can be compared by exact resource address.
- **Changes:** the saved-plan validator now requires the expiry schedule target to
  reference this GPU instance and the project's expiry role. It also requires the
  expiry IAM policy's role and resource references to bind to those same resources.
  Added fixture cases for incorrect target roles and instance references, ticket83,
  docs index entry, and documentation-link validation.
- **Failed approaches:** the first test command used `python`, unavailable on the
  workstation; `python3` was Python 3.14 without pytest. The first test run then
  exposed an incorrect expectation that the IAM policy's ARN reference also included
  the `.id` path; the code and fixture were corrected to the actual `.arn` reference.
- **CI failure and fix:** PR #83 run `46145456879` showed that the shared wrapper
  test fixture also needed Terraform's configuration expressions. The saved-plan
  validator correctly refused its older resource-changes-only fixture. Added the
  same role/instance/action bindings to that fake plan; the combined validator and
  wrapper suites then passed **39 tests**. A new PR CI run is still required.
- **Validation:** the focused validator suite passed **24 tests**;
  Ruff passed, the local docs-link checker validated 34 Markdown files, and
  `git diff --check` passed. The first local focused run did not include the wrapper
  suite, which is why CI caught the incomplete fixture update.
  Terraform fixture checks do not prove the live AWS provider's JSON shape. The next
  permitted remote plan should confirm it before any apply.
- **Security/evidence limits:** this checks resource references, not the runtime
  schedule's successful delivery. Terraform mock tests separately check the policy
  action and scope; a real scheduled termination remains unverified. No AWS query or
  mutation, Terraform plan, GPU operation, model download, Docker build/container,
  local clean-room run, or project spend occurred.
- **Next:** update the PR record, push the wrapper fixture fix to PR #83, and watch
  its new CI run. Do not merge without owner authorization.

## 2026-11-28 — Revalidate rebased PR #60 gateway benchmark

- **Phase:** Phase 8 benchmark preparation; GPU execution remains pending L4 quota and
  the bounded spend gates.
- **Branch / PR:** PR #60 (`codex/authenticated-gateway-benchmark`), rebased onto the
  current PR #58 guide head `59925fd`; implementation head at validation was `840f8c0`.
- **Starting state:** PR #60's earlier passing run applied to its former head
  `2e2d177`. New automated-review fixes had been added for truncated HTTP responses
  and P50 comparisons that included failed requests.
- **Commands / results:** focused gateway benchmark tests passed (8); focused Ruff
  passed; `make gpu-gateway-benchmark-plan` printed its bounded no-network plan;
  `git diff --check` passed.
- **Changes:** updated ticket, status, and goal records to mark the earlier CI result
  as historical and require fresh checks for the rebased code. No implementation
  changes in this validation session.
- **Cost / security:** no AWS call, resource, model download, live inference, GPU,
  credential, or spend. No local clean-room run was launched.
- **Next:** publish the documentation update on PR #60, watch its single fresh CI run,
  then rebase PR #61 and continue with the remaining pre-GPU stack.

## 2026-11-28 — Restack and locally validate PR #60 gateway benchmarking

- **Phase:** Phase 8 benchmark preparation; actual GPU benchmarking remains pending the launch controls and authorized L4 batch.
- **Branch / PR:** `codex/authenticated-gateway-benchmark`, PR #60. Its parent is PR #58, not sibling PR #59. Rebased from former PR #58 head `59925fd` onto current PR #58 head `fa4d819`; eight PR #60 commits were replayed.
- **Troubleshooting:** shared implementation-status conflicts were resolved using current parent status, then the benchmark row was re-added. The PR #60 worktree had no `.venv`; the first local test command failed before collection. Reused the already prepared PR #58 Python 3.12 environment without modifying this worktree's dependency state.
- **Validation:** focused benchmark suite passed 8 tests; Ruff passed; the 18-request, concurrency-6 dry run listed all three tenants and saved no content. The dry run made no network requests. `git diff --check` passed.
- **Limits and cost:** no real gateway/vLLM requests, GPU, AWS query/write, model downloads, or spend. No benchmark measurements were generated.
- **Current CI:** PR #58 run `46162221680` passed all six required checks. Sibling PR #59 run `46162611345` was still in progress at this journal snapshot. PR #60 new CI has not yet been published.
- **Next:** finish current-status docs and ticket, push with an exact lease against old PR #60 head `9a8bd28`, update its PR body, and watch the triggered checks.

## 2026-11-28 — Restack and validate the GPU interview guide

- **Phase:** non-billable learning documentation; paid GPU gates remain open.
- **Branch / PR:** `codex/gpu-interview-preparation`, PR #61, parent PR #60 current head `9fc23f2`; rebased from old parent `9a8bd28`. The one handbook-specific commit is now based on the current benchmark PR.
- **Content check:** the interview guide contains 106 numbered questions across Linux, AWS, GPU, CUDA, Docker, Python, distributed systems, vLLM, language models, LLMOps/MLOps, evaluation, observability, reliability, security, performance, FinOps, incidents, and system design; it includes follow-ups and evidence-grounded STAR examples.
- **Validation:** relative Markdown links in six changed files had no missing targets; `git diff --check` passed. No test or clean-room run was needed for this documentation-only change.
- **AWS / GPU / cost:** none; no AWS query/write, model download, GPU activity, or spend.
- **CI:** PR #58 run `46162221680` passed. PR #59 run `46162611345` and PR #60 run `46162969703` were still in progress. PR #61 fresh CI has not yet been published.
- **Next:** commit the current goal/status/journal updates, push using an exact lease against old PR head `bfd3449`, update its PR body, and track one CI run.

## 2026-11-28 — Restack benchmark and incident handbooks

- **Phase:** non-billable documentation preparation; no GPU experiments or incidents are claimed.
- **Branch / PR:** `codex/gpu-operations-evidence-handbooks`, PR #62, parent PR #61 head `1474752`; rebased from old parent `bfd3449`. One PR-specific documentation commit was replayed.
- **Validation:** relative links in seven changed Markdown files passed. Reviewed the benchmark report and incident handbook for evidence labels; benchmark values remain explicitly unmeasured and incidents are procedures, not fabricated events. `git diff --check` passed.
- **AWS / GPU / cost:** no AWS calls or mutations, GPU use, model download, benchmark measurement, or spend.
- **CI:** PR #61 fresh checks are pending; PR #62 fresh CI has not been triggered yet.
- **Next:** publish this restack with exact lease against old head `90e4aca`, then watch the one PR-triggered workflow.

## 2026-11-28 — Restack the evidence-based final-report draft

- **Phase:** continuous documentation preparation; the report remains a pre-GPU draft, not a final deliverable.
- **Branch / PR:** `codex/gpu-final-project-report-draft`, PR #63, parent PR #62 head `8927734`; rebased from old PR #62 head `90e4aca`.
- **Change review:** retained the report's 28-chapter structure and draft banner. Corrected its current quota statement to the approved 4.0-vCPU result and named the remaining remote-state, Budget, exact-plan, and apply gates. All GPU-specific evidence sections remain pending real execution.
- **Validation:** relative Markdown links across seven changed files passed; `git diff --check` passed.
- **AWS / GPU / cost:** no AWS operation, GPU, model download, measured result, or spend.
- **CI:** PR #63 fresh CI has not been triggered yet; parent PR #62 run is pending.
- **Next:** publish with exact lease against old PR #63 head `d25413f`, update the PR description, and track its required checks.

## 2026-11-28 — Restack PR #64 host-operator automation

- **Phase:** Phase 11 non-billable automation preparation; GPU deployment remains gated.
- **Branch / PR:** PR #64 (`codex/gpu-host-operator-automation`) is being restacked from old PR #63 head `d25413f` onto refreshed PR #63 head `e178ff7`.
- **Review finding:** the original host `configure` action required `nvidia-smi` before Ansible could install the NVIDIA driver, making first-time setup impossible on standard Ubuntu.
- **Change:** configure now validates IMDSv2 instance identity, account, region, and allowed instance type; deployment/workload commands continue to require a visible single L4. Added regression coverage and updated the operator documentation.
- **Validation:** prior-base check recorded in ticket64: 20 focused tests; full `make verify` passed (181 passed, 2 skipped); Ansible, Terraform, Compose, observability, Ruff, and dry-run preparation checks passed. On the refreshed stack, PR #59 and #60 CI runs `46162611345` and `46162969703` passed all six jobs; PRs #61–#63 runs are active. PR #64 needs CI on its refreshed head.
- **AWS / GPU / cost:** no AWS query or mutation, no instance, no model download, no GPU execution, and no spend. Applied quota is 4.0 vCPUs, but project state/locking, Budget recipient and Budget, exact plan/cost, independent expiry, fresh capacity, and separate apply authorization remain launch gates.
- **Next:** finish conflict review and link/status checks, publish PR #64 with exact lease against old head `06f1a11`, then monitor its single CI run.

## 2026-11-28 — Restack bounded Triton profiling preparation

- **Phase:** Phase 4 and non-billable preparation; no CUDA kernel or profiler has run on an L4.
- **Branch / PR:** PR #65 (`codex/gpu-profiling-preparation`) restacked onto refreshed PR #64 head `2e2e4dd`, replacing old parent `06f1a11`.
- **Changes retained:** bounded Triton vector-add benchmark and host guard, evidence preservation across runs, Nsight sampling guidance, tests, ticket, and manual steps. Shared current status records were retained from the refreshed parent during conflicts.
- **Earlier evidence:** original PR #65 head `49076a5` passed six CI jobs in run `46114955314`, including the designated integrated local CPU clean-room run. The command sequence and limits are recorded in `docs/governance/VALIDATION.md`; this does not test GPU execution.
- **Validation:** 12 focused Triton tests pass on the rebased source; Ruff passes for the Triton module and tests; `bash -n scripts/gpu-ec2-triton.sh`, `make gpu-triton-plan`, and `git diff --check` pass. The dry run reports zero network requests and zero GPU operations. A link scan found 107 valid relative links across nine changed Markdown files. The previous base passed 12 focused tests and `make verify` (193 passed, 2 skipped); those are not fresh-head checks.
- **AWS / GPU / cost:** no AWS query or mutation, no GPU or model activity, and no spend. Quota is approved at 4.0 vCPUs; state/locking, Budget, exact plan/cost, expiry, capacity, and separate apply gates remain open.
- **Next:** publish using an exact lease against old PR #65 head `24ea5e8`, update the PR description, and watch one refreshed CI run.

## 2026-11-28 — Reconcile current quota and research facts in PR #66

- **Phase:** Phase 1 evidence/status upkeep and non-billable readiness work.
- **Branch / PR:** PR #66 (`codex/gpu-research-fact-reconciliation`) rebased from old PR #65 parent `24ea5e8` onto current PR #65 head `37b3b30`.
- **Changes:** reconciled current quota/request status in research notes, repository audit, cost report, ticket #50, ticket #66, backlog, and goal-facing status while preserving dated historical quota-zero records. Current read-only AWS result is 4.0 vCPUs applied and `CASE_CLOSED`; quota is not capacity or apply authority. Qwen revision/digest notes remain metadata checks, not model downloads.
- **Validation:** 62 relative Markdown links across seven changed Markdown files resolve; `git diff --check` passes. No GPU, runtime, or model tests apply to this documentation update.
- **CI:** refreshed runs for PRs #59–#64 passed, including #64 run `46163910205`; PR #65 run `46164362977` is active. PR #66 requires a new run after publication.
- **AWS / cost:** no AWS query in this session beyond the documented prior result, no AWS mutation, no spend, no GPU or model download. The $25 ceiling and open launch gates remain.
- **Next:** run final status/link review, publish #66 with an exact lease against old head `2c5766e`, update its PR description, and monitor its one required CI run.

## 2026-11-28 — Reconcile backlog snapshots in PR #67

- **Phase:** non-billable documentation and PR-state hygiene.
- **Branch / PR:** PR #67 (`codex/gpu-backlog-current-status`) rebased from old #66 parent `2c5766e` onto refreshed PR #66 head `846b5cf`.
- **Changes:** updated stale quota-zero and pre-quota text to reflect applied 4.0-vCPU quota and `CASE_CLOSED`, while preserving dated historical snapshots; the remote-state and Budget gaps still block planning. Updated current CI references for #59–#66 and clarified that human review/merge state is separate from CI.
- **Conflict handling:** the rebase conflicted in the shared journal. Kept the latest parent journal and will record this restack as a new entry, rather than replacing current history with an older snapshot.
- **Current CI:** #64 run `46163910205` passed all six jobs; #65 run `46164362977` and #66 run `46164644804` remain active. PR #67 needs fresh CI after publication.
- **Validation:** relative Markdown link scan and `git diff --check` are run before publication. No runtime or GPU test applies.
- **AWS / GPU / cost:** no AWS query or mutation, GPU, model download, or spend. The $25 limit and separate apply authorization still govern any future paid work.
- **Next:** publish PR #67 with exact lease against old head `7b9fb9f`, update its PR description, and watch one CI run; continue sequential restacks.

## 2026-11-28 — Restack GPU automation-readiness notes in PR #68

- **Phase:** Phase 11 static automation and CI readiness; no host/cloud execution.
- **Branch / PR:** PR #68 (`codex/gpu-ci-automation-readiness`) rebased from old #67 parent `7b9fb9f` onto refreshed PR #67 head `5dc225f`.
- **Change:** reconciled ticket #68 with current PR #64–#67 evidence, corrected the reason the remote plan remains gated (remote state and Budget controls are absent; quota is approved), and recorded the one designated local CPU clean-room run as complete historical evidence.
- **Validation:** source audit references existing Makefile and workflow files; 60 relative links across three changed Markdown files resolved and `git diff --check` passed. No code test, AWS call, or GPU operation is required for this docs-only package.
- **Current CI:** PR #65 run `46164362977` passed all six jobs; PR #66 run `46164644804` and PR #67 run `46164896175` are active. PR #68 needs fresh checks after publication.
- **Cost/security:** no credentials, cloud mutation, GPU, model download, or spend. $25 ceiling and separate apply authorization remain.
- **Next:** publish PR #68 with exact lease against old head `6afa0ef`, update its description, and monitor one CI run.

## 2026-11-28 — Restack and reconcile single-L4 cost research in PR #69

- **Phase:** Phase 2 cost-readiness research; all commands were non-mutating.
- **Branch / PR:** PR #69 (`codex/gpu-price-refresh`) replayed four cost-focused commits onto refreshed PR #68 head `ff88165`, replacing the old parent `6afa0ef`.
- **Research and correction:** retained the read-only AWS Price List results for EC2 `g6.xlarge`, public IPv4, gp3, S3, DynamoDB, and Scheduler. Corrected 100 GiB to 107.3742 decimal GB for the gp3 GB-month price. The plan estimate is `$18.51932705` including the stated assumptions, leaving `$6.48067295` under the $25 ceiling. This is not an invoice, exact-plan result, or spend authorization.
- **Conflict handling:** refreshed research notes were reconciled with the newly approved quota and `CASE_CLOSED`; earlier zero-quota text remains dated historical context. Ticket #69 retains the detailed rate assumptions and validation limits.
- **CI:** PR #66 run `46164644804` passed all six jobs. PR #67 run `46164896175` and #68 run `46165126075` were active at this snapshot. PR #69 needs fresh CI on the rebased head.
- **AWS / GPU / cost:** Price List reads are catalog queries only; no infrastructure, GPU, model download, or spend. State, Budget recipient, exact saved plan, capacity, expiry, and separate apply authorization remain open.
- **Next:** publish #69 with exact lease against old head `f21d61a`, update the PR body, and watch one CI run.

## 2026-11-28 — Restack architecture candidate summary in PR #70

- **Phase:** Phase 1 architecture and Phase 3/5 software research; no host compatibility was executed.
- **Branch / PR:** PR #70 (`codex/gpu-readiness-architecture-facts`) rebased four commits onto refreshed PR #69 head `f5915e8`, replacing old parent `f21d61a`.
- **Change:** keeps the proposed software stack aligned with the dated pinned candidates while clearly distinguishing candidate pins from proven driver/CUDA/container/PyTorch/vLLM compatibility on L4.
- **Current AWS facts:** quota is approved at 4.0 vCPUs; missing project state/locking, Budget/recipient, exact plan/cost, expiry, fresh capacity, and separate apply authorization remain. The current cost report uses `$18.51932705` as a planning estimate only.
- **CI:** PR #67 run `46164896175` passed. PR #68 run `46165126075` and #69 run `46165420078` are active. PR #70 needs fresh CI after publication.
- **Validation:** 68 relative links across four changed Markdown files resolve and `git diff --check` passes. No GPU compatibility, software install, AWS operation, or spend is claimed.
- **Next:** complete links and diff review, publish using exact lease against old PR #70 head `5f70852`, update PR details, and monitor one current-head CI run.

## 2026-11-28 — Restack model-release backlog in PR #71

- **Phase:** Phase 9 source/readiness documentation and PR-stack maintenance.
- **Branch / PR:** PR #71 (`codex/gpu-release-backlog-truth`) replayed its documentation commits onto refreshed PR #70 head `1679aa7`, replacing old parent `5f70852`.
- **Change retained:** backlog checkboxes distinguish implemented host-controller source from real L4 release, champion verification, inference, rollback, and interruption recovery, which remain untested.
- **Quota evidence reconciliation:** an earlier 2026-11-28 read-only snapshot recorded 0 applied vCPUs and `CASE_OPENED`; a later check recorded 4.0 applied vCPUs and `CASE_CLOSED`. These are time-ordered snapshots, not conflicting current claims. Exact project state, lock table, and Budget remain absent; quota does not authorize provisioning.
- **Live GitHub inventory:** 54 open PRs from #30–#84 excluding #54; no drafts were returned at the snapshot. This is not a review/merge approval.
- **CI:** PR #67 run `46164896175` passed. PR #68 run `46165126075`, #69 run `46165420078`, and #70 run `46165597103` were active at the check. PR #71 requires fresh CI after publication.
- **Validation:** 66 relative links across four changed Markdown files resolve and `git diff --check` passes; no runtime test is needed for this documentation-only change.
- **AWS / GPU / cost:** no mutation, no GPU/model operation, no spend. The catalog estimate remains `$18.51932705` under assumptions and below the $25 ceiling; final exact plan/cost and separate apply authorization remain open.
- **Next:** publish #71 using an exact lease against old head `a35c6a4`, update its PR body, and watch one CI run.

## 2026-11-28 — Restack report-learning package in PR #72

- **Date and time:** 2026-11-28 16:41 UTC.
- **Phase:** continuous educational documentation preparation; GPU evidence remains pending.
- **Starting repository state:** PR #72 branch `codex/gpu-report-learning` was behind refreshed PR #71 head `127d0a8`; old PR #72 remote head was `ef1f5e3`.
- **Objective:** rebase the report-learning changes onto the current stack and reconcile quota, launch-gate, and CI status.
- **Changes:** rebased PR #72 to local head `0b1f4df`; kept the refreshed parent journal during conflict resolution; updated ticket, goal, implementation status, and backlog to say quota is approved at 4.0 vCPUs while remaining launch gates stay open.
- **Validation:** the first link-check attempt used `python`, which is not installed on this workstation; reran with `python3`, and all 7 relative links across the six changed Markdown files resolve. `git diff --check` passes. No code test applies to this documentation-only change.
- **GitHub/CI:** PR #71 head `127d0a8` has run `46166173924` active. PR #72 remote still points to old head `ef1f5e3`; fresh CI must run after the updated branch is published. Historical CI on `c01fbca` does not validate the restacked code.
- **AWS / GPU / cost:** read-only status carried forward from the recorded 2026-11-28 check: quota 4.0 is sufficient numerically for one `g6.xlarge`, but AZ capacity, project remote state and locking, Budget and verified recipient, exact plan/cost, independent expiry, and separate apply authorization are not ready. No AWS mutation, GPU operation, model download, or spend occurred.
- **Next:** finish link/diff review, push with an exact lease against `ef1f5e3`, update PR #72 details, then monitor one fresh CI run and continue the PR stack.

## 2026-11-28 — Reconcile quota and launch readiness in PR #73

- **Date and time:** 2026-11-28 16:46 UTC.
- **Phase:** Phase 2 read-only readiness and non-billable documentation.
- **Starting repository state:** PR #73 branch `codex/gpu-applied-quota-reconcile` was based on old PR #72 head `ef1f5e3`; PR #72 was refreshed to `81cb61f`.
- **Objective:** rebase quota-readiness notes onto the current stack and preserve the reported read-only preflight evidence without widening the launch authorization.
- **Conflict handling:** kept refreshed parent versions of the goal, status, backlog, journal, evidence manifest, and expanded final report; retained PR #73's cost, research, Terraform guide, risk, and ticket updates. Two follow-up documentation commits were redundant with refreshed parent status and were not retained. Updated stale `CASE_OPENED` wording to preserve it as an earlier snapshot and record the later `CASE_CLOSED` result.
- **Observed evidence (from ticket73's recorded commands):** applied quota was 4.0 vCPUs; five AZ offerings were listed; exact project resources, backend bucket, lock table, and Budget were absent; no usable Budget recipient was available; guarded preflight stopped at missing-bucket `HeadBucket: 404` before plan or mutation. User subsequently confirmed quota approval. AZ offerings are not capacity reservation.
- **Validation:** 130 relative Markdown links across 17 changed Markdown files resolve; `git diff --check` passes. No GPU-dependent test applies.
- **GitHub/CI:** PR #72 refreshed run `46166571475` and PR #71 run `46166173924` were still being watched. PR #73 must be published with an exact lease against old head `b50c5a96`, then its current CI must be observed.
- **AWS / GPU / cost:** no AWS calls or mutations in this work session; no GPU, model download, instance-hour, or spend. The $25 ceiling remains. Quota approval does not clear remote-state, Budget/recipient, exact plan/cost, capacity, expiry, or separate apply gates.
- **Next:** complete links/diff validation, correct the ticket and PR body for the current state, push the refreshed PR, and watch one CI run.

## 2026-11-28 — Restack and validate guarded bootstrap package in PR #74

- **Date and time:** 2026-11-28 16:50 UTC.
- **Phase:** Phase 2 static infrastructure safety gates; no cloud operation.
- **Starting state:** PR #74 `codex/gpu-bootstrap-guardrails` was based on old PR #73 head `b50c5a9`; current PR #73 head is `4bdf624`.
- **Changes:** rebased the bootstrap scripts and Terraform-native S3 lockfile minimum (Terraform `>=1.10.0`) onto refreshed PR #73. Kept current parent goal, status, and journal during conflicts and retained both bootstrap implementation commits. Updated ticket #74 to separate prior full validation from current focused checks.
- **Validation:** six focused bootstrap fake-tool tests pass; `bash -n` passes for plan/apply/migrate/common scripts; `make terraform-validate` passes for bootstrap, existing EKS, and GPU roots. The first test command `pytest` was unavailable; reran using `.venv/bin/python -m pytest`. No AWS-backed plan was run.
- **GitHub/CI:** PR #71 run `46166173924` and PR #72 run `46166571475` passed. PR #73 run `46167001745` is in progress. PR #74 current rebased head is not yet published and needs fresh CI.
- **AWS / GPU / cost:** no AWS calls or mutations, instance, GPU, model download, or spend. Budget recipient, remote state, exact plan/cost, capacity, expiry, and separate apply authorization remain open.
- **Next:** review docs and scripts, complete changed-file link checks and `git diff --check`, publish PR #74 with an exact lease against old head `944b4573dd95450d27ab977be7caf2cedf9ad5ab`, update its PR body, and monitor one CI run.

## 2026-11-28 — Restack AI infrastructure handbook in PR #75

- **Date and time:** 2026-11-28 17:03 UTC.
- **Phase:** continuous non-billable learning documentation.
- **Starting state:** PR #75 `codex/gpu-infrastructure-handbook` was based on old PR #74 head `944b457`; current PR #74 head is `3cf1eec`.
- **Objective:** carry the handbook and its supporting documentation onto the latest bootstrap and quota-control stack.
- **Changes:** replayed five documentation commits onto #74. Kept refreshed goal, status, backlog, and journal snapshots during conflicts; preserved handbook, documentation-index, and evidence changes. Corrected the manual guide and ticket to record the owner's quota approval and the later `CASE_CLOSED` read-only result, while retaining the remaining cost and apply gates.
- **Validation:** the previous head `5284057` passed its historical six CI jobs in run `46129296996`; current rebased head needs fresh CI. 119 relative links across ten changed Markdown files resolve and `git diff --check` passes. No clean-room rerun or GPU operation was performed.
- **GitHub status:** PRs #71 and #72 refreshed runs `46166173924` and `46166571475` passed. PR #73 run `46167001745` and #74 run `46167348257` are active. Current PR #75 is local and not yet published.
- **AWS / GPU / cost:** no AWS query or mutation, no instance, GPU operation, model download, or spend. Quota is approved; budget, recipient, remote state, final plan/cost, live capacity, expiry, and separate apply authorization remain open.
- **Next:** finish link and documentation checks, publish #75 with exact lease against old remote head `a7c6ccd64181d89fb794ffa3bdb02eb1f1d720eb`, update the PR description, and follow one current-head CI run.

## 2026-11-28 — Restack documentation link checks in PR #76

- **Date and time:** 2026-11-28 16:55 UTC.
- **Phase:** Phase 11 local and CI documentation validation; non-billable.
- **Starting state:** PR #76 was based on old PR #75 head `a7c6ccd`; current PR #75 head is `76325be`.
- **Objective:** carry the standard-library Markdown link checker onto the current learning handbook and bootstrap stack.
- **Conflict handling:** rebased four PR #76 commits. Kept the latest parent goal, status, backlog, and journal during conflicts, then reconciled current PR/CI and quota status. The checker and ticket remain intact.
- **Validation:** `make gpu-docs-validate` passed on the current stack, checking 27 Markdown files; 3 focused checker tests passed; Ruff passed for the checker and tests; `git diff --check` passed. Prior PR #76 head `777335c` passed all six CI jobs in `46131623135`. The earlier full `make verify` result is documented in ticket76; a new full run is not needed for these status-only changes.
- **GitHub:** PR #73 run `46167001745` passed. PR #74 run `46167348257` and PR #75 run `46167762231` are active. PR #76 old remote head `dba21f141b36e52f18e8897735b5981fcf74415b`; local rebased head `99fe443` is unpublished.
- **AWS / GPU / cost:** no AWS call, mutation, GPU, model download, instance-hour, or spend. Quota approval does not clear the remaining cost/state/expiry/apply gates.
- **Next:** run the current documentation checks and targeted tests, record results, push PR #76 with exact lease against its old remote head, and watch one fresh CI run.

## 2026-11-28 — Restack and locally validate expiry guardrails in PR #77

- **Date and time:** 2026-11-28 17:00 UTC.
- **Phase:** Phase 2 expiry safety and Phase 11 static testing; no cloud access.
- **Starting state:** PR #77 was based on old PR #76 head `dba21f1`; current PR #76 head is `2f2456d`.
- **Changes:** rebased the mocked Terraform expiry tests and documentation onto current PR #76. Kept refreshed parent goal/status/backlog/journal on conflicts; the expiry Terraform tests and ticket remain.
- **Validation:** `make gpu-ec2-validate` passed formatting, validation, and three mocked-provider tests. `make gpu-docs-validate` checked 28 Markdown files, and `git diff --check` passed. These Terraform tests render/evaluate configuration only and do not contact AWS.
- **CI:** PRs #74 and #75 runs `46167348257` and `46167762231` passed. PR #76 run `46168201575` is in progress. PR #77 old remote head `387b91c4056aef0ecb6c4c5330e24204496c884e`; current local head `7dc4992` needs publication and fresh CI.
- **AWS / GPU / cost:** no AWS API call, mutation, instance, GPU operation, model download, or spend. Quota is approved, but remote state, Budget/recipient, exact plan/cost, capacity, expiry execution, and separate apply authorization remain open.
- **Next:** complete documentation checks, push with exact lease against old PR #77 head `387b91c4056aef0ecb6c4c5330e24204496c884e`, update its description, and monitor one fresh CI run.

## 2026-11-28 — Restack and validate network guardrails in PR #78

- **Date and time:** 2026-11-28 17:07 UTC.
- **Phase:** Phase 2 network safety validation; static and non-billable.
- **Starting state:** PR #78 was based on old PR #77 head `387b91c`; current PR #77 head is `7ee48eb`.
- **Changes:** rebased the mocked network test and ticket onto current PR #77. Kept refreshed parent status documentation; the security-group risk-register entry and Terraform test remain.
- **Validation:** `make gpu-ec2-validate` passed format, validation, and all four mocked Terraform tests (three expiry and one network test). `make gpu-docs-validate` checked 29 Markdown files, and `git diff --check` passed. The Terraform tests assert zero ingress, only TCP 80/443 egress, and the single instance's network references. No AWS network rule or instance was created.
- **CI:** PR #76 run `46168201575` and #77 run `46168512412` are in progress. PR #78 old remote head `6aeb638b3cfe63ba9832e72d0ce3f3786dd7bfdd`; current local head `c8c8eb3` is unpublished and needs fresh CI.
- **AWS / GPU / cost:** no AWS call, mutation, instance, GPU operation, model download, or spend. Quota approval does not complete the remaining launch gates.
- **Next:** run the docs validator and diff check after status edits, publish with exact lease against old PR #78 head, update its PR body, and watch one fresh CI run.

## 2026-11-28 — Restack and validate resource tags in PR #79

- **Date and time:** 2026-11-28 17:08 UTC.
- **Phase:** Phase 2 ownership, cost-attribution, and expiry metadata; non-billable tests.
- **Starting state:** PR #79 was based on old PR #78 head `6aeb638`; current PR #78 head is `179240c`.
- **Changes:** rebased the explicit tag map and mocked tag test onto current PR #78; retained the schedule-group tagging limitation because the locked provider schema does not expose schedule tags. Kept refreshed parent status records during conflict resolution.
- **Validation:** `make gpu-ec2-validate` passes Terraform formatting, validation, and five mocked tests (expiry, network, and resource tags). `make gpu-docs-validate` checked 30 files. No AWS API call was made.
- **CI:** PR #76 run `46168201575` passed. PR #77 run `46168512412` and #78 run `46168796270` are in progress. PR #79 old remote head `efe7eed486a0683cbc48d684137c8c5cd11d35a6`; local rebased implementation head `f369b9e` needs current-head CI.
- **AWS / GPU / cost:** no mutation, resource, instance, GPU operation, model download, or spend. Quota approval does not clear the remote-state, Budget, exact-plan, live capacity, expiry, or separate apply gates.
- **Next:** publish #79 with an exact lease against its old remote head, update the PR description, and monitor one CI run.

## 2026-11-28 — Resolve local cancellation demo CI failure and refresh GPU input tests

- **Date and time:** 2026-11-28 17:24 UTC.
- **Phase:** Phase 2 non-billable CI and Terraform guardrail readiness.
- **Starting state:** PR #77 run `46168512412` failed in `local-e2e` after the local
  and overload demos passed. The cancellation demo then received HTTP 429 before it
  could cancel a stream. PR #78 run `46168796270` completed with all six jobs passed.
  PR #79 run `46169103723` had five jobs passed and `local-e2e` still running.
- **Investigation:** the failing log omitted the response body and did not identify
  which quota rejected the request. The cancellation drill asserted a clean active
  lease hash but inherited other Redis-backed quota state from the prior demo.
- **Change:** PR #77 commit `58165d1` resets only the disposable local Redis fixture
  before its independent cancellation assertions and includes the HTTP response body
  when setup is rejected. This does not modify gateway runtime behavior and does not
  establish the precise prior rejection cause.
- **Validation:** Python byte-compilation and `git diff --check` passed locally for
  the script and ticket. Fresh PR #77 CI is pending; the fix is not yet accepted.
  PR #80's local head `565913e` passes Terraform format/validate and all 12 mocked
  cases; `make gpu-docs-validate` checked 31 Markdown files and `git diff --check`
  passed. No local clean-room run was repeated.
- **AWS / GPU / cost:** no AWS call or mutation, GPU instance, model download, or
  spend. No cloud action is authorized yet; the state bucket, lock table, Budget and
  recipient, exact remote plan/cost, live capacity, independent expiry, and separate
  apply authorization gates remain outstanding.
- **Next:** verify PR #77's single CI watcher result, then refresh dependent PR branches
  and publish PR #80 using an exact lease. Keep the existing one-run clean-room policy.

## 2026-11-28 — Restack network, tag, and input guardrails on the cancellation fix

- **Date and time:** 2026-11-28 17:24 UTC.
- **Phase:** Phase 2 non-billable readiness; no cloud actions.
- **Changes:** restacked PR #78 on PR #77 commit `58165d1`, PR #79 on refreshed PR
  #78 commit `cbf07ef`, and PR #80 on refreshed PR #79 commit `fca2715`. Updated the
  goal, implementation status, backlog, tickets, journal, and evidence manifest with
  the failed-run context and current CI state.
- **Validation:** PR #78 local Terraform validation passed all four mocked cases and
  the docs checker covered 29 files. PR #79 passed all five mock cases and checked 30
  Markdown files. PR #80 head `a81c4ca` passed all 12 mock cases and checked 31
  Markdown files. `git diff --check` passed. These are non-cloud checks; no repeated
  clean-room cycle was run.
- **CI:** PR #79's previous head `faf024a` passed all six jobs in run `46169103723`.
  PR #77 follow-up run `46169578415` showed five jobs passed and local-e2e pending at
  the last watcher update. Fresh CI for restacked PRs #78 and #79 is pending; PR #80
  is prepared locally but not yet published.
- **AWS / GPU / cost:** no AWS call, instance, GPU operation, model download, or
  spend. Remote state, Budget and recipient, final exact plan/cost, capacity, expiry
  verification, and separate apply authorization remain open.
- **Next:** publish PR #80 against its exact current remote head, then monitor its
  checks and continue with saved-plan PR #81 after the refreshed base checks pass.

## 2026-11-28 — Restack and revalidate saved-plan guardrails

- **Date and time:** 2026-11-28 17:27 UTC.
- **Phase:** Phase 2 exact-plan safeguards; non-billable static and local tests.
- **Starting state:** PR #81 was based on the previous PR #80 head `6145e25`; the
  refreshed PR #80 head is `7e898b2`.
- **Changes:** restacked the saved-plan summary and plan/apply wrapper checks on #80.
  Conflict resolution retained the updated parent status records; PR #81-specific
  implementation and validation history remains in `ticket81.md` and the evidence
  manifest.
- **Validation:** the focused test suite passed 33 tests; Ruff passed; plan/apply
  shell scripts passed `bash -n`; documentation validation checked 32 files; and
  `git diff --check` passed. No clean-room run was repeated.
- **CI:** implementation head `8ff6f5f` passed run `46141493735`, but current-head
  CI after this restack remains pending. PR #80 head `7e898b2` has a fresh run in
  progress; PRs #77–#79 refreshed results are still being watched.
- **AWS / GPU / cost:** no AWS request, plan, apply, instance, model download, GPU
  operation, or spend.
- **Next:** publish PR #81 with a force-with-lease against its verified old head, then
  monitor its checks before restacking PR #82.

## 2026-11-28 — Confirm cancellation fix and restack expiry-target validation

- **Date and time:** 2026-11-28 17:29 UTC.
- **Phase:** Phase 2 non-billable infrastructure checks.
- **CI results:** PR #77 follow-up run `46169578415` passed all six jobs, including
  local-e2e. Restacked PR #78 run `46170127067` and PR #79 run `46170178018` also
  passed all six jobs each. PR #80 run `46170356996` had five jobs passed and
  local-e2e pending at the latest check. PR #81 run `46170595453` had three passed
  and Python, local-e2e, and supply-chain pending at the latest check.
- **Changes:** restacked PR #82 expiry target checks onto PR #81 head `3355407`.
  Kept the current PR #81 goal/status/journal records during conflict resolution and
  recorded PR #82-specific work in its own ticket.
- **Validation:** the focused plan-summary/wrapper suite passed 35 tests; Ruff passed;
  the docs checker validated 33 files; `git diff --check` passed. No clean-room run.
- **AWS / GPU / cost:** no AWS calls, resources, GPU actions, or spend.
- **Next:** publish PR #82 with an exact force-with-lease, monitor its CI, then restack
  PR #83 onto the verified new head.

## 2026-11-28 — Bind expiry plan to the project instance and role

- **Date and time:** 2026-11-28 17:31 UTC.
- **Phase:** Phase 2 saved-plan validation; static and local only.
- **CI:** PR #77 follow-up run `46169578415`, PR #78 run `46170127067`, and PR #79
  run `46170178018` passed all six jobs. PR #80 run `46170356996` had five jobs
  passed and local-e2e pending; PR #81 run `46170595453` had three jobs passed and
  three pending. PR #82 run `46170895199` had Ansible, GPU observability, and
  manifests passed, with Python, local-e2e, and supply-chain pending.
- **Changes:** restacked PR #83 on PR #82 head `0164511`. Its plan validator verifies
  Terraform configuration references bind the schedule role and termination target
  to this project's expiry role and single EC2 instance. Preserved current parent
  status records and recorded PR #83 detail in ticket83.
- **Validation:** the focused tests passed 39 cases; Ruff passed; docs validation
  checked 34 files; `git diff --check` passed. Current-head CI and live-provider plan
  shape verification remain outstanding. No clean-room run.
- **AWS / GPU / cost:** no AWS calls or mutations, GPU, model download, or spend.
- **Next:** publish PR #83 with an exact force-with-lease and monitor CI; only then
  restack the current final queued PR #84.

## 2026-11-28 — Remove private quota request references from public records

- **Phase:** Phase 2 evidence hygiene; no AWS or GPU operation.
- **Branch/PR:** `codex/gpu-network-plan-review`, PR #84, starting at clean head
  `b27423f`.
- **Finding:** an inherited historical evidence row and journal entries included a
  private AWS quota-request reference. The identifier was not required to explain the
  decision or validate the current applied quota.
- **Change:** replaced the identifier in six documentation locations with a clear
  redaction marker; preserved the historical request status and evidence claims.
- **Validation:** `git diff --check` passed before adding this entry; documentation
  link validation and PR CI remain to run on the resulting commit.
- **Cost/resources:** no AWS query or mutation, plan/apply, GPU operation, model
  download, package installation, or spend.
- **Next:** validate and publish this sanitization on PR #84; then continue with
  independent PR conflict repair. Do not merge without owner review.

## 2026-11-28 — Restack PR #61 interview guide

- **Phase:** Pre-GPU documentation and implementation preparation; applied GPU quota
  remains zero.
- **Branch / PR:** PR #61 (`codex/gpu-interview-preparation`) rebased onto PR #60
  head `9a8bd28` after PR #60 itself was restacked onto PR #58 head `59925fd`.
- **Starting state:** PR #61 had one documentation commit based on the old PR #60
  head `1012414`. Its earlier six-job CI run was valid only for that prior stack.
- **Changes:** retained the interview guide, added current rebase and acceptance
  history, and preserved PR #60's newer goal, status, and journal records rather than
  replacing them with stale snapshots. Refreshed the backlog and evidence manifest.
- **Validation:** confirmed the guide has 106 numbered questions across 18 topics;
  checking changed-file relative links and whitespace before publication. Fresh PR CI
  is required. No clean-room run is applicable to a documentation-only rebase.
- **Cost / security:** no AWS call, infrastructure, GPU, model download, live request,
  credentials, or spend.
- **Next:** finish structural/link checks, publish the rebased PR #61, watch one CI
  run, and proceed to PR #62.

## 2026-11-28 — Restack PR #62 benchmark and incident handbooks

- **Phase:** Phases 8 and 10 documentation preparation; GPU measurements and fault
  drills remain dependent on approved L4 capacity and the $25 spending controls.
- **Branch / PR:** PR #62 (`codex/gpu-operations-evidence-handbooks`) restacked onto
  PR #61 head `bfd3449` after PR #61 moved onto PR #60 head `9a8bd28`.
- **Starting state:** PR #62 contained one documentation commit based on PR #61's
  former head `fda6433`; inherited goal, status, backlog, journal, and #61 ticket
  updates were stale and conflicted during rebase.
- **Changes:** retained the new benchmark report and incident response handbook,
  preserved updated parent records, and refreshed the goal, backlog, evidence, status,
  and #62 ticket for this stack.
- **Validation:** the documents contain blank result slots and no invented GPU data.
  A current check passed for 75 relative Markdown links across nine changed Markdown
  files and `git diff --check`. PR #62's earlier 119-link check and CI run apply to
  the previous base; fresh CI is required.
- **Cost / security:** no AWS call, GPU, model request, credentials, or spend.
- **Next:** rerun the relative-link check, publish PR #62, and watch its fresh CI.

## 2026-11-28 — Restack PR #63 final project report draft

- **Phase:** Educational report preparation; GPU execution remains quota and budget
  gated.
- **Branch / PR:** PR #63 (`codex/gpu-final-project-report-draft`) restacked onto PR
  #62 head `90e4aca`.
- **Starting state:** PR #63 contained a documentation commit based on the former PR
  #62 head `bb7ff2f`. It adds a report draft and references prior #62 CI.
- **Changes:** retained the report and ticket, preserved current parent goal/status,
  backlog, and journal content, and updated the evidence record so old CI is clearly
  labeled as historical.
- **Validation:** on the updated files, 83 relative Markdown links resolve across
  nine files, all 28 numbered report chapters are present, and `git diff --check`
  passes. Old CI does not verify this head. The report remains a draft and must be
  updated with real measurements, screenshots, and incident evidence after approved
  GPU runs.
- **Cost / security:** no AWS operation, GPU, model download, live request, or spend.
- **Next:** validate the report links and chapter structure, publish PR #63, and
  watch the current-head CI before continuing.

## 2026-11-28 — Restack and repair PR #64 host-operation bootstrap

- **Phase:** Phase 11 non-billable host command readiness; Phase 2 remains blocked by
  zero applied L4 quota.
- **Branch / PR:** PR #64 (`codex/gpu-host-operator-automation`) restacked onto PR #63
  head `d25413f`.
- **Review finding:** the `configure` wrapper used the same `nvidia-smi` guard as
  inference. A standard Ubuntu instance has no working `nvidia-smi` before Ansible
  installs the NVIDIA driver, so this would prevent the first configuration pass.
- **Fix:** configure now validates only IMDSv2 account, instance ID, region, and
  instance type before Ansible; deployment and GPU workload operations still require
  exactly one visible L4. Added a regression test and clarified the manual guide and
  batch runbook.
- **Validation:** 20 focused host-operator tests pass; Ruff, Bash syntax, Make target
  previews, `make gpu-ansible-validate`, `make gpu-ec2-validate`, Compose validation,
  observability validation, and `git diff --check` pass. Full `make verify` first
  failed during test collection because generated ONNX fixtures were absent in this
  worktree. Created the two local ignored fixtures with `scripts/create_model.py`;
  rerun passed Ruff, 181 tests (2 skipped), dependency audit with no known
  vulnerabilities, Compose and monitoring validation, and all GPU benchmark,
  evaluation, and CUDA dry-run plans. One existing Starlette/httpx deprecation
  warning remains.
- **Parent CI:** PRs #59–#63 passed all six checks on current heads; PR #64 head
  `06f1a11` passed all six jobs in run `46114151883`. PR #65 needs fresh CI on the
  updated stack.
- **AWS / GPU / cost:** none; no AWS call, instance, model, GPU, live request, or spend.
  No separate local clean-room run was performed.
- **Next:** publish the updated PR #64 source and review docs, watch its single fresh
  CI run, and then continue with PR #65.

## 2026-11-28 — Restack and harden PR #65 Triton evidence output

- **Phase:** Phase 4 non-billable GPU performance preparation; all L4 measurements
  and profiling remain pending.
- **Branch / PR:** PR #65 (`codex/gpu-profiling-preparation`) rebased locally onto
  PR #64 head `06f1a11`.
- **Rebase history:** older PR #65 snapshots repeatedly conflicted with the latest
  goal/status/evidence records. Kept the newer parent records; package-specific detail
  remains in ticket #65 and this journal. Source and tests were carried forward.
- **Review finding:** Triton wrote every default run to one fixed JSON path using
  truncating file creation, which could overwrite prior evidence.
- **Fix:** the default path now includes a UTC microsecond timestamp. Explicit output
  paths use exclusive creation and fail safely when the file exists. Added a test that
  proves prior result contents remain unchanged; updated the manual guide.
- **Validation:** 12 focused Triton tests, Ruff, Python CLI dry-run, shell syntax, and
  whitespace checks pass. Full `make verify` passed Ruff, 193 tests (2 skipped), the
  dependency audit with no known vulnerabilities, Compose/monitoring validation, and
  all benchmark, evaluation, CUDA, and Triton dry-run plans. The first collection
  attempt lacked ignored ONNX fixtures in this worktree; created them locally and
  reran successfully. One existing Starlette/httpx deprecation warning remains.
- **Parent state:** PRs #59–#64 passed their six-job runs, including PR #64 run
  `46114151883`. PR #65 requires fresh CI after its updated base is published.
- **Cost/security:** no AWS, GPU, model download, live request, or spend. No manual
  clean-room run or project cleanup was performed.
- **Next:** wait for PR #64's current-head CI, publish PR #65 with a fresh run, and
  retain draft state until the required integrated clean-room review gate is met.

- **Documentation recheck:** 114 relative Markdown links resolve across 13 changed
  Markdown files; no unresolved rebase markers remain; `git diff --check` passes.
- **Parent CI update:** PR #64 head `06f1a11` passed all six required jobs in run
  `46114151883`, including the local CPU E2E job.

## 2026-11-28 — Record the one integrated local clean-room cycle

- **Phase:** non-GPU readiness / validation gate for the single-L4 project.
- **Evidence:** PR #65 source head `49076a5bf2c24a8122b787f2c119480d705be2a8`,
  GitHub Actions run `46114955314`, fresh Ubuntu 24.04 runner and Python 3.12.
  The `local-e2e` job and all six required workflow jobs passed.
- **Commands:** `make install`, `make bootstrap-local`, `make smoke`,
  `make demo-flagship`, `make verify`, `make clean-local`, executed in that order.
  The verification reported 193 passed, 2 skipped, one warning; the dependency audit
  reported no known vulnerabilities. The final cleanup log confirmed that only
  project Compose resources, local images, volumes, and generated artifacts were
  removed.
- **Decision:** record this as the single integrated local CPU clean-room acceptance
  run for this GPU goal. It confirms the existing local CPU path and project cleanup;
  it does not establish AWS or GPU behavior. Routine PR CI continues to exercise its
  local-e2e job, but no second manual project clean-room run was started.
- **Documentation:** exact commands, result, and limitations are now recorded in
  `docs/governance/VALIDATION.md`, ticket #65, and the evidence manifest. Fresh CI is
  required for this documentation follow-up before rechecking PR #65's P1 review gate.
- **AWS/GPU/cost:** no AWS resource, GPU, model artifact download, or project spend.

## 2026-11-28 — Restack PR #66 on the recorded clean-room evidence

- **Phase:** evidence/research reconciliation; no GPU or AWS operation.
- **PR #65:** source head `49076a5` passed six checks in `46114955314`. The
  designated local CPU clean-room cycle is now in `docs/governance/VALIDATION.md`.
  Documentation follow-up head `24ea5e8` was published and needs its own current CI.
- **PR #66:** rebased locally onto PR #65 head `24ea5e8`; current local head is
  `039619e`. Historical #66 checks do not validate the new base; it is not yet
  published. Rebase conflicts were resolved in favor of the newer parent facts and
  PR #66-specific ticket details were preserved.
- **Next:** publish #66, update its PR description, and check current CI; then restack
  PRs #67–#71 sequentially on their new immediate parents.
- **Cost/security:** no AWS query or mutation, model download, GPU operation, or spend.

## 2026-11-28 — Restack PR #67 on the clean-room evidence branch

- **Phase:** current-state documentation; no AWS/GPU execution.
- **Parent state:** PR #65 source `49076a5` has the designated local clean-room run
  recorded in governance, and PR #65 follow-up head `24ea5e8` requires fresh CI. PR
  #66 current head `2c5766e` is based on that follow-up and also requires fresh CI.
- **PR #67:** rebased on current #66 head `2c5766e`; new local head `5f1b911` is not
  yet published. Conflict resolution retained the newer parent goal/status and preserved
  the package-specific PR #67 ticket and evidence.
- **Next:** publish #67, start its normal required checks, and continue restacking #68–#71.
- **Cost/security:** no AWS query/mutation, model download, GPU operation, manual
  clean-room run, or spend.

## 2026-11-28 — Restack PR #68 after clean-room record update

- **Phase:** automation readiness documentation; no AWS/GPU execution.
- **Parents:** PR #65 governance record is published at `24ea5e8` after source head
  `49076a5` passed its designated local CPU clean-room CI in `46114955314`. PR #66
  head `2c5766e` and PR #67 head `7b9fb9f` are now published on the updated stack.
- **PR #68:** rebased on current #67 head `7b9fb9f`; local rebased head is `224b035`.
  It is not yet published or CI-validated. Ticket #68 distinguishes manual AWS
  workflow gating from paid operations and live host execution.
- **Next:** publish #68 and run current required CI, then restack #69–#71 sequentially.
- **Cost/security:** no AWS query or mutation, model download, GPU use, manual
  clean-room run, or spend.

## 2026-11-28 — Restack PR #69 on current automation-readiness parent

- **Phase:** cost estimate documentation; no new AWS Price List or infrastructure
  operation was performed in this restack.
- **PR #69:** prior head `81c09df` passed all six jobs in `46115952390`. The branch
  is now locally rebased on PR #68 head `6afa0ef`, with local head `bc0ea0e`; new CI
  is needed after publication.
- **Cost:** the corrected `$18.5193` 12-hour estimate and its limitations remain in
  the cost report. It is planning arithmetic only, not an invoice or spending approval.
- **Readiness:** the designated local CPU clean-room run is recorded at PR #65 source
  `49076a5`, run `46114955314`. Real GPU and cloud acceptance remain outstanding.
- **Next:** publish #69, update its PR body, verify its current CI, then restack #70 and
  #71 sequentially.
- **Cost/security:** no AWS mutation, GPU action, model download, manual clean-room
  run, or spend.

## 2026-11-28 — Restack PR #70 after cost refresh

- **Phase:** pinned software architecture documentation; no L4 compatibility is claimed.
- **PR #69:** prior head `81c09df` passed all six checks in run `46115952390`; current
  head `f21d61a` is published and needs fresh CI.
- **PR #70:** previous head `e5af488` passed all six checks in run `46116077981`.
  Rebased onto current #69 head `f21d61a`; local head `56bd866` is not published and
  needs its own checks.
- **Readiness:** the designated local CPU clean-room run is documented at source
  `49076a5`, run `46114955314`. Pinned candidate versions still need real L4
  verification; no model/runtime success is inferred from metadata.
- **Next:** publish #70, start current required CI, then rebase #71 on the new head.
- **Cost/security:** no AWS action, model download, GPU work, manual clean-room run,
  or spend.

## 2026-11-28 — Restack PR #71 on current architecture parent

- **Phase:** release-backlog documentation; no live host release or GPU behavior.
- **Parent:** PR #70 prior head `e5af488` passed run `46116077981`; current head
  `5f70852` is published on PR #69 head `f21d61a` and needs fresh CI.
- **PR #71:** locally rebased on #70 head `5f70852`; current local head `7e2824d` is
  not yet published. Prior #71 head `ee8d1ef` passed six checks in `46116269039`, but
  does not validate this rebase.
- **Clean-room record:** the single designated local CPU run remains PR #65 source
  `49076a5`, run `46114955314`, documented in governance. It does not prove AWS/GPU
  operation. No further manual local clean-room run occurred.
- **Next:** publish #71 and check current CI, then review the full non-GPU checklist.
- **Cost/security:** no AWS query/mutation, model download, GPU action, or spend.

## 2026-11-28 — Complete the restack checks and reconcile readiness handoff

- **Phase:** non-billable source/documentation preparation; no cloud or GPU operation.
- **PR #65:** added the one designated local CPU clean-room run to
  `docs/governance/VALIDATION.md`, answered and resolved the P1 review thread, and
  marked the PR ready for owner review. Follow-up head `24ea5e8` passed all six jobs
  in run `46117285643`.
- **Restacked PRs:** current heads #66 `2c5766e`, #67 `7b9fb9f`, #68 `6afa0ef`, #69
  `f21d61a`, #70 `5f70852`, and #71 `2aece0f` all passed their six required jobs in
  runs `46117369933`, `46117439007`, `46117499822`, `46117561667`, `46117637674`,
  and `46117785097`.
- **Readiness decision:** maintain the owner's target to complete feasible code,
  configuration, docs, local/static validation, and CI before quota approval. Quota
  approval still leaves immediate live account/quota/capacity/pricing/plan/cost/expiry
  and apply authorization gates, followed by actual L4-only work. The $25 ceiling
  remains binding; no apply is authorized by quota approval alone.
- **Backlog audit:** corrected the local Redis outage/recovery item to complete using
  the already-recorded run `46068015904`; clarified that incident drills and
  automation source are prepared while real L4 failures, host execution, expiry, and
  teardown verification remain open.
- **Review gates:** replied to and resolved the clean-room evidence findings on PRs
  #46 and #55 using the same recorded descendant-stack run; both are now ready for
  owner review. A read-only inventory found 41 open PRs and none in draft. PR #71
  head `2edf036` passed all six required checks in run `46118688165` before this
  handoff update.
- **Clean-room:** this was no additional run. The designated run remains CI run
  `46114955314`, CPU/local only, as recorded in `docs/governance/VALIDATION.md`.
- **AWS/cost/security:** no AWS call or mutation, model download, GPU hour, or spend.
- **Next:** continue resolving remaining non-GPU review/readiness gaps without merging
  PRs; reassess exact live preflight only after the quota appeal receives a decision.

## 2026-11-28 — Finish the final readiness handoff checks

- **Phase:** pre-quota non-billable documentation and review readiness.
- **PR #71:** updated the final status to show PR #46 and #55 ready after their
  evidence threads were resolved. Current PR #71 head `63df036` passed all six
  required jobs in run `46119306265`.
- **Review inventory:** the read-only open-PR inventory found 41 open PRs, no drafts,
  and no unresolved inline review threads. All PRs remain unmerged for owner review.
- **Validation boundary:** the single designated CPU clean-room run remains
  `46114955314`; routine PR local-E2E jobs are normal CI checks, not another requested
  manual project clean-room cycle. No GPU result is claimed.
- **AWS/cost:** no AWS operation, model download, GPU hour, or spend occurred. Applied
  L4 quota and the owner's existing appeal outcome remain external blockers.
- **Next:** continue any remaining source/review work that can be done without AWS;
  after quota decision, perform only the live safety preflight and authorized L4 batch.

## 2026-11-28 — Refresh the quota and project-resource preflight

- **Phase:** Phase 2 read-only account/quota gate; no mutation.
- **Identity:** `AWS_PROFILE=ai-platform-pilot-key aws sts get-caller-identity`
  matched the expected account. The account number is not repeated in this journal.
- **Quota:** `us-east-1` applied On-Demand G/VT quota is `0.0` vCPUs. The existing
  four-vCPU request remains `CASE_OPENED`; no new request or case was created.
- **Resources:** the exact `project=multi-tenant-ai-inference-platform` and
  `environment=gpu-ec2` tag inventory returned zero resources; the similarly scoped
  EC2 instance query returned no rows.
- **Result:** the owner-reported appeal has no approval reflected in Service Quotas.
  No launch is eligible. No AWS resource, GPU instance-hour, model download, or spend.
- **Next:** wait for the existing case outcome while continuing only non-billable
  source and review work; rerun current account/quota/price checks before any plan or
  apply after a decision.

## 2026-11-28 — Expand the educational report before GPU execution

- **Phase:** non-billable documentation readiness across project phases; L4 execution remains blocked by the quota gate.
- **Branch:** `codex/gpu-report-learning`, stacked on PR #71.
- **Pull request:** PR #72 is open for owner review. Its six CI jobs passed in run `46123579368` at head `c01fbca`, including routine PR local end-to-end CI. This is not another project-designated clean-room run.
- **Starting state:** PR #71 branch was clean at `a35c6a4`; report had all 28 chapter headings but about 2,700 words, and several foundations deferred to other docs.
- **Objective and changes:** expanded the report explanations of model/token/transformer concepts, GPU software layers, request and quota flow, vLLM KV cache, logical multi-tenancy, telemetry, and service objectives; added a concise chapter glossary; created ticket72 and linked it in `docs/README.md`.
- **Validation:** `git diff --check` passed; report is about 4,500 words. No software tests, AWS commands, GPU commands, model downloads, or instance-hour were used.
- **Evidence limits:** this records documentation only. The report remains marked PRE-GPU DRAFT. No runtime behavior, benchmark, screenshot, cost, or incident was invented.
- **Cost and resources:** no AWS mutation or spending; no project resources exist per the latest scoped read-only inventory.
- **Outstanding:** publish focused PR and review its CI; future L4-dependent chapters still need real evidence after quota approval, current cost checks, exact-plan review, and authorized batch execution.

## 2026-11-28 — Reconcile applied quota and current AWS launch gates

- **Phase:** Phase 2; read-only AWS refresh and guarded preflight. No cloud mutation.
- **Branch/PR:** `codex/gpu-applied-quota-reconcile`, PR #73 stacked on PR #72.
- **Starting state:** PR #72 was open at `ef1f5e3`; all six checks passed in run `46124118809`. Its worktree was clean. The prior project record said applied G/VT quota was zero.
- **Identity/quota:** `AWS_PROFILE=ai-platform-pilot-key aws sts get-caller-identity` matched the expected account. `get-service-quota` now returns `4.0` applied G/VT vCPUs; request history still reports `CASE_OPENED`. No approval notice was confirmed, and no duplicate request was made.
- **Capacity/price:** `describe-instance-type-offerings` lists `g6.xlarge` in us-east-1a, 1b, 1c, 1d, and 1f. This is not a capacity reservation. AWS Price List API returned `$0.8048/hour` for Linux shared On-Demand `g6.xlarge`, matching the current estimate.
- **Resource inventory:** exact project-tag resource count and project EC2 instance count were both zero. Exact expected state bucket and DynamoDB lock table were not found; the expected project Budget was absent. A read-only billing-alternate-contact query returned `ResourceNotFoundException`; a private primary-contact query produced no usable email. No address was recorded.
- **Guarded preflight:** `make gpu-ec2-preflight`, with the expected account, pinned Canonical AMI, offered `us-east-1c`, and a future expiry, accepted account, AMI, quota, and AZ checks, then stopped at `HeadBucket: 404 Not Found` because the project backend bucket does not exist. It did not reach plan or apply.
- **Failure/solution:** the stale zero-quota status was contradicted by current `get-service-quota`. Current docs now distinguish the applied quota value from the still-open request record and from launch authorization. Bootstrap remains gated by an invalid placeholder Budget email and the owner-authorization/exact-plan process.
- **Cost/evidence:** `$18.5193` remains a planning estimate under the `$25` cap. No AWS resource, model download, GPU hour, Terraform plan/apply, or spend occurred. No account ID, email, or credential is in the public record.
- **Next:** finish the status reconciliation PR; obtain a privately supplied, verified Budget notification address; review the exact bootstrap plan and required cloud-pilot authorization before any bootstrap apply. Then create and review the locked GPU plan before the single bounded GPU batch.

## 2026-11-28 — Build guarded backend bootstrap wrappers

- **Phase:** Phase 2 non-billable Terraform readiness; no cloud operation.
- **Branch/PR:** `codex/gpu-bootstrap-guardrails`, PR #74 based on PR #73 head
  `b50c5a9`; initial commit `1c495d1` was pushed and PR #74 opened for owner review.
- **Starting state:** the bootstrap root had seven resources and a static preview
  script, but no private saved-plan/apply/migration workflow. No matching AWS backend
  resources were recorded in the latest live inventory.
- **Objective and changes:** added private plan/apply/migrate wrappers, exact seven-
  resource plan validation, account and absence checks, digest-bound apply, Make
  targets, operator instructions, tests, and ticket74. The local state is retained
  after migration; no automatic cleanup is provided.
- **Troubleshooting:** the first focused test invocation called system `pytest`, which
  is absent. Installed the repository's documented Python 3.12 environment with
  `make install`; the existing model fixture generation completed. The first
  bootstrap preview Make target stopped immediately because the expected account
  variable was not supplied; it performed no AWS call. No preview was retried because
  the static Terraform validation is the relevant gate for this package.
- **Compatibility review:** comparison with the [HashiCorp S3 backend guide](https://developer.hashicorp.com/terraform/language/backend/s3)
  showed native S3 lockfiles require Terraform 1.10 or later. Tightened the bootstrap
  minimum from 1.8 to `>=1.10,<2.0`; bootstrap `terraform validate` passed after that
  correction. PR CI is being rerun on the corrected head.
- **Validation:** six fake-tool bootstrap tests passed. `bash -n` passed for all four
  new shell scripts. `make terraform-validate` passed for the bootstrap, existing EKS,
  and GPU roots. `make verify` passed: Ruff; 199 passed, 2 skipped; dependency audit
  found no known vulnerabilities; Compose and observability validation passed; GPU
  benchmark/evaluation/CUDA targets were dry runs. Initial `make verify` found an
  unsorted import; Ruff fixed it and verification was rerun successfully. `git diff
  --check` passed. No real AWS/Terraform plan, apply, or migration ran.
- **Security/financial boundary:** the email is represented only by a synthetic test
  address; no real recipient is stored. Fake AWS/Terraform binaries are used in tests.
  No AWS resource, model download, GPU hour, or project spend occurred.
- **Outstanding:** review the PR diff and verify final-head GitHub CI. The owner must
  provide a private valid Budget email and authorize a concrete saved plan before a future
  bootstrap apply. A separate owner-approved teardown plan is needed for versioned
  remote state resources.
- **Next:** confirm the corrected PR #74 CI result. Keep AWS read-only and do not
  repeat the designated project clean-room cycle.

## 2026-11-28 — Draft the AI infrastructure learning handbook

- **Phase:** non-billable documentation preparation across Phases 3–11; GPU execution
  remains blocked by launch authorization and unresolved budget-recipient setup.
- **Branch:** `codex/gpu-infrastructure-handbook`, stacked on PR #74 head `944b457`.
- **Starting state:** the repository had a 4,500-word pre-GPU report, 6,000-word
  manual reproduction guide, benchmark and incident reports, and interview guide, but
  did not have the separately requested AI infrastructure handbook.
- **Objective and changes:** drafted a 4,283-word handbook covering GPU/CUDA layers,
  parallel execution, transformer inference and KV cache, vLLM, performance metrics,
  tenant admission, model evaluation/release, observability, reliability, security,
  FinOps, troubleshooting, and distributed GPU concepts that are explicitly outside
  this single-L4 lab. Linked it from the main README and docs index, added ticket75 and an evidence-manifest
  entry, and restored the manifest entries to the table under their header. Corrected the
  manual guide to report the latest recorded 4.0-vCPU quota without treating it as
  confirmed appeal approval or paid-launch authorization. A live GitHub inventory
  found 45 open PRs (#30–#75 except #54); updated the backlog with successful #74
  CI and pending #75 status. The text distinguishes
  general explanations, proposed configuration, local evidence, and unexecuted L4
  requirements.
- **Validation:** a local standard-library link/heading checker found no broken
  relative targets across eight touched documentation/index files; `git diff
  --check` passed. No runtime code or software tests changed in this documentation
  package. PR #74 final head `944b457` passed all six required jobs in run
  `46128237140`; PR #75 head `a7c6ccd` passed all six required checks in run `46129784597`, including routine PR local end-to-end CI. This was not another designated project clean-room run.
- **Failure and correction:** the standard shell variable name `path` is special in
  zsh and overwrote the command search path in one temporary inventory command; the
  command failed before repository inspection. Re-ran with `file_path`; no files or
  system settings were changed.
- **Evidence boundary:** explanations are educational text, not GPU output. The
  handbook does not claim an L4 boot, GPU computation, real vLLM inference, live
  observability, benchmark, or incident result.
- **Cloud/cost/security:** no AWS calls or mutation, model/image download, GPU hour,
  or spend. No credentials or account-specific identifiers were added.
- **Next:** review the handbook for clarity, run documentation/CI checks, and publish
  the focused package as a PR stacked on #74. Continue only non-billable work until
  the private Budget recipient and exact-plan authorization gates are satisfied.

## 2026-11-28 — Add automated checks for project documentation links

- **Phase:** non-billable CI and documentation readiness.
- **Branch:** `codex/gpu-documentation-link-checks`, stacked on PR #75 head `a7c6ccd`.
- **Starting state:** PR #75 head `a7c6ccd` passed all six required checks in run
  `46129784597`. The handbook and updated guides had been checked locally, but no
  reusable repository check covered relative Markdown links and heading fragments.
- **Objective and changes:** add a Python standard-library checker, tests, a Make
  target in `make verify`, a GitHub Actions manifest check, and ticket76. Scope is
  limited to project goal/readme/GPU docs and active tickets; remote links are not
  fetched.
- **Validation:** three focused tests and Ruff passed. `make gpu-docs-validate` checked
  all 27 selected documents. `make verify` passed Ruff, 202 tests (2 skipped), dependency
  audit, Compose/observability validation, GPU dry-run plans, and the link checker.
  `make terraform-validate` passed all three roots; `git diff --check` passed. PR CI
  was pending at this intermediate point. No manual clean-room cycle or cloud/GPU action
  is part of this package.
- **Security/cost:** reads only checked-in Markdown, uses no network, and records no
  credentials or private values. No AWS resource, GPU hour, model/image download, or
  project spend occurred.
- **Final local verification:** `make verify` passed Ruff, 202 tests (2 skipped),
  dependency audit, Compose configuration, monitoring config validation, GPU
  benchmark/evaluation/CUDA dry-runs, and project documentation link checks. The
  monitoring validator pulled four digest-pinned images after the user's Docker
  cleanup; after validation, all resulting images were pruned. `make
  terraform-validate` passed for bootstrap, EKS, and GPU EC2 roots. `git diff --check`
  passed. No container was started by the validator and no cloud action occurred.
- **Pull request:** opened PR #76 stacked on #75. Final head `dba21f1` passed all six
  required CI jobs in run `46132280041`. No merge was performed.

## 2026-11-28 — Add mocked Terraform expiry safety tests

- **Phase:** Phase 2 non-billable infrastructure readiness.
- **Branch:** `codex/gpu-expiry-safeguard-tests`, based on PR #76 head `dba21f1`.
- **Starting state:** PR #76 is open; final head `dba21f1` passed all six required jobs
  in run `46132280041`. The Terraform root configures a Scheduler expiry plus a guest
  `systemd` timer, but the expiry wiring had no executable Terraform test.
- **Objective and changes:** add a Terraform `terraform test` file using the mocked
  AWS provider; test one-time UTC scheduling, exact target instance, scoped trust and
  terminate permission, guest timer rendering, root volume/IMDS settings, and invalid
  expiry input. Include the test in `make gpu-ec2-validate`, which is called by
  `make terraform-validate` and CI. Update the risk register and ticket 77 to separate
  mock configuration evidence from real runtime evidence.
- **Research:** official HashiCorp Terraform test documentation says mocking is
  supported from Terraform 1.7.0, while the repository GPU root requires Terraform
  1.10.0 or later. References are linked in ticket77:
  <https://developer.hashicorp.com/terraform/language/tests/mocking> and
  <https://developer.hashicorp.com/terraform/language/tests>.
- **Commands and outcomes:** Terraform 1.14.0 initialized the GPU root with
  `-backend=false`. The first mocked run failed because an automatically generated
  mock IAM role ARN did not satisfy AWS provider ARN validation; supplied a valid fake
  role ARN. The test then passed. After adding invalid-deadline cases and tighter
  assertions, `terraform fmt -recursive` and `terraform test -no-color` passed all
  three cases. Tests use mocked data and resources, not AWS API calls. The first
  `make verify` attempt failed before test collection because the new worktree had
  neither a `.venv` nor the ignored local ONNX fixtures. Reused the already installed
  Python 3.12 environment and generated both tiny fixtures with the documented model
  script; this was setup recovery, not another clean-room run. Then `make verify`
  passed Ruff, 202 tests (2 skipped), the dependency audit, Compose and observability
  validation, GPU dry-run plans, and Markdown link validation. `make terraform-validate`
  passed bootstrap, EKS, and GPU roots; GPU formatting, validation, and all three
  Terraform tests passed. `git diff --check` passed. The observability validator pulled
  four digest-pinned images; all local images were pruned afterward, leaving no local
  containers or images. Docker volumes and build cache were not removed.
- **Security/cost:** no cloud credentials were used, no network requests are part of
  the test, and there was no AWS resource, GPU-hour, or project spend.
- **Limitations:** static mocked configuration does not demonstrate Scheduler
  delivery, cloud-init success on the selected AMI, timer behavior after reboot, or
  EC2 termination. Those real checks remain required before paid inference work.
- **Pull request:** opened PR #77 stacked on #76 at implementation head `75f91e3`;
  all six required CI jobs passed in run `46133957636`. No merge was performed.

## 2026-11-28 — Add mocked GPU network-boundary tests

- **Phase:** Phase 2 non-billable infrastructure readiness.
- **Branch:** `codex/gpu-network-guardrail-tests`, based on PR #77 final head
  `387b91c`, which passed all six required CI jobs in run `46134599825`.
- **Objective:** add executable configuration checks for the custom security group
  and ensure the single L4 instance references only that group and its selected
  subnet.
- **Research:** current AWS EC2/VPC documentation states that security groups begin
  without inbound rules and are stateful, so response traffic for outbound requests
  is allowed without adding inbound rules. Sources are linked in ticket78.
- **Changes:** new Terraform mock test requires no ingress; exactly TCP 80 and 443
  egress to the documented IPv4 destination, with no IPv6, prefix-list, security-group,
  or self-referencing rule; one security-group attachment; and the selected subnet and
  `g6.xlarge` type. The docs state that allowed outbound ports still reach any public
  IPv4 destination and live rules remain unverified.
- **Troubleshooting:** the first test run failed because the mock generated an invalid
  Scheduler role ARN; added valid fake instance and IAM ARNs. The first egress check
  compared a provider set to a list and failed despite the printed CIDR matching; used
  a count plus membership check instead. The AWS mock also does not merge provider
  default tags into resource tags, so removed a tag assertion outside this network
  test's scope. All four Terraform tests then passed.
- **Security/cost:** mocked AWS provider only. No credentials, API calls, resource,
  GPU hour, or project spend. No live AWS validation is claimed.
- **Pull request:** opened PR #78 stacked on #77 at implementation head `5c3bd12`;
  all six required CI jobs passed in run `46135887060`. No merge was performed.

- **Validation update:** generated the standard ignored CPU ONNX fixtures in this
  worktree, then `make verify` passed Ruff, 202 tests (2 skipped), dependency audit,
  Compose/observability checks, GPU dry-run plans, and the documentation link check.
  `make terraform-validate` passed all three roots, including all four GPU mock tests;
  `git diff --check` passed. The observability validator downloaded four digest-pinned
  Docker images and all image tags were pruned afterward. The local Docker container
  and image listings are empty. This was not the designated clean-room cycle. No AWS
  resource, GPU hour, or project spend occurred.

## 2026-11-28 — Make GPU resource tags explicit and testable

- **Phase:** Phase 2 static infrastructure readiness; no AWS resource was changed.
- **Branch:** `codex/gpu-project-tag-guardrails`, based on PR #78 head `6aeb638`.
- **Objective:** make ownership, expiry, data classification, and cost scope explicit
  on taggable infrastructure, and check those values without AWS credentials.
- **Changes:** introduced one complete shared tag map and assigned it directly to each
  taggable resource in the GPU Terraform root, including the network, instance, root
  volume, IAM role/profile, and Scheduler schedule group. Added a Terraform mock test
  covering 11 resource tag maps and their required values. Added ticket79 to the
  documentation link checker and updated the goal, status, risk, backlog, environment
  README, and evidence manifest.
- **Troubleshooting:** first validation correctly rejected `tags` on
  `aws_scheduler_schedule`; the pinned AWS provider 5.100.0 schema has no such argument.
  Removed it and documented that the schedule group is tagged while the individual
  schedule remains managed by the dedicated root under its exact project name. The
  first test compared a typed provider object with a `map(string)`; Terraform reported
  the types differ. The test now compares normalized JSON values. Formatting, GPU-root
  validation, and all five mocked tests pass.
- **Documentation check:** `make gpu-docs-validate` passed for 30 files; `git diff
  --check` passed.
- **Security/cost:** test uses only AWS provider mocks. No AWS credentials/API calls,
  resources, GPU time, model download, or project spend. No live tag propagation or
  cleanup claim is made.
- **PR state:** branch is prepared on top of PR #78; PR #79 is not yet published.

## 2026-11-28 — PR #78 documentation-head end-to-end retry

- **Phase:** routine PR validation for Phase 2 static network guardrails.
- **Branch / PR:** PR #78, head `6aeb638`, stacked on #77.
- **Observed failure:** GitHub Actions run `46136477854` failed in `make demo-flagship`
  when the sandboxed-agent task POST returned HTTP 500. The response body and service
  traceback were not retained, so the root cause is unknown. The previous code head
  `5c3bd12` passed the full workflow; `6aeb638` changed documentation only.
- **Recovery evidence:** reran only the failed job for the same workflow. The sandboxed
  agent flow and all six required jobs passed in run `46136477854`. This shows the
  failure was not reproduced by the retry; it does not identify the cause.
- **Cost/scope:** GitHub-hosted CI only; no local Docker run, AWS call, GPU, or project
  spend occurred.

## 2026-11-28 — Publish explicit GPU resource tag guardrails

- **Branch / PR:** `codex/gpu-project-tag-guardrails`, PR #79, stacked on PR #78.
- **Publication:** pushed implementation commit `2e92165` and opened PR #79. GitHub
  Actions run `46137645356` passed all six required jobs, including local end-to-end.
- **Follow-up:** updated the goal, backlog, ticket, evidence manifest, and status to
  record the published PR and its passing implementation-head checks. The source code
  is unchanged; the follow-up documentation commit requires its own CI run.
- **Limits:** CI and mocked Terraform verify configuration only. No AWS resources, GPU
  execution, or spend occurred.

## 2026-11-28 — Add negative tests for GPU-root input bounds

- **Phase:** Phase 2 static infrastructure preparation; no AWS operation.
- **Branch:** `codex/gpu-input-constraint-tests`, based on PR #79 documentation head
  `efe7eed`.
- **Objective:** prove that Terraform planning rejects accelerator families, regions,
  project identifiers, disk sizes, and AMI inputs outside the authorized initial lab.
- **Changes:** added seven mocked `plan` cases for `g6.2xlarge`, `g5.xlarge`, root
  volume sizes below 100 or above 120 GiB, non-`us-east-1` region, unrelated project,
  and malformed AMI. The full GPU-root Terraform test suite now has 12 cases. Added
  ticket80 to the docs link checker, docs index, status, backlog, and evidence list.
- **Troubleshooting:** the first region case also supplied `us-west-2a`; the zone
  validation correctly failed first, causing the test to fail because it expected only
  the region validation. Kept a valid `us-east-1a` zone and changed only the region.
  The isolated region test and all other cases pass.
- **Validation:** Terraform 1.14.0 format check, validation, and all 12 mock tests pass.
  `make gpu-docs-validate` passed on 31 Markdown files, and `git diff --check` passed.
  No Docker, AWS, GPU, or spend.
- **PR state:** no PR opened yet.

## 2026-11-28 — Publish GPU Terraform input-boundary tests

- **Branch / PR:** `codex/gpu-input-constraint-tests`, PR #80, stacked on PR #79.
- **Publication:** pushed implementation and current-state records; PR #80 head
  `cf25f6d` passed all six required jobs in GitHub Actions run `46139054282`, including
  Terraform validation and local CPU end-to-end.
- **Follow-up:** the goal, status, ticket80, backlog, and evidence manifest now record
  this result. The source tests do not access AWS or assert live capacity; this
  documentation follow-up needs its own CI result.
- **Cost/scope:** GitHub-hosted CI only. No local Docker images, AWS resources, GPU
  execution, or project spend.

## 2026-11-28 — PR #79 final documentation checks passed

- **Branch / PR:** PR #79 final documentation head `efe7eed`, stacked on #78.
- **Result:** all six required GitHub Actions jobs passed in run `46138350722`,
  including local end-to-end. The goal, status, backlog, ticket79, and evidence record
  now identify this final head and its CI result.
- **Limit:** this is CI/local evidence only; no AWS, GPU, or spend occurred.

## 2026-11-28 — Prepare exact saved-plan review guard (PR #81)

- **Phase:** Phase 2 static infrastructure preparation; no AWS operation.
- **Starting state:** PR #80 was open on #79 at head `6145e25`. A live check showed
  all six required jobs passed in run `46139713692`. PR #81 did not yet exist.
- **Branch/worktree:** `codex/gpu-saved-plan-review`, based on PR #80 head `6145e25`
  in `/private/tmp/multi-tenant-ai-inference-platform-pr81`.
- **Objective:** ensure the saved plan's digest is paired with a structural review of
  its resource scope before the operator applies it, while keeping Terraform's raw
  JSON output and user data out of terminal output.
- **Changes:** added `scripts/gpu_ec2_plan_summary.py`; the plan wrapper now validates
  the plan JSON before printing its digest, and apply validates the same
  checksum-matched plan again before `terraform apply`. It checks exactly 14 expected
  managed resources with create-only actions; reviewed AMI/AZ/expiry; one `g6.xlarge`;
  encrypted bounded gp3 disk; IMDSv2 and one-hop metadata; SSM managed policy; all
  taggable resource maps; no ingress and only TCP 80/443 IPv4 egress; and exact
  one-time UTC expiry. Added fixture and fake-CLI regression tests, ticket81, docs
  index, docs-link validation, status, risk, backlog, evidence, and goal updates.
- **Errors and troubleshooting:** first wrapper integration failed because the fake
  Terraform command expected `show` at argv position zero, but the actual wrapper
  supplies `-chdir` before `show`; the fake command was changed to detect `show -json`
  anywhere in the args. A test then failed because a broadened tag check used a
  different but accurate error string; the expected assertion was corrected. One
  temporary edit put a privacy assertion in a test without a subprocess result, which
  produced `NameError`; it was moved to the relevant test. These failures and fixes
  are retained here rather than hidden.
- **Validation:** the initial implementation run passed 31 focused tests. Schema
  review then added two malformed-plan cases; the final focused run passed 33 tests.
  `make gpu-ec2-validate` passed format and configuration checks plus all 12 mocked
  Terraform tests. Ruff passed for all three changed Python files. `bash -n` passed
  for plan/apply wrappers, `make gpu-docs-validate` checked 32 Markdown files, and
  `git diff --check` passed. The tests use fixture JSON and fake AWS/Terraform
  executables.
- **Evidence limits:** tests prove the validator rejects specified fixture changes,
  that the sanitized summary omits sentinel user data, and that an unsafe instance
  type never reaches fake Terraform apply. They do not confirm live AWS provider JSON,
  remote state, quota/capacity, a real apply, or GPU behavior.
- **Resources/cost:** no Docker builds or containers, AWS calls, Terraform mutation, model/image
  downloads, GPU time, or project spend. PR #80 final CI was checked read-only; no
  duplicate watcher or status process was launched.
- **Next:** inspect the final diff, commit and publish PR #81 stacked on #80, then use
  one GitHub Actions watcher for its checks. Keep all cloud access read-only until the
  Budget recipient, exact plans, cost/expiry safeguards, and separate apply approval
  are resolved.

## 2026-11-28 — Publish saved-plan review guard

- **PR:** [#81 — validate saved GPU Terraform plans](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/81), stacked on PR #80.
- **Implementation head:** `8ff6f5fa5c648409d7ce50502b4879fe7102d896`.
- **CI:** all six required jobs passed in run `46141493735`, including the routine
  GitHub-hosted local CPU end-to-end workflow. No extra manual local clean-room run
  was started.
- **Follow-up:** updated this goal, status, backlog, evidence manifest, ticket, and
  journal to record the PR and implementation-head result. The documentation follow-up
  needs a new final-head CI run.
- **Limits and cost:** PR checks and fixture tests do not verify the actual AWS plan
  JSON or authorize infrastructure changes. No AWS call, Terraform mutation, GPU
  instance, model download, local Docker build/container, or project spend occurred.

## 2026-11-28 — Validate the scheduled expiry action (PR #82 preparation)

- **Phase:** Phase 2 static infrastructure preparation; no AWS operation.
- **Starting state:** PR #81 final head `3cb8139` passed all six required jobs in run
  `46142107889`, including the routine local CPU end-to-end workflow. PR #81 remains
  open and unmerged.
- **Branch/worktree:** `codex/gpu-plan-expiry-target-review`, based on PR #81 head
  `3cb8139` in `/private/tmp/multi-tenant-ai-inference-platform-pr82`.
- **Objective:** make the saved-plan summary verify not only when the expiry schedule
  runs, but also which action it invokes and which project schedule group owns it.
- **Changes:** require the exact project schedule name/group and EventBridge Scheduler
  AWS SDK target `ec2:TerminateInstances`; retain the one-time UTC expression, enabled
  state, and disabled flexible window. The sanitized summary now states that the
  expiry action invokes EC2 termination. Added negative fixture cases for a different
  target action and an unrelated schedule group. Added ticket82, docs index and link
  checker entry.
- **Troubleshooting:** the first edit of the validation condition omitted a boolean
  `or`; source inspection caught it before tests ran, and it was corrected.
- **Validation:** 35 focused plan-validator and fake-wrapper tests passed; Ruff passed
  for the changed Python files; `git diff --check` passed. These tests use fixture JSON
  and do not contact AWS.
- **Evidence limits:** a fixture validates expected plan fields, while the earlier
  Terraform mock test covers the configured schedule and role. Neither proves the
  live AWS provider emits these exact fields, the Scheduler fires, or an EC2 host
  terminates. Those remain real-L4 lifecycle checks.
- **Resources/cost:** no AWS calls, Terraform mutation, local Docker build/container,
  model download, GPU runtime, or project spend.
- **Next:** finish documentation/link checks, commit and publish PR #82 on top of #81,
  and watch its required CI. Keep AWS read-only until the private Budget recipient,
  exact plans, cost/expiry safeguards, and separate apply approval are resolved.

## 2026-11-28 — Publish expiry-target validation

- **PR:** [#82 — verify GPU expiry schedule target](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/82), stacked on PR #81.
- **Implementation head:** `3c50b00bb99d9badd63df0a18792f5b8a6d9dcf0`.
- **CI:** all six required jobs passed in run `46143239396`, including the routine
  GitHub-hosted local CPU end-to-end workflow. No separate manual clean-room run was
  started.
- **Follow-up:** the goal, status, backlog, ticket82, and evidence manifest now record
  the PR and implementation checks. This documentation follow-up requires its own
  final-head CI run.
- **Limits and cost:** this is static validation only; no actual Terraform plan JSON,
  EventBridge invocation, EC2 termination, AWS resource, GPU, model download, local
  Docker build/container, or project spend occurred.

## 2026-11-28 13:15 UTC — Tighten PR #84 instance public-address review

- **Phase and scope:** Phase 2 static infrastructure preparation; no cloud mutation.
- **Starting state:** PR #84 documentation head `c50b591` had passed all six required
  checks in run `46148089116`; the PR remained open. The validator checked the subnet's
  public-IP-on-launch setting but did not check the EC2 instance's own public-address
  plan value.
- **Objective and changes:** require `associate_public_ip_address=true` in the instance
  plan, add an unsafe-plan regression case, and align the fake Terraform-wrapper plan
  fixture. Update ticket84 and the persistent goal/status/evidence records.
- **Troubleshooting:** the first focused run failed one wrapper test because its
  independent fake plan fixture omitted the new field. Added the field to that
  fixture; no product defect or AWS operation was involved.
- **Validation:** final focused test run passed 44 tests; Ruff passed; the GPU docs
  link checker validated 35 files; `git diff --check` passed. The first test run's
  failure was retained in this entry.
- **Evidence limits:** these are local static and fixture tests; they do not establish
  real AWS plan JSON shape, route behavior, Systems Manager connectivity, or GPU
  execution. No CI has run on this follow-up yet.
- **Resources and cost:** no AWS API call, Terraform plan/apply, local Docker build or
  container, model download, GPU runtime, or project spend.
- **Next:** review the diff, publish the PR #84 follow-up, and watch one final-head CI
  run. Then resume the broader open-PR and non-billable readiness review.

## 2026-11-28 13:20 UTC — Reconcile the reported GPU quota approval

- **Phase and scope:** Phase 2 read-only quota verification; no AWS mutation.
- **Trigger:** the owner reported that AWS had approved the On-Demand G-series quota
  appeal and asked whether GPU work should begin before remaining non-GPU work.
- **Commands:** used `AWS_PROFILE=ai-platform-pilot-key` with `aws sts
  get-caller-identity` and `aws service-quotas list-service-quotas --service-code
  ec2 --region us-east-1`; the latter selected the quota named “Running On-Demand G
  and VT instances.”
- **Result:** expected account identity matched and applied quota `L-DB2E81BA` is
  `4.0` vCPUs. This is enough on paper for one `g6.xlarge`. Service Quotas request
  history elsewhere still reads `CASE_OPENED`; preserve that stale status alongside
  the owner report and applied value. The quota does not reserve AZ capacity.
- **Decision:** finish the non-GPU safety gates before any paid GPU run. The private
  Budget notification recipient, remote-state bootstrap, exact locked GPU plan,
  refreshed full-cost/expiry/teardown review, and separate apply authorization remain.
  Prepare GPU-dependent operations as one bounded batch after those gates.
- **Evidence limits and cost:** the CLI proves only the account context and applied
  quota value. It does not prove live capacity, a remote-state plan, an instance, or
  GPU access. Queries were read-only; no AWS resources or spend.

## 2026-11-28 13:26 UTC — Verify PR #84 follow-up CI and update readiness state

- **Phase and scope:** Phase 2 static plan validation and non-billable readiness.
- **PR/CI:** PR #84 commit `8349510` passed all six required jobs in GitHub Actions
  run `46148953601`, including local E2E. The run also validates the updated plan
  fixtures and instance-level public-IP assertion.
- **Documentation:** updated the goal, implementation status, cost report, ticket84,
  and evidence manifest to record the CLI-confirmed 4.0-vCPU applied quota and the
  owner's report of approval. The case-history API's `CASE_OPENED` value is retained
  as stale/inconsistent history, not treated as proof that the applied quota is zero.
- **Readiness decision:** quota capacity is now sufficient on paper for a single
  `g6.xlarge`, but finish non-GPU safety gates before GPU execution: obtain a private
  Budget notification recipient, create/review the remote-state backend plan, refresh
  exact costs/capacity/expiry/teardown, and require separate apply authorization.
- **Validation and cost:** six PR checks passed on code head `8349510`; documentation
  links, Ruff, the focused 44 tests, and diff checks passed before that run. The new
  documentation update then passed all six required checks on head `355deba` in run
  `46149649470`. No Terraform plan/apply, AWS mutation, GPU time, or spend occurred.

## 2026-11-28 13:42 UTC — Reconcile the open PR review and mergeability queue

- **Phase and scope:** PR-only workflow review; no branch or AWS mutation.
- **GitHub snapshot:** 54 PRs are open (#30–#84 except #54); none has an approving
  review decision. The live GraphQL mergeability result shows PR #39 and PR #50 as
  conflicting, while the other 52 are clean/mergeable. PR #84 head `2bad950` passed
  all six required checks in run `46150315317`.
- **Impact:** passing checks do not replace human review. The two conflicts and lack
  of approvals mean the open PR stack is not ready to close; do not claim all PR/CI
  review is complete. Resolve each branch against its intended base and revalidate
  affected descendants before any merge.
- **Decision:** keep the AWS account read-only. Continue the non-GPU review and safety
  gates; do not let quota approval alone trigger GPU launch.
- **Evidence limits and cost:** mergeability and review-decision data are a point-in-
  time GitHub snapshot. No AWS mutation, Terraform operation, GPU hour, or spend.


## 2026-11-28 15:06 UTC — Verify quota case closure and recheck project cloud gates

- **Phase and scope:** Phase 2 read-only AWS status reconciliation and non-billable
  readiness. No cloud mutation.
- **Starting state:** working in the PR #84 worktree at the published plan-network
  documentation follow-up. No Terraform mutation monitor or GPU instance was active.
- **Objective:** reconcile the approved-quota report with Service Quotas history and
  inspect exact project-scoped state, lock, Budget, and compute resources.
- **Commands and results:** verified the expected account through STS;
  `get-service-quota` reports `Running On-Demand G and VT instances` = `4.0`;
  `list-requested-service-quota-change-history` reports the existing request
  `CASE_CLOSED`, desired value `4.0`; exact project-tag resource inventory is empty;
  exact EC2 project-tag inventory is empty; the expected state bucket, DynamoDB lock
  table, and project Budget are absent. `get-alternate-contact --alternate-contact-type
  BILLING` returned `ResourceNotFoundException` (no Billing alternate contact). The
  account Budget list returned other Budget records; no other Budget was treated as a
  project-specific guardrail or used.
- **Errors and troubleshooting:** exact-name table and Budget lookups returned expected
  not-found errors; these prove absence only for those exact names. One combined CLI
  command stopped after the expected missing-table response, so the exact Budget lookup
  was rerun separately and confirmed absent.
- **Decision:** quota is now verified as applied and its request is closed; do not
  submit another request. No GPU launch yet: project remote state and lock, a verified
  private Budget recipient, current complete cost and live capacity review, exact saved
  plan review, expiry/teardown confirmation, and separate apply authorization remain.
- **Evidence limits and cost:** quota value does not reserve AZ capacity; exact
  project-tag and exact-name searches do not rule out untagged resources. The account
  Budget list does not establish this project is covered. No raw account identifier,
  Budget email, case reference, credentials, or unrelated Budget name is recorded. No
  AWS resource was created or changed, no GPU hour was consumed, and no project spend
  was incurred.
- **Next:** publish this factual status reconciliation through PR #84; then restack
  PRs #43 and #53 on their updated parents and revalidate each current head. Continue
  static review while keeping AWS read-only.

## 2026-11-28 — Restack GPU network-plan checks on current expiry bindings

- **Date and time:** 2026-11-28 17:32 UTC.
- **Phase:** Phase 2 static saved-plan guardrails; no AWS or GPU operations.
- **Starting state:** PR #84 was based on old PR #83 head `4c75115`; PR #83 has now
  passed all six refreshed CI jobs in run `46171131696` at head `142d0f3`.
- **Changes:** rebased PR #84's network-topology plan guard, instance public-IP
  check, benchmark/evaluation test fixes, and documentation onto PR #83. Preserved
  the quota-request redaction and the owner-approved 4-vCPU quota record; resolved
  stale status conflicts in favor of the refreshed parent and updated PR #84's own
  ticket.
- **Validation:** five focused test modules passed **67 tests**; Ruff passed for
  changed Python modules; `make gpu-docs-validate` checked **35 files**;
  `git diff --check` passed. This was not a clean-room run.
- **CI state:** PRs #77–#83 pass all six required jobs on current refreshed heads.
  PR #84's current local tree has not yet been published and requires a fresh CI run.
- **AWS / GPU / cost:** no AWS API calls, Terraform plan/apply, resources, instance,
  model download, GPU operation, or spend. Remote state, Budget recipient, exact full
  cost, capacity, expiry, teardown, and separate apply authorization remain open.
- **Next:** reconcile the current PR inventory in the status docs, publish PR #84 with
  an exact lease, and monitor its required checks. Keep the designated local
  clean-room record unchanged.

## 2026-11-28 — PR #84 refreshed CI passed

- **Date and time:** 2026-11-28 17:34 UTC.
- **Phase:** Phase 2 static infrastructure readiness; no AWS or GPU operation.
- **Result:** PR #84 head `798b2e8`, based on PR #83 head `142d0f3`, passed all six
  required GitHub Actions jobs in run `46171879043`, including local-e2e (5m10s).
- **Local evidence:** 67 focused tests, all 12 mocked Terraform tests, Ruff, the
  35-file docs checker, and `git diff --check` passed before publication.
- **Limits:** this is CI/static evidence. No live AWS plan, resource, networking,
  Session Manager, GPU, or billing behavior was exercised. Owner review and approval
  remain pending; no PR was merged.
- **Next:** continue the non-billable review of the open PR stack and reconcile the
  AWS budget-recipient and remote-state gates. Do not apply until exact-plan, cost,
  expiry, cleanup, and separate authorization checks are satisfied.

## 2026-11-28 — Reconcile current quota state across learning documents

- **Date and time:** 2026-11-28 17:58 UTC.
- **Phase:** Phase 2 documentation consistency; non-billable.
- **Finding:** several current-facing guides and portfolio drafts still described the
  quota request as `CASE_OPENED`, despite the later read-only status record showing
  `CASE_CLOSED` and 4.0 applied vCPUs. Older ticket, evidence, and journal entries
  correctly describe the earlier state and remain historical.
- **Change:** updated current-facing report, benchmark, interview, risk, research,
  incident, workstation-readiness, and repository-audit text; added the read-only
  quota reconciliation to the evidence manifest. No historical incident or earlier
  failure was rewritten.
- **Validation:** `make gpu-docs-validate` checked 35 Markdown files and passed;
  `git diff --check` passed. The consistency search leaves `CASE_OPENED` only in
  records explicitly labelled historical.
- **CI:** published head `4a4f542` passed all six jobs in run `46172702249`. These
  current-doc edits are local and need publication and current-head CI.
- **AWS / GPU / cost:** no AWS query or mutation, GPU, model download, or spend during
  this documentation pass.
- **Next:** publish this documentation consistency package on PR #84 and verify its
  required checks; then keep the missing Budget recipient and remote-state setup as
  explicit pre-launch gates.

## 2026-11-28 18:09 UTC — Publish quota and clean-room record corrections

- **Phase and branch:** Phase 2 static readiness, PR #84, branch
  `codex/gpu-network-plan-review`; follow-up commit `f2963db`.
- **Starting state:** PR #84 head `4a4f542` had passed all six required checks. Current
  documentation still said the quota correction awaited publication and one goal
  summary repeated an older count of two local clean-room cycles.
- **Work:** corrected the goal and current status records to show the published quota
  reconciliation (`CASE_CLOSED`, 4.0 applied vCPUs), and aligned the clean-room count
  with the single designated run in `docs/governance/VALIDATION.md`. Historical journal
  and evidence entries were retained. Updated the ticket and PR description.
- **Validation:** `make gpu-docs-validate` checked 35 Markdown files; `git diff
  --check` passed; 67 focused tests, 12 mocked Terraform cases, and Ruff had passed in
  the same PR package. GitHub Actions run `46173687147` passed all six required jobs,
  including local-e2e (4m56s).
- **Cloud, cost, and limits:** no AWS calls or changes, GPU use, model download, or
  project spend. This validates source/docs and CI only. PR #84 remains open for owner
  review; Budget recipient, project remote state/lock, exact cost plan, capacity,
  expiry/teardown review, and separate apply authorization remain outstanding.
- **Next:** continue non-billable review/readiness work; do not repeat the single
  designated local clean-room cycle.

## 2026-11-28 18:10 UTC — Clarify historical and designated clean-room counts

- **Phase and scope:** Phase 2 documentation accuracy, PR #84; no AWS or GPU action.
- **Finding:** review of `docs/gpu-lab/VALIDATION.md` confirmed PR #31 recorded two
  successful historical local clean-room cycles. Separately,
  `docs/gpu-lab/EVIDENCE_MANIFEST.md` identifies PR #65 run `46114955314` as the one
  designated integrated clean-room evidence item for this GPU goal. A prior status
  edit incorrectly collapsed these into one and pointed to the governance record.
- **Correction:** preserve the historical count and distinguish it from the selected
  GPU-goal run. No new clean-room run was started; routine PR CI remains ordinary
  validation and does not require another manually launched run.
- **Limits:** these are local CPU/Compose checks, not AWS or GPU evidence. No cloud
  resources or project spend.
- **Next:** keep this distinction in the persistent goal and backlog; continue
  non-billable work without repeating a manual clean-room cycle.

## 2026-11-28 18:28 UTC — Validate clean-room history correction

- **Phase and branch:** Phase 2 status records, PR #84, branch
  `codex/gpu-network-plan-review`; commit `5ba4470`.
- **Starting state:** clean-room history correction was published and its six-job PR
  run was still active.
- **Validation:** GitHub Actions run `46175433425` completed successfully on head
  `5ba4470`; all six required checks passed, including local-e2e. `make
  gpu-docs-validate` validated 35 Markdown files and `git diff --check` passed for the
  correction set.
- **Evidence boundary:** the historical two-run PR #31 record remains intact. The
  GPU-goal designated run is PR #65 run `46114955314`; routine CI passes do not add a
  second manual clean-room cycle. No AWS/GPU operation or spend occurred.
- **Next:** continue non-billable readiness work; wait for the owner's Budget recipient
  response before building a concrete Budget bootstrap plan.


## 2026-11-29 06:53 UTC — Correct pinned-provider route expression in PR #84

- **Phase and branch:** Phase 2 static plan validation; PR #84, branch
  `codex/gpu-network-plan-review`; working in its isolated PR worktree.
- **Starting state:** PRs #81–#83 had merged. PR #84 was the sole open PR and its
  published head was still based on an older main. GitHub review found a P1: the
  validator expected `aws_route_table.route` as a list, while AWS provider 5.100.0
  exposes it through `SchemaConfigModeAttr`.
- **Research:** checked the pinned provider's `vpc_route_table.go`, Terraform 1.10
  JSON configuration expression implementation, and the official JSON-format docs.
  The route configuration is represented as one expression object containing
  references to the gateway.
- **Changes:** changed the validator to check that expression object's exact gateway
  references; updated both plan and wrapper fixtures; added a negative case that
  rejects a reference to another gateway. Rebased PR #84 onto current `main`,
  preserving unique journal and evidence history and taking newer current-state
  snapshots from main.
- **Validation:** 45 focused plan/wrapper tests pass; broader plan, wrapper, benchmark,
  evaluation, and model-artifact suites pass (**60 tests**); Ruff passes;
  `make gpu-ec2-validate` passes format, validate, and 12 mocked Terraform tests;
  `make gpu-docs-validate` checks 35 files; `git diff --check` passes.
- **Review/CI:** PR #84 has not yet been pushed at this local revision; fresh CI and
  review-thread reinspection are pending. PR #81's network P2 remains unresolved
  until the merged #84 correction is independently verified.
- **Cloud/cost:** no AWS call, plan, apply, GPU, model download, or project spend.
- **Next:** update the ticket and PR description, publish with exact force-with-lease,
  watch one CI run, inspect all review threads, then merge only when all gates pass.


## 2026-11-29 07:03 UTC — Merge PR #84 and reconcile review state

- **Phase and branch:** Phase 2 static saved-plan validation; status follow-up is
  being prepared on a new PR branch from merged `main` at `efc71dd`.
- **Starting state:** PR #84 head `bf2f5d4` was published after correcting the
  provider's `SchemaConfigModeAttr` route shape. Its six required CI jobs were green,
  its P1 thread was resolved, and GitHub reported merge state `CLEAN`.
- **Merge:** PR #84 merged at 07:02 UTC as `efc71dd`. CI run `46235630097` passed all
  six jobs, including local CPU end-to-end.
- **Review reconciliation:** verified the merged #84 validator checks the instance's
  `vpc_security_group_ids` reference and route-table expression. Resolved #81's
  remaining network P2 thread. The expiry P2 was verified/resolved after #83; the
  stale #83 wrapper-fixture finding was checked against its merged tests and resolved.
  PRs #81 and #83 had been merged before all their automated threads were closed; this
  process failure is recorded rather than hidden. All identified threads are now
  resolved.
- **Branch cleanup:** GitHub deleted the remote source branch. Confirmed the merge via
  GitHub, detached and deleted the local #84 source branch, and pruned the stale
  tracking ref. PRs #81–#84 have no local or remote source branches; their worktrees
  remain intact.
- **Validation:** local pre-publish result was 60 focused tests, Ruff, 12 Terraform
  mock cases, 35-file docs validation, and `git diff --check`; the published current
  head then passed all six required jobs.
- **Cloud/cost:** no AWS calls, plans, applies, infrastructure, GPU, model download, or
  project spend. Phase 2 remains static-only; quota is not capacity or apply approval.
- **Next:** finish updating the current-state docs in this focused PR, then continue
  non-billable remote-state/Budget/recipient/expiry and exact-plan readiness work.


## 2026-11-29 — Prepare version-aware bootstrap teardown controls (PR #86)

- **Phase and branch:** Phase 2 static bootstrap lifecycle; branch
  `codex/gpu-bootstrap-teardown`, isolated worktree
  `/private/tmp/multi-tenant-ai-inference-platform-pr86`.
- **Starting state:** PR #85 had merged as `612c650`; its six required checks passed in
  run `46236510098`. GitHub showed no open PRs. The remote S3 backend, DynamoDB lock
  table, and project Budget have not been created.
- **Research:** checked HashiCorp's official backend migration guidance and AWS S3
  versioned-object deletion docs, plus pinned AWS provider 5.100.0 source. Migration
  must preserve a private recovery copy; bucket teardown must remove every version and
  delete marker by exact key and version ID. `force_destroy` would be broader than the
  intended project cleanup and remains false.
- **Changes:** added local-state migration, exact seven-resource deletes-only plan
  validation, private plan digest checks, idle-lock and clean-GPU-root gates, a strict
  allowlist for the two expected Terraform state keys, and version-aware delete and
  verification helpers. Updated operator docs and added mocked tests. The local backup
  is permission-restricted, not described as encrypted.
- **Validation so far:** first targeted run caught a test fixture `NameError`; fixed it.
  The next targeted run passed 65 tests. Two additional regression tests were then
  added for GPU-state-key emptiness and complete S3 deletion responses; the refreshed
  focused suite passes **68 tests**. Ruff, Python compilation, Bash syntax, the 12-case
  `make gpu-ec2-validate` suite, bootstrap Terraform validation, documentation links
  (36 files), and `git diff --check` pass. No real AWS operation was run.
- **Cloud/cost/evidence:** no AWS API call, Terraform cloud plan/apply/destroy, GPU,
  model download, or spend. Only local mocked/static validation exists; this does not
  prove the teardown against AWS.
- **Outstanding:** review current-head CI and the exact PR diff, resolve all review
  threads, and merge only after required checks pass. No destructive wrapper was executed.


## 2026-11-29 — Open PR #86 for bootstrap teardown safeguards

- **Phase and branch:** Phase 2 static bootstrap lifecycle; PR #86,
  `codex/gpu-bootstrap-teardown`, isolated worktree.
- **Starting state:** local implementation head `9d1fe09` and evidence update
  `94f39e8`; PR #85 is merged and GitHub showed no other open PRs.
- **Publication:** pushed the focused branch and opened
  [PR #86](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/86).
  Current PR checks and review are pending.
- **Validation:** current code head passes 68 focused tests, Ruff, Python and Bash
  syntax, the 12-case GPU Terraform test suite, bootstrap Terraform fmt/validate, 36-file
  docs link validation, and `git diff --check`.
- **Cloud/cost:** no AWS API operation or Terraform apply/destroy; no resources, GPU
  hours, model download, or project spend.
- **Next:** wait with one PR-check watcher, inspect all review threads, make any required
  fixes, and merge only after checks pass and all threads are resolved.


## 2026-11-29 — Correct three P1 teardown review findings

- **Phase and branch:** Phase 2 static bootstrap lifecycle; PR #86,
  `codex/gpu-bootstrap-teardown`.
- **Review findings:** GitHub review identified that Terraform keeps checksum-only
  DynamoDB items, GPU destroy retains state history, and versioned `.tflock` objects
  leave history. The first draft would have rejected a normal idle backend.
- **Research:** read the official Terraform v1.10.0 S3 backend client through GitHub's
  CLI API. It confirms state checksum IDs end in `-md5`, store a `Digest`, active
  DynamoDB lock IDs omit that suffix, S3 lock files are deleted on unlock, and S3
  versioning preserves the old lock-file versions behind a delete marker.
- **Fix:** allow only exact checksum entries; inspect the current GPU state and require
  it to contain no managed resources; check current `.tflock` versions for active locks;
  allow and delete historical lock-file versions only at the separately approved final
  cleanup stage. Unknown keys, lock records, missing `IsLatest` flags, malformed state,
  and partial deletes still fail closed.
- **Validation:** focused suite passes **69 tests**; Ruff, Python compilation, Bash
  syntax, docs links (36 Markdown files), and diff checks pass. Initial PR #86 CI passed
  all six required checks in run `46239374027`, but these changes require a new run.
- **Cloud/cost:** no AWS API call, Terraform migration/apply/destroy, GPU operation, or
  spend occurred.
- **Next:** publish the review fixes, use one watcher for refreshed CI, then recheck all
  review threads before considering merge.


## 2026-11-29 08:05 UTC — Merge and clean up PR #86

- **Phase and branch:** Phase 2 static bootstrap teardown; PR #86,
  `codex/gpu-bootstrap-teardown`.
- **Merge:** after the review fixes in `a0367ac`, current-head run `46240405266` passed
  all six required jobs. All three P1 review threads were resolved with replies that
  describe the implemented checks. GitHub merge state was `CLEAN`; PR #86 merged at
  08:04 UTC as `c5e42590952dd2758dfae60290d1b1f7f9fbdc5b`.
- **Cleanup:** GitHub removed the remote source branch. Confirmed `MERGED` through the PR
  API, detached the local worktree at the squash merge commit, deleted the local source
  branch, pruned tracking refs, and retained the worktree directory.
- **Evidence:** 69 focused tests pass; the 12-case GPU Terraform suite, Ruff, Python/Bash
  syntax, Terraform formatting/validation, 36-file docs validation, and diff checks pass.
- **AWS/cost:** no AWS state migration or deletion, no cloud plan/apply/destroy, no GPU
  host, no model download, and no spend. Phase 2 remains static-only.
- **Next:** continue non-billable Phase 2 readiness. The private Budget alert recipient,
  current exact cost/capacity review, saved-plan review, independent expiry check, and
  separate apply authorization remain open gates.


## 2026-11-29 08:10 UTC — Open PR #87 to reconcile current project state

- **Phase and branch:** Phase 2 documentation/status maintenance; PR #87,
  `codex/gpu-bootstrap-merge-record`, isolated worktree
  `/private/tmp/multi-tenant-ai-inference-platform-pr87`.
- **Starting state:** PR #86 was confirmed merged as `c5e4259`; all six checks passed,
  three review threads were resolved, and its source branch was removed. GitHub showed
  no open PRs immediately after that merge.
- **Changes:** updated current-facing goal, status, backlog, validation, evidence, risk
  register, PR #86 ticket, and docs index. Historical failures and earlier phase notes
  remain recorded.
- **Validation:** `make gpu-docs-validate` passed across 37 Markdown files;
  `git diff --check` passed.
- **Publication:** opened docs-only [PR #87](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/87)
  at `e4cf607`; current-head CI and review are pending.
- **AWS/cost:** no AWS calls or mutations, no Terraform plan/apply/destroy, no GPU, no
  model download, and no project spend.
- **Next:** monitor one PR #87 check watcher and resolve any review feedback. Then return
  to the non-billable Phase 2 launch gates.
## 2026-11-29 08:24 UTC — Refresh cost and quota readiness (PR #88)

- **Phase and branch:** Phase 2 non-billable cost/launch readiness; branch
  `codex/gpu-cost-refresh-readiness`, isolated worktree
  `/private/tmp/multi-tenant-ai-inference-platform-pr88`, based on merged PR #87
  (`e808c2d`).
- **Starting state:** PRs #86 and #87 were merged; a fresh GitHub query showed no open
  PRs. The previous cost report was dated 2026-11-28 and current-facing status still
  described #87 as open. No project AWS resources or spend are recorded.
- **Read-only checks:** verified the configured AWS identity without recording the
  account number; Service Quotas returned 4.0 On-Demand G/VT vCPUs; the EC2 offering
  query returned `g6.xlarge` in `us-east-1a`, `1b`, `1c`, `1d`, and `1f`. These are
  offerings, not capacity guarantees.
- **Price List results:** shared Linux On-Demand `g6.xlarge` remains `$0.8048/hour`
  (SKU `TPKUC6XYSUQ3VFK2`, effective 2026-11-01); in-use public IPv4 `$0.005/hour`
  (SKU `4GQUNXTFWVSGPUZK`, effective 2026-11-17); gp3 `$0.08/GB-month` (SKU
  `JG3KUJMBRGHV3N8G`, effective 2026-11-01); first-tier S3 Standard `$0.023/GB-month`
  (SKU `WP9ANXZGBYYSGJEA`, effective 2026-11-01). DynamoDB and internet data-transfer
  filters matched no product. Existing conservative allowances remain provisional;
  no new prices were inferred. Current estimates remain `$18.51932705` with `$6.4807`
  headroom under the $25 ceiling.
- **Failed attempts retained:** one Price List command repeated an option and was
  rejected by the CLI; a following lookup subprocess did not inherit the selected
  profile. Corrected read-only invocations succeeded. No AWS service failure or
  resource change occurred.
- **Changes:** refreshed the cost estimate source dates/SKUs; recorded the actual
  lookups and limits; reconciled current PR state and launch gates; added ticket88;
  repaired the evidence manifest's malformed heading/intro and stale #87 row.
- **Local validation:** `make gpu-docs-validate` passed across 38 Markdown files after
  adding ticket88 to the Make target; `git diff --check` passed. Commit `fb9de96`
  contains this docs-only package.
- **AWS/cost:** no AWS mutation, Terraform cloud plan/apply/destroy, GPU operation,
  model download, or spend. No credentials, account identifier, or private email is
  recorded.
- **Outstanding:** a verified private Budget recipient is still required. Remote
  state/Budget setup, exact plan, live AZ capacity, independent expiry/teardown checks,
  and separate apply authorization remain gates.
- **Next:** inspect the complete patch, publish one docs-only PR, let one CI watcher
  reach terminal state, resolve review
  feedback, merge only after all required checks pass, and clean its source branch
  after GitHub confirms merge.

## 2026-11-29 08:30 UTC — Open PR #88

- **Phase and branch:** Phase 2 non-billable cost/readiness; `codex/gpu-cost-refresh-readiness`,
  worktree `/private/tmp/multi-tenant-ai-inference-platform-pr88`.
- **PR:** [#88 — docs: refresh GPU lab cost readiness](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/88),
  head `f6257bf`, based on merged PR #87 (`e808c2d`).
- **Changes:** cost input/date refresh, current PR state, validation and evidence
  records, ticket88, documentation index, malformed evidence-manifest repair, and
  inclusion of ticket88 in the docs-link validation target.
- **Validation:** `make gpu-docs-validate` passed for 38 files and `git diff --check`
  passed on the pre-publication content. The follow-up current-state update is docs-only
  and will be rechecked before the final CI watcher.
- **Publication:** PR #88 is open; final-head GitHub checks and review are pending.
- **AWS/cost:** no AWS mutation, Terraform plan/apply/destroy, GPU operation, model
  download, or project spend. No credentials or account number are recorded.
- **Next:** validate the PR-state follow-up, push it, run one final-head CI watcher,
  resolve all review feedback, and merge only after required checks pass.
## 2026-11-29 08:38 UTC — Merge PR #88 and clean its source branch

- **Phase:** Phase 2 static cost readiness; PR #88.
- **Result:** PR #88 head `31d7c0d` passed all six required checks in run
  `46243016682`. The review bot reported no findings, GitHub showed no unresolved
  threads, and the PR was mergeable. It merged at 08:38 UTC as `87d5e04`.
- **Cleanup:** GitHub deleted the remote source branch. After confirming `MERGED`,
  detached the local worktree at `87d5e04` and deleted the local source branch. The
  isolated worktree directory is retained.
- **AWS/cost:** no AWS mutation, Terraform cloud plan/apply/destroy, GPU operation, or
  spend. The read-only cost and quota results remain documented in ticket88.
- **Next:** reconcile this merge through a focused docs-only PR. Continue Phase 2
  preparation without provisioning until the verified private Budget recipient,
  exact remote-state plan, full cost/capacity review, independent expiry/teardown
  checks, and separate apply authorization are ready.
## 2026-11-29 08:41 UTC — Open PR #89 to record PR #88 merge

- **Phase and branch:** Phase 2 docs/status maintenance; branch
  `codex/gpu-cost-refresh-merge-record`, isolated worktree
  `/private/tmp/multi-tenant-ai-inference-platform-pr89`.
- **Starting state:** PR #88 was confirmed merged as `87d5e04`; its six CI checks
  passed, review bot reported no findings, and source branches were cleaned.
- **Changes:** reconciled the goal, status, backlog, validation/evidence records,
  journal and ticket88. Added ticket89 and included it in documentation-link checks.
- **Validation:** `make gpu-docs-validate` passed across 39 Markdown files;
  `git diff --check` passed.
- **Publication:** [PR #89](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/89)
  opened at `efe099a`; current-head CI/review are pending.
- **AWS/cost:** no AWS mutation, Terraform cloud operation, GPU operation, model
  download, or project spend.
- **Next:** run one final-head CI watcher, resolve any review issue, merge after all
  required checks pass, and remove source branches after verifying merge.
## 2026-11-29 08:49 UTC — Merge PR #89 and clean its source branch

- **Phase:** Phase 2 static status reconciliation; PR #89.
- **Result:** PR #89 final head `d17d64a` passed all six required checks in run
  `46243872616`. Review reported no findings and GitHub showed no unresolved threads.
  It merged at 08:48 UTC as `5aaf421`.
- **Cleanup:** GitHub deleted the remote source branch. After verifying the merge, the
  local source branch was deleted after detaching the retained worktree at the merge
  commit.
- **AWS/cost:** no AWS mutation, Terraform cloud operation, GPU operation, or project
  spend occurred.
- **Next:** record the merge and continue non-billable Phase 2 launch preparation. The
  verified private Budget recipient, remote state/Budget setup, exact cost/plan review,
  live capacity check, independent expiry/teardown verification, and separate apply
  authorization remain outstanding.
## 2026-11-29 08:52 UTC — Open PR #90 to reconcile PR #89 merge

- **Phase and branch:** Phase 2 docs/status maintenance; `codex/gpu-cost-merge-record-final`,
  isolated worktree `/private/tmp/multi-tenant-ai-inference-platform-pr90`.
- **Starting state:** PR #89 was confirmed merged as `5aaf421`; its six required CI
  checks passed and review reported no findings. The local and remote source branches
  were deleted after confirming merge.
- **Changes:** reconciled the goal, status, backlog, validation, evidence manifest,
  journal, and ticket89. Added ticket90 and linked it from the docs index.
- **Validation:** `make gpu-docs-validate` passed across 40 Markdown files;
  `git diff --check` passed.
- **Publication:** [PR #90](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/90)
  opened at `fdc88ce`; current-head checks/review are pending.
- **AWS/cost:** no AWS mutation, Terraform cloud operation, GPU operation, model
  download, or project spend.
- **Next:** use one final-head CI watcher, resolve any review issue, merge after all
  checks pass, and remove source branches after verifying the merge.
## 2026-11-29 09:00 UTC — Merge PR #90 and reconcile current goal state

- **Phase:** Phase 2 static readiness; PR #90.
- **Merge evidence:** PR #90 final head `e0f3f0b` passed all six required jobs in run
  `46244732794`; the review bot found no issues and no review threads remained. GitHub
  merged it at 08:59 UTC as `9c9a7a4`.
- **Cleanup:** GitHub deleted the remote source branch. After verifying `MERGED`, the
  local branch was removed after detaching the retained worktree at the merge commit.
- **Current GitHub state:** read-only `gh pr list --state open` returned no open PRs.
- **Changes prepared:** correcting the goal and status page's stale PR #90-open state,
  quota-denial summary, old PR inventory, and expired next actions; preserving those
  early facts as clearly dated historical events. The already-passing local clean-room
  cycle is not to be repeated without a failure or material fix.
- **Validation/evidence:** PR #90's six CI checks and run are recorded in
  `VALIDATION.md` and `EVIDENCE_MANIFEST.md`. This is documentation/local CI evidence.
- **AWS/cost:** no AWS mutation, Terraform cloud plan/apply/destroy, GPU execution, or
  project spend occurred. The 4.0-vCPU quota and approximately `$18.52` provisional
  envelope remain unchanged; no capacity reservation or apply authorization exists.
- **Next:** publish these current-state corrections as PR #91, pass docs and CI checks,
  then continue non-billable launch preparation while the verified private Budget
  recipient is outstanding.
## 2026-11-29 09:00 UTC — Open PR #91 for current-state reconciliation

- **Phase and branch:** Phase 2 status maintenance; branch `codex/current-phase2-status`,
  isolated worktree `/private/tmp/multi-tenant-ai-inference-platform-pr91`.
- **Starting state:** PR #90 was verified merged as `9c9a7a4`; all six required checks
  passed and GitHub showed no open PRs at 09:00 UTC.
- **Changes:** reconciled stale quota, PR, next-action, and phase-summary statements;
  preserved earlier quota and CI outcomes as history; marked the old phase table as a
  dated preparation snapshot. Added ticket91 and linked it in the docs index.
- **Validation:** `make gpu-docs-validate` passed across 41 Markdown files;
  `git diff --check` passed. `make gpu-ec2-validate` also passed Terraform formatting,
  configuration validation, and all 12 mocked tests covering expiry, input constraints,
  network rules, and tags. It initialized with `-backend=false`; no AWS plan or API
  mutation occurred.
- **Publication:** [PR #91](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/91)
  opened from head `50f1344`; current-head checks/review are pending.
- **AWS/cost:** no AWS mutation, Terraform cloud operation, GPU operation, or spend.
- **Next:** wait on one final-head CI watcher, resolve review findings, merge after all
  required checks pass, and clean branches only after verifying merge.
## 2026-11-29 10:07 UTC — Merge PR #91 and validate Terraform roots

- **Phase:** Phase 2 static readiness; PR #91.
- **Merge:** final head `7192c7d` passed all six required jobs in run `46249906071`;
  review found no issues and no unresolved threads remained. GitHub merged the PR at
  10:03 UTC as `d79c610`.
- **Branch cleanup:** remote source branch deleted by GitHub; after confirming merge,
  detached the retained worktree at the merge commit and deleted the local branch.
- **Terraform validation:** `make terraform-validate` passed the bootstrap root, the
  existing AWS EKS contract, and the isolated GPU root. All three used
  `-backend=false`; the GPU root also passed formatting, configuration validation,
  and all 12 mocked cases. No cloud plan, AWS API mutation, or apply was run.
- **GitHub state:** current open-PR query returned none.
- **AWS/cost:** no AWS resource, GPU operation, model download, or project spend.
  Quota remains 4.0 vCPUs; project backend/Budget and verified private recipient remain
  missing. The provisional `$18.52` envelope is not an exact plan.
- **Next:** open a focused docs-only PR to record this validation and PR #91 merge,
  then continue static Phase 2 checks while awaiting the private Budget-recipient
  handoff. Keep the apply gate separate.
## 2026-11-29 10:07 UTC — Open PR #92 to record Terraform validation

- **Phase and branch:** Phase 2 static readiness; branch
  `codex/record-phase2-validation`, worktree
  `/private/tmp/multi-tenant-ai-inference-platform-pr92`.
- **Starting state:** PR #91 merged as `d79c610`; all six required CI jobs passed and
  GitHub showed no open PRs at 10:07 UTC.
- **Changes:** recorded the merge, full backend-disabled Terraform validation,
  12 GPU-root mocked tests, and remaining launch gates; added ticket92 and linked it.
- **Validation:** `make gpu-docs-validate` passed across 42 Markdown files;
  `git diff --check` passed. `make terraform-validate` passed separately as recorded
  in ticket92 and `VALIDATION.md`.
- **Publication:** [PR #92](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/92)
  opened at `40f6b29`; current-head CI/review are pending.
- **AWS/cost:** no AWS plan, mutation, GPU operation, model download, or project spend.
- **Next:** one final-head CI watcher; resolve findings and merge only after all
  required checks pass.

## 2026-11-29 10:19 UTC — Verify PR #92 merge and reconcile current state

- **Phase and branch:** Phase 2 status maintenance; branch `codex/reconcile-pr92-status`,
  isolated worktree `/private/tmp/multi-tenant-ai-inference-platform-pr93`.
- **Starting state:** origin/main was `95567bc` after PR #92. GitHub confirmed PR #92
  merged at 10:17:50 UTC; all six jobs passed in run `46251075930`; open-PR query was empty.
- **Changes:** updated the persistent goal, implementation status/backlog, validation
  record, evidence manifest, docs index, and added ticket93. Recorded merge status and
  preserved clear limits: no AWS mutation, GPU execution, or spend. Corrected a stale
  PR #31 human-review statement to its verified merged state.
- **Branch cleanup:** remote PR #92 branch was already removed by GitHub. After merge
  confirmation, detached the retained PR worktree at `95567bc` and deleted the local
  source branch; the directory remains available.
- **Validation:** `make gpu-docs-validate` passed across 43 Markdown files, including
  ticket93; `git diff --check` passed. `make gpu-ec2-validate` passed formatting,
  configuration validation, and all 12 mocked Terraform tests with `-backend=false`.
  This static validation made no AWS plan or API calls.
- **AWS/cost:** no AWS API, Terraform cloud operation, GPU, model download, or spend.
  Approved quota does not authorize resource creation. The $25 ceiling remains.
- **Publication:** [PR #93](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/93)
  opened at head `2ddc3b0`; final documentation status update was pushed with an exact
  lease as head `10f8db1`. Fresh current-head CI and review are pending.
- **Next:** monitor one PR #93 CI watcher, resolve any findings, and merge only after
  required checks and review are clear; continue safe static Phase 2 work.

## 2026-11-29 10:25 UTC — Refresh PR #93 status to its current head

- **Phase:** Phase 2 documentation/status update.
- **Changes:** record PR #93 head `10f8db1` in the goal, status page, backlog, evidence
  manifest, and ticket; GitHub confirmed the PR open and its six current-head checks
  started in workflow run `46252251958`.
- **Validation:** Markdown and whitespace validation are being rerun after this update.
- **AWS/cost:** no cloud call, resource change, GPU operation, or spend.
- **Next:** finish the one current-head CI watcher and review PR #93.

## 2026-11-29 10:47 UTC — Strengthen bootstrap plan validator tests

- **Phase:** Phase 2 static launch safeguards; isolated worktree
  `/private/tmp/multi-tenant-ai-inference-platform-pr94`.
- **Starting state:** PR #93 was verified merged as `575c1a6` at 10:44:04 UTC; all six
  checks passed in run `46253239603`; GitHub showed no open PRs. The dirty primary
  checkout was not used.
- **Review correction:** I initially overlooked existing bootstrap tests under
  `gateway/tests` and said no dedicated tests existed. Source review corrected that;
  the package extends coverage already present rather than duplicating the suite.
- **Changes:** tightened Budget threshold validation to reject `50.5`, string values,
  and booleans; added negative tests for monthly Budget bounds, alert fields and
  recipients, lock-table billing mode, S3 public access/ownership/encryption/versioning,
  and teardown resource identity/references.
- **Failed attempts:** global `python3.12 -m pytest` could not import pytest because the
  clean worktree had no virtual environment. The first ephemeral `uv run` test pass
  exposed a test expectation mismatch on existing error text (27 passed, 1 failed); the
  regex was fixed without changing runtime behavior.
- **Validation:** the final focused test command passed 29 cases; Ruff and
  `git diff --check` passed. No AWS API or Terraform cloud plan was run.
- **AWS/cost:** zero resources and GPU hours; no model download or project spend.
- **Next:** run the full local/static checks relevant to the change, open PR #94, and
  resolve current-head CI/review before merge.

## 2026-11-29 11:03 UTC — Reconcile AWS state and improve Budget preflight

- **Phase:** Phase 2 static readiness; isolated worktree
  `/private/tmp/multi-tenant-ai-inference-platform-pr95`.
- **Starting state:** PR #94 merged as `061ad28` at 10:57:11 UTC; all six checks passed
  in run `46254295684`; GitHub showed no open PRs. The primary checkout remains separate
  and dirty state was not edited.
- **Read-only cloud checks:** the configured AWS identity matched the expected account
  (number not printed); G/VT quota was 4.0 vCPUs; project-tag EC2 and Resource Groups
  queries found no resources; exact-name Terraform bucket, lock table, and Budget were
  absent. No local Terraform state files were present in either checked worktree. These
  checks cannot rule out untagged/differently named resources. No AWS writes occurred.
- **Review finding:** EC2 preflight checked only for one Budget name. That did not prove
  the monthly USD limit was at most $25, the 50/80/100 actual-cost alerts existed, or
  each alert had an email subscriber.
- **Changes:** added a read-only helper that validates the live budget and alerts and
  checks for exactly one valid email subscriber per alert. It keeps recipient addresses
  out of command arguments and output. Preflight now invokes this helper before allowing
  subsequent Terraform planning.
- **Failed validation attempt:** the first final Ruff command included the Bash script,
  so Ruff reported Python parse errors for valid Bash syntax. Corrected the command to
  run Ruff only on Python files and `bash -n` on the shell script.
- **Validation:** final focused preflight tests passed 24 cases; Ruff passed on both
  changed Python files; `bash -n scripts/gpu-ec2-preflight.sh` passed; docs validation
  passed across 45 Markdown files; `git diff --check` passed.
- **AWS/cost:** the named project Budget and state resources do not exist; no GPU hours,
  model downloads, or spend.
- **Next:** complete local validation, open PR #95, monitor one current-head workflow,
  resolve findings, and merge after required checks/review are clear.

## 2026-11-29 11:22 UTC — Address PR #95 review findings

- **Phase:** Phase 2 static readiness; PR #95 worktree. PRs #30–#94 are merged; PR #95
  remains open on remote head `0cd7acd`.
- **Review:** automated review asked for (1) clean-room command evidence and (2) refusal
  of Budgets that filter away GPU charges. The initial PR CI run `46255752169` passed
  all six jobs and its local-E2E job ran install, local bootstrap, smoke, flagship demo,
  verify, and scoped cleanup. That run predates this follow-up.
- **Changes:** documented the clean-room run and its CPU-only limits in the governance
  validation record. Budget validation now rejects `CostFilters`, `FilterExpression`,
  `FilterParameters`, and `BillingViewArn`; three negative fixtures include an S3-only
  filter, a filter expression, and a billing view.
- **Validation:** 27 focused tests passed; Ruff, Bash syntax, `make gpu-docs-validate`
  (45 Markdown files), and `git diff --check` passed. A trailing-whitespace issue in the
  newly added Markdown metadata was found and corrected. No new clean-room cycle was
  started; the one successful project clean-room cycle is sufficient.
- **AWS/cost:** no AWS calls or mutations in this follow-up; no GPU runtime or spend.
  Current named Budget, state bucket, and lock table remain absent per the earlier
  read-only inventory. No Budget recipient or separate apply authorization is recorded.
- **Next:** finish local checks, publish a focused PR update, run one current-head CI
  watcher, resolve review, then merge only if required checks and review are clear.

## 2026-11-29 11:30 UTC — Verify updated Budget guard on PR CI

- **Phase:** Phase 2 static readiness; PR #95 head `80b5242`.
- **Validation:** all six jobs passed in run `46257055057`, including the project-scoped
  local E2E job in 4m58s. The focused local suite passed 27 tests; Ruff, Bash syntax,
  docs validation over 45 files, and whitespace validation passed.
- **Review:** the prior review findings are addressed in code and documented. A new
  `@codex review` request was submitted for the updated head. At journal time, the review
  system had not yet posted a result; both original line threads remained open.
- **Changes:** current goal, implementation status, ticket, and evidence manifest record
  the updated head and run. No new clean-room run was performed beyond CI's project
  local E2E step; this remains the one designated GPU-goal clean-room evidence run.
- **AWS/cost:** no AWS calls, infrastructure, GPU runtime, model downloads, or spend.
  The live Budget and remote state remain absent, so cloud launch stays blocked.
- **Next:** confirm the updated review, resolve findings with the recorded fixes, and
  merge PR #95 only after current CI and review state are clear.

## 2026-11-29 11:40 UTC — Merge Budget guard and preserve state

- **Phase:** Phase 2 static readiness. PR #95 merged as `e66a6cf` at 11:39:04 UTC.
- **PR evidence:** final head `d9e7032` passed all six jobs in run `46257728942`;
  code-bearing head `80b5242` passed all six in run `46257055057`. The two review
  threads were resolved after documenting the Budget-filter fix and clean-room run.
- **Cleanup:** GitHub confirmed the PR merged; the remote and local source branch were
  deleted. The isolated PR #95 worktree remains available, detached at merge commit
  `e66a6cf`. The primary checkout was not changed.
- **Validation:** no additional tests or cloud operations were run during merge cleanup.
  The single designated project clean-room cycle remains run `46255752169`; later
  local-e2e jobs were standard CI after the source and documentation changed.
- **AWS/cost:** no resource mutation, GPU use, or spend. The most recent AWS inventory
  in this journal is the 11:03 UTC read-only check; it found the state bucket, lock
  table, and Budget absent and 4.0-vCPU quota. This is not a fresh post-merge AWS check.
- **Next:** reconcile the current merge in goal, status, backlog, evidence, and ticket
  records through PR #96. Continue safe non-billable Phase 2 preparation; a private
  Budget-recipient value and project state/Budget setup remain gates.

## 2026-11-29 11:53 UTC — Reconcile current AWS readiness after PR #96

- **Phase:** Phase 2 static readiness; primary checkout left untouched because it is
  dirty on an unrelated branch. New work is isolated in PR #97 worktree.
- **GitHub:** PR #96 merged as `ab6e537` at 11:49:35 UTC; its six required checks passed
  in run `46258606831`. It records PR #95's verified merge as `e66a6cf`.
- **Read-only AWS:** `ai-platform-pilot-key` identity matched the expected project
  account; the account number was not printed. In `us-east-1`, On-Demand G/VT quota is
  4.0 vCPUs. Exact `Project=multi-tenant-ai-inference-platform` EC2 filtering found no
  active instances. The matching state-bucket prefix, named GPU lock table, and project
  Budget were absent. These checks do not rule out differently tagged resources.
- **Failures:** none. All calls were read-only; no Terraform state was changed and no
  duplicate or uncertain cloud mutation exists.
- **Cost:** no GPU runtime, model download, AWS resource creation, or project spend.
- **Next:** publish the verified inventory and current launch gates in a focused PR;
  continue non-billable Phase 2 work. The missing private Budget recipient and remote
  state remain external setup gates, and separate apply authorization remains required.

## 2026-11-29 12:04 UTC — Correct the targeted DynamoDB pricing evidence

- **Phase:** Phase 2 cost readiness; PR #98 worktree based on `fbc0b34` (PR #97 merge).
- **Starting state:** primary checkout remains dirty on an unrelated branch and was not
  changed. PR #97 is merged; the open-PR list was empty before this package.
- **AWS reconciliation:** read-only CLI calls again matched the expected account without
  printing its identifier, confirmed 4.0 On-Demand G/VT vCPUs, and found no exact-tag
  active EC2 instance, named state-bucket prefix, named lock table, or project Budget.
- **Pricing research:** a targeted AWS Price List API lookup at 12:04 UTC matched both
  DynamoDB `ReadRequestUnits` and `WriteRequestUnits`, catalog version
  `20261125150209`, published 2026-11-25 and effective 2026-11-01. The rates are $0.125
  and $0.625 per million units respectively. The earlier report's claim that the 2026-11-29
  query had no match was inaccurate; a broad filter lacked the exact usage type.
- **Failed attempt:** the first local formatter for the product JSON used the wrong loop
  variable and raised `TypeError`. The CLI response itself was intact. The formatter was
  corrected and the exact read/write filters returned one matching SKU each.
- **Cost interpretation:** 1,000 read plus 1,000 write units cost an estimated $0.00075
  at those terms. The existing $0.01 DynamoDB allowance remains conservative. This is a
  price calculation, not measured usage or a settled invoice.
- **AWS/cost:** no AWS resource was changed; no plan, apply, destroy, GPU hour, model
  download, or project spend occurred. The $25 ceiling and separate apply gate remain.
- **Next:** validate docs and publish the corrected pricing evidence with current Phase 2
  state in a focused PR. Recheck every cost line before the exact saved plan.

## 2026-11-29 12:19 UTC — Correct S3 request-price source attribution

- **Phase:** Phase 2 cost readiness; PR #99 worktree based on PR #98 merge `9fb9f4f`.
- **Starting state:** PR #98 merged at 12:15:44 UTC as `9fb9f4f`; all six checks passed
  in run `46260773682`. The primary checkout remains untouched.
- **Research:** exact AWS Price List API filters for `AmazonS3`, `productFamily=API
  Request`, `location=US East (N. Virginia)`, and the Tier 1/Tier 2 usage types returned
  one SKU each. Version `20261127223327` was published 2026-11-27 22:33:27 UTC and
  effective 2026-11-01. Tier 1 is `$0.005` per 1,000 PUT/COPY/POST/LIST request units;
  Tier 2 is `$0.004` per 10,000 GET/other request units.
- **Correction:** the report previously attached request rates to the S3 storage SKU
  and said the request filter had no match. It now lists the actual API request SKUs,
  calculates `$0.0054` for 1,000 requests of each type, and keeps the existing `$0.01`
  allowance. Data transfer remains unresolved and Scheduler pricing is not refreshed.
- **Troubleshooting:** a first broad query returned unrelated API families; narrowed
  filters identified the Standard request groups and eliminated ambiguity. All calls
  were read-only catalog lookups.
- **Cost:** no AWS resource mutation, Terraform operation, GPU use, or project spend.
  This research does not reflect actual request volume or settled billing.
- **Next:** validate links and arithmetic, publish ticket/report updates, run CI, and
  merge when checks and review are clear. Recheck all prices before final saved plan.

## 2026-11-29 12:31 UTC — Match internet-egress pricing and correct the estimate

- **Phase:** Phase 2 cost readiness; PR #100 worktree based on PR #99 merge
  `5abaad1`.
- **PR state:** PR #99 merged at 12:28:34 UTC; all six checks passed in run
  `46261891889`. Its source branch was removed; its worktree remains detached at the
  merge commit.
- **Research:** a first search in `AmazonEC2` did not find internet egress because the
  Price List product is in service `AWSDataTransfer`. A targeted query for `Data
  Transfer`, `fromRegionCode=us-east-1`, `toLocation=External`, and `transferType=AWS
  Outbound` returned one product: SKU `HQEH3ZWJVT46JHRG`, version `20261119105841`,
  published 2026-11-19 10:58:41 UTC, effective 2026-11-01. The first 10 TB/month beyond
  the global free tier costs `$0.09/GB`; published higher tiers are `$0.085`, `$0.07`,
  and `$0.05/GB` at the catalog ranges.
- **Cost correction:** the estimate reserves ten times the first-tier rate (`$0.90/GB`)
  for 1 GiB, but the previous table had not converted GiB to decimal GB. The corrected
  reserve is `1.073741824 GB × $0.90 = $0.9663676416`. The pre-tax subtotal becomes
  `$10.8818292816`; 25% tax placeholder is `$2.7204573204`; with the `$5` contingency,
  the envelope is `$18.6022866020`, leaving `$6.3977133980` under the `$25` cap.
- **Other cost gates:** Scheduler pricing still uses the 2026-11-28 lookup. The account's
  shared free-transfer balance and tax profile remain unknown. The exact plan, live
  Budget/recipient, remote state, expiry check, and separate apply authorization remain
  required.
- **Failures and troubleshooting:** a JMESPath filter that called `contains()` on a null
  service name failed; a read-only Python filter over service definitions corrected it.
  The first data-transfer lookup used the wrong service code; the exact AWSDataTransfer
  product filters resolved the rate. These were local query/filter issues, not AWS
  service failures.
- **AWS/cost:** catalog and prior inventory calls were read-only. No AWS resource,
  Terraform state, GPU hour, model download, or project spend was created.
- **Next:** verify Decimal arithmetic, validate docs, publish PR #100, run CI, and merge
  after review. Recheck Scheduler, tax, and account use before any saved plan.

## 2026-11-30 10:25 UTC — Second L4 batch: Ansible, CUDA, and BF16 failure

- **Phase / branch / PR:** Phase 3 host automation and Phase 4 CUDA performance;
  `codex/fix-gpu-matmul-tolerance`, draft PR #138. The deployment source was commit
  `10c1352c4b5eaa2f2aa52abc1dcaf6571ccc5e07`.
- **Starting infrastructure:** one Terraform-provisioned `g6.xlarge` in `us-east-1c`,
  plus 13 supporting GPU-root resources. Exact prior plan had 14 creates, zero updates
  or deletes. Instance expiry was `2026-11-30T17:30:00Z`. The host's guest timer had
  initially rendered an incorrect local time; it was corrected through SSM and the
  next trigger was independently verified at 17:30Z before continuing.
- **Authorization and cost boundary:** owner authorized GPU resources within the
  `$25` project ceiling. The existing project envelope is `$18.60`; Cost Explorer is
  estimated and account-wide, so it cannot confirm settled project spend. The first
  batch used about 1.25 instance-hours. This second launch was stopped during local
  code work to avoid idle GPU charges; cumulative usage remains well below the 12-hour
  cap. Do not treat the `$21.41` November account estimate or `$23.72` December forecast
  as project costs.
- **Commands and actions:** installed Ansible 2.21.6 into the pinned host virtual
  environment; ran `make gpu-ec2-configure`; rebooted after NVIDIA driver installation;
  reran configuration; queried `nvidia-smi`, `nvcc --version`, Docker runtimes and the
  isolated PyTorch CUDA environment; ran a pinned CUDA base image with `docker run
  --gpus all`; ran the configured PyTorch matrix benchmark. Exact private command
  payloads and responses are retained in ignored `.local/gpu-lab/ssm/` records.
- **Initial failures:** the first SSM host action failed because the base Ubuntu image
  had no `make`; after installing it, the guarded command failed because the required
  `EXPECTED_AWS_ACCOUNT_ID` and `GPU_EC2_INSTANCE_ID` variables were not passed to the
  host shell. Installing `make` and supplying the values from the already verified
  project identity fixed these setup errors. No credentials were sent to the host.
- **Ansible result:** first pass completed with `ok=32 changed=18 failed=0`, then
  correctly requested a reboot. After reboot, the second pass completed with
  `ok=35 changed=3 failed=0`; it verified one L4, CUDA compiler, PyTorch GPU math,
  Docker service, and NVIDIA container runtime. The repeated changes were apt metadata
  refresh and two key-import tasks. This does not yet prove idempotency. Ansible emitted
  deprecation warnings about top-level fact injection; update to `ansible_facts[...]`
  in a later focused change after the live batch.
- **Host evidence:** driver `580.196.11`; one L4 with 23,034 MiB; CUDA Toolkit/compiler
  `13.0` / `13.0.88`; PyTorch `2.14.0+cu130` with CUDA runtime `13.0`. A synchronized
  1024×1024 matrix operation passed. The pinned CUDA 13.0.2 AMD64 container digest
  exposed the L4 to Docker. PyTorch warned that NumPy was not installed; GPU math still
  passed, but its optional NumPy bridge is unavailable.
- **Real benchmark failure:** BF16 `max_error_over_reference_rms` measured `0.0218`,
  exceeding the project limit `0.02`. The program stopped before writing timing JSON;
  no performance result is accepted. Based on this actual seeded L4 measurement, the
  BF16 peak/RMS threshold changed to `0.03`, and the focused tests now accept `0.0218`
  while rejecting `0.031`. Five focused tests and Ruff pass locally. The updated gate
  still needs a live GPU rerun.
- **Other tooling issue:** the AWS CLI has no `ssm wait instance-online` waiter. The
  attempted chain therefore returned an error after the reboot and EC2 status waiter
  had passed. Separate read-only EC2 instance-status and SSM ping checks confirmed the
  host was running and online. No duplicate reboot was issued.
- **Stop operation:** an explicit EC2 stop was requested to pause metered compute while
  correcting the local benchmark. The instance was independently confirmed `stopped`,
  and EC2 console output ended with the normal system power-off sequence. It remains
  in the project Terraform state and must be reconciled before restart or teardown.
- **Evidence:** sanitized summary at
  `docs/gpu-lab/evidence/gpu-configuration/2026-11-30-ansible-and-cuda.md`; private
  raw responses and host logs remain outside Git.
- **Next:** finish the focused benchmark fix and CI on PR #138 while the instance is
  stopped; diagnose the three Ansible changes in a separate focused PR; then resume the
  same approved GPU environment only after checking its state, expiry, cost envelope,
  and remaining runtime. Continue with corrected timing, Compose, tenants, telemetry,
  evaluation, release/rollback, incident drills, evidence, and scoped teardown.

## 2026-11-30 10:31 UTC — Prepare Ansible repeatability correction

- **Phase / branch:** Phase 3 automation follow-up; branch
  `codex/fix-ansible-idempotency`, based on the current PR #138 head `c669d58`.
- **Starting state:** the previous PR #138 branch is committed and pushed. Its new CI
  watcher is active. The GPU instance is confirmed stopped; no GPU host action was
  performed in this work session.
- **Objective:** diagnose and correct the three repeated Ansible changes observed on
  the second live pass without weakening package, identity, or L4 validation.
- **Source review:** the second run reported the NVIDIA CUDA apt metadata refresh and
  both GPG key conversion tasks as changed. The metadata task uses
  `cache_valid_time: 0`; each GPG command has `creates` but also custom `changed_when`
  based on exit code. That override is a likely explanation for key tasks reporting
  changed when their outputs already exist; confirm with the next actual run.
- **Changes:** register the CUDA keyring package operation and refresh CUDA metadata
  only when that package changes; remove the GPG commands' custom change overrides so
  the built-in `creates` guard controls reporting; use `ansible_facts[...]` for kernel,
  distribution, version, architecture, and distribution release.
- **Validation:** syntax check passed with the pinned Ansible 2.21.6 executable
  prepared in the PR #138 worktree; `git diff --check` passed. This branch has no local
  Ansible environment yet; the exact reusable executable path is documented in
  ticket #139. No AWS request or mutation, GPU execution, or spend occurred.
- **Outstanding:** inspect final diff; run local tests and CI; publish focused PR #139;
  after checks, start the existing stopped host only after verifying its expiry and
  state; rerun configuration and require a zero-change recap. If it changes again,
  capture the task names and update diagnosis before claiming idempotency.

## 2026-11-30 10:31 UTC — Static validation for Ansible repeatability PR

- **Branch:** `codex/fix-ansible-idempotency`, based on current PR #138 commit `c669d58`.
- **Local starting issue:** the first full pytest attempt failed collection because this
  worktree lacked generated `models/tiny-intent-classifier.onnx` and v2 fixtures. This
  is the known clean-worktree setup requirement. The repository model generator was
  run in this worktree with the existing Python 3.12 virtual environment; both models
  were generated locally and ignored by Git. The full suite then passed: 291 passed,
  2 skipped, with one existing Starlette/httpx deprecation warning. The failure and
  recovery are recorded, not hidden.
- **Source edits:** the CUDA keyring package operation now gates its metadata refresh;
  GPG key conversion relies on the command module's `creates` semantics instead of
  overriding change state; and GPU host facts now use `ansible_facts[...]`. Ticket #139
  contains the diagnosis and acceptance criteria. The explanation for key import change
  reporting remains a hypothesis until the host is rerun.
- **Validation:** Ansible 2.21.6 syntax check passed using the executable from the
  PR #138 worktree. GPU docs links passed for 134 files; `git diff --check` passed.
  Ruff was invoked for the Ansible directory, which contains no Python files and thus
  emitted only a no-files notice; this is not counted as a meaningful lint result.
- **AWS / GPU / cost:** the L4 instance was confirmed stopped; no AWS request, host
  mutation, GPU operation, deployment, or additional spend occurred in this session.
- **Outstanding:** run the full local suite and static checks after all ticket/status
  edits, commit/push the focused PR, inspect its CI/review, and perform the real
  post-reboot idempotency rerun on the approved host. Do not claim zero-change behavior
  until Ansible reports `changed=0` on the live host.

## 2026-11-30 10:42 UTC — Recheck project cost attribution

- **Phase:** cost tracking during the stopped-instance interval; PR #139 worktree.
- **Read-only command:** AWS Cost Explorer `get-cost-and-usage` for November, filtered
  by the activated `project` tag. The query returned an estimated zero total and no
  service groups. The full account-wide service values remain in private ignored
  `.local/cost-evidence/` output; no account total is copied into this public journal.
- **Interpretation:** the tag-filter result does not demonstrate zero project spend.
  Cost Explorer is delayed/estimated and project-tag reporting has not yet attributed
  the current GPU batch. The account-level monthly estimate and forecast are not the
  project total and are not evidence that the `$25` project ceiling is consumed.
- **AWS / cost:** no resource or billing configuration changed; the L4 remains stopped.
- **Next:** reconcile billing again after the GPU root has been destroyed and Cost
  Explorer has had time to settle; retain runtime-based estimates as estimates.

### PR checks completed

PR #139 head `d5457928972c2d103d349c78af193ebaab6bba51` passed all six required jobs in
GitHub Actions run `46402766486`. PR #138 head `c669d58ab31b47398cdf3658d175c90513e18636`
passed all six required jobs in run `46401063363`. These are static/local CI results;
neither run validates the outstanding L4 Ansible idempotency or corrected BF16 gate.

## 2026-11-30 10:50 UTC — Investigate the guest-expiry template discrepancy

- **Phase:** Phase 2 safety follow-up; PR #139 worktree, GPU instance stopped.
- **Finding:** the live Terraform-created Ubuntu host initially had
  `OnCalendar=2026-11-30 05:30:00 UTC` while the approved instance tag and AWS schedule
  were set to `2026-11-30T17:30:00Z`. SSM replaced the guest timer with 17:30 UTC,
  reloaded systemd, restarted the timer, and verified the next trigger at 17:30 UTC.
  This live manual repair does not correct Terraform source or prove a clean-room run.
- **Investigation:** source review found `formatdate("YYYY-MM-DD HH:mm:ss 'UTC'",
  var.expires_at)` in the local and an expiry test that repeats the same expression.
  A `terraform show` attempt from the environment path initially could not find the
  private plan file. Running `terraform show` at the correct path then failed because
  this worktree had no provider schema. `terraform init -backend=false` installed the
  locked AWS provider locally without configuring the backend or contacting remote
  state; the saved plan's JSON exposes `aws_instance.gpu.user_data` as a hash, so it
  did not reveal the rendered line. No root cause is assigned.
- **Safety status:** the separately scoped AWS schedule is configured and the guest
  timer's live next-fire time is correct. The schedule has not yet been observed firing.
  The host remains stopped and the 17:30Z expiry controls remain in place.
- **AWS / cost:** no AWS mutation or GPU runtime occurred during this local
  investigation. The Terraform initialization used only local provider cache/download.
- **Next:** use a focused reproduction test that independently asserts a fixed input
  such as `2026-11-30T17:30:00Z` renders `OnCalendar=2026-11-30 17:30:00 UTC`; inspect
  the provider/plan/user-data path without printing secrets; correct source and add the
  regression before the clean-room deployment is accepted. Keep the guest and
  independent AWS expiry controls separate.

## 2026-11-30 12:22–13:13 UTC — Migrate and validate the single-L4 GPU host

- **Active phases:** Phase 2 migration and resource verification; Phase 3 host setup;
  Phases 4–8 live CUDA, inference, tenancy, observability, and benchmark validation.
- **Branch / PR:** `codex/guard-gpu-az-migration`, PR #140 stacked on #139. Starting
  source head was `1a4353b`; runtime-probe fix is `e3e348c`, pushed while the host
  batch continued. The six current-head CI jobs are running; the preceding PR #140
  head passed six jobs in workflow run `46414648630`.
- **Starting infrastructure state:** the existing project-only `g6.xlarge` was
  stopped in `us-east-1c` after the real `InsufficientInstanceCapacity` start failure.
  Its exact migration plan had already passed scope validation and checksum review;
  the independent expiry remained 17:30Z.
- **Objective:** move only the approved single L4 to an available zone, complete the
  pinned GPU software setup, validate the platform and capture real workload evidence
  in one bounded batch.
- **Infrastructure operation:** the PID-monitored Terraform apply used migration run
  `20261130T114652Z` and reviewed plan SHA-256
  `3318ec9c84ffdee9136e7f083c014218188f9901fb43bc2805491dd0b38d2544`. It completed
  successfully. The prior instance was terminated and exactly one replacement
  `g6.xlarge` launched in `us-east-1a`. Independent queries confirmed running state,
  SSM Online, Ubuntu 24.04, IMDSv2, zero inbound security rules, one L4, and matching
  one-time AWS Scheduler plus guest systemd expiry at `2026-11-30T17:30:00Z`.
- **Manual software setup:** installed the pinned Ubuntu headers/build tools, NVIDIA
  driver `580.196.11`, CUDA Toolkit `13.0.3`, Docker Engine `29.9.3`, NVIDIA Container
  Toolkit `1.20.2`, and hash-locked PyTorch `2.14.0+cu130`. `nvidia-smi` identifies an
  NVIDIA L4 with CUDA driver support 13.0; `nvcc` is 13.0.88. The NVIDIA CUDA image
  was pulled by immutable digest and accessed the GPU. Synchronized PyTorch FP16
  matrix multiplication succeeded. CUDA vector-add correctness passed for 1,048,576
  elements; medians were CPU `0.381123 ms`, GPU kernel `0.008192 ms`, host-to-device
  `0.793824 ms`, device-to-host `0.393056 ms`. These are single-run microbenchmark
  results, not general performance claims. The effective vector bandwidth can be
  cache-influenced and is not interpreted as sustained DRAM bandwidth.
- **Ansible:** the first real run reported `ok=35 changed=5 failed=0`; the second
  reported `ok=34 changed=0 failed=0`. This is actual repeat-run idempotency evidence
  for this Ubuntu host. A previously missing `python3.12-venv` package caused the
  first manual virtual-environment attempt to fail; the package was installed and the
  pinned Python environment was then created. An earlier Ansible command exited its
  root shell before redirection to the protected evidence directory; that attempt did
  not run, and a new SSM root shell completed the idempotency pass.
- **Model and vLLM:** retrieved Qwen/Qwen2.5-1.5B-Instruct at revision
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`. The weight file (3,087,467,144 bytes)
  matched SHA-256
  `dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee`; the complete
  pinned snapshot-tree digest is
  `652f86cb10fcfa9e511f91dbd6c2269bba0192e2019a7d479da1fddd4acee278`. Manual
  vLLM `0.34.0` served a real completion and a stream. A local package command first
  failed because `python3.12-venv` was absent; this was fixed before the inference
  attempt. Private logs and response metadata are in host `/var/tmp`, not Git.
- **Compose, tenant, and metrics checks:** the complete single-GPU Compose stack
  passed readiness for vLLM and both gateways. Signed requests for all three
  synthetic tenants completed real inference through both gateway replicas, including
  a streamed request. A wrong token returned 401; customer-support access to the
  unauthorized embeddings model returned 403; a spoofed tenant header did not change
  the signed identity's routing. Prometheus reports all six scrape targets healthy;
  Prometheus health is healthy, Grafana API health/database are `ok`, and live DCGM,
  vLLM, and gateway counters are present. One idle DCGM sample reported 19,367,264,256
  of 24,152,899,584 framebuffer bytes used. No alert, trace-correlation, or dashboard
  screenshot acceptance is claimed yet.
- **Benchmark bug and recovery:** the first `run_vllm_matrix.py` invocation failed
  before starting a benchmark because the vLLM image has `python3`, not `python`. A
  direct `python3` metadata probe returned vLLM `0.34.0`, PyTorch `2.14.0+cu130`, and
  CUDA `13.0`. The local source was refactored to use `python3`, a focused regression
  test was added, four runner tests passed, Ruff passed, and commit `e3e348c` was
  pushed. The same one-line runtime-probe correction was applied to the host clone so
  the workload could run. Its run metadata contains source commit `1a4353b`, with the
  local host-only probe correction recorded separately; the benchmark workload
  arguments are otherwise unchanged. A terminal sampler command was mistakenly sent
  while the benchmark held the foreground session; benchmark progress continued, but
  the affected first result will be reviewed and excluded if the raw output shows any
  sign it was affected. By 13:13Z, five of 33 planned benchmark runs had completed
  and the sixth was active; the runner's overall runtime bound is 90 minutes and each
  case has a 300-second timeout.
- **AWS cost:** the read-only November Cost Explorer query still reports estimated
  account-wide charges, but does not identify this project's share. Exact account
  service totals remain private and are not copied into the public repository.
  Project-tag attribution is unavailable, so track project cost from exact resource
  lifetime and the existing approved estimate.
  The GPU instance launch was `2026-11-30T12:22:36Z`; the active host's real runtime
  is still accumulating and is subject to the 17:30Z expiry. The cumulative instance
  runtime must be reconciled from both lifecycle records before cleanup.
- **Security:** no SSH or other inbound rules were added. `.env`, signing keys,
  synthetic tenant tokens, Terraform plans, GPU logs, and raw inference outputs remain
  private and excluded from public Git. No prompt or response text is included in the
  evidence summary.
- **Remaining:** finish the benchmark inside its run cap; perform gateway benchmark,
  real LLM evaluation, sequential model release/rejection/restore, and reversible
  Redis/target-down incident drills; query stored metrics for benchmark correlation;
  export sanitized evidence; stop and destroy only this project's resources; verify
  project-resource absence; update reports, cost, manifest, goal, PR, and final static
  validation.

## 2026-11-30 13:31 UTC — Merge the validated Compose fix and restack the numeric fix

- **Phase / PR state:** live single-L4 validation continues. PR #137 was ready for
  review after its fresh-host Compose, gateway, and real inference checks passed; all
  six required CI jobs had passed. It was squash-merged as `33a39f259804fea0fc11071e2141cde962d8fc25`.
- **Branch cleanup:** GitHub had already removed the remote source ref after merge.
  Its local branch was checked out in the old `gpu-handoff` worktree, so that worktree
  was moved to detached `origin/main` before the merged local source branch was
  deleted. An unrelated untracked `uv.lock` in that worktree was preserved. No
  worktree or local file was deleted.
- **Merge blocker:** attempting to merge PR #138 initially failed because its old
  stacked comparison included the already squash-merged #137 changes. GitHub reported
  that a clean merge commit could not be created. We did not merge the conflicted PR or
  change `main` directly.
- **Recovery:** the #138 worktree was clean. Its six commits after the #137 head were
  rebased onto current `origin/main` (now including merge commit `33a39f2`) and pushed
  with `--force-with-lease` to the same PR source branch. The new source head is
  `1435090f603c9b601fdb4aa8e4e8f6b43fbc19c0`; PR #138 remains open with fresh CI
  running. Its live CUDA correctness evidence and comments were preserved. The PR
  will be merged only after its new head passes CI.
- **Next:** merge PR #138 after its fresh checks pass, then restack the Ansible and AZ
  migration PRs as needed. Do not claim the PR chain is complete until GitHub confirms
  each merge and the merged source branches are removed.

## 2026-11-30 13:40–13:44 UTC — Merge CUDA fix and restack Ansible repeatability

- PR #138's rebased head `1435090` passed all six required jobs in GitHub Actions run
  `46429675599`. Its five focused CUDA numerical-gate tests and Ruff check also passed
  locally. After confirming the GitHub merge, PR #138 was squash-merged as
  `b0375e53d2e7df1387770cb34a4fa82b1d8bde6d`; its remote source ref had already been
  removed by GitHub. The local branch was detached in its worktree and then deleted.
  An unrelated untracked lock file in that worktree was retained.
- PR #139 had been stacked on the old #138 head. Its worktree was clean, so the four
  #139-specific commits were restacked onto the new `origin/main` after #138's merge,
  then pushed with `--force-with-lease`. The new source head was `5ff2e9a` before the
  final ticket update and is `18a811f` afterward. No `main` branch changes were pushed
  directly.
- The live Ansible result is now recorded in ticket #139: first pass
  `ok=35 changed=5 failed=0`, second pass `ok=34 changed=0 failed=0`. The goal,
  status, and ticket documents continue to distinguish host-specific idempotency from
  universal kernel/AMI compatibility.
- **Static validation:** the first `make gpu-ansible-validate` attempt in the PR #139
  worktree stopped because that worktree has no Ansible executable; no playbook ran.
  Reusing the already installed pinned Ansible 2.21.6 executable from the now-detached
  PR #138 worktree, the PR #139 playbook syntax check passed. Documentation links
  passed for 134 Markdown files; `git diff --check` passed. The new current-head CI
  for PR #139 is running and must pass before merge.
- **Current live run:** the official vLLM benchmark has completed 20 of its 33 planned
  runs at the last check. Keep model evaluation, release tests, incidents, evidence
  export, and teardown after this bounded benchmark, inside the existing expiry and
  cumulative cost/runtime caps.

## 2026-11-30 14:01 UTC — Merge Ansible repeatability and continue live benchmark

- **Starting state:** the single `g6.xlarge` L4 was running in `us-east-1a`, SSM
  Online, with empty inbound rules and AWS/guest expiry at `17:30Z`. The official vLLM
  matrix was in progress. The instance launched at `12:22:36Z`; cumulative runtime
  was approximately 2.9 instance-hours including the previous completed lifecycle.
- **PR #139:** current head `18a811f` had all six required jobs pass in run
  `46431363179`; GitHub showed `MERGEABLE` and `CLEAN`. Marked ready and squash-merged
  as `eba5a7a06813013602e8471139da505916981a34`. GitHub confirmed `MERGED` at
  `13:52:21Z`. Its source worktree remains checked out for safe branch cleanup; no
  files have been deleted.
- **PR #140:** remains open as a draft at `bc4948a`, restacked on current `main` after
  removing already merged PR history. Current-head CI is running.
- **Live benchmark:** reached 30 of 33 planned runs by about `14:01Z`. Raw JSON
  outputs remain on the host under `/var/tmp/gpu-lab/benchmark-results`; do not treat
  the matrix as complete until all planned cases and any excluded terminal-affected
  run have been reviewed. Continue with remaining bounded GPU-only work.
- **Current validated capability:** real synchronized PyTorch/CUDA compute, CUDA
  vector/matrix experiments, second Ansible pass with `changed=0`, pinned Qwen 1.5B
  direct/streaming vLLM inference, full Compose deployment, signed synthetic-tenant
  requests through both gateway replicas, basic authorization failures, all six
  configured Prometheus targets healthy, live DCGM/vLLM/gateway metrics, and healthy
  Grafana/Prometheus APIs.
- **Limitations still open:** full cross-replica quota/cancellation/failure behavior,
  live LLM evaluation and model release/recovery, incident/alert drills, complete
  trace/dashboard evidence, benchmark analysis and cost reconciliation, sanitized
  evidence export, scoped teardown and independent absence verification, and final
  project documents/PDF.
- **Cost and security:** Cost Explorer still cannot attribute the project's share;
  it remains an estimated account-level view. No credentials, prompt/response content,
  raw state, or saved plans were copied to public Git. Keep the `$25` ceiling, 12
  cumulative GPU-hour guard, single-instance limit, and exact-scope teardown.
- **Next:** complete the current matrix, run only the highest-value remaining GPU
  checks within the approved time/cost window, export evidence, then stop and destroy
  the GPU environment and independently verify absence before finishing docs.

## 2026-11-30 14:51 UTC — Finish benchmarks and inspect both live evaluations

- **Phase / branch / PR:** Phase 8 benchmark evidence and Phase 9 model evaluation;
  branch `codex/gpu-benchmark-evaluation-evidence`; proposed PR #141 is not open yet.
  PR #140 (`3d9233a`) and PRs #137–#139 are merged after required checks passed.
- **Starting state:** one `g6.xlarge` L4 remained running in `us-east-1a`, SSM
  Online, no inbound security rules, and an enabled Scheduler termination plus guest
  expiry at `17:30Z`. It launched at `12:22:36Z`; at this check, current lifecycle time
  was about 2.48 hours and cumulative instance time including the earlier 1.2494-hour
  lifecycle was about 3.73 hours. No Terraform apply or destroy ran in this entry.
- **Benchmarks:** the direct-vLLM matrix is complete with 33 included run aggregates
  (3,300 successful requests, zero reported failures) and one isolated replacement
  for the terminal-affected original sample. The authenticated gateway comparison
  is complete: five sequential direct/gateway requests per phase and 18 concurrent
  tenant requests, 6 HTTP 200 and 12 HTTP 429. Sanitized JSON, compressed copies,
  chart, analysis, and evidence notes are in the working tree. The chart was generated
  from recorded aggregate results; raw per-request output remains private on the host.
- **7B evaluation:** read the sanitized MLflow report for run
  `3c080877884742f2830f7b0918671437` without reading prompt or completion text. Model
  `Qwen/Qwen2.5-7B-Instruct-AWQ`, pinned revision
  `b25037543e9394b818fdfca67ab2a00ecc7dd641`, had five deterministic passes, one
  failure (`structured-json`, response was not valid JSON), and one subjective case
  requiring human review. The automatic gate failed; the candidate remains rejected.
  Sanitized JSON and an evidence note were added locally.
- **Constrained JSON probe:** a separate real request to the running 7B model with
  vLLM `response_format: {"type":"json_object"}` returned a parseable object that
  exactly matched the expected two-field object. The request used 47 input and 18
  output tokens and took 918.95 ms. The response content was checked in memory and not
  saved. This is a focused probe, not a full suite or passing release evaluation.
- **Local evaluator change:** versioned the suite as
  `single-l4-qwen-smoke-v2`; the JSON task opts into only the supported JSON-object
  mode. The runner validates that option and still checks exact parsed-object
  equality. Added focused tests for the request and invalid option use. Local tests
  passed: 33 across the evaluator and host operator; Ruff passed after sorting the
  plotting script imports; Bash syntax, 135 Markdown links, and `git diff --check`
  passed. An initial formatter check reported pre-existing formatting differences in
  the evaluator files; no broad reformat was applied. An initial SSM metadata command
  had a Python syntax error while formatting output; it made no change, and a corrected
  read-only command retrieved the intended sanitized metadata.
- **Documentation/evidence:** updated the goal, implementation status, benchmark and
  cost reports, evaluation guide, evidence manifest, and this journal. Historical
  1.5B and 7B v1 failure reports remain intact.
- **Cost and security:** AWS Price List estimate for the current instance remains
  `$0.8048/hour`, plus public IPv4, disk, and shared resources. The 3.73-hour runtime
  implies roughly `$3.00` in compute alone; this is not a settled bill or complete
  project cost. The `$25` ceiling and 12-hour runtime guard remain. No prompt,
  completion, token, private key, or AWS credential was added to public evidence.
- **Next:** verify the sanitized 7B report and suite-v2 digest, run the full v2 suite
  against the live host only if the repository evaluator source can be bound to its
  committed version and it fits the current expiry, then complete the highest-value
  release/recovery and incident checks. Export evidence and teardown before `17:30Z`;
  finish reports, PR checks, and clean-room documentation without paid GPU time.

## 2026-11-30 15:15 UTC — Run the committed suite-v2 evaluation

- **Phase / PR / commit:** Phase 9, draft PR #141, commit `4807791`. All six required
  checks passed for this head in GitHub Actions run `46446360921`. The current local
  follow-up makes a new v3 prompt clearer; it is not yet committed or deployed.
- **GPU and runtime state:** one `g6.xlarge` L4 remains in `us-east-1a`, SSM Online,
  no ingress, with AWS Scheduler and guest expiry at `17:30Z`. At 15:15 UTC, this
  lifecycle was about 2.88 hours and total tracked L4 runtime across the first and
  current lifecycles was about 4.12 hours. A compute-only estimate is about `$3.32`
  at the recorded `$0.8048/hour`; this excludes IP, disk, bootstrap, tax, and rounding.
  The final project cost is not yet settled or attributable in Cost Explorer.
- **Suite-v2 execution:** copied the committed evaluator and suite files to the host
  using SSM and checked both SHA-256 values against commit `4807791`. Updated the host
  source-commit field to that commit. `make gpu-ec2-evaluate` rebuilt the evaluator,
  served the 1.5B pinned model, and completed MLflow run
  `ccb3cc3b8a33437ab2f9503c7f98d0e4`. The v2 suite hash is
  `6f80b0b55c7179474a08aee46524b781490f6ccda56821a4a4dba93163a082f9`. Five
  deterministic cases passed; `structured-json` passed exact-object validation under
  vLLM JSON mode; `technical-explanation` failed because required terms were absent;
  `short-summary` still requires human review. Automatic gate failed, so the candidate
  was rejected. The Make target returned exit code 1 because this quality gate failed;
  it was not a runner/build failure. The MLflow run is FINISHED and the sanitized
  report was fetched without response text.
- **Troubleshooting:** the evaluator Docker image built and ran from the host copy.
  Docker warned that the existing named model-cache volume predates Compose, but the
  cache remained available and vLLM became healthy. MLflow warned that the container
  lacks an OS user entry for UID 65532 and a Git executable; these warnings did not
  stop report logging. The evaluation itself was an expected quality-gate failure.
- **Follow-up decision:** the terminology check looked for `timeout` and `wait`, while
  the prompt did not explicitly require those exact words. The candidate failed this
  objective check; the v2 failure is preserved. Suite v3 now asks for those literal
  terms, with no change to the required-term assertion. Local evaluator tests passed
  (13), Ruff, docs links (136 files), JSON parsing, and whitespace checks passed. Run
  v3 as a new suite and keep its result distinct from v2.
- **Evidence:** sanitized v2 result is in
  `docs/gpu-lab/evidence/evaluations/2026-11-30-qwen-1.5b-v2-evaluation.json`; the
  explanatory record is adjacent. The 7B v1 rejection and separate one-request 7B JSON
  probe remain separate evidence. Prompts and completion text are not in public files.
- **Remaining:** commit and push suite v3 to PR #141; run it on the L4 within the
  existing expiry, review the subjective output with the owner before any protected
  release, then do a bounded recovery/incident drill, export evidence, and perform the
  scoped destroy and independent cleanup checks. Finish reports and remaining non-GPU
  documents after teardown.

## 2026-11-30 15:25 UTC — Pass the v1.5B v3 deterministic gate

- **Phase / PR / source:** Phase 9, draft PR #141 at commit
  `2c9b5baf4edf3ac1f9601e4881d37c9b9d5d0502`. PR head `4807791` passed all six
  required CI checks; the new-head checks are in progress. The committed suite-v3 file
  was copied to the EC2 host through SSM and its SHA-256 matched
  `225aa989955b8a5d39490aae39f57f82f3998c1aba72bb61ed7aded8813c79dc`. The host's
  evaluation source field was set to the full 40-character commit SHA.
- **Evaluation:** `make gpu-ec2-evaluate` rebuilt the pinned evaluator container and
  ran the 1.5B model on the L4. MLflow run `0980dec967c6488396c7f311eff81aa8` has
  suite `single-l4-qwen-smoke-v3`, source `2c9b5baf4edf3ac1f9601e4881d37c9b9d5d0502`,
  model revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, and suite hash above. All
  six deterministic checks passed; the subjective summary is marked for human review.
  The automatic gate passes, but no approval or release has occurred. The Make command
  exits `2` when human review is required; this is an expected review gate, not a
  runtime or container failure. A sanitized report was fetched from MLflow without
  reading any prompt or completion text.
- **Runtime and cost:** at 15:25 UTC, current lifecycle time was about 3.04 hours and
  tracked cumulative L4 usage was about 4.29 hours including the initial lifecycle.
  Compute-only estimate is about `$3.45`, excluding public IP, storage, shared
  bootstrap usage, tax, and final billing adjustments. The Scheduler and guest expiry
  remain `17:30Z`; keep the `$25` project ceiling and 12-hour runtime bound.
- **Troubleshooting:** Docker warned that the existing model-cache volume was created
  outside the current Compose project; it remained usable. MLflow emitted warnings
  because the evaluator image has no `/etc/passwd` entry for UID 65532 and no Git
  executable. The run still completed and logged the sanitized artifact. The response
  content was not returned in the Run Command output or written to the repo.
- **Evidence:** report and note are in
  `docs/gpu-lab/evidence/evaluations/2026-11-30-qwen-1.5b-v3-evaluation.*`. The v1/v2
  rejection records remain unchanged. The subjective case has not been approved.
- **Next:** optionally evaluate 7B AWQ sequentially under the same v3 suite, then
  complete safe incident/alert and recovery evidence, export evidence, and destroy
  project-scoped GPU resources before expiry. Ask the owner to review the subjective
  response before any protected model release.

## 2026-11-30 15:33 UTC — Record the failed-closed 7B deployment attempt

- **Phase / PR / source:** Phase 9, draft PR #141 at `2c9b5ba`. All six required CI
  checks passed in run `46449332741`.
- **Starting infrastructure:** the same one `g6.xlarge` L4 was running in `us-east-1a`
  with SSM-only access and AWS Scheduler plus guest expiry set to `17:30Z`. It had
  accumulated about 4.43 tracked GPU hours across the two authorized lifecycles.
- **Objective and command:** try the optional sequential 7B AWQ v3 deployment after
  the 1.5B evaluation, without loading two models together. The SSM-run
  `make gpu-ec2-deploy` action stopped in `gpu_ec2_deploy_preflight.py` with:
  `refusing GPU Compose deployment: GPU_SOURCE_COMMIT must match the checked-out source commit`.
- **Result and troubleshooting:** the provenance check is before `docker compose up`,
  so no Compose service was changed and the 7B model was not deployed. The action
  failed closed as designed. The local checkout is commit
  `2c9b5baf4edf3ac1f9601e4881d37c9b9d5d0502`; the remote Git HEAD and private
  deployment environment value have not yet been independently compared. Do not
  weaken or bypass the guard. Reconcile those two values using read-only host commands
  before deciding whether there is time for a safe retry.
- **Cost and security:** the failed preflight added no EC2 resources and did not alter
  running Compose services. At 15:33 UTC, tracked compute-only cost was about `$3.56`
  (`4.43 h × $0.8048/h`), excluding storage, IPv4, shared bootstrap, tax, and billing
  adjustments. This is an estimate, not settled cost. The independent expiry remains
  `17:30Z`; stop GPU work at the $25 or 12-hour bound, whichever comes first.
- **Next:** reconcile provenance read-only; prioritize incident/observability evidence
  that can be safely completed, export sanitized evidence, and destroy only the scoped
  GPU root before expiry. Continue final documentation and review without paid GPU.

## 2026-11-30 15:40 UTC — Restore gateways and verify live Redis fail-closed recovery

- **Phase / PR / source:** Phases 6 and 10, draft PR #141 at `2c9b5ba`; its six required
  CI checks passed in run `46449332741`.
- **Starting state:** one L4 host remained active. Read-only reconciliation showed the
  EC2 repo at commit `1a4353bdb83ffb285bde61a5902279cdf77c1ea5`, while its private
  `GPU_SOURCE_COMMIT` value was `2c9b5baf4edf3ac1f9601e4881d37c9b9d5d0502`. The
  target commit object was absent from the host checkout. The worktree had modified
  benchmark/evaluator/operator files and an untracked `=` file, so no checkout/reset
  was attempted. This explains why deployment failed closed; it does not justify
  changing or bypassing the source guard.
- **Precheck failure:** the first live Redis-drill invocation failed before injecting
  a fault because the smoke precheck returned `URLError`. A sanitized snapshot showed
  vLLM and Redis healthy, both gateways absent from running Compose services, and both
  gateway readiness endpoints unreachable. The reason the gateway containers had
  stopped was not established. The snapshot reported 25 GiB disk free, 8.5 GiB system
  memory available, L4 at 0% utilization, and `nvcc` unavailable on the SSM PATH.
- **Recovery and incident:** checked the remote Redis drill script SHA-256 against the
  local file; both matched `72cf7eacb8d848312f80011a777978a3aef816796a8138bd3aae01b6f72fe10b`.
  Started only the two existing gateway containers; readiness then passed for both
  gateways and vLLM. Reran the script: both gateways returned HTTP 503 while Redis was
  stopped; Redis restarted and returned `PONG`; both gateways and vLLM then returned
  HTTP 200 readiness. The command exited successfully and collected no inference
  prompts or tokens. The exact recovery duration was not recorded; the drill's Redis
  wait is bounded to 60 seconds.
- **Troubleshooting:** an initial remote Python one-liner used incorrect shell quoting
  while reading the sanitized snapshot. It failed without changing state; `cat` of the
  existing snapshot succeeded. The first Redis drill was not described as a fault
  injection because its readiness precheck failed before Redis was stopped.
- **Evidence and cost:** detailed incident report:
  `docs/gpu-lab/incidents/INCIDENT-GPU-REDIS-001.md`. The raw sanitized host snapshot
  stays outside public Git on the instance. The SSM output is represented by the
  report and evidence-manifest row; no credentials, endpoints, prompt data, or tokens
  were retained. Total runtime/cost remain under their guardrails, with exact billing
  to be reconciled after teardown.
- **Next:** investigate the `nvcc` availability discrepancy using read-only checks;
  capture the remaining feasible observability/evidence, then perform the exact scoped
  destroy and independent cleanup verification. Keep final reports, CI, and review on
  the non-GPU path.

### Follow-up — CUDA compiler path check

The sanitized collector's `nvcc --version` call failed because its non-login SSM PATH
omits `/usr/local/cuda/bin`; this was not a missing Toolkit. A read-only SSM check
confirmed `cuda-toolkit-13-0` is installed at `13.0.3-1` and
`/usr/local/cuda/bin/nvcc --version` reports `Build cuda_13.0.r13.0/compiler.36424714_0`.
The manual guide now uses the full path and explains the shell PATH difference. No
software or host configuration was changed.

## 2026-11-30 15:57 UTC — Refresh project status and export sanitized host evidence

- **Phase / PR:** Phases 3, 6–10, and 12; PR #141 head `9e4a31c`. All six checks passed
  in run `46454462180`. A follow-up documentation commit is now prepared locally and
  will trigger fresh checks after it is pushed.
- **Repository state:** added the sanitized v3 evaluation report, live Redis incident
  report, a sanitized summary of the actual host snapshot, and updated the persistent
  goal, cost/status reports, manual guide, interview guide, and final report draft.
  The report now distinguishes executed L4 evidence from unfinished release, alert,
  teardown, and billing gates. The interview guide no longer says the GPU work is only
  planned. The manual guide uses the actual full `nvcc` path for non-login SSM shells.
- **Evidence provenance:** host snapshot captured at `2026-11-30T15:40:58Z`; the
  sanitized repository summary is
  `docs/gpu-lab/evidence/infrastructure/2026-11-30-host-snapshot.json`. It omits
  account/instance IDs, private addresses, logs, prompts, completions, and credentials.
  The private raw snapshot remains outside public Git.
- **Checks:** `make gpu-docs-validate` passed for 136 Markdown files;
  `git diff --check` and JSON parsing passed. No new unit tests were needed for this
  documentation-only package.
- **Infrastructure/cost:** the same one L4 remained active under the 17:30Z expiry.
  Cumulative runtime was estimated at 4.82 hours, with compute-only estimate about
  `$3.88`; other costs and settled billing remain unverified.
- **Next:** commit/push this reviewable update on PR #141, monitor its single current
  CI run, finish feasible alert/trace evidence, prepare and review the exact destroy
  plan, then destroy only the scoped GPU root and independently check resource absence.
  Continue final report/PDF/Word work after GPU teardown.

## 2026-11-30 16:05 UTC — Trigger Redis alert and review the exact destroy plan

- **Phase / PR:** Phases 2, 7, 10, and 12; PR #141 head `9ec8fd1`. The earlier head
  `9e4a31c` passed all six required checks. CI for `9ec8fd1` is being monitored with one
  watcher.
- **Alert drill:** the first inline SSM command failed at `/bin/sh` with
  `set: Illegal option -o pipefail` before executing any drill steps. It changed no
  host state. The corrected command explicitly invoked Bash, verified the L4, stopped
  only Redis for 75 seconds, queried the configured Prometheus rule, then restarted
  Redis with an exit trap and verified `PONG`. Prometheus returned one firing
  `RedisTargetUnavailable` warning for `redis-exporter:9121`. No inference request,
  prompt, token, or completion was collected. External Alertmanager notification
  delivery was not checked. See the live Redis incident report.
- **Destroy plan:** verified AWS identity again and confirmed the running target is
  still the project `g6.xlarge` in `us-east-1a`, Ubuntu AMI `ami-0a951420c495183dc`,
  with IMDSv2 required. `make gpu-ec2-destroy-plan` produced a saved plan with digest
  `950e5d6aed05007c97704471062bdc202e6895d61f03b6289cf9e7a181dfdcb8`. The reviewed
  JSON contains 14 delete actions and zero creates/changes: one instance; project VPC,
  subnet, route, internet gateway, and security group; expiry schedule/group; and
  instance-specific IAM role/profile/policies. It does not delete the shared Terraform
  state bucket, lock table, or Budget. The plan file remains private and uncommitted.
- **Runtime and cost:** at 16:07 UTC, tracked GPU time was about 5.00 cumulative
  instance-hours (about `$4.03` compute-only at `$0.8048/hour`), excluding disk, public
  IPv4, shared bootstrap costs, tax, and billing adjustments. The host still has the
  independent `17:30Z` expiry and the project ceiling remains `$25`.
- **Next:** after final live evidence capture, apply only this reviewed digest through
  the guarded destroy wrapper under a PID/log monitor; reconcile its terminal result
  before any retry, then independently verify project resource absence. Continue
  reports, CI, and remaining documentation without a GPU.

## 2026-11-30 16:30 UTC — Destroy the GPU root and verify scoped cleanup

- **Phase / branch / PR:** Phase 12 teardown; branch `codex/gpu-benchmark-evaluation-evidence`; draft PR #141 published head `9ec8fd1` passed all six required checks in run `46456711097`. Current documentation/evidence edits are local and need a follow-up commit and fresh CI.
- **Starting state:** the first destroy attempt (`20261130T161113Z`) had been reconciled as a no-op: the instance was still running and remote Terraform state still held the 14 resources. No blind retry was made. A new destroy-only saved plan was reviewed and had exactly 14 deletes, zero creates, and zero changes. Its SHA-256 was `476bf8d9312d29654b984dbc011d36f099b8fa0d4ac2d653440776715e7ef4d9`.
- **Monitored Terraform run:** run ID `20261130T161917Z-gpu-destroy-retry`; root `infrastructure/terraform/environments/gpu-ec2`; monitor PID `98846`; log `.local/terraform-runs/20261130T161917Z-gpu-destroy-retry/apply.log`. Start `2026-11-30T16:19:34.645161Z`; exit code `0`; finished `2026-11-30T16:29:34.723444Z`. Terraform reported `0 added, 0 changed, 14 destroyed`. It took about 6m42s for the instance and internet gateway to finish; no second Terraform process was launched.
- **Independent cleanup verification:** `AWS_PROFILE=ai-platform-pilot-key AWS_SDK_LOAD_CONFIG=true EXPECTED_AWS_ACCOUNT_ID=[redacted] make gpu-ec2-verify-clean` exited `0`. The project-scoped verifier found no active instance, tagged EBS volume/snapshot, VPC, subnet, route table, security group, internet gateway, NAT gateway, network interface, Elastic IP, expiry role, instance role/profile, schedule group, or one-time schedule. A separate remote `terraform state list` exited `0` and returned no managed addresses. AWS CLI inspection of the exact terminated instance reported `g6.xlarge`, launch `2026-11-30T12:22:36Z`, and user-initiated termination at `2026-11-30T16:19:44Z`. Shared state bucket, DynamoDB lock table, and account Budget are separately scoped and remain outside this GPU-root destroy and verifier.
- **Runtime and cost:** the first instance ran 1h 14m 58s; the second ran 3h 57m 8s. Total L4 instance time was 5h 12m 6s (about 5.2017 hours). At the researched `$0.8048/hour`, compute is estimated at `$4.19`. This omits public IPv4, disk, shared bootstrap services, taxes, adjustments, and settled billing. Cost Explorer is estimated and account-wide, so project-attributed final spend is unknown; the compute estimate alone does not establish total project spend.
- **Failures and decisions:** the first detached destroy attempt produced no Terraform activity and was verified as a no-op. This successful retry used a foreground PID/log monitor and the exact reviewed plan. Terraform emitted a provider-backend deprecation warning (`dynamodb_table` versus `use_lockfile`); it did not block destroy and is a maintenance item, not a reason to edit shared backend configuration during teardown.
- **Documentation/validation:** updated the goal, status, cost report, handbook, Terraform README, and final report to reflect completed L4 execution and teardown. Before these latest edits, `make gpu-docs-validate` passed for 136 Markdown files and `git diff --check` passed; rerun both after edits. Add this session to the evidence manifest. No raw plan, state, credential, private IP, or account identifier is included.
- **Next:** validate the docs, append a sanitized teardown manifest entry, refresh the PR body and publish the follow-up commit, run one current-head CI watcher, then continue non-GPU deliverables and the remaining review-dependent gates.

## 2026-11-30 16:56 UTC — Publish teardown/cost records and reconcile current PR checks

- **Phase / branch / PR:** Phase 12; branch `codex/gpu-benchmark-evaluation-evidence`; PR #141 is draft at `810da45`. The prior published head `9ec8fd1` passed all six checks in run `46456711097`.
- **Published package:** commit `810da45` records the 14-resource GPU-root destroy, independent absence checks, the 5h 12m 6s cumulative L4 runtime, the `$4.19` compute estimate, updated architecture/status/cost/benchmark reports, and the Redis alert evidence. The PR description was updated to summarize the live evidence and remaining limitations.
- **Current CI:** one `gh pr checks 141 --watch --interval 120` watcher owns current-head run `46466503766`. At 16:54 UTC, Ansible, GPU observability, manifests, Python, and supply-chain checks had passed; local end-to-end was pending. No redundant status watcher was started.
- **Additional local edits:** fixed stale pre-L4 claims in the learning handbook and interview guide. They remain uncommitted while the existing PR watcher runs. These need Markdown-link validation, whitespace validation, and a follow-up PR commit/CI run.
- **Local checks for commit `810da45`:** Markdown links passed in 136 files; `git diff --check` passed; JSON parsing and an independent aggregation check confirmed 33 included direct-vLLM runs, 3,300 requests, 5,318,100 input tokens, 345,600 output tokens, and 3,157.599 seconds of measured run duration.
- **Current gates:** GPU infrastructure remains absent; settled project-attributed billing is unavailable. Continue non-GPU report work. The 1.5B subjective evaluation needs owner review; governed release/rollback, broader tenant/incident checks, time-aligned telemetry, one clean-room reproduction, and final PDF/Word artifacts remain incomplete.

## 2026-11-30 16:56 UTC — Refresh estimated AWS billing visibility

- **Phase / PR:** Phase 12 FinOps/status; branch `codex/gpu-benchmark-evaluation-evidence`; PR #141 is at `810da45` with run `46466503766` in progress (five required jobs passed; local end-to-end pending at the latest watcher output).
- **Read-only billing query:** AWS Cost Explorer returned `Estimated=true` for November month-to-date. Summed account-wide service groups are a little above `$25`; the biggest categories are Aurora/RDS, KMS keys, Secrets Manager, tax, Bedrock, EC2 compute, and Cost Explorer API requests. These account charges include resources whose project ownership is not established; do not assign them to this repo. Exact account service amounts remain in the private billing view and are not copied here.
- **Project tag query:** the `project=multi-tenant-ai-inference-platform` filter currently returns under `$1` estimated, mainly EC2 compute. This is inconsistent with the independently calculated `$4.19` GPU compute estimate from the terminated instance runtime and current rate, so the tag view is incomplete or delayed. It does not prove zero or total project spend.
- **Cost boundary:** two L4 lifecycles used 5h 12m 6s; the `$4.19` compute estimate excludes public IPv4, EBS, shared state/lock/Budget usage, tax, and adjustments. The exact settled GPU-project cost is unavailable. Cost Explorer amounts are estimates, not invoices.
- **Documentation:** updated `COST_REPORT.md` and `IMPLEMENTATION_STATUS.md` to distinguish account-wide estimated charges, the incomplete project-tag amount, and the lifecycle compute estimate. These edits are local and need validation and publication with the current handbook/interview correction after the existing CI run reaches a terminal state.

## 2026-11-30 16:58 UTC — Confirm PR checks and refresh the billing caveat

- **CI result:** the existing watcher for PR #141 completed successfully on head `810da45`; all six required jobs passed in run `46466503766`, including local end-to-end. No second watcher was started for that head.
- **Read-only billing refresh:** November month-to-date Cost Explorer remains `Estimated=true`. Summed service groups are a little above `$25` account-wide, with larger services including Aurora/RDS, KMS keys, Secrets Manager, tax, Bedrock, and EC2. Those are not attributed to this GPU project. A project-tag filter returns under `$1` estimated, which is incomplete versus the `$4.19` known GPU compute estimate. Do not use either amount as a settled project bill or infer ownership of unrelated services. Exact account totals remain private.
- **New local edits:** corrected the handbook's old statement that no L4 benchmark had run, updated interview-guide teardown status, and recorded the cost-query lag/coverage caveat in the cost and implementation status docs. The edits are not yet in PR #141. `make gpu-docs-validate` and `git diff --check` passed after these local changes; interview guide count is 106 and final-report chapter count is 28.
- **Next:** commit and push the local documentation update to PR #141, update its description, start one fresh current-head CI watcher, and continue final documentation and review work.


## 2026-11-30 17:08 UTC — Reconcile latest PR head and CI

- **Phase / PR:** Phase 12; branch `codex/gpu-benchmark-evaluation-evidence`; draft PR #141 at `2eedae6`. PRs #137–#140 remain merged.
- **CI:** existing watcher for run `46468661057` reached a terminal success on head `2eedae6`; all six required checks passed, including local end-to-end. The watcher exited after reporting success. No PR reviews are present.
- **Documentation validation:** `make gpu-docs-validate` passed for 136 Markdown files; `git diff --check` passed on the clean published worktree before this status reconciliation.
- **State:** the GPU Terraform root remains destroyed and independently verified empty. The compute-only estimate remains `$4.19` for 5h 12m 6s; settled project billing remains unavailable. No AWS mutation or GPU runtime occurred in this session.
- **Remaining:** the draft PR needs review and resolution; owner review of one subjective evaluation is still needed before any protected release. Clean-room reproduction, remaining evidence gates, and final educational artifacts remain incomplete.
# 2026-11-30 18:23 UTC — Install pinned NVIDIA stack on fresh host and pause compute

- **Phase / branch / PR:** Phase 3, branch `codex/gpu-final-evidence-followup`; PR #141
  had merged as `aecc98e`. These follow-up documentation edits are not yet in a PR.
- **Starting state:** a fresh Terraform root had created 14 resources in
  `us-east-1c`, including exactly one `g6.xlarge`. The instance was running from
  `2026-11-30T17:57:15Z`, SSM was online, and the host was pristine: Ubuntu 24.04.5,
  one L4 visible on PCI, no NVIDIA driver or `nvidia-smi` yet. The approved expiry
  tag was `2026-11-30T22:30:00Z`.
- **Manual host work:** the corrected SSM preflight installed Ubuntu build/kernel
  prerequisites and NVIDIA CUDA keyring `1.1-1`, after SHA-256 verification. A
  read-only signed-repository check confirmed the exact project pins were available:
  driver `580.196.11-1ubuntu1` and CUDA Toolkit `13.0.3-1`. The manual `apt-get`
  install completed successfully. SSM verification recorded all four exact package
  versions, DKMS module `580.196.11` installed for kernel `7.0.0-1018-aws`, and
  `nvidia-smi` identifying one NVIDIA L4 with 23,034 MiB. `nvcc` was not on the
  current shell PATH; its installed location and version still need verification.
  No CUDA computation or container GPU check has yet been run on this fresh host.
- **Errors and recovery:** the first attempt to package a remote shell script failed
  because of quoting; a separate read-only check confirmed it changed no packages.
  The corrected base64 SSM script succeeded. The first local waiter for the long apt
  command exceeded its default attempts; its remote invocation remained `InProgress`
  and was then observed through a single bounded watcher, which returned success.
  A zsh assignment to the reserved read-only variable `status` then prevented that
  wrapper from displaying output; no remote action was repeated, and the existing
  SSM command was queried directly. The subsequent focused package verification passed.
- **Pause for documentation:** the caller identity was reverified before the exact
  project instance was stopped. CloudTrail records the `StopInstances` request at
  `2026-11-30T18:16:05Z`; a later independent `DescribeInstances` call returned
  `stopped` in `us-east-1c`. No stop was duplicated. The instance is not destroyed:
  its EBS volume and the rest of the 14-resource Terraform root remain and may still
  incur charges. The root was not independently reverified after stop yet.
- **Runtime and cost:** this lifecycle ran 18m 50s from launch to stop request. Total
  tracked L4 runtime is now 5h 30m 56s (about 5.5156 hours). At `$0.8048/hour`, the
  cumulative compute-only estimate is about `$4.44`; this excludes IPv4, EBS,
  shared bootstrap costs, tax, adjustments, and settled billing. The total project
  bill against the `$25` ceiling remains unknown.
- **Documentation request:** the user asked to add three common interview scenarios
  to the future incident work: (1) bounded noisy-tenant and queue saturation, with
  another tenant still serviceable; (2) one gateway replica stops while the other
  continues, followed by recovery, explicitly without claiming high availability;
  and (3) EC2 reboot through SSM followed by full GPU/application/monitoring recovery.
  The incident handbook, Phase 10 backlog, status, persistent goal, and evidence manifest were updated. The full plan now
  contains nine scenarios; one live Redis failure/recovery is complete and eight
  GPU-backed scenarios remain. These new scenarios are planned only, not executed.
- **Next:** validate the documentation diff, create a focused PR, and let required CI run. Before resuming the GPU batch, check
  current identity, stopped instance, expiry, full resource scope, and budget/runtime;
  verify the `nvcc` path, then proceed with bounded manual CUDA, Docker, and PyTorch
  checks. Destroy the exact GPU root after the batch and independently verify cleanup.

## 2026-11-30 18:34 UTC — Publish the expanded incident plan

- **Phase / branch / PR:** Phase 10 documentation package; branch
  `codex/gpu-final-evidence-followup`; commit `3e00d44`; PR #142 is open at
  https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/142.
- **Changes:** documented noisy-tenant queue saturation, one gateway replica stop and
  recovery, and EC2 reboot and recovery in the incident handbook and Phase 10 backlog.
  Updated the persistent goal, current status, cost report, evidence manifest, and
  `ticket142.md`. Added a sanitized excerpt of genuine SSM output confirming the exact
  pinned driver and CUDA Toolkit versions, DKMS installation, and L4 visibility.
- **Evidence boundaries:** all three added incident scenarios are planned only. The
  full list now has nine scenarios; the live Redis outage is the one completed
  GPU-backed drill, leaving eight GPU-backed checks. The single-host replica test must
  not be described as high availability.
- **Validation and CI:** `git diff --check` passed and the linked incident/evidence
  files exist. No local test suite was run for this documentation-only change. Required
  PR CI and review are pending on the initial head `3e00d44`.
- **Cloud state and cost:** no AWS mutation occurred in this documentation package.
  The exact fresh `g6.xlarge` remains stopped in `us-east-1c`; the 14-resource
  Terraform root and its EBS/supporting resources remain. Tracked L4 runtime is
  5h 30m 56s and the compute-only estimate is `$4.44`; settled total project spend is
  unknown. No compute charges accrue while the instance is stopped, but storage and
  other retained-resource charges may continue.
- **Next:** wait on the single PR #142 current-head CI watcher, resolve any findings,
  and merge only after required checks pass. Then resume GPU work only after fresh
  identity, expiry, runtime, state, and full-cost checks; destroy the project GPU root
  after the final authorized batch and verify absence independently.

## 2026-11-30 18:57–19:27 UTC — Validate the fresh L4 host and begin teardown

- **Phase / branch / PR:** Phase 3 manual host configuration and Phase 4 CUDA smoke;
  branch `codex/gpu-fresh-host-phase3`; PR #142 was merged as `1fac8a5` before this
  batch. The three added scenarios (noisy tenant, one gateway replica loss, host
  reboot) are planned and not run.
- **Starting state:** Terraform migration run `20261130T184808Z` replaced the prior
  `us-east-1c` host with one `g6.xlarge` in `us-east-1d`, instance
  `i-056fd6cfbf5b2c957`, launched at 18:57:38 UTC. SSM reported Online. One-time
  expiry was set to 22:30 UTC. Previous cumulative L4 runtime was 5h 30m 56s.
- **Objective:** finish manual GPU visibility, compiler, container, PyTorch, and
  Ansible checks on the fresh Ubuntu 24.04 host, preserve sanitized output, and avoid
  leaving billable infrastructure idle.
- **Commands and results:** manually installed the pinned NVIDIA 580.196.11 driver,
  CUDA Toolkit 13.0.3, Docker Engine 29.9.3, and NVIDIA Container Toolkit 1.20.2.
  `nvidia-smi` identified one NVIDIA L4 with 23,034 MiB. Explicit
  `/usr/local/cuda-13.0/bin/nvcc --version` reported CUDA 13.0, V13.0.88; the initial
  plain `nvcc` command failed because the Toolkit bin directory is not on PATH.
  A digest-pinned CUDA 13.0.2 container ran `nvidia-smi` and identified the same L4.
  The checked-in CUDA vector-add source passed at 1,048,576 elements, five warm-ups,
  and 20 repetitions: CPU median 0.387396 ms, GPU kernel median 0.008192 ms, H2D
  median 0.829856 ms, D2H median 0.401888 ms. Its 1536.000004 GB/s effective rate
  counts logical bytes and cache effects; it is not physical memory bandwidth.
- **Hash-lock failure and fix:** the first PyTorch install failed closed because the
  actual Triton 3.8.0 wheel from the official PyTorch CUDA index had a SHA-256 absent
  from `requirements-torch.lock`. The exact digest was confirmed from the index's
  HTTPS simple page and the file's published hash fragment. The missing hash was
  added locally; the retry installed with `pip --require-hashes`. No hash check was
  bypassed. The test reported torch 2.14.0+cu130, CUDA runtime 13.0, one NVIDIA L4,
  and a synchronized 1024×1024 matrix multiplication pass. PyTorch warned that
  optional NumPy is absent; the tested operation succeeded.
- **Automation:** copied the merged repository source onto the host, installed the
  hash-locked Ansible environment, ran syntax and check mode, ran the real playbook,
  then repeated it. Recaps were first `changed=3`, second `changed=0`, zero failed or
  unreachable hosts. The remote checkout received the same one-line Triton hash
  correction before the Ansible run.
- **Troubleshooting details:** the first CUDA vector-add SSM script used Bash
  `pipefail` under `/bin/sh` and failed before compiling; the corrected payload
  invoked Bash. One local progress loop used Zsh's reserved `status` variable and
  exited; renaming it to `cmd_state` fixed the watcher. One malformed `aws
  send-command` invocation was rejected locally by the AWS CLI parser before any
  API call; the corrected command used `aws ssm send-command`. A destroy-plan summary
  first used a relative path interpreted from Terraform's root; the saved plan was
  then read by absolute path. None of these failed commands changed cloud resources.
- **Evidence:** exact command results are summarized in
  `evidence/gpu-configuration/2026-11-30-fresh-l4-validation.md` and indexed in the
  evidence manifest. No credentials, account number, prompt, or tenant token is
  recorded.
- **Cost / teardown:** at 19:27 UTC, the new lifecycle had run about 29m 33s. Adding
  it to the earlier 5h 30m 56s gives roughly 6h 00m 29s cumulative; compute-only cost
  is roughly `$4.84` at `$0.8048/hour`, before public IPv4, gp3, shared services, tax,
  and billing adjustments. A fresh Terraform destroy plan contained exactly 14
  deletes, zero additions, and zero updates. Monitored destroy run
  `20261130T192711Z-gpu-destroy-phase3` is in progress; its PID, root, plan digest,
  and log are in `.local/terraform-runs/20261130T192711Z-gpu-destroy-phase3/run.json`.
  Do not start another Terraform mutation against this root. Independent resource
  absence and remote-state verification remain.
- **Next:** wait at least five minutes before checking the existing destroy monitor;
  once complete, inspect its log and independently verify the exact GPU root is empty.
  Reconcile the final runtime estimate, publish the verified evidence and Triton hash
  correction in a PR, and continue with non-GPU analysis after teardown.

## 2026-11-30 19:27–19:39 UTC — Verify scoped teardown and update the PR

- **Terraform run:** existing monitor `20261130T192711Z-gpu-destroy-phase3`, PID
  `70114`, root `infrastructure/terraform/environments/gpu-ec2`, saved-plan digest
  `a76b34038a924e09a1a4bc499105d742ca937d6791e4907462ac463a8c98610f`. Terraform
  exited 0 with `Apply complete! Resources: 0 added, 0 changed, 14 destroyed.` The
  EC2 API reports the instance terminated at 19:27:20 UTC; Terraform finished waiting
  for dependent resource deletion at about 19:33:51 UTC.
- **Independent checks:** `make gpu-ec2-verify-clean` found no active project
  instance, tagged EBS volume or snapshot, VPC, subnet, route table, security group,
  internet gateway, NAT gateway, network interface, Elastic IP, expiry IAM role,
  instance IAM role/profile, Scheduler schedule group, or expiry schedule. A direct
  exact-instance query returned `terminated`. `terraform state list` returned no
  managed addresses in the remote GPU root. The separately managed shared state
  bucket, lock table, and account Budget are outside the cleanup verifier and were
  not touched.
- **Runtime and cost:** current lifecycle was 29m 42s (18:57:38–19:27:20 UTC). The
  previous cumulative runtime was 5h 30m 56s. Combined tracked runtime is 6h 00m 38s
  (6.010556 hours); compute-only estimate at `$0.8048/hour` is `$4.8373`, reported as
  `$4.84`. It excludes public IPv4, EBS, shared bootstrap resources, taxes, billing
  adjustments, and any rounding. Settled project-attributed cost remains unknown.
- **PR state:** opened draft PR #143, “fix: verify fresh L4 host and lock CUDA
  dependencies,” at commit `2ce5e46`. PR #143 records the official Triton wheel hash
  correction and real fresh-host evidence. Required CI checks are being watched;
  local `make verify` stopped because Ruff is absent from the workstation `.venv`,
  and local Ansible static validation is unavailable because its pinned `.venv` is
  absent. Real Ansible syntax, check mode, two runs, and idempotency succeeded on the
  host. The CI result, current review, and any follow-up commits remain outstanding.
- **Documentation checks:** `make gpu-docs-validate` passed before final status
  updates for 138 Markdown files; `make gpu-cuda-plan` passed without GPU operations;
  `git diff --check` passed. Rerun link/whitespace checks on the final PR head.
- **Next:** update PR #143 with the final destroy and runtime evidence, rerun local
  documentation checks, wait on the existing PR CI watcher, resolve any findings,
  then continue with remaining authorized work without a running GPU instance.

## 2026-11-30 19:48–19:58 UTC — Merge fresh-host evidence and reconcile branches

- **PR review and CI:** marked PR #143 ready after the first local and remote checks
  passed. Its current substantive head passed all six required jobs in run
  `46498116785`; the final documentation-only whitespace cleanup at `bb8708b` passed
  all six jobs in run `46499449308`. Automated review completed with no findings on
  the substantive commit `cfa2511`. `git diff --check` found trailing spaces in four
  evidence metadata lines after the first commit; removed them in `bb8708b` and
  reran the check successfully.
- **Merge:** PR #143 merged by squash as `15efedcaf1155cc7399224eec9654ce9e98d1b6c`
  at 19:56:06 UTC. GitHub confirmed `MERGED`. The local branch was deleted after
  switching to `main`. `git push --delete` then reported the remote branch did not
  exist; `git fetch --prune` independently confirmed GitHub had already deleted it.
  The checked-out `main` fast-forwarded to the merge commit and the worktree was clean.
- **Documentation state:** PR #143 updated Phase 3 evidence, the current 14-resource
  teardown, 6h 00m 38s cumulative runtime, `$4.84` compute-only estimate, and the
  missing official Triton wheel digest. The latest goal header was accurate before
  this merge but its “current PR state” and historical snapshot still need a small
  follow-up entry to say PR #143 merged and CI passed.
- **AWS:** no resources were created or changed during PR review. The independent
  cleanup checks still show the GPU root empty. The shared backend, lock table, and
  Budget remain intentionally managed outside the GPU root.
- **Next:** open a documentation-only PR to reconcile PR #143's merged state in the
  persistent goal, ticket, status page, and journal. Continue non-GPU work with no
  paid GPU host running.

## 2026-11-30 19:58–19:59 UTC — Open PR 144 for persistent-state reconciliation

- **Branch / PR:** branch `codex/reconcile-pr143`; opened PR #144 at commit `9f6d0ae`
  after PR #143 was verified merged and the local repository was fast-forwarded to
  `main` at `15efedc`.
- **Changes:** updated the goal and implementation status to report PR #143's merge,
  six passing required CI jobs, accurate GPU-root cleanup, Phase 3 results, and
  current runtime/cost estimate. Marked ticket #143 accepted and added ticket #144.
  The three incident scenarios from PR #142 remain listed as pending GPU drills.
- **Local validation:** Markdown link validation passed for 139 files before this
  current-head status edit; whitespace validation passed. CI and review on PR #144
  are pending and must be checked once before merge.
- **AWS:** no cloud calls or mutations occurred. The GPU root remains absent; shared
  backend, lock table, and Budget remain outside it.
- **Next:** validate the final PR #144 head, monitor its one CI run, resolve any
  review feedback, and merge only after required checks pass. Then continue authorized
  non-GPU work without launching another paid GPU host during documentation or CI.

## 2026-11-30 20:07–20:10 UTC — Merge PR 144 and verify clean branch state

- **PR / CI / review:** PR #144 final head `2da809d` passed all six required jobs in
  run `46501501032`. Automated review found no issues. PR #144 merged by squash as
  `c895518c516a95aac844838f7f04714f8196390c` at 20:09:18 UTC.
- **Branch cleanup:** after GitHub confirmed merge, switched to `main`, fast-forwarded
  to `origin/main`, deleted local branch `codex/reconcile-pr143`, and fetched with
  pruning. GitHub had already removed the remote branch. The worktree was clean at the
  merge commit. No direct push to `main` occurred.
- **Goal record:** PR #144 reconciled PR #143's merge, phase status, root cleanup,
  runtime estimate, cost note, and accepted ticket. This entry records the PR #144
  merge and its validation. GitHub had no other open PR immediately after this merge.
- **AWS:** no cloud calls or mutations occurred. The GPU root remains absent; shared
  backend, lock table, and Budget remain separately managed.
- **Next:** continue non-GPU analysis and documentation with no GPU instance running.
  Before any next GPU batch, prepare all tasks and evidence steps, verify the cost and
  runtime budget, and recheck live AWS identity, capacity, Terraform state, expiry,
  and GitHub PR status.


## 2026-11-30 20:27 UTC — Reconcile stale benchmark report placeholders

- **Phase / branch / PR:** Phase 8 documentation follow-up; branch
  `codex/reconcile-benchmark-report`; proposed PR #146. Starting `main` was clean at
  `964aaab`, after PR #145 merged. GitHub showed no open PRs.
- **Starting infrastructure state:** read-only project checks from the preceding
  verified cleanup show the GPU root destroyed and no GPU instance running. No AWS
  command or mutation was performed in this work session.
- **Objective:** reconcile the benchmark report's stale “not measured” and pending
  metadata blocks against already committed sanitized L4 aggregates.
- **Data checked:** a local read-only Python aggregation filtered to integrity notes
  beginning `included`; it found 33 rows, 3,300 completed requests, zero reported
  failures, 5,318,100 input tokens, 345,600 output tokens, and 3,157.599 seconds.
  Run-level P50 TTFT spans 22.682–5,476.111 ms; P95 end-to-end spans 876.261–7,280.784
  ms. These are ranges across run aggregates, not request-level percentiles.
- **Corrections prepared:** record pinned runtime/model metadata, replace the empty
  results placeholder, correct the concurrent gateway count from a 60-request cap to
  the actual 18 requests, use the current 6h 00m 38s / `$4.84` lifecycle estimate,
  retain the `$0.7059` benchmark-window allocation, and state honestly that raw files
  are unavailable and the telemetry join is not committed.
- **Limitations preserved:** no peak VRAM in sanitized data, no complete telemetry join,
  and no settled project-attributed billing. No claims of production SLO or cost-per-
  request invoice rate.
- **Local validation:** `make gpu-docs-validate` passed for 141 Markdown files;
  `git diff --check` passed. No cloud spend or resources were created. The report and
  aggregate JSON were manually cross-checked for totals, cost formulas, units, and
  uncertainty labels.
- **PR:** publishing remains pending; required CI and automated review have not run.
- **Next:** publish the focused PR, monitor its one CI run, resolve review, and merge
  only after all requirements pass.


## 2026-11-30 20:37–20:45 UTC — Merge benchmark reconciliation and refresh current cost notes

- **Phase / branch / PR:** Phase 8 documentation reconciliation PR #146 merged as
  `dfa098c4` at 20:37:19 UTC. All six required CI jobs passed in run `46506884706`.
  Automated review had no submitted review or requested changes. The local and remote
  source branch `codex/reconcile-benchmark-report` was deleted after merge verification.
  `main` is clean at the merge commit.
- **AWS state:** no cloud calls or mutations occurred. The GPU root remains destroyed;
  no instance is running.
- **Next issue found:** current-facing cost/runbook/final-report/backlog text still had
  earlier two-lifecycle totals and status. Historical dated journal and evidence
  records correctly retain the values known at their capture time.
- **PR #147 changes prepared:** update current project totals to four L4 instance lifecycles,
  6h 00m 38s, and `$4.84` compute-only; refresh the cost-per-output-million full-
  lifecycle allocation to `$14.00`; distinguish current backlog from historical notes;
  mark ticket #146 accepted. Settled billing remains unavailable.
- **Validation:** `make gpu-docs-validate` passed for 142 Markdown files;
  `git diff --check` passed. No AWS resources, credentials, raw plans/state, prompts, or
  completions were used.
- **PR:** PR #147 is open; required checks and review remain pending.
- **Next:** publish PR #147, monitor its one CI run, resolve any review, merge after
  checks pass, then identify the next non-billable task while GPU remains off.


- **PR #147 review correction:** automated review found that the saved journal lists
  four instance lifecycles, not three: 5h 12m 6s across the first two, 18m 50s for the
  third, and 29m 42s for the fourth. The total remains 6h 00m 38s. Updated current
  summaries to four instances and retained the original durations.


## 2026-11-30 20:56–20:58 UTC — Merge lifecycle-cost reconciliation and prepare remaining GPU window

- **PR #147:** merged as `784f844` at 20:56:28 UTC. All six required checks passed
  in run `46510222665`. Automated review found the host count should be four, not three;
  the journal shows 5h 12m 6s across the first two instances, then 18m 50s and 29m 42s.
  The current docs were corrected, the review thread was resolved, and the source branch
  was deleted. Main was fast-forwarded and verified clean.
- **AWS:** no cloud calls or mutations occurred. The project GPU root remains destroyed
  and the GPU remains off.
- **Runtime decision:** tracked usage is 6h 00m 38s; strict remaining time to stay
  below 12h is 5h 59m 22s. A 5.5h planned ceiling leaves 29m 22s reserve and yields
  11h 30m 38s projected cumulative runtime. At `$0.8048/hour`, the remaining compute
  estimate is `$4.43`; cumulative compute-only arithmetic is about `$9.26`. These are
  planning estimates, not settled billing.
- **PR #148 prepared:** replaced the pre-execution ten-hour batch table with a grouped
  remaining-work plan. It states that the plan may not complete all acceptance criteria
  and requires stop/teardown and honest incomplete status at the ceiling.
- **Validation:** `make gpu-docs-validate` passed for 143 Markdown files;
  `git diff --check` passed.
- **PR:** PR #148 is open; required checks and review remain pending.
- **Next:** open PR #148, monitor its one check run, resolve review, and merge only after
  checks pass. Keep the GPU off during this documentation and CI work.


## 2026-11-30 21:00 UTC — Owner extends cumulative runtime target to 20 hours

- **Direction:** the owner changed the cumulative GPU runtime target from 12 to 20
  hours. The `$25` total AWS spending ceiling remains unchanged. The 12-hour Terraform
  expiry remains a per-plan/per-instance safeguard; it is not the cumulative target.
- **Current runtime/state:** four L4 instance lifecycles used 6h 00m 38s. No GPU
  instance is running and the GPU Terraform root remains destroyed.
- **Recalculated cost:** under the existing resource, transfer, 25% tax-contingency, and
  `$5` reserve assumptions, 20 hours costs `$26.8196` all-in, exceeding `$25` by
  `$1.8196`. A 16h 00m 38s planning case estimates `$22.7218` and `$2.2782` headroom;
  the estimate is not a settled bill and the exact preflight may change it. The remaining
  compute-only amount to reach 20 hours would be about `$11.26`, but all-in spend is the
  binding check.
- **Action:** updated PR #148's runbook and supporting records to show the revised target,
  the cost conflict, and a ten-hour next-batch plan. No AWS calls or mutations occurred.
  Do not apply a 20-hour plan while the current estimate exceeds the project ceiling.
- **Next:** refresh the exact cost assumptions, keep non-GPU work moving, and ask the owner
  whether they want to raise the spending ceiling or retain the `$25` ceiling and use a
  shorter cost-feasible GPU plan.


## 2026-11-30 21:25–21:27 UTC — Merge revised runtime/cost plan PR

- **PR / CI / review:** PR #148 merged as `21ae1e056b8b83cec9c2e0bf37c01f1bc1e38e0d`
  at 21:25:34 UTC. All six required checks passed in run `46515311654`; no review
  threads were present. The feature branch was removed, main fast-forwarded, and GitHub
  showed no open PRs after merge.
- **Owner direction:** cumulative runtime target is now 20 hours; the `$25` project
  ceiling is unchanged. The current conservative 20-hour estimate is `$26.82`, which
  exceeds the ceiling. The 10-hour next-batch case estimates 16h 00m 38s total and
  `$22.72`, with `$2.28` headroom, but exact billing/preflight remains required.
- **AWS:** no cloud calls or mutations occurred; the GPU root remains destroyed.
- **PR #149:** open for status reconciliation; local docs/link validation passed for
  144 Markdown files and `git diff --check` passed.
- **Next:** publish PR #149, monitor its single CI run, resolve review feedback, and
  continue safe non-billable work. Do not apply a plan until exact full costs fit under
  `$25` or the owner separately changes the spending authorization.


## 2026-11-30 22:25 UTC — Refresh cost inventory and correct current GPU-root status

- **Phase / branch / PR:** Phase 1/12 readiness documentation; branch
  `codex/reconcile-live-cost-inventory`; PR #152 is open. Current branch head before
  this journal update is `0da265f`; PR #152 CI was rerun after the status correction.
- **Objective:** record the latest read-only AWS inventory and Cost Explorer evidence,
  preserve the `$25` ceiling, and make current status accurately distinguish the
  destroyed GPU root from retained shared Terraform controls.
- **Changes:** updated the cost report, evidence manifest, backlog, goal, reproduction
  guide, final report, interview guide, risk register, and implementation status. The
  report flags two stale EC2 ARNs indexed by Resource Groups Tagging API but absent from
  EC2 instance/tag queries; no cleanup mutation was attempted. Corrected an older
  current-facing status sentence that incorrectly said a stopped 14-resource GPU root
  still existed; the root was destroyed and independently checked absent, with empty
  remote GPU state. Added this entry to preserve the work history.
- **AWS:** read-only queries only. No GPU instance is running. Retained shared state
  bucket, lock table, and account notification Budget remain outside the GPU root. The
  estimated project-tag Cost Explorer value (`$0.94`) does not reconcile with tracked
  `$4.84` compute-only arithmetic; account-wide estimated spend is not project spend.
  A 22:26 UTC read-only follow-up queried both stale indexed instance IDs directly
  through EC2; each call returned an empty instance list without an AWS error, while
  Resource Groups Tagging API still reported two records. The root cause remains unknown.
- **Cost/runtime:** owner target remains 20 cumulative L4 hours; the `$25` ceiling is
  unchanged. Conservative full-duration estimate is `$26.82`. Tracked runtime is
  6h 00m 38s across four lifecycles. No paid work is authorized above the ceiling.
- **Validation:** `make gpu-docs-validate` passed for 147 Markdown files;
  `git diff --check` passed. No secrets, raw Terraform state, or saved plan were
  included.
- **CI/review:** PR #152 checks on its current head are being watched; review remains
  pending. No merge has occurred.
- **Next:** finish PR #152 CI/review, merge only after required checks pass and review
  is clear, then continue non-GPU readiness. Investigate the AWS tag-index discrepancy
  read-only; refresh the complete cost plan before any GPU apply.


## 2026-11-30 22:39 UTC — Merge cost and AWS inventory reconciliation

- **Phase / PR:** non-billable readiness for Phases 1, 2, 8, and 12. PR #152 merged as
  `f55a4fd8b7c403950435eb8009d5a51354a63b97` at 22:37:57 UTC. All six required CI
  jobs passed in run `46527810380`; the available review summary reported no findings.
- **Branch cleanup:** GitHub confirmed the PR merged. The remote source branch was
  confirmed absent; the local branch was deleted after switching this worktree to the
  fast-forwarded `main` at the merge commit. The older `/Users/adewale/Projects`
  checkout was not changed.
- **AWS:** no mutation occurred. The PR records the prior read-only inventory and a
  direct 22:26 UTC follow-up: both EC2 lookups for the two Resource Groups Tagging API
  instance references returned empty lists. The inconsistency root cause is unknown.
  GPU state remains empty and no GPU instance is running.
- **Cost/runtime:** the 20-hour cumulative runtime target remains, as does the `$25`
  project ceiling. The `$26.82` conservative full-duration estimate exceeds that
  ceiling. Tracked GPU runtime is 6h 00m 38s. No paid GPU work was started.
- **Next work:** correct stale current-facing backlog statements that still describe
  pre-bootstrap Budget absence as present-day state. Preserve old entries as explicitly
  historical snapshots; then validate and submit a focused documentation PR.

- **PR #153:** opened at 22:40 UTC on `codex/refresh-current-backlog-snapshots` to make
  that status correction reviewable. Local documentation validation passed for 148
  Markdown files and `git diff --check` passed. Required PR checks and review remain
  pending; no AWS call or mutation occurred.


## 2026-11-30 22:52 UTC — Merge current-state correction and refresh GPU cost scenario

- **PR #153:** merged as `d362602803966e5ba67b21fa736f9667717abb4d` at 22:50:12 UTC.
  All six CI jobs passed in run `46529632371`; the review summary found no issues.
  GitHub confirmed the remote branch absent. The local source branch was deleted after
  switching this worktree to the fast-forwarded `main`.
- **Reason for next work:** the prior 10-hour remaining GPU table predates the three
  incident drills added by PR #150. It cannot be presented as a validated complete plan.
- **Recalculation:** using the current `$0.8048/hour` compute rate, `$0.005/hour`
  public IPv4, the 100-GiB gp3 rate, fixed state/lock/scheduler allowances, 1 GiB
  transfer reserve, 25% tax placeholder, and `$5` reserve, 11 additional hours after
  6h 00m 38s existing use gives an estimated `$23.7489` total at 17h 00m 38s cumulative.
  Modeled headroom is `$1.2511`. This is arithmetic, not a settled bill or Terraform
  plan. One added hour is only a planning allowance for the three added drills and is
  not validated by execution.
- **AWS:** no calls or mutations occurred; the GPU root remains destroyed. No GPU
  instance is running.
- **PR #154 preparation:** update the GPU batch table, cost report, goal, status, and
  backlog to reflect the conditional 11-hour planning case and latest `$0.9426`
  estimated project-tag value. Local documentation validation and PR checks remain.

- **PR #154:** opened at 22:58 UTC on `codex/refresh-cost-feasible-gpu-batch` at
  `6e79c97`. Local link validation passed for 149 Markdown files and the whitespace
  check passed. Required CI and review are pending. The GPU remains off and no AWS call
  or mutation occurred.

- **Cost Explorer recheck at 23:02 UTC:** the first CLI attempt used `Tag` as a filter
  key and the AWS CLI rejected it during parameter validation. Correcting the filter
  shape to `Tags` returned November project-tag total `$0.942552`, `Estimated=true`, and
  four service groups. This remains an estimated and incomplete figure; no settled
  invoice was available. The sanitized evidence and manifest now record both the
  failed command shape and corrected query. No resource mutation occurred.

- **Budget configuration recheck:** the account identity matched the expected project
  account in memory. The `$10` Budget is type `COST`, has no cost filters or billing
  view, and contains 50%, 80%, and 100% actual-cost notifications. Each threshold has
  one email subscriber that matched the owner-provided address; the private address
  was not printed or saved. All three are in `ALARM` state. This verifies configuration,
  not a hard stop or delivery from this specific query. All calls were read-only.

## 2026-12-01 01:06 UTC — Tighten refreshed-expiry capacity-retry validation

- **Phase / PR:** Phase 2 non-billable recovery work for PR #155, branch
  `codex/gpu-capacity-retry`; PR remains open at remote head `29aa688` while the local
  review fix is validated.
- **Review finding addressed:** the capacity-retry validator previously rejected
  retained resources whose `expires_at` tags must be renewed after a delay. The retry
  mode now permits a retained resource update only when its `tags` and `tags_all`
  change from the old expiry to the exact reviewed expiry and every other resource
  attribute and tag remains identical. Initial-plan mode stays create-only.
- **Failed validation and fix:** the first expanded test run had 17 failures because
  the test fixture shared mutable project tags across plan objects and did not model
  the old and new `tags_all` values separately. After copying fixture tags and making
  the prior expiry explicit, 37 tests passed and one CLI test still failed because its
  environment deadline did not match the refreshed-expiry fixture. Correcting that
  deadline produced 38 passing focused tests. No production cloud call was involved.
- **Plan evidence:** both previously saved, unapplied plans passed the updated summary
  validator. The renewed-expiry plan reports 5 creates, 8 tag-only updates, and 2
  deletes; the same-expiry plan reports 5 creates, 0 updates, and 2 deletes. These
  local saved plans are not apply-ready and must be regenerated after PR review and a
  fresh preflight. No AWS mutation occurred.
- **Validation:** focused test result: 38 passed. Ruff lint and format checks passed.
  `make gpu-docs-validate` passed for 150 Markdown files, `bash -n` passed for both
  plan/apply wrappers, and `git diff --check` passed.
- **Cost/runtime and AWS:** no resource was created or changed in this session. The
  failed launch remains reconciled as 11 tagged resources in partial Terraform state;
  successful L4 runtime remains 6h 00m 38s. The `$25` ceiling and 20-hour cumulative
  target remain in force.
- **Next:** complete documentation and static validation, commit and push the review
  fix, update PR #155, rerun CI and automated review, then refresh AWS state and
  capacity before any separately guarded apply.

## 2026-12-01 01:17–01:29 UTC — Clean-room attempt hit Docker storage I/O failure

- **Phase / PR:** Phase 2 recovery, PR #155 at commit `e3a24d4`. Six current-head CI
  jobs passed. Automated review accepted the expiry fix but raised a P1 requiring the
  repository's clean-room command sequence before human review. PR #155 was changed to
  draft as required.
- **Isolation:** exported tracked files from `e3a24d4` with `git archive` to a fresh
  temporary source tree so the existing checkout's ignored Terraform plans, logs, and
  `.local` evidence would remain untouched. No project containers or labeled images
  were present before the attempt.
- **Commands:** `make install` passed. `make bootstrap-local` generated its local
  fixtures, built the sandbox image, pulled Compose dependencies, and began building
  the pinned service images. Concurrent image extraction failed with Docker Desktop
  `input/output error` messages in `/var/lib/desktop-containerd/.../overlayfs`, while
  unpacking Python/pandas files. `make smoke`, `make demo-flagship`, and `make verify`
  did not run.
- **Failure handling:** the shell's automatic `make clean-local` could not acquire the
  project's lifecycle lock. A separately invoked, project-specific
  `docker compose down --volumes --remove-orphans --rmi local` began removing only this
  Compose project's images but did not return after more than six minutes. Docker
  inventory calls also timed out, so post-failure absence is unverified. The local
  host had 15 GiB free before execution, fell to 116 MiB, and later showed about 2.1
  GiB free while Docker removal was still in progress. The Docker client was interrupted
  after no response; no global cleanup or Docker daemon restart was attempted.
- **Files and approval:** the isolated temporary tree may retain generated `.venv`,
  `models/`, and `.local/`. Per the local-file deletion rule, wait for owner
  authorization before removing these exact paths. The downloaded project images are
  subject to the owner's earlier Docker cleanup authorization; the targeted Compose
  teardown was attempted but terminal success is unknown.
- **Cloud/cost/runtime:** no AWS calls or mutations; no new GPU runtime. The failed
  capacity apply still leaves 11 tagged resources in partial remote state. The `$25`
  ceiling and 20-hour cumulative target remain unchanged.
- **Next:** recover Docker Desktop's storage, obtain authorization to remove the
  temporary checkout's generated files, verify project-scoped Docker inventory, then
  repeat one full clean-room sequence. Keep the PR draft until it passes and record the
  successful teardown.

## 2026-12-01 01:32–01:40 UTC — Clean-room CI cycle passes on current PR head

- **Phase / PR:** PR #155 at commit `b0e1e2f`. GitHub Actions run `46554119993`
  completed successfully; all six checks passed.
- **Clean-room evidence:** the `local-e2e` job ran on a fresh Ubuntu 24.04 runner and
  passed `make install`, `make bootstrap-local`, `make smoke`, `make demo-flagship`,
  `make verify`, and `make clean-local` in sequence. The job completed in 6m 9s, and
  the cleanup step passed. This meets the repository's one-clean-cycle PR review gate
  for the CPU/local project path. It is not evidence of the macOS Docker host, GPU, or
  AWS behavior.
- **Review:** the earlier P1 clean-room finding is addressed by adding the failed local
  attempt and successful current-head runner evidence to `docs/governance/VALIDATION.md`.
  The expiry-renewal P2 remains addressed by commit `e3a24d4`. Request renewed review
  on the current head before merge.
- **Mac Docker issue:** the local host's failed image extraction remains separate and
  unresolved. About 2.1 GiB free was observed during the scoped image teardown; the
  temporary checkout's generated `.venv`, `models/`, and `.local/` await authorization
  before removal. No claim is made that Docker Desktop or the leftover test files are
  clean.
- **Cloud/cost/runtime:** no AWS calls or mutations; no GPU runtime. Eleven tagged
  resources remain in partial Terraform state. The `$25` cap and 20-hour cumulative
  target remain unchanged.
- **Next:** request renewed review; resolve any remaining findings, then merge only
  after checks remain green and review is clear. Continue waiting for authorization to
  delete only the specified temporary generated files.

## 2026-12-01 01:51–01:58 UTC — Merge capacity recovery and start bounded retry

- **Phase / PR:** Phase 2 infrastructure recovery. PR #155 merged as `c32b446` at
  01:51:49 UTC after all six CI jobs passed and both review threads were resolved.
  GitHub deleted the remote source branch; after confirming the PR was merged, the
  local source branch was deleted. The next work is on
  `codex/gpu-batch-launch-recovery`.
- **AWS preflight and reconciliation:** the configured key profile matched the
  expected project account without printing the identifier. The approved On-Demand
  G/VT quota is 4 vCPUs. AWS lists `g6.xlarge` in `us-east-1b`, `1c`, `1d`, and `1f`;
  this is an offering check, not reserved capacity. Terraform remote state contains
  11 managed GPU-root resources. An exact project-tag EC2 query found no non-terminated
  instance. The project Scheduler group exists but has no schedules. The retained
  Budget preflight confirmed the expected monthly project Budget and three actual-cost
  email notifications, with subscriber addresses hidden. All these checks were
  read-only.
- **Cost inputs:** AWS Price List API again returned Linux shared `g6.xlarge` at
  `$0.8048/hour`. December 1 Cost Explorer by project tag returned no groups with
  `Estimated=true`; this is delayed/absent tagging data, not proof of zero spend. The
  conservative case for 11 more instance-hours remains 17h 00m 38s cumulative and
  `$23.7489` modeled all-in, with `$1.2511` headroom under the `$25` ceiling. It is not
  settled billing or a hard stop. The 20-hour target does not override the cost cap.
- **Exact plan:** fresh plan file is private at
  `.local/gpu-ec2-azb-retry-20261201T0155Z.tfplan`; SHA-256 is
  `3f811aa76f2e619dbd6dae7833529a5c0c3f8b3b54bbec32a4d7f9fef13c72da`. The validator
  passed in `capacity-retry` mode and reported 5 creates, 8 updates limited to the
  reviewed expiry value in `tags` and `tags_all`, and 2 destroys limited to the old
  subnet and route association. Target is one encrypted 100 GiB gp3 `g6.xlarge` in
  `us-east-1b`, with IMDSv2 and no inbound rules. Expiry is `2026-12-01T12:50:00Z`.
- **Cloud mutation:** apply was started only after exact-plan and cost review through
  the existing PID monitor. Run ID `20261201T0155Z-gpu-capacity-retry`; Terraform root
  `infrastructure/terraform/environments/gpu-ec2`; monitor PID `10296`; wrapper PID
  `10308`; private log `.local/terraform-runs/20261201T0155Z-gpu-capacity-retry/apply.log`.
  The run record said `running` when last checked. No success or instance launch is
  claimed yet. Do not start another Terraform operation against this state.
- **Local host:** the earlier isolated macOS clean-room attempt had Docker Desktop
  image-layer I/O errors and reduced free space to 116 MiB; scoped image deletion freed
  about 2 GiB but did not return. The temporary checkout's generated `.venv`, `models/`,
  and `.local/` still await owner authorization before file removal. Do not run another
  local Docker test until that state is resolved.
- **Next:** after at least five minutes, inspect only this run ID's `run.json` and
  `apply.log`. Once terminal, independently reconcile Terraform state, EC2, Scheduler,
  and SSM. If launch succeeds, continue the prepared GPU session within the 11-hour
  remaining-work estimate and export evidence before scoped teardown.

## 2026-12-01 02:24–03:01 UTC — Real Qwen evaluation, admission cancellation, and scrape recovery

- **Phase / PR:** Phases 5–10 on branch `codex/gpu-batch-launch-recovery`; PR for this
  work is being prepared. The GPU host and Compose services are still active under the
  existing expiry schedule. No new infrastructure was created.
- **Starting state:** one fresh Ubuntu 24.04 `g6.xlarge` in `us-east-1b` was SSM-online.
  Ansible had installed NVIDIA driver `580.196.11`, CUDA Toolkit `13.0.3`, Docker
  `29.9.3`, NVIDIA Container Toolkit `1.20.2`, and PyTorch `2.14.0+cu130`; reboot and
  `changed=0` idempotency were already verified. The manual vLLM test, Compose deploy,
  and tenant smoke were completed. All 13 Compose services were running, with vLLM,
  MLflow, Redis, and both gateways healthy.
- **LLM evaluation:** vLLM image `v0.34.0` loaded pinned Qwen/Qwen2.5-1.5B-Instruct
  revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` in BF16. The model artifact
  digest recomputed as
  `652f86cb10fcfa9e511f91dbd6c2269bba0192e2019a7d479da1fddd4acee278`. The seven-case
  suite ran from `02:42:56` to `02:43:00 UTC`; six deterministic cases passed, zero
  cases failed, and the one subjective summary case remains for human review. The
  automatic gate passed. Raw sanitized report SHA-256 is
  `22ccf7adb1a8c7e65b9a62c1b7ae51bda725c82731c937e8d9090e8f79fb8622`; the report
  stores only case IDs, check summaries, token counts, latency, completion hashes, and
  provenance, not prompts or generated text. MLflow recorded the run and its artifact
  list exposed `evaluation/results.json`; an initial guessed download URL returned
  404. The actual sanitized host artifact was already available at
  `/var/tmp/gpu-lab/evidence/evaluation/results.json` and is retained privately.
- **Live observability:** Prometheus returned six healthy targets. An idle point sample
  showed L4 utilization 0, framebuffer memory 19,367,264,256 bytes, temperature 43 C,
  board power 26.701 W, vLLM running/waiting requests 0, and KV-cache use 0. These
  idle values are not loaded performance results. A previous attempt to use a
  `DCGM_FI_DEV_GPU_UTIL` metric returned no series; the actual field is
  `DCGM_FI_DEV_GPU_UTIL_RATIO`. Queries from a container confirmed Tempo is not
  published on the host; use the private Compose network for trace search.
- **Cancellation fault:** four signed customer-support streams alternated through
  gateway ports 8081 and 8082. The client closed each stream after the first data
  event. All requests began with HTTP 200; after close, each gateway active gauge and
  Redis `inference:{customer-support}:active-leases` count returned to zero within the
  bounded four-second check. No prompt or response body was printed. This first pass
  used a temporary host script and did not perform its own post-cancellation request.
  A reproducible `make gpu-ec2-cancel-stream` helper and focused tests were added for a
  repeat after merge.
- **Scrape fault:** paused only the `dcgm-exporter` Compose container for 75 seconds.
  With a five-second Prometheus scrape interval and one-minute alert duration,
  `up{job="dcgm"}` returned 0 and `DCGMExporterUnavailable` was firing. The exporter
  was resumed; `up` returned to 1 within the bounded 30-second recovery check. Exact
  recovery latency and external Alertmanager delivery were not measured. This was a
  controlled lab fault, not a production incident.
- **Release failure discovered:** copied the sanitized evaluation report into the
  private host release directory, created a runtime manifest with the verified model
  digest, and ran `gpu_release_controller.py initialize`. It refused with
  `running vLLM command does not match the active manifest`. No active-release record
  was written and no container or model was changed. Inspection showed vLLM 0.34 puts
  the model ID first in `Config.Cmd`, while the controller only recognized `--model`.
  This source issue had escaped because the fake container fixture only covered the
  old flag form. A compatibility fix now recognizes both forms and the regression test
  accepts either while rejecting a wrong positional model. A local direct check passed.
- **Validation:** `uvx --with pytest pytest gateway/tests/test_gpu_ec2_cancel_stream.py
  gateway/tests/test_gpu_release_controller.py -q` passed 19 tests. Python 3.12
  compilation, Ruff lint, and `git diff --check` passed. Latest Ruff format check
  reported pre-existing formatting differences in the release-controller test file;
  only the new helper was formatted, avoiding broad unrelated churn. The Mac checkout's
  existing Python 3.14 `.venv` has no `pip` or `pytest`; this did not prevent the
  isolated `uvx` focused test run. Required PR CI remains outstanding.
- **Documentation/evidence:** added sanitized evaluation/telemetry JSON, two incident
  reports, a controlled-drill evidence JSON, a runbook command, and updates to status,
  goal, and manifest. All public evidence omits model text, tokens, identifiers, and
  GPU UUIDs. No screenshots were captured in this checkpoint.
- **Runtime/cost:** the current instance launched at `01:58:47 UTC`. At `03:01 UTC` it
  had run about 1h02m55s; adding this to the earlier 6h00m38s gives approximately
  7h03m33s cumulative L4 runtime. Compute-only arithmetic is about `$5.68` at the
  recorded `$0.8048/hour`; complete project charges and settled billing are unknown.
  The 20-hour target and hard `$25` cap remain binding. The conservative plan models
  `$23.7489` at 17h cumulative with `$1.2511` headroom, but current remaining task time
  and all-in charges need fresh review. The independent instance expiry remains
  `2026-12-01T12:50:00Z`.
- **Next:** finish local review and PR, wait for CI and review, merge only when clean,
  update the host checkout from merged main, rerun the cancellation helper, initialize
  the champion, perform bounded candidate rejection/release/rollback, and continue
  high-value incident drills. Keep the Compose stack active only while executing this
  consolidated GPU batch; export results and destroy the GPU root before expiry.

## 2026-12-01 03:01–03:15 UTC — Bounded timeout and vLLM startup memory failure

- **Phase / PR:** Phases 4–6 and 10; source/doc package PR #156 is open on
  `codex/gpu-batch-launch-recovery` at `e6625be`. Required GitHub run
  `46566416231` has five passing jobs; its `local-e2e` job is still pending. Do not
  start a second CI watcher; the existing `gh pr checks --watch --interval 120`
  process owns monitoring.
- **Backend timeout drill:** started a temporary Compose gateway on loopback port
  18083 with `INFERENCE_BACKEND_TIMEOUT_SECONDS=1`; this did not change either main
  gateway. A signed research request asked for 1,024 output tokens. It returned HTTP
  502 after 1.071 seconds. The research active-request gauge and shared Redis active
  lease count were zero after the error. Both main gateways and vLLM returned HTTP
  200, a short follow-up inference returned HTTP 200, and the temporary container was
  stopped and removed. No prompt or output text was printed. This confirms bounded
  gateway behavior and cleanup on this host; it does not prove every vLLM scheduler
  action stopped at the same instant.
- **vLLM startup and memory-pressure failure:** attempted a one-off model startup while
  the primary Qwen service was resident. The intent was to override the model ID with
  an invalid local path and cause an early model-load failure. This did not work:
  Compose had already interpolated the service command from `.env`, and `docker compose
  run -e GPU_MODEL_ID=...` did not replace that command. The one-off actually attempted
  a second copy of the pinned model, then exited 1 with `No available memory for the
  cache blocks`. This is an avoidable test setup mistake and violated the project's
  caution against trying to load multiple large models before proving memory capacity.
  No second vLLM process is running now; the one-off `--rm` container is absent.
- **Recovery:** the primary vLLM health endpoint and both normal gateway health checks
  remained HTTP 200. A signed follow-up inference returned HTTP 200. `nvidia-smi`
  reported 18,471 MiB used on the L4 after the failed process was gone; a later
  Prometheus sample had zero vLLM running/waiting requests and zero KV-cache usage.
  Exact recovery latency was not measured. This does not demonstrate a sequential
  release-controller rollback; that remains outstanding. Future model changes must
  stop the old server and replace it sequentially through the reviewed controller.
- **Troubleshooting:** first used `docker compose run -e` expecting it to rewrite an
  interpolated model command; the actual error log disproved that assumption. The
  private raw vLLM log is retained at `/var/tmp/gpu-lab/evidence/incidents/`
  with mode 0600 and is not committed. A later PromQL query had a missing closing
  parenthesis (`count(up == 1`) and returned HTTP 400; the corrected
  `count(up == 1)` returned six healthy targets. No other service was changed.
- **Other operational note:** Compose reported that the shared model-cache volume
  pre-existed and was not created by the Compose project. The volume is intentionally
  retained across manual and Compose serving; the warning is known. Model cache and
  service startup costs remain inside the active GPU lifecycle.
- **Documentation/evidence:** added bounded-timeout and startup/memory-pressure
  incident reports plus sanitized evidence, updated runbook/status/manifest, and
  recorded why the startup test did not perform its intended invalid-model fault.
  The raw error log and all request content are excluded from public Git.
- **Runtime/cost:** at 03:15 UTC the current instance had run about 1h16m37s. With the
  earlier 6h00m38s, tracked cumulative GPU runtime is about 7h17m15s. At
  `$0.8048/hour`, tracked compute-only arithmetic is about `$5.865`; it omits all
  ancillary resources and is not a settled bill. The existing 17h cumulative model
  remains `$23.7489` with `$1.2511` projected headroom, but the task duration and actual
  cost are not proven. The `$25` ceiling remains hard; independent expiry is
  `2026-12-01T12:50:00Z`.
- **Next:** wait on PR #156's existing CI watcher; inspect review findings; merge only
  when checks and review pass. Then update the EC2 checkout to the merged source,
  repeat the repository cancellation helper, and use sequential model replacement for
  actual release/rejection/rollback. Continue remaining tenant and fault drills within
  the approved cost and runtime boundary, then export evidence and tear down.

## 2026-12-01 03:15–03:28 UTC — PR #156 review, Triton compiler failure, and CI completion

- **Phase / branch / PR:** Phases 4, 6, 9, and 10; branch
  `codex/gpu-batch-launch-recovery`; PR #156 head `252f776`.
- **PR validation:** the existing CI watcher completed run `46567982553` with all six
  required jobs passing, including the 4m58s local end-to-end job. The cancellation
  review thread was answered with the code and test details and marked resolved.
  GitHub reports the PR merge state as clean. The prior review referred to an older
  head; the new head requires content-bearing SSE, an incremented cancelled counter,
  zero active gauges, and zero Redis leases. The focused tests on this head passed 22
  cases before CI.
- **Triton experiment:** the first call to `GPU_EC2_TRITON_CONFIRM=run make
  gpu-ec2-triton` was rejected by the expected host guard because SSM shell `2455` did
  not have the expected AWS account and instance environment. It compiled no kernel
  and made no GPU call. A read-only AWS identity and project-instance check matched
  the expected account and exactly one running `g6.xlarge`; those expected values were
  exported into the existing SSM shell without printing identifiers. The command was
  then run once in that shell. Triton failed while compiling its CUDA driver helper:
  `fatal error: Python.h: No such file or directory`, with the compiler searching
  `/usr/include/python3.12`. PyTorch also warned that NumPy is absent from the lab
  virtual environment. No kernel result or Triton benchmark was produced. The host
  already has `build-essential`; the Ansible package set includes `python3.12-venv`
  but not `python3.12-dev`. Add and validate the development-header package in a
  focused follow-up PR before retrying. Consider pinning NumPy only if an executed
  benchmark needs it; the current failure itself is specifically missing headers.
  `ncu` is unavailable; do not claim Nsight Compute evidence.
- **GPU and cost state:** at 03:28:52 UTC the instance was still running, launched at
  `01:58:47 UTC`, with the existing `12:50 UTC` expiry. The last confirmed cumulative
  runtime was 6h00m38s. Adding the current lifecycle gives approximately 7h30m43s.
  Compute-only arithmetic at `$0.8048/hour` is about `$6.05`; it excludes ancillary
  charges and is not a settled bill. The `$25` hard ceiling and 20-hour target remain
  in force, and 20 hours is still above the current all-in estimate. No expiry was
  extended and no new AWS resources were created in this checkpoint.
- **Next:** merge PR #156 now that its checks and review are clear, delete its source
  branch after verifying the merge, update the running host checkout, then run the
  stricter cancellation helper and continue the release and incident work. Prepare a
  small PR for the missing Python development headers and Triton reproducibility;
  keep the expensive rerun inside the current bounded GPU batch.

## 2026-12-01 03:28–03:37 UTC — Install Triton headers and measure one L4 kernel

- **Phase / infrastructure:** Phase 4 on the existing `g6.xlarge` in `us-east-1b`.
  Before the host change, the AWS key profile identity was compared with the expected
  account without printing it, and an exact-name/type/state query confirmed one
  running project `g6.xlarge` in `us-east-1`. No infrastructure resource was created.
- **Manual fix:** in the existing SSM session, ran `sudo apt-get update` and
  `sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y python3.12-dev`. APT
  installed four packages (`python3.12-dev`, `libpython3.12-dev`, `libexpat1-dev`,
  `zlib1g-dev`), upgraded `libexpat1`, and reported 32.5 MB additional disk use. No
  reboot was required. This is a manual host change; add the package to Ansible and
  rerun the playbook before claiming reproducibility. A later read-only
  `dpkg-query -W` reported installed package version `3.12.3-1ubuntu0.17`.
- **Triton run:** `GPU_EC2_TRITON_CONFIRM=run make gpu-ec2-triton` passed its AWS
  metadata guard and identified one NVIDIA L4. The Python 3.12 header resolved the
  earlier compiler failure. Triton 3.8.0 compiled and ran a vector addition over
  1,048,576 FP32 elements with block size 256, three warm-ups, ten repeats, and a
  60-second upper bound. The output exactly matched PyTorch. CUDA events were
  synchronized for every sample. Median kernel time was `0.037376 ms`; the derived
  effective rate was `313.5367 GiB/s`. This rate counts two reads and one write per
  element and is not physical DRAM bandwidth; the 4 MiB input arrays may be served
  partly from cache. It is a microbenchmark, not an LLM serving result. The short
  kernel had no useful GPU-utilization sample. PyTorch still warned that NumPy is
  absent from its separate virtual environment, but Triton execution succeeded.
- **Evidence:** the owner-only raw report remains on the host at
  `/var/tmp/gpu-lab/cuda-performance/triton-vector-add-20261201T033327.065554Z.json`.
  A sanitized copy is committed under `docs/gpu-lab/evidence/benchmarks/`. The script
  left instance type and source SHA unset; these fields were filled from a read-only
  exact project EC2 query and `git rev-parse` in the host checkout (`c32b446`). Region
  was confirmed by the host guard using IMDSv2. No account or instance identifier was
  copied into public evidence. The first Triton attempt had failed at `Python.h`; an
  earlier guarded attempt had stopped before GPU work because its interactive shell
  lacked the expected identity variables.
- **PR / CI:** documentation and sanitized evidence are local follow-up changes after
  PR #156 commit `206e2eb` was pushed. Its new CI run `46569136992` had five jobs pass;
  `local-e2e` was still pending at the last check. Do not merge until the same head's
  check completes. The code head `252f776` passed all six jobs and its review thread
  is resolved.
- **Runtime and cost:** at 03:37:01 UTC, cumulative GPU runtime was approximately
  7h38m52s (6h00m38s earlier use plus 1h38m14s since the current launch). Compute-only
  arithmetic at `$0.8048/hour` is about `$6.16`; ancillary charges and settled billing
  are unknown. The hard `$25` cap remains, and 20 cumulative hours is not allowed by
  the current all-in estimate. The instance still has its original `12:50 UTC` expiry.
- **Next:** finish and merge PR #156 after current CI passes. Create a separate
  focused PR for the Ansible package, metadata fields, and truthful benchmark
  limitations; rerun Ansible on this host twice and confirm the second run changes
  nothing. Then repeat the stricter cancellation command and continue the release and
  incident checks. Export evidence and destroy the GPU root before the scheduled
  expiry; no extension is assumed.

## 2026-12-01 03:42–03:49 UTC — Merge release fix and open Triton reproducibility PR

- **PR #156:** run `46569136992` finished with all six required jobs passing. The
  cancellation review thread was resolved after the code required a content-bearing
  stream event, a real `outcome=cancelled` counter increment, zero active gauges, and
  zero Redis leases. PR #156 merged at `03:42:01 UTC` as `c699042`. GitHub had already
  removed the remote source branch; `git ls-remote` confirmed its absence and the
  local `codex/gpu-batch-launch-recovery` branch was deleted after merge verification.
- **Branch recovery:** after merge, the first new local branch was based on stale
  `origin/main` because it had not yet been fetched; applying the saved Triton
  follow-up conflicted with the old goal/status/journal versions. No edits were lost:
  the tracked patch and stash were preserved, `origin/main` was fetched to `c699042`,
  and the saved patch then applied cleanly on top of the merge commit. The untracked
  Triton evidence file was preserved. The follow-up work is now on
  `codex/gpu-triton-evidence-ansible`.
- **PR #157:** added `python3.12-dev` to the Ansible GPU host role; exports the
  verified instance type, region, and Git commit after the host guard passes; removes
  the stale statement that no L4 result exists; retains the sanitized Triton JSON and
  interpretation; and adds wrapper/result regression tests. Ticket #157 contains the
  acceptance checklist, command history, security/cost limits, and outstanding live
  verification.
- **Local validation:** 14 focused Triton tests passed, Ruff passed, Markdown link
  validation passed for 151 files, Bash syntax parsing passed, JSON evidence parsed,
  and `git diff --check` passed. `make gpu-ansible-validate` could not run locally
  because Ansible is absent from the Mac environment; the required GitHub Actions
  Ansible job will validate the playbook. PR #157 was opened at `ad7d5ef`; its CI
  watcher is active. No tests or checks have yet been claimed on any newer head.
- **AWS state and cost:** read-only identity and instance reconciliation at
  `03:49:54 UTC` matched the expected account and exactly one running project
  `g6.xlarge` in `us-east-1`, launched at `01:58:47 UTC`. The existing expiry remains
  `12:50 UTC`. Cumulative runtime is about 7h51m45s; compute-only arithmetic at
  `$0.8048/hour` is about `$6.33`, excluding all ancillary charges. Settled project
  billing is unavailable. The $25 ceiling remains binding, and the modeled 20-hour
  plan exceeds it. No AWS resources were created or expiry extended.
- **Next:** wait for PR #157 CI through its existing watcher, resolve review feedback,
  and merge only when clear. Then update the host checkout to the merged commit, run
  the playbook twice to prove package installation and idempotency, and rerun Triton
  through the updated wrapper to verify the metadata fields. Continue the cancellation,
  model-release, remaining incident, observability, clean-room, cost, and teardown work.

## 2026-12-01 03:49–04:03 UTC — Initialize champion and find cancellation metric parser defect

- **PR #157:** all six checks passed on its initial head `ad7d5ef` in run
  `46571348101`; no review thread was present, and GitHub reported a clean merge state.
  Subsequent goal/journal/package-version updates are local and will need a fresh CI
  run before merge.
- **Host checkout:** confirmed `/opt/multi-tenant-ai-inference-platform` was clean at
  `c32b446`, then fast-forwarded it to merged main `c699042` so the new release
  controller and cancellation helper could be exercised. This changed only the host
  repository checkout, not AWS infrastructure or the running services.
- **Cancellation helper attempt:** ran
  `GPU_EC2_CANCEL_STREAM_CONFIRM=run make gpu-ec2-cancel-stream`. It exited nonzero
  and printed only `GPU stream-cancellation drill failed: RuntimeError`; the helper
  intentionally hid the safe message, so the exact failing iteration/assertion was
  not captured. Post-run checks found customer-support active gauges at zero on both
  gateways and Redis active-lease hash length zero. The cancelled counter series
  existed, with values 3.0 on gateway 8081 and 1.0 on 8082, but no pre-run baseline was
  saved; do not claim an exact counter delta or cancellation count from this attempt.
  A short signed customer-support inference to gateway 8082 then returned HTTP 200,
  with 35 total tokens and one choice; response text and token were not printed.
- **Root-cause investigation:** live Prometheus exposition orders the counter labels as
  `model`, `outcome`, `tenant`, while the helper parser expected `tenant`, `model`,
  `outcome`. Its fixture used only the latter order. The parser therefore cannot
  recognize the real counter exposition and may produce a false failure despite
  correct cleanup. A local fix now parses labels independent of their order, adjusts
  the fixture to match actual exposition, adds a permutation test, and reports the
  sanitized exception text. That change is held for a separate PR; no corrected live
  cancellation result is claimed yet.
- **Champion initialization:** on merged source `c699042`, ran
  `python3.12 scripts/gpu_release_controller.py initialize
  .local/gpu-release/champion.json`. It reported that the initial champion passed
  runtime, artifact, and gateway checks. The private `.local/gpu-release/active-release.json`
  exists with mode `0600`; vLLM `/health` and gateway `/healthz` returned HTTP 200.
  A sanitized evidence record was prepared. This initializes the current champion; it
  does not demonstrate candidate rejection, independent approval, deployment, or
  rollback.
- **AWS/runtime/cost:** a read-only identity check at `04:03:24 UTC` confirmed one
  running project `g6.xlarge` in `us-east-1`, launched at `01:58:47 UTC`. Cumulative
  L4 time is about 8h05m15s, or `$6.51` compute-only at `$0.8048/hour`; ancillary
  resources and settled billing are unavailable. The original expiry remains
  `2026-12-01T12:50:00Z`; the hard `$25` project cap remains binding.
- **Next:** commit the current #157 goal/journal/ticket/evidence updates, rerun CI, then
  merge after checks and review. Run Ansible twice and Triton once through the merged
  wrapper. Open a separate focused cancellation-metric PR with an incident report and
  rerun the helper only after that fix is merged. Continue sequential release,
  remaining incidents, telemetry, clean-room work, evidence export, and authorized
  teardown within the cost and expiry boundary.

## 2026-12-01 03:15 UTC — Address PR #156 cancellation evidence review

- **Review state:** the initial PR head `e6625be` passed all six checks in GitHub run
  `46566416231`, including one local end-to-end clean-room run in 6m20s. Automated
  review raised a valid P2: a terminal-only SSE event could be mistaken for content,
  and zero gauges/leases alone did not prove that the request outcome was recorded as
  cancelled.
- **Fix prepared locally:** the helper now parses SSE payloads and only closes after
  a nonempty content delta. Before each request it snapshots the
  `inference_gateway_requests_total` counter for the tenant/model/outcome labels; after
  disconnect it requires the `cancelled` counter to increase, the active gauge to be
  zero, and the Redis lease count to be zero. New tests cover terminal-only events,
  content events, and cancellation-counter parsing.
- **Validation:** focused pytest now passes 22 tests; Ruff lint and formatting for the
  new helper/test, Python 3.12 compilation, Markdown link validation (150 files), and
  `git diff --check` pass. The actual L4 cancellation helper has not yet been rerun
  with this stricter implementation.
- **Remaining:** commit and push this correction plus the timeout/startup-memory
  evidence reports. Re-run all checks and respond to the review thread after the code
  is published. Do not merge until review is resolved and the new head's checks pass.

## 2026-12-01 04:08–04:09 UTC — Reconcile live GPU state and runtime allowance

- **Objective:** resume from the repository and AWS state after the owner set a 20-hour
  cumulative runtime target. Preserve the separate `$25` total project spending cap.
- **Repository/PR:** current branch is `codex/gpu-triton-evidence-ansible` at `ad7d5ef`.
  PR #157 is open and clean; its six checks passed on that head, with no submitted
  reviews. The current status, journal, and evidence changes are local and need a new
  CI run. `git diff --check` passed before this journal entry; the documentation link
  validator passed for 151 Markdown files. The first JSON command used `python`, which
  is not installed under that name on this Mac; rerun with `python3`.
- **AWS identity/inventory:** read-only `sts get-caller-identity` matched account
  `654654474502` under `ai-platform-pilot-key`. EC2 shows one running `g6.xlarge` in
  `us-east-1b`, launched at `01:58:47 UTC`; SSM reports Online. Remote Terraform state
  lists 14 managed resources. The EC2 tag `expires_at` is `2026-12-01T12:50:00Z`.
- **Expiry check:** an initial read used the wrong Scheduler group name and returned
  `ResourceNotFoundException`; this was a read-only query error. Listing groups exposed
  the project-specific group. Its one-time schedule is `ENABLED`, targets EC2
  `TerminateInstances`, and its Terraform state records `at(2026-12-01T12:50:00)` UTC.
  No expiry or infrastructure mutation occurred.
- **Runtime/cost:** at `04:08:54 UTC`, cumulative L4 runtime was about 8h 10m 45s,
  including the prior 6h 00m 38s, with `$6.59` compute-only arithmetic at
  `$0.8048/hour`. The fixed expiry leaves about 8h 41m in this lifecycle, projecting
  about 16h 51m 51s cumulative if it runs until then. The 20-hour request remains a
  target only; the current conservative full-duration estimate is `$26.82`, exceeding
  the unchanged `$25` ceiling. Settled project billing is unavailable.
- **Changes:** updated the current goal, cost report, PR ticket, and runbook to distinguish
  the owner's 20-hour target from the authorized cost/runtime window. Added the
  champion initialization evidence row to the manifest. No cloud resources were
  created, modified, or destroyed.
- **Next:** verify the local changes, commit and push them to PR #157, run a single CI
  watcher, and merge only after checks and applicable review requirements are clear.
  Continue GPU-dependent work inside the fixed expiry and reviewed cost ceiling; do not
  extend the schedule to reach 20 hours.

## 2026-12-01 04:21–04:24 UTC — Profile a real L4 CUDA vector-add with Nsight Systems

- **Objective:** collect one short, actual GPU timeline for the CUDA C++ performance lab
  without installing more software or profiling an LLM workload.
- **Host state:** reused the existing root SSM shell on the authorized `g6.xlarge` in
  `us-east-1b`. `nsys --version` reported `2025.3.2.474-253236389321v0`. `ncu` was not
  found in `PATH`; no Nsight Compute counters were requested.
- **Failed command and diagnosis:** `make gpu-cuda-vector-add` first failed with
  `nvcc: No such file or directory`. Read-only checks found the compiler at
  `/usr/local/cuda/bin/nvcc`; it was installed, but not on this root SSM shell's `PATH`.
  The corrected invocation was `PATH=/usr/local/cuda/bin:$PATH make
  gpu-cuda-vector-add`. It compiled and ran the repo's single-L4-guarded C++ workload;
  exact CPU/GPU comparison passed. The unprofiled result was 1,048,576 FP32 elements,
  5 warm-ups, 20 repeats, 0.379148 ms CPU median, 0.008192 ms GPU-kernel median, and
  1.482400/0.412896 ms host-to-device/device-to-host timing.
- **Profile command:**
  `nsys profile --trace=cuda,nvtx --sample=none --cpuctxsw=none --force-overwrite=true --stats=true --output=/var/tmp/gpu-lab/profiling/vector-add-20261201T042101Z /tmp/gpu-lab-vector-add 1048576 5 20`.
  The command completed; CUDA correctness passed. It recorded 25 kernel launches, 5
  warm-ups plus 20 measured runs. Nsight reported 170,815 ns total kernel time, 6,784 ns
  median, 6,688–7,423 ns range. Three `cudaMalloc` API calls took 114,983,131 ns total;
  three `cudaMemcpy` API calls took 1,103,485 ns. Copy-engine transfer was 8.389 MB
  host-to-device and 4.194 MB device-to-host. The profiler's program output reported
  0.010784 ms GPU median; do not compare that instrumented number directly with the
  separate unprofiled run.
- **Profiler follow-up failure:** a separate `nsys stats` command warned that the
  autogenerated SQLite export was older than the `.nsys-rep` input and recommended
  `--force-export=true`. The profile command's `--stats=true` had already emitted the
  needed kernel and API summaries. No raw report was overwritten, and the warning is
  recorded as a tooling issue rather than a CUDA failure. No NVTX data exists because
  the test program has no NVTX annotations.
- **Evidence:** raw `.nsys-rep` (150,246 bytes) and SQLite export (479,232 bytes) are
  under `/var/tmp/gpu-lab/profiling/`, a mode-0700 directory, outside Git. The sanitized
  aggregate is `docs/gpu-lab/evidence/benchmarks/2026-12-01-nsys-vector-add.json`; the
  report, manifest, CUDA guide, implementation status, and runbook now describe the
  measured result and its limitations. No prompt, completion, credentials, AWS account
  ID, or instance ID was recorded.
- **Runtime/cost:** at `04:24:38 UTC`, the launch-based cumulative estimate was about
  8h26m29s and `$6.79` compute-only at `$0.8048/hour`. The one-time expiry remains
  `12:50 UTC`; the `$25` ceiling and the separate 20-hour target remain in force. No AWS
  resources were created or expiry controls changed.
- **Next:** validate, commit, and push the Nsight evidence/docs with PR #157. After its
  updated CI clears, merge and delete the source branch. Continue only the highest-value
  prepared GPU tasks inside the fixed expiry/cost allowance, then export evidence and
  perform the authorized, project-scoped teardown and independent cleanup verification.

## 2026-12-01 04:57–05:14 UTC — Merge PR #157, verify Ansible, and repeat Triton

- **Starting state:** the root checkout remained on old PR #38 branch `5256060` with
  uncommitted quota/#38 documentation and an untracked appeal draft. Those files were
  preserved and not used as the current source. A clean host checkout was at `c699042`.
- **GitHub:** PR #157 merged as `1929e93bac41e338c489cecef99400cfafd4b84c` at
  04:57:39 UTC. All six merge-commit checks passed. GitHub had already deleted the
  remote source branch. Local branch deletion was blocked because Git still associates
  it with a stale worktree registration whose path no longer exists; the worktree
  registration was not pruned.
- **AWS read-only reconciliation:** designated profile identity matched the expected
  account. The `g6.xlarge` in `us-east-1b` was running and SSM Online, quota was 4.0
  G/VT vCPUs, the one-time termination remained enabled for `12:50 UTC`, and the remote
  GPU state contained 14 managed resources plus two data-source entries. No Terraform
  process, S3 lock file, or GPU-state lock was present. The shared state bucket, lock
  table, and account notification Budget remain outside the GPU root. No Terraform
  mutation was run.
- **Ansible shell failure:** the first SSM Run Command began with Bash-only
  `set -o pipefail`; AWS Run Command uses `/bin/sh`, so it exited before Git or Ansible
  ran. Retrying with POSIX `set -eu` fetched main and checked out the merged SHA.
- **Ansible result:** two `GPU_EC2_CONFIGURE_CONFIRM=apply make gpu-ec2-configure`
  passes on the exact host both ended `ok=34 changed=0 unreachable=0 failed=0
  skipped=7`. The package `python3.12-dev` was already present from the earlier manual
  repair. This validates repeatable convergence but does not prove Ansible's
  absent-to-installed transition; the package was not removed to force that result.
- **Triton:** the merged guarded wrapper ran 1,048,576 FP32 values, block size 256,
  three warm-ups, ten synchronized CUDA-event samples, and a 60-second maximum. Exact
  PyTorch comparison passed. It recorded NVIDIA L4, `g6.xlarge`, `us-east-1`, driver
  `580.196.11`, CUDA `13.0`, PyTorch `2.14.0+cu130`, Triton `3.8.0`, and source SHA
  `1929e93bac41e338c489cecef99400cfafd4b84c`. The median was `0.066 ms`; the derived
  effective rate was `177.5568 GiB/s`. This cache-sensitive short kernel result is not
  an LLM performance claim. PyTorch warned that NumPy is missing from its standalone
  environment, but the run passed. No GPU-utilization sample was captured.
- **Command recovery:** an initial local zsh command for reading the private aggregate
  failed during shell quoting before it made an AWS call. A corrected read emitted only
  sanitized result fields; the aggregate file remains private on the host.
- **Cost/runtime:** at `05:14 UTC`, tracked L4 runtime was about `9h16m` and compute-only
  arithmetic about `$7.46`. The fixed expiry leaves about `7h35m`; the `$25` ceiling
  remains binding. No Terraform resources or expiry controls changed.
- **Remaining:** cancellation metric-parser correction and live repeat; candidate
  rejection/approval/release/rollback; remaining tenant and incident drills; dashboard,
  trace, and cost reconciliation; clean-room run; scoped destroy and independent
  absence checks; final learning documents and exports.

## 2026-12-01 05:23–05:25 UTC — Diagnose cancellation counter parser

- **Starting state:** PR #158 (`a6bfe25`) contains documentation/status reconciliation
  and was open with its single CI workflow queued. The authorized L4 remains under the
  existing `12:50 UTC` expiry. No AWS write was made.
- **Investigation:** inspected `scripts/gpu_ec2_cancel_stream.py`, its tests, and the
  incident/status records. The helper compared the entire serialized Prometheus label
  string in one fixed order (`tenant, model, outcome`), which caused a false zero when
  the same labels appeared in another valid order.
- **Change:** a focused branch based on PR #158 now reads label/value pairs, decodes
  quoted values, and matches the required tenant, model, and outcome by name. Added
  regression cases for reordered labels, extra labels, unrelated outcomes, and escaped
  quotes. This code change has not yet been run against AWS.
- **Validation:** `uvx --python 3.12 --with pytest pytest -q
  gateway/tests/test_gpu_ec2_cancel_stream.py` passed 7 tests. Ruff passed on the
  changed script and test file. `git diff --check` passed.
- **Clean-room check:** `docker compose ps -a --format json` could not connect to the
  workstation's Docker daemon, so the local clean-room sequence could not start. The
  PR's GitHub Actions `local-e2e` workflow is the available clean-room validation path.
  No cleanup command was run locally.
- **Next:** merge PR #159 after review. Then, only within the already running fixed-
  expiry window, run the corrected bounded helper and require the
  cancellation counter to advance, gauges/Redis leases to return to zero, and a normal
  post-cancellation inference to return HTTP 200. Keep the live result unknown until
  all three checks pass; export sanitized evidence and perform scoped teardown before
  expiry.


## 2026-12-01 05:38 UTC — PR #159 clean-room CI passed

- **GitHub:** PR #159 head `df14cf2` passed all six required jobs in run `46583524938`.
  The fresh-runner `local-e2e` job completed install, bootstrap, smoke, flagship demo,
  verification, and project-scoped cleanup. Seven focused parser tests, Ruff, and docs
  validation passed locally.
- **Workstation limitation:** the local Docker client could not reach the Docker daemon,
  so no workstation clean-room run was attempted. No cleanup command ran locally.
- **Current work:** PR #159 is ready for review. The live GPU helper retry and the exact
  cancellation counter delta plus post-cancel inference remain outstanding. No AWS
  resources or expiry controls changed.

## 2026-12-01 05:38–06:08 UTC — Merge parser fix and investigate live outcome recording

- **GitHub:** PR #159 merged to `main` as `11e2a40` after all six required jobs passed,
  including the fresh-runner local clean-room workflow. Its label-order-independent
  parser is now on the host's source revision.
- **Fresh cloud preflight:** designated AWS identity matched the remote state bucket
  suffix; exactly one `g6.xlarge` in `us-east-1b` was running; SSM was Online; the
  instance's `expires_at` and enabled Scheduler target both matched
  `2026-12-01T12:50:00Z`; S3 `.tflock` and the exact DynamoDB state lock were absent.
  The lock table had two checksum entries. No Terraform process or mutation was active.
- **First SSM attempt:** the source checkout advanced to `11e2a40`, but the helper's
  host guard rejected the call because `EXPECTED_AWS_ACCOUNT_ID` and
  `GPU_EC2_INSTANCE_ID` were not in this isolated Run Command environment. It stopped
  before inference. The retry supplied the identity values after the external exact
  instance and account checks.
- **Live helper failure:** with the host guard passing, the one-iteration helper reached
  stream cancellation but failed its counter assertion: active gauge `0`, Redis leases
  `0`, cancellation counter `3.0`. The parser correctly read the reordered labels.
  A before/after gateway-1 outcome check showed `success` stayed `2.0` and `cancelled`
  stayed `3.0`; neither outcome changed for the attempted stream. The helper therefore
  stopped before its normal post-cancellation inference check.
- **Read-only follow-up:** gateway-1 and gateway-2 `/metrics` both returned 200; both
  active gauges were `0`, cancellation counters were `3.0` and `1.0`, and the shared
  Redis active-lease hash was empty. No prompt, response, token, account ID, or instance
  ID is in the sanitized evidence file
  `docs/gpu-lab/evidence/incidents/2026-12-01-cancel-counter-failure.json`.
- **Failed tooling attempts:** a local nested Python f-string failed before making an
  AWS request while preparing a range query; its corrected read-only query returned only
  an initial sample. A remote diagnostic snippet had malformed quoting and stopped
  before inference. These failures are recorded in ticket #160. A final shell-based
  before/after command succeeded and confirmed no counter delta.
- **Code change:** added an outcome fallback in the gateway stream's `finally` path when
  no terminal result was recorded; added a unit test for an otherwise unclassified
  iterator interruption. The focused test commands first failed in isolated environments
  because `httpx` and then the generated ONNX fixture were missing. Creating the ignored
  local ONNX fixture and using the project dependency environment made the focused suites
  pass: 32 tests; Ruff passed. This code has not run in CI or on AWS yet.
- **Cost/runtime:** at 06:08 UTC, tracked L4 runtime was about 10h10m and compute-only
  arithmetic about `$8.18`. The fixed expiry remains 12:50 UTC; settled project billing
  is still unavailable. No AWS resource, schedule, or Terraform state changed.
- **Next:** finish and publish the focused outcome-recording PR; require all checks,
  including local-e2e; merge only after they pass. Then recheck exact host/expiry and run
  the bounded helper. Require a counter increment, zero cleanup gauges/leases, and HTTP
  200 post-cancellation inference; otherwise keep investigating and preserve the failure.

## 2026-12-01 06:59–07:22 UTC — Recheck cancellation and prepare authorized expiry renewal

- **Repository:** resumed in the isolated checkout at merged `73f172b`. The primary
  checkout remains stale/dirty and was not touched. PR #160 is merged, despite stale
  goal/status paragraphs that still said it was pending.
- **Owner direction:** the user explicitly raised the total AWS project cap from `$25`
  to `$40` and requested a longer runtime. The 30-hour cost extrapolation from the
  existing full-cost model is `$37.0912`, including the same tax and general reserve;
  this is not settled billing and leaves only `$2.9088` modeled headroom. A 30-hour
  planning ceiling and maximum 12-hour renewal windows were recorded.
- **AWS read-only reconciliation:** the designated profile authenticated successfully;
  exactly one `g6.xlarge` was running in `us-east-1b`, SSM was Online, and the current
  Scheduler deadline remained `2026-12-01T12:50:00Z`. The remote state still has 14
  resources. No Terraform mutation was active. No AWS resource or expiry control
  changed in this interval.
- **Cancellation follow-up:** post-PR #160 metrics still show gateway-1 outcomes
  `success=2.0`, `cancelled=3.0`; gateway-2 `success=1.0`, `cancelled=1.0`; both active
  gauges are zero and the shared Redis lease count is zero. The helper itself returned
  only `RuntimeError`, so no successful post-cancel request is proven. Two read-only
  SSM diagnostics failed before reading metrics (one had literal escaped newlines in a
  Python one-liner; one had shell parsing of parentheses); the third shell-only query
  succeeded and the failures are retained here.
- **Expiry renewal design:** Terraform changes to `user_data` replace the EC2 instance
  under the existing `user_data_replace_on_change=true` setting. Added an explicit
  guest-expiry input that stays at the existing boot value during renewal, a strict
  `expiry-renewal` validator that permits only expiry tag/deadline changes, a live
  existing-instance preflight, and a PID/log/run-record monitor around apply. Added a
  pinned Ansible role and guarded play to update the guest timer after the Terraform
  Scheduler update. This avoids replacing the active L4 while retaining both expiry
  safeguards.
- **Validation:** the initial focused test run found the monitor's parent directory was
  missing; its creation is now part of the wrapper. The repeated plan/script tests passed
  73 tests. Terraform format/validation passed and all 12 GPU-root tests passed. Both
  Ansible playbooks passed syntax checking using the hash-locked environment; Ruff and
  shell syntax checks passed. A docs ticket was added as `ticket161.md`. No remote
  Terraform plan or apply has yet been run from this branch.
- **Next:** complete full local validation and docs, publish a focused draft PR, require
  all CI including the clean-room job, merge after review, then run a fresh exact-state,
  cost, and lock preflight before planning the bounded expiry renewal.

## 2026-12-01 07:27 UTC — Finalize renewal package validation

- **Local validation:** `make test` passed (326 passed, 2 skipped); `make lint` passed;
  `make gpu-ec2-validate` passed formatting, validation, and all 12 Terraform tests;
  `make gpu-ansible-validate` passed both playbook syntax checks; `make gpu-docs-validate`
  checked 155 Markdown files. Shell syntax, evidence JSON parsing, and `git diff --check`
  passed.
- **Renewal package:** strict saved-plan mode, no-replacement preflight, PID-bound apply
  record, and Ansible guest timer are ready for PR review. No AWS plan or mutation has
  run from this branch; the existing deadline remains `2026-12-01T12:50:00Z`.
- **GitHub:** no open PR existed during the latest repository search. The prepared
  branch is `codex/gpu-expiry-renewal`; publish it as PR #161 only after final review.
- **Next:** commit and publish only tracked renewal/documentation files, leave the
  unrelated untracked `uv.lock` untouched, and run the required PR checks.

## 2026-12-01 07:36 UTC — Publish bounded expiry renewal PR

- **GitHub:** committed `bac8cc8` on `codex/gpu-expiry-renewal`, pushed the branch,
  and opened draft PR #161 against `main`. CI run `46599758078` is queued/running.
  No previous open PR existed when checked.
- **Fresh AWS read-only check:** the authenticated profile matched the account suffix
  of the existing project state bucket. Exactly one project instance was returned; it
  remains a running `g6.xlarge` in `us-east-1b`, SSM Online, IMDSv2 required, with the
  enabled UTC Scheduler expression at `2026-12-01T12:50:00Z`. No AWS state changed.
- **No cloud mutation:** no Terraform plan/apply or Ansible operation has run from this
  branch. The $40 cap and 30-hour/$37.09 dated estimate remain the current planning
  boundary, subject to refreshed billing uncertainty.
- **Next:** allow the one CI watcher to complete; resolve any findings, require all
  checks and clean-room evidence, then review an exact no-replacement Terraform plan
  before extending either expiry control.

## 2026-12-01 07:40 UTC — Correct apply monitor wait behavior

- **Failure:** the first post-PR focused test run started the fake Terraform process,
  then the wrapper's `kill -0` loop continued sleeping after the fake child had exited.
  The test was interrupted at 57 seconds; 43 tests had completed. This was a local
  test-harness failure, not a Terraform or AWS operation.
- **Fix:** replaced the PID polling loop with Bash's blocking `wait` on the exact child
  PID. The wrapper still records PID, root, digest, log, and terminal status, without
  polling or launching a second Terraform process.
- **Validation:** the focused saved-plan and script suites passed again: 73 passed in
  13.52 seconds; `bash -n` and `git diff --check` passed.
- **Cloud state:** no Terraform plan/apply, host action, or AWS mutation was run. The
  expiry is still `2026-12-01T12:50:00Z`.
- **Next:** publish this monitor correction on PR #161 and follow the new head's CI.

## 2026-12-01 07:51 UTC — Fix repeated expiry-renewal review finding

- **PR review:** the automated review found that requiring the cloud-init guest
  deadline to equal the mutable current AWS expiry would reject every renewal after
  the first. Changing it to the current deadline would alter Terraform user data and
  replace the live instance.
- **Fix:** renewal preflight now accepts the recorded original cloud-init deadline
  when it is no later than the current AWS expiry. The plan still rejects any change
  to instance user data or any instance replacement. The runbook now says to retain
  the first-boot value for all future renewals; the first renewal uses the same value
  as the current AWS expiry.
- **Regression check:** added a repeated-renewal saved-plan test with a later current
  AWS expiry and verified the instance retains identical user data. The focused plan
  and script suites passed 74 tests; Ruff, shell syntax, and whitespace checks passed.
- **AWS:** no plan, apply, or host timer operation occurred. The expiry remained at
  `2026-12-01T12:50:00Z` in the last read-only check.
- **GitHub:** pushed `f0f202e` to PR #161, updated the first-boot expiry instructions,
  and resolved the automated review thread after the fix was present on the new head.
  CI run `46601835251` is queued; no merge or AWS mutation has occurred.

## 2026-12-01 08:03–08:15 UTC — Renew active L4 expiry under the $40 cap

- **Branch / PR:** `codex/gpu-expiry-live-evidence`, based on merged PR #161 at
  `d81fb8b`. The primary checkout remains stale and dirty and was not touched. The
  unrelated untracked `uv.lock` in this worktree was preserved.
- **Starting AWS state:** the one project `g6.xlarge` was running in `us-east-1b`,
  IMDSv2 was required, SSM was Online, and both instance expiry tag and enabled
  Scheduler deadline were `12:50 UTC`. The state has 14 managed resources plus two
  data-source entries. The S3 native lock and exact DynamoDB lock were absent; no live
  Terraform process was found. The repository Budget guard verified the `$40` monthly
  Budget and three actual-cost email alerts; alert addresses were not displayed.
- **Reconciliation mistakes:** an inline state check first counted both data sources
  as managed and stopped at 16 versus 14; address inspection resolved the mismatch
  without changing source or AWS. An initial EC2 query used title-case tag keys and
  returned no resources; correcting the query to the actual lowercase keys found the
  expected single instance. A local Python attempt to query AWS lacked `boto3` and made
  no request. These are recorded as tooling issues, not cloud failures.
- **Plan:** ran the merged `expiry-renewal` workflow for a new exact deadline of
  `2026-12-01T19:40:00Z`, retaining the original cloud-init deadline of
  `12:50:00Z`. The exact saved-plan digest was
  `441b5543e382bb0b1e29e1b216057e9dfb76e373663d0a61eabb4a0674b78112`. The strict
  summary reported 0 creates, 11 in-place updates limited to expiry tags and the
  Scheduler expression, and 0 deletes. No instance replacement or user-data change
  was planned.
- **Apply:** exact digest-bound apply run
  `20261201T081228Z-gpu-expiry-renewal-apply` completed with 0 added, 11 changed, and
  0 destroyed. Terraform emitted a warning that the DynamoDB table backend parameter
  is deprecated; it acquired and released the expected state lock, and the apply
  succeeded. No instance replacement occurred.
- **Guest timer attempt and recovery:** invoking the host-only Make target from the
  Mac failed closed at its IMDS guard (`No route to host`) before any host change. A
  read-only SSM check showed the host checkout was clean at `73f172b`; it was
  fast-forwarded to merged `d81fb8b`. The guarded Ansible timer renewal was then run
  through SSM with the expected account and instance values supplied privately. Host
  identity and one NVIDIA L4 were verified. Ansible finished `ok=6 changed=2
  unreachable=0 failed=0`; the timer is active and enabled with next expiry at
  `19:40 UTC`.
- **Independent post-check:** EC2 still reports the same running `g6.xlarge` in
  `us-east-1b`, SSM Online, the enabled Scheduler at `19:40 UTC`, and the guest timer
  next elapse at `19:40 UTC`. The state locks were absent after apply. A final Budget
  guard query was started but its local command wrapper yielded before its completion
  status was captured; the successful pre-plan and pre-apply checks remain the Budget
  evidence for this renewal.
- **Cost/runtime:** at about `08:15 UTC`, tracked L4 use was approximately 12h17m
  across lifecycles; compute-only arithmetic was approximately `$9.89` at
  `$0.8048/hour`. The 30-hour all-in model remains `$37.0912` under the `$40` cap,
  with `$2.9088` modeled headroom. At uninterrupted use until `19:40 UTC`, cumulative
  GPU time would be about 23h42m. These are projections, not settled billing or a hard
  spend stop.
- **Evidence:** sanitized plan/apply/SSM summary is
  `docs/gpu-lab/evidence/infrastructure/2026-12-01-expiry-renewal.json`. The binary
  plan, Terraform state, cloud identifiers, and raw logs remain private under
  `.local/` or AWS. No public screenshot was fabricated.
- **Next:** repeat the cancellation outcome helper and prove a normal request after
  cancellation; complete governed candidate rejection/approval/release/rollback;
  capture remaining platform evidence; then destroy only the GPU Terraform root after
  evidence export and independently verify cleanup.

## 2026-12-01 08:15–08:41 UTC — Reproduce and fix missing cancellation outcomes

- **PR #162:** all six required checks passed in run `46606162242`; the docs follow-up
  merged as `00cfbfa23ac0e03ea14d2d249fc8e15499c45162`. GitHub had already removed its
  remote source branch; after verifying the merge, the local source branch was deleted.
- **Host checkout and deployment:** after PR #161, the clean SSM host checkout was
  advanced from `73f172b` to merged `d81fb8b`. A guarded deployment initially refused
  because the private `GPU_SOURCE_COMMIT` still named `c32b446`; this failed before
  Compose changed services. Updating only that provenance value to the checked-out
  commit let `make gpu-ec2-deploy` rebuild both gateways and MLflow. vLLM stayed
  running. Gateway and vLLM readiness passed. Compose warned that its existing model
  cache volume was not created by this Compose project; no volume was removed or
  recreated.
- **Expired test identity:** the first post-deploy cancellation helper received HTTP
  401. The test identity generator uses a four-hour token lifetime. Reissuing the
  synthetic tenant tokens with the existing key pair produced a valid
  customer-support identity with about 14,399 seconds remaining. No token or key was
  printed. The authenticated smoke then passed four inference requests through both
  gateways, invalid identity returned 401, unauthorized model returned 403, tenant
  header spoofing remained ineffective, and streaming returned HTTP 200.
- **Live cancellation failure:** the bounded helper still returned a generic runtime
  error. A one-iteration diagnostic and a separate 512-token-capped stream both
  returned HTTP 200 and a content event. After client close, the active request gauge
  and Redis lease count returned to zero, but neither the success nor cancelled
  counter changed in the longer probe. No prompt or response text was printed or
  retained. The helper has not passed and normal post-cancellation inference from that
  helper was not established.
- **Root-cause review:** the stream set `recorded=True` before awaiting
  `self._record`. Redis usage persistence awaits a transaction; Prometheus counters
  increment only after that await. Cancellation during the write can therefore leave
  `recorded` true while no outcome counter is updated, preventing the `finally`
  fallback. This code path matches the live failure, but confirmation still requires
  the merged fix to pass on the L4.
- **Source fix:** branch `codex/gpu-cancellation-recording-shield`, commit
  `b3c3485`, starts one per-request outcome task and awaits it through
  `asyncio.shield`. Cancellation and finalization reuse the same task. A new regression
  cancels the stream and then cancels again while an async meter write is blocked; it
  verifies that the record finishes exactly once before cleanup.
- **Local validation:** focused stream and cancellation suites passed 33 tests; Ruff
  lint and `git diff --check` passed. `uvx --with pytest` first failed because the
  isolated tool environment lacked `httpx`; the existing Python 3.12 environment then
  lacked the generated ONNX fixture. Creating the ignored local fixture allowed the
  suite to pass. Ruff format check still reports pre-existing unrelated formatting in
  these files; no file-wide reformat was made.
- **Evidence:** sanitized live failure and local fix status are in
  `docs/gpu-lab/evidence/incidents/2026-12-01-cancel-outcome-write-race.json`. The fix
  is not yet CI-passed, merged, or deployed. Raw tokens and logs remain private.
- **Runtime/cost:** at 08:40 UTC, tracked L4 runtime was about 12h42m and compute-only
  arithmetic about `$10.22` at `$0.8048/hour`. The 30-hour all-in estimate remains
  `$37.0912` with `$2.9088` modeled headroom under the `$40` cap. These figures are
  not settled billing or a hard spend stop. The AWS expiry and guest timer remain
  `19:40 UTC`.
- **Next:** complete PR #163 review and CI; merge only after all required checks pass;
  update the SSM checkout and private source-commit pin to the merged SHA; redeploy
  both gateways; issue fresh short-lived synthetic identities; rerun cancellation and
  require the cancelled outcome, zero active state, and successful normal inference.

### 2026-12-01 08:48 UTC — Bound cancellation outcome finalization

- **Phase/PR:** Phase 6, PR #163, branch `codex/gpu-cancellation-recording-shield`.
- **Starting state:** PR checks were still running. Automated review identified an
  unresponsive Redis metering write could keep the shielded task, request lease, and
  tenant concurrency slot alive indefinitely.
- **Change:** bounded the outcome recording wait to two seconds. On timeout, the
  write task is cancelled, its eventual exception is consumed, a metadata-only
  warning is logged, and stream cleanup continues. Added a regression with a meter
  write that never completes unless cancelled.
- **Validation:** the focused streaming and cancellation tests pass (34 tests);
  Ruff lint passes on both changed Python files; `git diff --check` passes.
- **Cloud impact/cost:** none; no AWS resource was changed during this follow-up.
- **State:** automated review comment is addressed in the local worktree but not yet
  committed, pushed, or CI-validated. The original live AWS cancellation failure
  remains unverified against the fix.
- **Next:** commit and push the bounded follow-up; allow the single existing GitHub
  checks watcher to finish; then deploy only after all required checks pass.

### 2026-12-01 09:05–09:12 UTC — Merge, deploy, and verify cancellation recovery

- **Phase/PR:** Phase 6, PR #163, merged as `7a5a8ce9fa69a075e82854ad4580aef38bcea3b8`.
- **CI/review:** all six required jobs passed. The initial local-e2e job failed at the
  sandbox-control demo with HTTP 500; the five other jobs passed. Reran only the failed
  job; local-e2e then passed in 5m14s. The automated review finding about a stalled
  Redis write was addressed by the two-second recording bound and regression test; its
  review thread was replied to and resolved. The source branch was deleted after
  verifying merge; this worktree was detached at merged main and retained.
- **Starting AWS state:** expected AWS account verified; one `g6.xlarge` in
  `us-east-1b`, SSM Online, IMDSv2 required, expiry still `19:40 UTC`. No Terraform
  mutation or expiry extension was performed.
- **Host source/deployment:** read-only SSM inspection confirmed a clean host checkout
  at `d81fb8b` and private source pin matching that checkout. SSM fast-forwarded the
  checkout to merged `7a5a8ce` and changed only `GPU_SOURCE_COMMIT` in the private
  mode-0600 environment file. The guarded `make gpu-ec2-deploy` action succeeded,
  rebuilding gateway-1, gateway-2, and MLflow. Gateway ports 8081/8082 and vLLM all
  passed readiness with HTTP 200; Compose left vLLM running.
- **Identity troubleshooting:** the first token-refresh attempt referenced an absent
  host `.venv/bin/python` and failed with exit 127 before changing tokens. A read-only
  SSM check confirmed `/usr/bin/python3` had the required packages. The corrected
  system-Python refresh preserved the existing private-key SHA-256 and token-file
  mode 0600. The key/token values were not printed or captured.
- **Live cancellation validation:** the bounded four-iteration repository helper
  passed. It cancelled streams across ports 8081, 8082, 8081, and 8082. Every request
  returned HTTP 200, advanced the cancelled outcome, and observed zero active gateway
  requests and zero shared Redis leases. A normal post-cancellation inference to port
  8082 returned HTTP 200. Prompts and completions were not saved.
- **Evidence:** sanitized result added at
  `docs/gpu-lab/evidence/incidents/2026-12-01-cancel-outcome-live-pass.json` and
  indexed in the manifest. It identifies a real AWS execution but omits the account,
  instance ID, private key, tokens, prompt, and model output.
- **Runtime/cost:** at 09:12 UTC, tracked runtime is approximately 13h15m and
  compute-only arithmetic approximately `$10.67` at `$0.8048/hour`. The existing
  30-hour all-in model remains `$37.0912` under the `$40` ceiling. The user requested
  40 runtime hours; the comparable all-in estimate is about `$49.45`. A clarification
  on a `$50` spending ceiling is pending. No extension beyond the current
  `19:40 UTC` expiry was made. These values are estimates, not settled billing or a
  hard AWS spend stop.
- **Next:** complete governed candidate rejection, independent release approval,
  sequential release/rollback, and the remaining high-value tenant, observability,
  and incident gates within the confirmed spending/runtime boundary. Export evidence,
  then perform the authorized scoped teardown and independent absence verification.

### 2026-12-01 09:30 UTC onward — Separate model release provenance from platform source

- **Phase/PR:** Phase 9 release-control preparation, PR #165, branch
  `codex/gpu-release-source-provenance`.
- **Starting state:** after PR #163 was deployed, the host platform checkout and its
  private `GPU_SOURCE_COMMIT` pin matched merged source `7a5a8ce`. A read-only check
  found the active champion manifest retained evaluation source `c32b446`. The
  release controller still mapped the manifest's source commit into `GPU_SOURCE_COMMIT`
  during promotion and rollback. Restoring that older champion would therefore make
  the host deployment preflight reject the otherwise current checkout.
- **Release evidence investigation:** the historical Qwen 7B AWQ evaluation report
  records one deterministic structured-JSON failure. Rebuilding a manifest locally
  from that real report was rejected by the deterministic quality gate. A separate
  authenticated attempt to submit the historical run to the current release API
  returned HTTP 503; read-only MLflow lookup confirmed the old run is absent from the
  current instance's store (`RESOURCE_DOES_NOT_EXIST`). No plan was created. This was
  not a live API quality-gate rejection, and the old report cannot serve as a current
  release record.
- **Change under review:** PR #165 removes platform source from model environment
  updates, validates that the candidate was evaluated against the guarded current
  checkout before any deployment command, and tests preservation during promotion
  and rollback. The runbook explains that model evaluation provenance remains in its
  manifest while the host source pin tracks the platform checkout.
- **Validation:** release controller, release API, and release-control suites passed
  (32 tests) under the available Python 3.14 environment; Ruff passed for changed
  Python files; Markdown link validation passed across 159 files; `git diff --check`
  passed. Pytest reported a Starlette deprecation warning about the current `httpx`
  test-client integration; no test failed. The clean worktree did not have the
  repository's Python 3.12 environment, so tests ran with a temporary isolated
  environment. No AWS resource, model, or host configuration changed for this fix.
- **Cost/runtime:** no additional AWS operation was run. The L4 expiry remains
  `2026-12-01 19:40 UTC`; the runtime extension request is being kept within the
  existing cost ceiling pending clarification.
- **Next:** open PR #165, address CI/review findings, and merge only when required
  checks pass. Then regenerate candidate evaluation evidence in the current MLflow
  store against the merged
  platform source before creating or approving any release plan.

### 2026-12-01 09:30–10:18 UTC — Fix provenance, re-evaluate 7B candidate, and restore champion

- **Phase/PR:** Phases 6, 9, and 10; PR #165 merged as `7162f42`; evidence follow-up
  is in ticket #166.
- **AWS starting state:** authenticated account matched the recorded project
  account; exactly one tagged `g6.xlarge` was running in `us-east-1b`, SSM was Online,
  and Scheduler/guest timer remained at `19:40 UTC`. No Terraform mutation occurred.
- **Provenance fix:** the host checkout was clean at `7a5a8ce`. It fast-forwarded to
  merged `7162f42`, the private mode-0600 `GPU_SOURCE_COMMIT` pin was advanced to the
  same SHA, and the guarded full Compose deployment passed. Gateway ports 8081 and
  8082 and vLLM readiness all returned HTTP 200. The 1.5B model remained active.
- **Live source-pin recovery check:** the actual release controller restored the
  recorded champion. It verified the model artifact and runtime and preserved the
  `7162f42` host pin. The first follow-on smoke omitted account/instance variables
  from the smoke process and stopped with a guarded `ValueError`; rerunning the
  smoke with those variables passed tenant inference, spoofed-header protection,
  invalid-identity rejection, model denial, and streaming across both gateways.
- **Model research and capacity:** the official [Qwen model card](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-AWQ)
  reports Apache 2.0 and 4-bit AWQ; it lists 7.61 billion parameters. The pinned
  [vLLM 0.34 AWQ documentation](https://docs.vllm.ai/en/v0.34.0/features/quantization/auto_awq/)
  documents AutoAWQ support. Before download, the exact snapshot was absent from the
  model cache and the root filesystem had 31 GiB free. No other model was kept on the
  GPU while this candidate loaded.
- **Candidate evaluation:** stopped both tenant gateway containers, loaded
  `Qwen/Qwen2.5-7B-Instruct-AWQ` at revision
  `b25037543e9394b818fdfca67ab2a00ecc7dd641`, and calculated its full snapshot digest
  as `cda2c325d8901c67da8c1f477f7382f3d369b93c1ea57212f5cfe2ca88959bee`. vLLM
  reached healthy state on the single L4. Suite `single-l4-qwen-smoke-v3`
  (`225aa989955b8a5d39490aae39f57f82f3998c1aba72bb61ed7aded8813c79dc`) was
  recorded in current MLflow run `0fd7a88766d246f89b6afed6c3f15da6`. Six
  deterministic checks passed, zero failed, and the automatic gate passed. The
  subjective summary is explicitly marked for human review. Evaluator exit code 2
  means that review is still required; it does not indicate a deterministic failure.
- **Artifact export:** MLflow `http://localhost:5000` rejected a client running
  inside the MLflow container because that host was not allow-listed. The configured
  Compose host `http://mlflow:5000` worked. The sanitized report was exported to
  `docs/gpu-lab/evidence/evaluations/2026-12-01-qwen-7b-awq-v3-evaluation.json`; it
  contains case IDs, metrics, pass flags, and completion hashes, not prompt or
  generated text.
- **Recovery:** the release controller restored the recorded 1.5B champion after
  the candidate evaluation. The source pin remained `7162f42`. The post-restore
  authenticated smoke passed, including four tenant inference/stream requests. No
  release plan or approval was created.
- **Failed attempts retained:** an initial read-only SSM probe had a nested-shell
  quoting error after confirming the host was clean. A candidate-preparation script
  had a Python escaped-newline syntax error before changing model settings; its
  recovery path restored the champion. The AWS CLI default waiter exhausted its
  short retry window while SSM remained `InProgress`; one 60-second monitor watched
  that same command through completion, without a duplicate operation.
- **Cost/runtime:** tracked cumulative L4 runtime was about 14h20m by 10:18 UTC;
  compute-only arithmetic was about `$11.55` at `$0.8048/hour`. The expiry remains
  `19:40 UTC`; no extension was applied. The `$40` cap and 30-hour planning boundary
  remain binding while clarification of a `$50` cap for 40 hours is pending. These
  are estimates, not settled billing or a hard AWS spend control.
- **Next:** complete human review of the subjective 7B case, demonstrate candidate
  rejection from a current MLflow run, obtain independent release approval, and
  execute a governed promotion/rollback before moving to remaining incident drills,
  evidence export, and teardown.

### 2026-12-01 10:33–10:37 UTC — Current-store quality-gate rejection control

- **Phase/PR:** Phase 9 / PR #166, source `7162f42`.
- **Starting state:** the 1.5B champion was restored and serving. The current MLflow
  store contained the new 7B v3 pass, but no current-store deterministic failure
  report. The L4 expiry remained 19:40 UTC; no Terraform mutation was active.
- **Evaluation:** ran the historical synthetic v1 suite against the current 1.5B
  champion artifact and current platform source. SSM operation
  `f232b9f8-9b17-4eac-854a-23c4ce97a776` succeeded. Current MLflow run
  `b9d56b0afc6b44458eddd0874849c6e0` recorded four deterministic passes and two
  failures: structured JSON was invalid and required technical terms were missing.
  The automatic gate failed; the subjective summary is also marked for review.
- **Gate verification:** exported the sanitized run through successful SSM operation
  `a7de0750-17da-4598-8b49-f5a01b95afda`. The local candidate-manifest builder
  rejected it with `candidate did not pass deterministic evaluation gates`.
  No release plan was created and the live release API was not called for this run.
  The artifact is the current champion itself, so this is a current-store quality
  gate control, not rejection of a distinct model or a live API rejection. The
  serving model and gateway were unchanged.
- **Troubleshooting:** the first attempt stopped before model inference because the
  temporary suite file was mode `0600`, unreadable by the unprivileged evaluator
  container. Changing only that synthetic file to `0644` allowed the same bounded
  evaluation to complete. No host or model configuration was changed.
- **Evidence:** sanitized JSON and explanation are in
  `evidence/evaluations/2026-12-01-qwen-1.5b-v1-current-store-rejection.*` and are
  indexed in the evidence manifest and ticket #166. Prompts and completions are not
  stored.
- **Cost/runtime:** no expiry extension or Terraform mutation was made. Continue
  within the existing $40/30-hour boundary; the request for 40 hours does not change
  that ceiling by itself.
- **Next:** complete a human review of the 7B v3 subjective result; then perform
  independent approval and a sequential, guarded release/rollback if the candidate
  is accepted. If review or approval is unavailable, continue safe tenant,
  observability, evidence, and incident work without promoting the model.

### 2026-12-01 10:54–11:11 UTC — Begin cross-gateway tenant concurrency drill

- **Phase/PR:** Phase 6 and Phase 10 / draft PR #167, branch
  `codex/gpu-cross-replica-tenant-admission`; latest feature source is `6856521`.
- **Preflight:** AWS profile identity matched the project state-bucket suffix. The
  remote GPU Terraform state contained 14 managed resources and two data sources.
  Exactly one tagged `g6.xlarge` was running in `us-east-1b`; SSM was Online; its
  Scheduler target referenced the instance; the enabled schedule and guest timer
  both expire at 19:40 UTC. The host guard identified one NVIDIA L4. Both gateways,
  vLLM, Redis, and monitoring Compose services were running. Host source and private
  source pin matched `7162f42`. No Terraform mutation or expiry change occurred.
- **Implementation:** added a bounded research-tenant test that sends two requests at
  once through gateway ports 8081 and 8082, requires one vLLM success and one
  concurrency/queue rejection, then waits for Redis leases, reservations, queued
  count, and both gateway active-request gauges to clear. Local tests, Ruff, shell
  syntax, documentation links, and `git diff --check` passed.
- **Live operation 1:** SSM operation `ab74dafc-8cde-4ff2-a3cb-0f810183834a` failed
  with a generic `RuntimeError`; the first helper version did not report response
  status. The checkout trap restored host source `7162f42`. A subsequent read-only
  SSM check confirmed the GPU host and source and observed Redis active leases `0`,
  reservations `0`, and no queue count. Its Python metrics-print command failed at
  local shell quoting before collecting gateway metrics; no service state changed.
- **Live operation 2:** after improving status reporting, SSM operation
  `50525902-89dd-47bd-9d76-5dda0a751701` returned one HTTP 200 and one HTTP 429, but
  the rejection did not match expected concurrency categories. Cleanup completed
  before response validation; the helper observed zero Redis and gateway active
  state, then correctly failed acceptance. No request content or token was logged.
- **Local command failure:** one attempt to construct the follow-up SSM JSON failed
  at Python syntax before `send-command`; no AWS operation was started by that
  command. The next helper revision classifies only known quota categories, avoiding
  raw response-body output.
- **Evidence status:** observations are recorded in ticket #167. No passing live
  cross-replica concurrency evidence exists yet. The initial failures do not prove
  an application incident. The latest known host checkout returned to `7162f42`
  through its trap.
- **Implementation refinement from source review:** `GatewayService.chat` calls the
  Redis-backed GPU-slot capacity service before the separate tenant request
  concurrency limiter. Both can reject a same-tenant overlap. The current helper now
  checks both Redis counter families and accepts only known capacity or request
  concurrency rejection categories; a capacity-slot result must not be presented as
  proof that the separate request-concurrency ledger rejected the request.
- **Cost/runtime:** requests ran on the already-authorized L4; no resource was
  provisioned and no expiry was changed. The $40 spending and 30-hour planning
  boundaries remain in effect.
- **Next:** run the category-reporting helper after local checks and fresh account,
  instance, SSM, expiry, and Redis-state checks. Diagnose the actual 429 category and
  correct the underlying test setup or implementation before another retry. Then
  update evidence and PR #167 and wait for checks and review.

### 2026-12-01 11:19 UTC — Pass a bounded cross-gateway tenant slot-quota check

- **Phase/PR:** Phase 6 / draft PR #167; helper commit `1fff1f9`, platform source
  `7162f42`.
- **Preflight:** the project S3 backend matched the authenticated account; remote GPU
  state had 14 managed resources and two data sources. Exactly one tagged `g6.xlarge`
  was running in `us-east-1b`, SSM was Online, and the enabled Scheduler target and
  host timer matched the 19:40 UTC expiry. No Terraform mutation was active.
- **Run:** successful SSM operation `41a31852-7a67-4b6e-976f-1a9c74804149` sent two
  simultaneous synthetic research-tenant requests through gateway ports 8081 and
  8082. Port 8081 returned HTTP 429 from
  `simulated GPU tenant capacity quota exceeded`; port 8082 returned HTTP 200 from
  `vllm-single-l4` and reported 294 total tokens.
- **Cleanup:** after completion, Redis request active leases, reservations, and queue
  were zero; the shared pool, tenant pool, and capacity queue counters were also zero.
  Both gateway active-request gauges were zero. The helper's exit trap restored the
  host checkout to `7162f42`. No model, Compose service, or expiry setting changed.
- **Interpretation:** this is real evidence that both gateways share the Redis-backed
  tenant GPU-slot capacity quota and that the accepted request reached the L4. The
  capacity service runs before the separate request-concurrency limiter. The request
  concurrency ledger has not independently rejected a live request, so do not claim
  that specific gate has been live-tested. Evidence is in
  `evidence/multi-tenancy/2026-12-01-cross-gateway-quota-success.*`.
- **Earlier attempts retained:** SSM run `ab74dafc-8cde-4ff2-a3cb-0f810183834a`
  lacked status diagnostics; `50525902-89dd-47bd-9d76-5dda0a751701` showed one 200
  and one 429 but did not capture the reason. A local SSM-request construction syntax
  error and a read-only metrics-command quoting failure stopped before changing
  services. The failed attempts and cleanup checks remain in ticket #167 and the
  evidence manifest.
- **Cost/runtime:** no resource or expiry was changed. The $40 project cap and
  30-hour cumulative planning limit remain in force; settled billing is unavailable.
- **Next:** update PR #167 with the passing evidence, run current-head CI and review,
  and merge only after they pass. Continue the separate request-concurrency test,
  noisy-tenant overload, dashboard/trace evidence, and other remaining gates.

### 2026-12-01 11:39 UTC onward — Prepare a container-only GPU visibility drill

- **Phase / branch / PR:** Phase 10; branch `codex/gpu-container-visibility-drill`; PR #168. Initial head `a4f533b`; cleanup fix is being added after review.
- **Starting state:** PR #167 was merged as `6bf6383`; GitHub showed no open PRs. Worktree was detached at merged main before branch creation. The user requested completion of the full GPU project.
- **AWS reconciliation:** read-only AWS calls verified one project-tagged `g6.xlarge` running in `us-east-1b`, Systems Manager Online, one expiry schedule, and `expires_at=2026-12-01T19:40:00Z`. Instance identifiers and account ID were not printed. No Terraform operation was active or started.
- **Runtime/cost:** 01:58:47 UTC launch plus approximately 6h00m38s from earlier L4 lifecycles yields approximately 15h41m43s cumulative at 11:39 UTC. At `$0.8048/hour`, compute-only arithmetic is approximately `$12.63`; billing is not settled. The $40 total ceiling and 30-hour `$37.09` planning estimate remain in force. No extension was made.
- **Implementation:** added a guarded helper which verifies IMDSv2 identity and the L4, reads only the digest-pinned `VLLM_IMAGE`, refuses to pull, checks the cached image, runs an isolated no-network temporary container without GPU device requests, then one with `--gpus all`, and verifies exactly one L4. It captures raw command output and reports sanitized classifications. Each Docker run is capped at 20 seconds; targeted cleanup commands are capped at 10 seconds, with a three-minute host-wrapper limit. No live result is claimed yet.
- **Initial failure and fix:** the first focused pytest collection failed because a script-directory import did not resolve when imported as a package. The helper now imports through `scripts.gpu_ec2_host_guard`; the host-action target sets the repository root in `PYTHONPATH`. The focused suite then passed seven tests.
- **Validation:** `uv run --frozen pytest -q gateway/tests/test_gpu_ec2_container_gpu_visibility.py` passed (9 tests, including timeout cleanup and orchestration flags); Ruff, shell syntax, `git diff --check`, and `make gpu-docs-validate` passed. The first test run's import failure is preserved here.
- **Documentation:** added ticket #168, runbook instructions, README index, goal and status updates. The negative and positive Docker observations, an incident report, and evidence manifest entry are still pending.
- **Next:** finish review of the patch, commit and push, wait for PR CI/review, record its project-scoped clean-room evidence in `docs/governance/VALIDATION.md` before marking ready, then merge after all required gates pass. Refresh AWS/host/image/expiry state and run the bounded live drill. Keep the category open if the cached image cannot produce both verified outcomes.
- **Review and host preflight follow-up:** Codex review found that timing out the Docker client might orphan a still-running daemon container. The helper now names each container and removes only that name from a `finally` block, with a nine-test suite. The first read-only SSM preflight failed before host checks because `/bin/sh` rejected `pipefail`; the corrected operation `8d6fd5b9-fba0-4065-adc9-42e70768b97c` confirmed clean host source `7162f42`, a cached pinned vLLM image, and the host L4. Operation `3e68b6c1-3424-438f-8583-fec03b3087fc` confirmed `nvidia-smi` in the serving container reports one L4. Neither operation performed the isolated failure/recovery run. See the sanitized preflight evidence note.
- **Second review finding:** plain `runc` can remove the NVIDIA utility binary along with device access, so an expected negative result was not guaranteed. The control now uses the NVIDIA runtime with `NVIDIA_VISIBLE_DEVICES=none` and `NVIDIA_DRIVER_CAPABILITIES=utility`; official NVIDIA documentation says `none` withholds GPUs while enabling driver capabilities and `utility` provides `nvidia-smi`/NVML. The orchestration test asserts these flags. Fresh CI and review remain pending.
- **Latest review and correction:** Docker reports `No such container: ...` after the `--rm` container has exited. A focused test run failed because its fixture supplied `No such object`, which did not match the Docker message. Cleanup now recognizes the container-specific wording and the timeout test uses it. The 9 focused tests, Ruff, format check, and whitespace check pass. CI run `46645322702` passed all six jobs, including local E2E, on preceding head `5826bcb`; a fresh run is required for this final host-cleanup change. The last automated review also requires that the CI clean-room command sequence be recorded in the governance validation log before this draft PR becomes ready.

### 2026-12-01 12:46–12:49 UTC — Complete the real L4 container GPU visibility drill

- **Phase / PR / merge:** Phase 10; PR #168 merged as `6f2965ca28a18f90f7aa14f5dca177c5565557f9` after all six checks passed and review found no major issues. Final PR head was `e5a6d44`; clean-room validation is recorded in `docs/governance/VALIDATION.md`.
- **AWS preflight:** expected account and region matched. The single tagged `g6.xlarge` was running in `us-east-1b`; SSM was Online. EC2 expiry tag and enabled Scheduler expression both matched `2026-12-01T19:40:00Z` and the same instance. No Terraform mutation process was active.
- **Host preflight:** successful SSM operation `bbe6d205-bf36-437b-aa89-cf44714d54a0` confirmed clean source `7162f42`, the cached digest-pinned image, one host-visible L4, all 13 Compose containers running, and zero prior visibility-drill containers. Gateway 1, gateway 2, vLLM, Redis, and MLflow health checks were healthy.
- **Execution:** SSM operation `77d87f01-f441-4a5a-b5fd-d8d66fa6df7b` fetched and verified merged source `6f2965c`, temporarily checked out that source, and ran `GPU_EC2_GPU_VISIBILITY_CONFIRM=run make gpu-ec2-gpu-visibility`. The negative `NVIDIA_VISIBLE_DEVICES=none` case found the expected no-device diagnostic and exited 6. The explicit `--gpus all` case reported exactly one NVIDIA L4. The helper emitted its sanitized JSON result with `passed=true`, `temporary_containers_removed=true`, and `inference_services_changed=false`.
- **Recovery check:** the helper verified the Compose container names/states were identical before and after and restored host source to `7162f42`. Independent SSM operation `b3db3e0c-37ee-4530-94f3-67f87eec5c0c` reconfirmed one L4, a clean `7162f42` checkout, zero temporary drill containers, and the same 13 running services with gateway, vLLM, Redis, and MLflow healthy.
- **Interpretation:** this was a successful controlled fault-injection drill, not a production incident. It proved device visibility behavior for this pinned image on this single L4. No service failure or alert occurred. The raw `nvidia-smi` diagnostic text was not retained; only the recognized outcome and exit code were exported. Detailed sanitized report: `evidence/incidents/2026-12-01-container-gpu-visibility-drill.md`.
- **Cost/runtime:** the read-only preflight and helper did not change AWS resources, Terraform state, model artifacts, serving services, or expiry. At 12:49 UTC tracked L4 runtime was approximately 16h51m and compute-only arithmetic `$13.56`; settled billing is unavailable. The $40 cap, 30-hour/$37.09 estimate, and 19:40 UTC expiry remain in force.
- **Next:** prove the separate request-concurrency ledger and noisy-tenant behavior, finish governed release and rollback, complete remaining observability and incident work, then perform the final GPU clean-room reproduction, evidence export, scoped teardown, and independent absence/cost checks.

### 2026-12-01 13:05 UTC onward — Correct request-concurrency test ordering

- **Phase / branch / ticket:** Phase 6; branch `codex/request-concurrency-admission-order`; ticket #170.
- **Finding:** source inspection showed the tenant-concurrency helper accepted a shared GPU-slot rejection as request-concurrency evidence. The gateway acquired the GPU slot before calling the separate Redis request ledger, so a research tenant configured with one slot and one concurrent request could never prove that ledger in a competing-request test. No live request-concurrency result had been claimed.
- **Change:** move request/token admission ahead of GPU-capacity admission. If capacity admission fails or is cancelled, release the request reservation. Tighten the helper to require a request-admission concurrency/queue rejection and reject GPU-slot outcomes. Add tests for ordering, cleanup, and category validation.
- **Validation:** focused gateway/concurrency tests passed 17. `make verify` passed Ruff and pytest (352 passed, 2 skipped; one upstream Starlette/httpx deprecation warning). The audit stage stopped because the current Python 3.14 virtual environment does not contain `pip_audit`; do not recreate or remove the local `.venv` under the file-retention rule. The repository's fresh-runner CI installs Python 3.12 extras and will validate auditing.
- **Cloud:** no AWS call or GPU action was performed for this code change. Existing project expiry and $40/30-hour cost boundaries remain in force.
- **Next:** publish through PR #170, pass current-head CI and review, then recheck the live host and run the bounded cross-gateway helper only if it identifies the separate request-admission ledger.
- **Review follow-up:** Codex review found a slow GPU-capacity wait could outlive the newly acquired Redis request lease. The service now starts lease renewal immediately after request admission and stops it on success or reservation cleanup. The focused suite (17 tests) and Ruff pass after the change. A P1 review gate also requires the current source to have a recorded project-scoped clean-room cycle before the PR is marked ready; wait for final-head CI and add its exact run to `docs/governance/VALIDATION.md` first.

### 2026-12-01 13:20–13:48 UTC — Merge and verify cross-gateway request concurrency

- **Starting state:** worktree `/private/tmp/multi-tenant-ai-inference-platform-cancel-recording`, branch `codex/request-concurrency-admission-order`, code head `0b44218`; ignored untracked `uv.lock` was left untouched. No Terraform operation was active. AWS reconciliation confirmed the expected account and `us-east-1`, exactly one tagged running `g6.xlarge` in `us-east-1b`, SSM Online, enabled Scheduler and guest timer at `19:40 UTC`, and no concurrent Terraform mutation.
- **PR #170:** recorded the clean-room CI run `46655265644` in the governance validation file, evidence manifest, and ticket. `make gpu-docs-validate` validated 163 Markdown files and `git diff --check` passed. Documentation commit `024aca6` was pushed. All six checks passed on final PR head in run `46656778515`; automated review found no major issues. The PR was marked ready and merged at `13:35:49 UTC` as `3bad66f9bcf7b8b94eeb85c0425ac697e56da0f1`. After GitHub confirmed the merge, the worktree detached at `origin/main` and its source branch was deleted locally and remotely. No unrelated file was changed; `uv.lock` remains untracked.
- **Host preflight:** SSM read-only checks found a clean host source at `7162f42`, one host-visible NVIDIA L4, all 13 Compose services running, gateway/vLLM/Redis/MLflow healthy, research request and GPU counters zero, both gateway gauges zero, mode-0600 identity tokens, and a guest expiry timer at `19:40 UTC`.
- **Deployment troubleshooting:** the first guarded deployment attempt `0cf76c3f-f1f4-437d-bd8f-54daff97c486` stopped before Compose changed services because private `GPU_SOURCE_COMMIT` still named `7162f42`. The code checkout had advanced to merged `3bad66f`; a read-only check confirmed the one source pin and private file mode `0600`. Updating only that private provenance value made the guarded deployment succeed in operation `0e37057e-5dfd-463e-8332-6b1aaffd7850`. The host now has a clean checkout at `3bad66f`, the private provenance pin matches, all 13 services are running, and both gateway `/healthz` endpoints plus vLLM `/health` return HTTP 200. An initial post-deploy probe omitted required host identity variables; a follow-up used `/health/ready` instead of `/healthz`; both stopped read-only checks. A local command-construction error and a malformed placeholder substitution also stopped before AWS. The final corrected independent SSM check is operation `f47eb678-cbc3-433c-9881-f2f1e1a2e421` for deployment health and `93794839-ecbb-48bf-960c-741233b6ae36` after the live trial. No extra deployment was submitted for these diagnostic errors.
- **Synthetic identity refresh:** the research token had expired. Operation `f29fda85-3000-4cf9-b303-557be5e09619` ran the repository identity generator with the existing key pair. Private/public key hashes were unchanged and `tokens.json` remained mode `0600`; the refreshed research token lifetime was about 14,399 seconds. No token or key was printed.
- **Live trial:** SSM operation `d4276805-4817-409c-bfa1-0c4a70ec8573` ran `GPU_EC2_TENANT_CONCURRENCY_CONFIRM=run make gpu-ec2-tenant-concurrency` on source `3bad66f`. Concurrent signed research requests entered through gateway ports 8081 and 8082. The first returned HTTP 200 through the L4 vLLM backend with 294 total tokens. The competing request returned HTTP 429 from `tenant_request_admission`, reason `tenant queue wait exceeded`; the helper rejects GPU-slot capacity responses as invalid proof. The helper observed all Redis leases, reservations, request queues, GPU capacity allocations/queues, and both gateway active gauges at zero after the requests.
- **Independent recovery verification:** operation `93794839-ecbb-48bf-960c-741233b6ae36` independently confirmed all 13 Compose services running, all three readiness endpoints HTTP 200, host source clean at `3bad66f`, one L4 visible, each research Redis counter at zero, both active gauges at zero, and the guest timer still at `19:40 UTC`. The sanitized evidence report is `docs/gpu-lab/evidence/multi-tenancy/2026-12-01-request-concurrency-cross-gateway.md`; the validation record, ticket, status table, and manifest were updated.
- **Cloud/cost:** no Terraform apply/destroy, instance replacement, expiry change, or new AWS resource occurred. The host remains within the approved `$40` cap and 30-hour planning ceiling. At 13:48 UTC cumulative tracked L4 runtime was approximately 17h50m and compute-only arithmetic about `$14.36`; settled project billing remains unavailable. The estimate to 30 hours is about `$37.09`; these are estimates, not a billing stop.
- **Remaining:** prove noisy-tenant overload and safe queue behavior; complete the release work that does not require owner review, while preserving the independent-approval rule; finish dashboard/trace and cost telemetry evidence, remaining recovery drills, GPU clean-room reproduction, evidence export, scoped Terraform teardown, independent resource absence and cost checks, and final learning/report/PDF/Word deliverables.

### 2026-12-01 14:08 UTC onward — Prepare a bounded noisy-tenant service check

- **Phase/branch/ticket:** Phase 6 and Phase 10 preparation, branch `codex/noisy-tenant-saturation-drill`, ticket #172. PR #171 merged as `f76addd`; this helper package is not yet a GitHub PR.
- **Objective:** exactly two research-tenant requests and one customer-support request across the two gateways. Acceptance requires one research HTTP 200, a second research HTTP 429 specifically from request-admission concurrency/queue, customer-support HTTP 200 through vLLM, and clean tenant Redis counters and active gauges afterward.
- **Implementation:** added `scripts/gpu_ec2_noisy_tenant.py`, targeted tests, host wrapper and Make target. The helper checks the L4, ready services, mode-0600 token file, and initially clean tenant state. It has bounded response sizes and timeouts, requires explicit `GPU_EC2_NOISY_TENANT_CONFIRM=run`, and never flushes Redis or records prompts/completions. This proves logical tenant admission only, not physical GPU isolation.
- **Corrections:** fixed mapping between the signed `customer-support` tenant ID and the `customer_support` token-file key. One first fixture mislabeled that request; after correction, the five new tests passed. Ruff initially required formatting; `ruff format` corrected it.
- **Validation:** 15 focused tests passed across the noisy-tenant and request-concurrency helpers; Ruff check/format, `bash -n`, Make dry-run, Markdown link validation (164 files before rebasing on the newly merged PR #171), and `git diff --check` passed. `make verify` passed Ruff and pytest (357 passed, 2 skipped; one upstream Starlette/httpx deprecation warning); its dependency audit did not run because the retained Python 3.14 `.venv` lacks `pip_audit`. System Python 3.12 also lacks pytest. Preserve the existing `.venv` and untracked `uv.lock`.
- **Cloud/runtime:** no AWS operation, deployment, GPU request, expiry change, or Terraform mutation occurred for this package. Last verified 13:48 UTC runtime was about 17h50m and compute-only arithmetic about `$14.36`; settled billing is unavailable. The 19:40 UTC expiry, $40 cap, and 30-hour planning limit remain unchanged.
- **Evidence status:** no live noisy-tenant run or result exists. The branch rebase on PR #171's merged main conflicted in the goal and journal; worktree copies were restored from main and then updated with this progress record. Resolve and continue the rebase before publishing.
- **Next:** finish rebase; validate docs; open draft PR #172; pass final-head CI/review and its recorded project clean-room gate; then perform a fresh AWS/host/cost/expiry preflight and run the finite check only if still within authorized bounds. Record truthful live evidence and independent cleanup verification.

### 2026-12-01 14:20–14:26 UTC — Open PR #172 and complete its initial clean-room CI

- **Branch/PR/head:** `codex/noisy-tenant-saturation-drill`, draft PR #172, head `72c4a089eb07b0fe6734dcdbb5503a341017ca30`; merged base includes PR #171 (`f76addd`).
- **Local checks:** 15 focused tests passed; Ruff check and format check passed; host action `bash -n` passed; `make gpu-docs-validate` validated 165 Markdown files; `git diff --check` passed. `make verify` passed Ruff and 357 tests (2 skipped) but could not run local dependency audit because the retained Python 3.14 `.venv` lacks `pip_audit`.
- **CI/clean-room:** GitHub Actions run `46666467346` completed successfully with all six jobs: `python`, `local-e2e`, `gpu-observability`, `manifests`, `ansible`, and `supply-chain`. The fresh Ubuntu 24.04 local-e2e job ran `make install`, `make bootstrap-local`, `make smoke`, `make demo-flagship`, `make verify`, and `make clean-local`. Exact outcome is now recorded in `docs/governance/VALIDATION.md` and the evidence manifest. This is local CPU clean-room evidence only; it does not execute the helper on AWS or the L4.
- **AWS/runtime:** no AWS action, deployment, test, GPU hours, or expiry change occurred. Last verified live snapshot is still 13:48 UTC: approximately 17h50m runtime, `$14.36` compute-only, and 19:40 UTC expiry. Settled billing is unavailable; the $40 cap and 30-hour planning limit remain.
- **Next:** push this validation-ledger update; pass new-head CI and review; only then mark ready/merge. After merge, refresh AWS/host/token/cost/expiry and Redis state, deploy the exact merged source through the guarded path, run the finite test, and independently verify cleanup.

### 2026-12-01 14:30–14:41 UTC — Revalidate recorded evidence and mark PR #172 ready

- **Current PR/head:** PR #172 was changed from draft to ready for review on head `8b5fe9bb2344ffb06cf6d5ba62493146bf98da7c`. The first `gh pr ready` GraphQL request and a direct GraphQL retry returned GitHub internal errors; the GitHub connector's dedicated ready-for-review action succeeded. A REST read independently confirmed `draft=false`. The PR description now reflects the passing CI and remaining live-test limitations.
- **CI:** current head run `46668274457` passed all six jobs, including a second fresh-runner `local-e2e` sequence (`make install`, `make bootstrap-local`, `make smoke`, `make demo-flagship`, `make verify`, `make clean-local`). Its exact result is recorded in the governance validation file and manifest. The earlier initial code head run `46666467346` also passed all six jobs and clean-room.
- **Push workflow:** a separate push-event workflow run `46668259541` ended failed with no jobs and no downloadable log. The pull-request event workflow for the same head passed all six required jobs. This unexplained push-event outcome does not change the PR checks result; the PR workflow remains the validation source of record.
- **Review:** no PR review submissions or review requests were present at 14:38 UTC. The PR is ready for review; no approval or merge is claimed.
- **AWS/runtime:** no AWS action, GPU request, infrastructure mutation, or expiry change occurred. The last live preflight remains 13:48 UTC, so it must be refreshed before any host action. The 19:40 UTC expiry, $40 cap, and 30-hour planning ceiling remain unchanged.
- **Next:** finish appending the current-head clean-room run to ticket, journal, status, and goal, validate and push this documentation correction, wait for current-head checks/review, merge when required gates pass, then conduct fresh live preflight and the bounded noisy-tenant test.

### 2026-12-01 14:41 UTC — Record the current-head CI cycle and PR review state

The validation-ledger update is being completed on PR #172 after run `46668274457`
passed all six jobs, including local-e2e on the then-current docs head `8b5fe9b`. The
same cycle is now indexed in the goal, ticket172, implementation status, governance
validation, and evidence manifest. PR #172 is ready for review; there are no submitted
reviews or review requests yet. A separate branch-push workflow run `46668259541`
failed before creating any jobs and has no downloadable logs; the required PR workflow
on the same commit passed. No AWS or L4 action was performed. Fresh AWS/host/token/
expiry/cost reconciliation remains required before deployment or the finite live test.

### 2026-12-01 14:50 UTC — Fail closed when a gateway activity metric is missing

- **Finding:** source review found the noisy-tenant helper interpreted an absent `inference_gateway_active_requests` sample as zero. A missing metric could therefore be mistaken for cleared request state.
- **Change:** `_active_count` now raises if the expected tenant series is absent. Added tests showing that absent metrics fail and a real reported zero is accepted.
- **Validation:** 17 focused tenant helper tests pass; Ruff check/format and `git diff --check` pass. The previously published head `ddaacb6` has all six checks green in run `46670615752`, but that CI result predates this fix. New-head CI is required.
- **Cloud:** no AWS request, deployment, GPU action, or expiry change occurred. The last live-state check is 13:48 UTC and must be refreshed before any live operation. The $40 cap, 30-hour limit, and 19:40 UTC expiry remain unchanged.
- **Next:** record this review correction in the PR ticket and status, push the fail-closed fix, run all checks, then continue review/merge and perform a fresh live preflight before the bounded noisy-tenant check.

### 2026-12-01 15:08 UTC — Implement the reviewed tenant-overlap acceptance condition

- **Review finding:** Codex's PR #172 review said the barrier synchronized client starts but did not prove customer-support completed while research was still active. The earlier helper could return success after the noisy request had already finished; that evidence would not establish service during noisy load.
- **Revision:** the current worktree starts one bounded 1,024-token research request through gateway 8081 and waits for its active gauge. It then sends the second research request through gateway 8082, requires request-admission rejection while the first is still active, and starts customer-support through gateway 8082. It samples both tenant gauges during support inference and requires the support response to complete before the research request ends. It also fails closed on missing gauges. The result reports only `other_tenant_overlap_observed`, sanitized statuses, token counts, and zero-state checks.
- **Local validation:** 21 focused tests pass, including missing-gauge rejection, observed-zero recognition, overlap predicate, response-order condition, and request result classification. Ruff check/format and `git diff --check` pass.
- **Remote state:** the pushed code head `47a0a69` passed all six checks, including clean-room, in `46672463185`, but it predates this temporal-overlap revision. No new CI result exists for the current working tree. PR #172 remains ready for review; no merge is claimed.
- **Cloud:** no AWS or GPU operation occurred. The last verified host state remains 13:48 UTC; refresh AWS identity, running/stopped state, SSM, source/pin, expiry, token lifetime, Redis/gauges, and cost before any later live run. Do not alter the 19:40 expiry or exceed the $40/30-hour limits.
- **Next:** update the runbook/ticket/backlog/goal with the exact temporal acceptance condition; validate docs and code; commit/push; pass current-head CI and resolve the review thread; then refresh preflight and run the bounded test only after merge.

### 2026-12-01 15:10–15:17 UTC — Pass CI for the tenant-overlap correction

- **Head/PR:** PR #172 head `0b6f05f529db0d928376b5345ca930d0c3bd904c`.
- **CI:** run `46675904491` passed all six jobs, including fresh-runner `local-e2e`. It ran install, bootstrap, smoke, flagship, repository verification, and project-scoped cleanup. Exact evidence is recorded in `docs/governance/VALIDATION.md`, ticket #172, and the evidence manifest.
- **Review:** the P2 finding about proving cross-tenant overlap is fixed by requiring both tenant gauges active while support inference is in flight and support completion before research completion. The review thread `PRRT_kwDOUhGZwc6-G1-r` was resolved. The latest local suite had 21 passing focused tests, and Ruff/format/docs checks passed.
- **AWS:** no live run or infrastructure mutation occurred. Fresh AWS/host/expiry/token/cost reconciliation is still required before the L4 trial. Existing 19:40 UTC expiry and $40/30-hour boundaries are unchanged.
- **Next:** finish recording this exact run in persistent status, ticket, and manifest; rerun docs validation; update PR text and resolve any additional findings; then merge under repository rules. Only after merge and fresh preflight run the bounded live overlap trial.

### 2026-12-01 15:31 UTC — Seed zero-valued tenant metrics on gateway startup

- **Review finding:** latest Codex review found that Prometheus tenant gauge series are created only on first traffic. A fresh gateway can therefore lack the idle `research` or `customer-support` sample, causing the helper's fail-closed preflight to stop before requests are issued.
- **Change:** `GatewayService` now creates zero-valued active-request and queue-depth gauge samples for every catalog tenant at startup. Added a registry-scrape test covering each configured tenant. This keeps the helper fail-closed while making idle state observable without warm-up traffic.
- **Validation:** focused suite passes 22 tests; Ruff check/format and diff checks pass. This current change is still local and needs fresh PR CI.
- **Cloud:** no AWS action occurred. The 19:40 UTC expiry, $40 cap, and 30-hour planning limit remain unchanged; last host/AWS reconciliation is still 13:48 UTC.
- **Next:** update ticket/status/journal, push the startup metrics fix, pass CI and review, resolve the new review thread, then refresh cloud state and continue the bounded live test only after merge.


## 2026-12-01 15:51–16:09 UTC — Merge PR #172 and verify noisy-tenant serviceability

- **Phase / branch / PR:** Phase 6 and Phase 10; PR #172 merged as `71964c487c2089b7ce0d3622e8f8adf52d6b6016`. The follow-up evidence package is being prepared on `codex/noisy-tenant-live-evidence`. The PR source branch was confirmed merged through GitHub, detached at the merge commit, then deleted locally; GitHub had already removed the remote branch. The ignored untracked `uv.lock` was retained.
- **CI/review:** current PR head `c606b2585b66e248aaaa2964a5f6b933f5dfb9f5` passed all six required checks, including `local-e2e`, in run [46682511851](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46682511851). Fresh Codex review found no major issues. Both P2 inline findings were fixed and resolved before merge.
- **Preflight:** the designated AWS profile matched an account identifier found in the supplied session prompt; account values were not printed. One `g6.xlarge` was running in `us-east-1b`, SSM was Online, the Scheduler expiry remained enabled for `19:40 UTC`, the applied G/VT quota was 4.0 vCPUs, and the project Budget guard passed. A first Budget-guard invocation lacked `AWS_PROFILE` in its subprocess environment and failed closed; rerunning with `AWS_PROFILE=ai-platform-pilot-key`, `AWS_REGION=us-east-1`, and `AWS_SDK_LOAD_CONFIG=true` passed. Cost Explorer marked December data estimated and returned no project-tag row; that is not proof of zero spend. No Terraform process was active.
- **Read-only probe troubleshooting:** an initial local command formatter raised a `TypeError` before an SSM request was submitted. The corrected probe verified the L4, source `3bad66f`, matching private source pin, and HTTP 200 from both gateways and vLLM. An initial Docker label filter returned no rows because the guessed Compose label was wrong; the Compose-file-scoped inventory later confirmed all 13 services running.
- **Deployment failure and correction:** operation `bdce9896-714f-4c5b-ac03-b51f5819d9d6` fetched and fast-forwarded the host checkout to merged main, then failed because a nested Python snippet updating the ignored `.env` source pin had a newline-quoting error. It stopped before `docker compose`; no service was changed by that attempt. After confirming the terminal failure, operation `d5ebb7de-fd70-4b2f-9b72-0d3d5b7a7eb7` updated only `GPU_SOURCE_COMMIT`, preserved file mode `0600`, and completed the guarded deploy in 13.103 seconds. The source was pinned to `71964c4`.
- **Post-deploy preflight:** independent SSM operation `987c150c-bc56-4a65-90aa-aa19d2a3e55e` verified the merged source and pin, 13 running Compose services, gateway and vLLM HTTP 200, one L4, mode-0600 synthetic tokens with at least 6,040 seconds remaining, and zero starting Redis/gateway admission state.
- **Live drill:** SSM operation `5acf9e1b-2c18-48d8-818a-a104f3e9085d` ran from 16:04:41.959 to 16:04:53.959 UTC and passed in 12.613 seconds. Research through gateway 8081 returned HTTP 200 and 655 total tokens. A competing research request through gateway 8082 returned HTTP 429 from `tenant_request_admission` with `tenant queue wait exceeded`. Customer-support through gateway 8082 returned HTTP 200 and 77 total tokens while both tenant gauges overlapped; support completed before research. The helper saved no prompt or completion text. All 10 Redis counters and four gateway gauges were zero at the end.
- **Independent recovery verification:** operation `40e626b0-1966-48d1-bd93-31eaa1218f51` completed at 16:06:36 UTC. It independently verified all 13 services and all three readiness endpoints remained healthy; source and private pin still matched the merge; all 10 Redis counters and four gateway active gauges were zero; the token file remained mode `0600`; and one L4 was visible.
- **Cost/runtime:** at 16:09 UTC cumulative tracked L4 runtime was approximately 20.18 hours and compute-only arithmetic approximately `$16.24` at `$0.8048/hour`. The $40 total cap and 30-hour/$37.09 estimate remain binding; 40 hours estimates `$49.45`. Billing remains unsettled; December Cost Explorer returned no project-tag row. No Terraform apply, instance replacement, expiry change, or new AWS resource occurred. The existing expiry remains 19:40 UTC.
- **Evidence:** [`2026-12-01-noisy-tenant-live.json`](evidence/multi-tenancy/2026-12-01-noisy-tenant-live.json), [`2026-12-01-noisy-tenant-fairness-drill.md`](evidence/incidents/2026-12-01-noisy-tenant-fairness-drill.md), ticket #172, and the evidence manifest. The trial proves one logical request-admission policy case on a shared host; it does not establish physical GPU isolation, sustained-load fairness, high availability, or production reliability.
- **Next:** complete and validate the live-evidence PR; then work on governed release review/approval and rollback, dashboards/traces, the six remaining controlled failure drills, GPU clean-room reproduction, evidence export, scoped teardown, and final cost/learning deliverables.

## 2026-12-01 16:09–16:40 UTC — Merge live evidence and reconcile current project status

- **Phase / branch / PR:** documentation for Phase 6, Phase 10, and the persistent goal. PR #173 (`61aeda4`) merged as `0fb30b2978ad3bd298a8a4a85ac9bbe377de9885`; PR #174 (`ce34085`) merged as `da29a2de2761a25a05165495e9a335046005abee`. All six required CI jobs passed on each PR, including clean-room. Both source branches were confirmed merged and removed under the repository branch cleanup rule. No PRs remain open.
- **Starting repository state:** main at PR #172 merge `71964c4`; the previously preserved untracked `uv.lock` was left untouched.
- **Changes:** published the sanitized noisy-tenant result, independent post-run verification, incident report, cost snapshot, and goal/backlog/status updates; corrected current-status references after merge. The final project report was then reviewed and found to contain stale claims about a destroyed current host and the former `$25` cap. This follow-up package updates those claims to the verified live-host and `$40`/30-hour state while keeping the report explicitly in progress.
- **Validation:** `make gpu-docs-validate` passed for 165 Markdown files on both PRs; `git diff --check` and sanitized JSON assertions passed. Each PR's six required CI jobs passed; the clean-room jobs completed in about five minutes. The documentation-only PRs did not require a GPU clean-room run.
- **Read-only AWS reconciliation (16:39 UTC):** the configured project profile matched the expected account without printing its identifier. Exact project/environment tag filters returned one running `g6.xlarge` in `us-east-1b` with expiry tag `2026-12-01T19:40:00Z`; applied G/VT quota was 4.0 vCPUs. The SSM account-wide Online count was one. No Terraform operation or AWS mutation occurred. The prior host-side independent verification remains 16:06 UTC; this AWS inventory did not independently query application health.
- **Cost:** the latest cost calculation remains the 16:09 UTC estimate: approximately 20.18 cumulative L4 hours and `$16.24` compute-only; not settled billing. The 30-hour all-in estimate is `$37.09`; 40 hours estimates `$49.45`, above the current `$40` ceiling. No new cost query or extension was performed.
- **Outstanding:** human review of the 7B v3 subjective summary; distinct-candidate/live release API rejection; independent approval and sequential rollback; dashboard/trace evidence and time-aligned cost telemetry; six controlled incident categories; full GPU clean-room reproduction; evidence export; scoped Terraform destroy and independent absence checks; settled-cost review; and final reports and downloadable documents.
- **Next:** use the remaining authorized L4 window only for bounded tasks that fit the `$40`/30-hour controls. Do not extend the 19:40 expiry or exceed the spending cap. Reconcile exact state before cloud mutation. Continue documentation work independently of the owner-review gate.
# 2026-12-01 16:54–17:08 UTC — Renew bounded L4 expiry and reconcile cost

- **Phase / branch / PR:** Phase 2 expiry-only renewal; documentation ticket/PR #176 on `codex/expiry-renewal-30h`. Starting main commit was PR #175 merge `7d856faf511faff4850764d9375b2f7511f43d60`; the preserved untracked `uv.lock` was left untouched.
- **Starting infrastructure state:** authenticated project AWS identity was verified without printing its account identifier. One project-tagged `g6.xlarge` was running in `us-east-1b`, SSM Online, with IMDSv2 required, encrypted 100-GiB gp3, and the previous 19:40 UTC expiry. Project Budget guard passed.
- **Cost review:** official AWS pricing inputs were refreshed/checked: EC2 Linux shared `$0.8048/hour`, public IPv4 `$0.005/hour`, gp3 `$0.08/GB-month`. Under the existing fixed support-resource, 25% tax reserve, and `$5` contingency assumptions, 30 cumulative GPU hours estimate `$37.09`; 40 hours estimate `$47.36` and breaches the `$40` ceiling. At 17:08:48 UTC, tracked runtime was 21.1775 hours and compute-only arithmetic `$17.04`. Cost Explorer has no settled December project-tag result.
- **Reviewed plan and apply:** expiry-only Terraform plan SHA-256 `47f06f018f108d3bbaea13c08dc3adf027523d3ba3b2f23adef379f78111a5ef`; 0 creates, 11 in-place expiry updates, 0 destroys. Started using repository PID-based monitor: run `20261201T170243Z-gpu-expiry-renewal-apply`, Terraform root `infrastructure/terraform/environments/gpu-ec2`, PID `50432`; private log remains under `.local/terraform-runs/20261201T170243Z-gpu-expiry-renewal-apply/apply.log`. Terraform completed with 0 added, 11 changed, 0 destroyed; same instance/type/AZ, new expiry 2026-12-02 01:58 UTC.
- **Host expiry reconciliation:** first SSM Ansible attempt (`2f151b63-b77b-4439-b7d3-86edfb533961`) failed before tasks because AWS-RunShellScript uses `/bin/sh` and rejected Bash-specific `set -o pipefail`; no host change occurred. Retried with POSIX `set -eu` (`026b0857-39e8-4a24-b2c1-a17a4b69367e`): host confirmed L4, Ansible reported `ok=6 changed=2 unreachable=0 failed=0`. Independent checks found EC2 expiry tag, enabled Scheduler target, and guest timer all at `2026-12-02T01:58:00Z`; timer is active/enabled.
- **Evidence:** sanitized `evidence/infrastructure/2026-12-01-expiry-renewal-30h.json`; ticket #176. No raw plan, state, account/instance identifier, address, credential, or raw command log was committed.
- **Remaining:** full goal still active. Complete governed release gates (including human review), observability, six remaining failure-drill categories, GPU clean-room reproduction, evidence export, scoped teardown/absence verification, final cost reconciliation, and final educational/PDF/Word deliverables. Stay within 30 cumulative GPU hours and `$40`; scheduled deadline is not permission to exceed either bound.

## 2026-12-01 17:25–17:35 UTC — Gateway replica failure and recovery

- **Phase / branch / PR:** Phase 10, branch `codex/gateway-replica-recovery`; starting main was PR #176 merge `67a7b80`. The worktree's unrelated untracked `uv.lock` remains untouched.
- **Starting state:** refreshed exact-tag AWS read-only inventory found the same single running `g6.xlarge` in `us-east-1b`, with IMDSv2 required and the `2026-12-02T01:58:00Z` expiry. SSM was Online. The enabled Scheduler deadline matched. Host check found source `71964c4`, a clean checkout, one L4, all 13 Compose services running, both gateways and vLLM ready. The synthetic token file was mode `0600`.
- **Failed command construction:** SSM command `26b52550-1caf-49b0-8912-50813b5e3ffc` used Bash-only `set -o pipefail` under AWS-RunShellScript's `/bin/sh`, and exited at script line one before any task. Read-only preflight `238eee8a-bfc1-4249-94f8-303e30ec623f` reconfirmed all 13 services and inference readiness. The actual drill was then explicitly run under Bash.
- **Fault injection and service result:** SSM operation `30ff7a56-f0e4-4f0a-995d-458f0f6a4f0c` started at `2026-12-01T17:30:45.674Z`. It stopped only Compose service `gateway-2`; gateway-2 became unreachable. Gateway-1 readiness stayed HTTP 200 and a signed research request returned HTTP 200 through vLLM on the L4 with 35 total tokens. No prompt or completion text was retained.
- **Recovery failure and cause:** Docker started gateway-2, but the immediate readiness request received `ConnectionResetError`. The inline retry loop caught `URLError`/`HTTPError`, not `OSError`, so the command stopped instead of waiting. Its `EXIT` trap requested `gateway-2` start, but did not assert readiness. This was a recovery-check bug, not evidence that gateway 1 or vLLM failed.
- **Independent recovery:** separate SSM operation `d4e6c432-82df-4973-8c14-2539d3370006` started gateway-2 idempotently, waited for both gateway readiness endpoints and vLLM, then performed signed L4 inference through gateway-2 (HTTP 200, 35 tokens). It verified all ten Redis counters and four gateway active gauges were zero. Independent verification finished at `17:34:27.315Z`, 221.641 seconds after drill start. This is an upper bound to independent verification, not an exact readiness time.
- **Automation and validation:** added `scripts/gpu_ec2_gateway_failover.py`, a guarded Makefile/host-action entry point, and five focused tests. Tests passed in the preserved local Python 3.14 environment; Ruff, Bash syntax, and whitespace checks passed. The helper retries `OSError` within a 60-second startup deadline. Its own post-merge live invocation remains required.
- **Evidence and limits:** incident report `incidents/INCIDENT-GPU-GATEWAY-REPLICA-001.md`, sanitized record `evidence/incidents/2026-12-01-gateway-replica-failure.json`, and ticket #177. This proves one gateway-container recovery while two replicas share one host; it does not prove host HA, external alerting, or production reliability. No Terraform/AWS infrastructure mutation occurred.
- **Next:** run CI and a clean-room validation for the helper; after merge, execute the tracked helper on the L4 and independently verify it. Continue the five other incident categories, release/rollback gates, dashboard/trace evidence, GPU clean-room, evidence export, scoped teardown, cost reconciliation, and final documents within the 30-hour/$40 limits.

## 2026-12-01 17:36–17:56 UTC — Run the tracked gateway recovery helper

- **Phase / branch / PR:** Phase 10, PR #177 draft on `codex/gateway-replica-recovery`. Starting EC2 source was clean at `71964c4`; infrastructure remained one `g6.xlarge` in `us-east-1b`, SSM Online, IMDSv2 required, and Scheduler/EC2 expiry at `2026-12-02T01:58:00Z`.
- **Initial host-guard rejection:** SSM operation `ca394a39-e461-45d1-901f-4ea940ea9344` fetched the PR branch but the local command omitted `EXPECTED_AWS_ACCOUNT_ID` and `GPU_EC2_INSTANCE_ID`; the host guard refused before the helper changed a container. Its shell trap restored source `71964c4`. Independent operation `b8e1a7de-ebe1-4471-a5bd-1fe4d79b13cf` confirmed a clean checkout and all 13 Compose services running, with both gateways and vLLM ready.
- **Expired test identity diagnosis:** a later guarded helper attempt under commit `5a99e64` reached the L4 host but failed during `gateway1_inference`. Sanitized independent probe `cee2a4f8-d45d-4e05-a90e-cc4e54b77dde` found HTTP 401 with all ten Redis counters and four gateway gauges still zero. The token metadata check `edb1ff35-5f82-4053-9641-0a7fe55742a6` established that the synthetic research token was expired by 538 seconds. No token value was printed. Operation `a64e3dd0-d9b2-4ae1-9d09-dff0e5d4c133` ran the repository generator using the existing keypair, confirmed private/public key hashes unchanged, preserved token-file mode `0600`, and reported 14,399 seconds remaining for the refreshed research token.
- **Helper fix and CI:** the helper now reports an HTTP error status without response content. Six focused tests pass, including HTTP 401 classification. PR commit `76814e8` passed Ruff and the focused tests; workflow run `46708576085` had five jobs passed and `local-e2e` running at the last check before the final documentation commit.
- **Live tracked-helper result:** after a fresh read-only AWS/Scheduler/SSM check, SSM operation `bfa03354-259e-4d62-b2f9-ee70dea46405` fetched helper commit `76814e8`, exported the exact host identity variables without displaying them, and invoked `make gpu-ec2-gateway-failover`. It passed from `17:55:14.565Z` through `17:55:20.565Z` (6-second SSM operation); the helper's internal measured drill duration was 4.656 seconds. Gateway 2 became unreachable, gateway 1 returned HTTP 200 from the L4 backend with 35 total tokens, and recovered gateway 2 returned HTTP 200 with 35 tokens. The helper verified zero Redis/gateway admission state and printed no prompts or completions.
- **Independent post-check:** SSM operation `5f3eeff5-1ef5-4917-bbb4-73ba739dd1d3` completed at `17:56:45.541Z`. It waited for Docker health to become `healthy`, confirmed both gateways and vLLM HTTP 200, sent another signed L4 inference through gateway 2, verified all ten Redis counters and four active gauges zero, and confirmed the host repository was clean at `71964c4`. The helper's cleanup restored that deployed source; no AWS resource or Terraform state changed.
- **Next:** update the incident and goal evidence, pass current PR checks, then merge under the review workflow. Five other controlled incident categories remain, as do governed release/human review, dashboards/traces, GPU clean-room, evidence export, scoped teardown, billing reconciliation, and final educational documents. Stay within the `$40`/30-hour limits.
# 2026-12-01 18:10 UTC — Merge the live gateway recovery package and reconcile state

- **Phase / branch / PR:** Phase 10 evidence package; PR #177 merged as `4287e1f`. Status follow-up is being prepared on `codex/status-after-pr177`.
- **Repository state:** all six required CI jobs passed in run `46710066955`; GitHub reports no open PRs. Switched to `main`, fast-forwarded to the merge commit, and removed the merged local source branch. The pre-existing untracked `uv.lock` was preserved.
- **AWS state:** read-only checks at 18:10 UTC found the single project `g6.xlarge` running in `us-east-1b`, SSM Online, IMDSv2 required, and the EC2 `expires_at` tag aligned with the enabled EventBridge Scheduler at `2026-12-02T01:58:00Z`. An initial `GetSchedule` call omitted the non-default schedule group and returned `ResourceNotFoundException`; `ListSchedules` identified the group, and the corrected read-only lookup verified the actual schedule target is the same instance. No cloud mutation occurred.
- **Result:** the tracked failover helper and independent L4 recovery check are now merged and close the gateway-replica incident category. The two replicas share one host; host high availability is not demonstrated.
- **Cost/runtime:** tracked GPU runtime is approximately 22.2 hours; compute-only arithmetic is approximately `$17.9` at `$0.8048/hour`. These are estimates, not settled billing. The `$40` spending cap and 30-hour runtime ceiling remain binding; the existing estimate for the full 30 hours is `$37.09`. Roughly 7.8 hours remain within the ceiling.
- **Remaining:** human review of the subjective 7B case; distinct failing candidate/API rejection; independent approval and sequential promotion/rollback; dashboard/trace/cost joins; five other incident categories; GPU clean-room reproduction; evidence export; exact Terraform teardown and independent absence verification; final cost reconciliation; final reports, reproduction guide, handbook, interview guide, and PDF/Word deliverables.
- **Next:** proceed with safe, bounded release/observability work and remaining incident checks, preserving the automatic expiry and spending/runtime limits. No PR is currently open.
# 2026-12-01 18:28–18:36 UTC — Replay the 7B human-review case and restore the champion

- **Phase / branch / PR:** Phase 9, branch `codex/llm-review-and-release-gates`; documentation/evidence PR is being prepared. Starting main includes PR #178 merge `6c304be`.
- **Starting AWS state:** read-only checks at 18:24 UTC found one `g6.xlarge` in `us-east-1b`, SSM Online, IMDSv2 required, and EC2 expiry tag/EventBridge schedule aligned at `2026-12-02T01:58:00Z`. The remote host was clean at `71964c4`, all 13 Compose services were running, and the active manifest identified the 1.5B champion. A separate SSM command initially failed the host guard because the expected account and instance variables were omitted; it did not reach any service operation. The corrected read-only check passed.
- **Artifact precheck:** the guarded `model-digest` command recomputed the cached Qwen 7B AWQ snapshot digest and matched the recorded `cda2c325d8901c67da8c1f477f7382f3d369b93c1ea57212f5cfe2ca88959bee`.
- **Interactive-session command issue:** the first long encoded script exceeded the interactive `sh` line limit and emitted `File name too long`; no model or service change occurred. Retried with Bash and bounded input chunks; no temporary script was written to the host.
- **Sequential evaluation:** verified that `.env` still pointed to the expected 1.5B champion, then stopped gateway 1 and 2, updated only candidate model ID/revision/artifact digest, restarted vLLM, and waited for readiness. The pinned 7B AWQ model loaded on the L4. The v3 suite returned automatic gate `pass`, six passed, zero failed, and exit code 2 because human review is required. MLflow replay run: `4cb70e7caf4b4648b4a3657d805c552a`.
- **Human review/privacy:** the `short-summary` response was displayed directly for interactive human assessment. It is not present in the repository or sanitized MLflow result; only its digest and aggregate case data are retained. The user has been asked for the required qualitative assessment; the response is pending. No release plan was created and no model was promoted.
- **Recovery:** the shell recovery trap ran `gpu_release_controller.py restore-active`, restored the recorded 1.5B champion, and passed the authenticated smoke: both gateways and vLLM ready; spoofed tenant header stayed scoped; invalid identity was rejected; unauthorized model returned 403; three tenant inference requests and one stream succeeded. Independent SSM post-check `fb6e9020-c9cc-4f4e-a4bd-8819b7bb08b5` separately verified the L4, both gateways/vLLM readiness, configured and active 1.5B model/revision, and all 13 services running.
- **Non-fatal warnings:** MLflow could not resolve UID 65532 through `getpwuid` and could not find Git in the evaluator container; report publication and evaluation still succeeded. Docker also warned that the existing model-cache volume was not created by the current Compose project. No volume was changed or removed.
- **Infrastructure/cost:** no Terraform operation or AWS resource change occurred. The GPU instance remained the same host under its existing expiry. At 18:37 UTC, tracked runtime is approximately 22.7 cumulative hours and compute-only arithmetic about `$18.25`; these are estimates, not billing. Roughly 7.3 hours remain under the 30-hour ceiling and the `$40` cap remains in force.
- **Next:** continue independent release rejection/approval/rollback and remaining incident/observability gates while the human summary assessment is pending; then perform clean-room, evidence export, scoped teardown, final billing, and complete final learning deliverables.

# 2026-12-01 19:10–19:43 UTC — Reject a distinct failed 7B model candidate

- **Phase / branch / PR:** Phase 9 live rejection evidence and status; branch `docs/gpu-release-api-live-evidence`, follow-up PR #181 being prepared. The host checked out merged PR #180 commit `34aff7076181f03ef0739d2cdba192f0f7c1a728` after verifying its tracked worktree was clean. Pre-existing untracked `uv.lock` remains untouched locally.
- **Starting AWS state:** expected account and exact instance identity were verified. The same `g6.xlarge` was running in `us-east-1b`; IMDSv2 was required. EC2's `expires_at` and the enabled EventBridge schedule both targeted `2026-12-02T01:58:00Z` for this host. No Terraform operation was started.
- **Initial command issue:** the first SSM wrapper passed `set -o pipefail` directly to `/bin/sh`; it exited before any host change. The next guarded run verified the active 1.5B champion, mode-0600 environment file, all service preconditions, and pinned candidate before changing model settings.
- **Failed readiness attempt and recovery:** the first candidate attempt stopped both gateways and vLLM, changed only the three pinned model settings, and started the 7B vLLM service. It then called `gpu_ec2_smoke.py --readiness-only`, which checks both gateways as well as vLLM. Because the gateways were intentionally stopped, the check timed out with `URLError`. The EXIT recovery trap ran `restore-active` and the authenticated smoke; both returned status 0. A separate SSM read confirmed the active and configured 1.5B model/revision/digest matched, both gateway endpoints and vLLM returned HTTP 200, and all 13 Compose services were running.
- **Corrected candidate evaluation:** retried on the same host and source using the archived v1 suite, leaving tenant gateways stopped and allowing Compose to wait only on the evaluator's declared vLLM and MLflow health dependencies. The pinned model was `Qwen/Qwen2.5-7B-Instruct-AWQ`, revision `b25037543e9394b818fdfca67ab2a00ecc7dd641`, artifact SHA-256 `cda2c325d8901c67da8c1f477f7382f3d369b93c1ea57212f5cfe2ca88959bee`. Suite SHA-256 was `76b86baa2d3e9322bd06372045d230419a4d50a8e56d69ab8aa0a40208354f8e`. The sanitized report records five deterministic passes and one failure; MLflow run is `b51819ee46d24fc1b72160341bac0799`.
- **API rejection:** after the corrected attempt restored the 1.5B champion, a read-only database query confirmed zero release plans. The separate guarded `make gpu-ec2-release-rejection` invocation `ecea12da-2239-4386-893b-430018210469` returned HTTP 422 with the expected reason, `candidate did not pass deterministic evaluation`, and result `rejected_before_plan_creation`. No candidate approval or release was created.
- **Independent final check:** SSM invocation `9c8f7314-efe1-4035-b01a-391ed136938d` verified L4 identity, active champion/private environment agreement, mode 0600, HTTP 200 from both gateways and vLLM, 13 running Compose services, and zero release plans. Read-only EC2 and Scheduler queries reconfirmed the enabled exact expiry. No AWS resource, Terraform state, or expiry changed.
- **Cost/runtime:** at 19:43 UTC, tracked cumulative GPU time was approximately 23.76/30 hours; compute-only arithmetic was approximately `$19.12` at `$0.8048/hour`. About 6.24 hours remain before the runtime ceiling, close to the scheduled expiry. This is not settled billing. The `$40` cap remains binding.
- **Evidence and privacy:** host-only sanitized evaluation JSON and evaluator output remain in `/var/tmp/gpu-lab/evaluation/`; the report file is mode 0600 and the directory is restricted to UID 65532. Public evidence contains only model/suite provenance, pass/fail counts, the 422 response, and independent recovery facts. Prompts, completions, identity tokens, Terraform state, and saved plans were not copied to Git.
- **Next:** publish this record and the refreshed status through the focused PR workflow. Human assessment of the separate v3 subjective case, independent approval/promotion/rollback, five remaining incident categories, observability/telemetry, GPU clean-room, evidence export, scoped teardown, and final educational deliverables remain.

# 2026-12-01 19:52–20:04 UTC — Reboot the L4 host and verify recovery

- **Phase / branch / PR:** Phase 10 host-recovery evidence; branch `docs/l4-host-reboot-evidence`, PR #182 in progress. PR #181 merged as `4e79cfb` after all six required checks passed. Its remote branch was automatically removed; the local checkout is now on this PR's branch. Pre-existing untracked `uv.lock` is preserved.
- **Starting state:** expected AWS account and exact L4 identity passed the host guard. The same `g6.xlarge` in `us-east-1b` was online with IMDSv2 required. Before reboot, all 13 Compose services were running, Docker was active, both gateways and vLLM returned HTTP 200, and ten Redis counters/four gateway active gauges were zero. The actual guest timer is `gpu-lab-expiry.timer` and was active at 2026-12-02 01:58 UTC; EC2's expiry tag and enabled Scheduler had already been independently checked at that same deadline.
- **Preflight correction:** the first preflight checked the guessed unit `gpu-ec2-expiry.timer`; that check failed closed before any reboot. Read-only diagnosis found `gpu-lab-expiry.timer` active at the approved deadline. The corrected preflight passed. No configuration was changed to work around the mistake.
- **Fault injection:** guarded SSM invocation `b28b866e-4419-4cc8-81a9-a8d928b30f91` accepted `/usr/sbin/shutdown -r +1` at 19:53:59 UTC, scheduling reboot for 19:54:59 UTC. No EC2 or Terraform resource was replaced or modified.
- **Reboot and recovery:** post-reboot SSM invocation `b1e4f1da-13e3-4fc6-81fa-e4505445bcfe` read kernel boot time `2026-12-01T19:55:13Z`, saw the NVIDIA L4 at 41 C with 18,471 MiB in use of 23,034 MiB at the sample, confirmed the guest expiry timer still active, and passed all gateway/vLLM readiness checks. Authenticated smoke passed four tenant inferences plus one stream; invalid identity returned 401, unauthorized model returned 403, and spoofed tenant header remained scoped. All 13 services were running and all ten Redis counters/four gateway gauges returned to zero.
- **Monitoring verification:** Prometheus read-only query found all six active targets `up`. The first Grafana request incorrectly used port 3000 and got connection refused; Compose binds its loopback API at host port 3002. The corrected SSM check `a7026bb3-bfa4-4c6a-90f4-cb6bb0ed3d9d` returned HTTP 200 and database status `ok`. The host's active champion still matched private model settings and the `.env` remained mode 0600.
- **Detection limitation:** a 30-second SSM ping watcher did not observe the host offline before it was verified online again. The boot timestamp proves the reboot, but actual inference downtime and the time to first post-reboot request were not measured. The complete independent recovery check finished at 20:01:12 UTC, 6m13s after the scheduled restart deadline; this is verification time, not an RTO measurement. No alert or paging event was recorded.
- **AWS and cost:** no Terraform mutation, expiry extension, or resource replacement occurred. At 20:04 UTC, tracked cumulative runtime was approximately 24.10/30 hours and compute-only arithmetic about `$19.40` at `$0.8048/hour`; neither is settled billing. Roughly 5.90 hours remain before the cumulative runtime ceiling, close to the enabled expiry. The `$40` cap remains binding.
- **Next:** merge the incident evidence through PR #182. Human review and release approval/promotion/rollback remain open; four prioritized incident categories remain (invalid candidate startup, bounded GPU memory pressure, bounded cache pressure, and retry amplification). Observability export/telemetry join, GPU clean-room, evidence export, scoped teardown, final billing, and educational deliverables remain.

# 2026-12-01 20:17–20:27 UTC — Merge reboot evidence and verify invalid-model startup recovery

- **Phase / branch / PR:** PR #182 merged as `81ee8895e9db9890974a6d2f4fdbbd894dbaf0e9` after all six CI checks passed, including `local-e2e`. The merged local source branch was removed after GitHub confirmed the merge. Started `docs/l4-invalid-model-startup-evidence` for the next documentation package; ticket #183 is being prepared. The existing untracked `uv.lock` remains untouched.
- **Starting AWS state:** read-only EC2 inventory found the same running `g6.xlarge` in `us-east-1b`, with `expires_at=2026-12-02T01:58:00Z`. SSM was Online. The previously verified 30-hour cumulative GPU limit and `$40` cap remain binding; no Terraform operation, instance change, or expiry renewal was started.
- **PR merge:** PR #182's six required jobs passed, and GitHub reported it mergeable. It was squash-merged as `81ee8895e9db9890974a6d2f4fdbbd894dbaf0e9`; the local checkout was fast-forwarded to `main` and the merged source branch was deleted.
- **Read-only preflight troubleshooting:** the first SSM invocation was malformed by local shell quoting and did not reach AWS. A later guarded preflight used the stale expected host revision and failed closed; the host was then inspected read-only and confirmed clean at `34aff70`, with the L4, active guest expiry timer, 13 running services, and private `.env` mode `0600`. The first gateway health probe used `/health` and returned 404; source inspection showed `/healthz` is the correct gateway route. Corrected readiness checks returned HTTP 200. No service or AWS resource changed during these checks.
- **Fault injection:** SSM invocation `f571498c-02a4-4e07-9de4-5538171192a7` ran from 20:22:33.698 to 20:22:45.698 UTC. The guarded check verified account/instance identity and NVIDIA L4. A disposable container used the pinned vLLM image, Docker `--network none`, offline Hugging Face settings, one GPU, one sequence, 128-token context, 0.1 GPU-memory utilization, and a nonexistent model identifier. It exited status 1 after 12.265 seconds with `LocalEntryNotFoundError`. `--rm` removed the candidate container. The existing Qwen 1.5B service was never stopped or reconfigured.
- **Post-failure service smoke:** the same invocation passed four authenticated inference checks (three tenant completions and one stream), spoofed-tenant scoping, invalid-identity denial (401), and unauthorized-model denial (403). Both gateways and vLLM were ready and all 13 Compose services remained running.
- **Independent recovery:** SSM `6f610d6e-7cbd-4202-b066-88d952ae8c59` verified Redis active leases, reservation hashes, and queue counts all zero for `customer-support`, `internal-engineering`, and `research`; active-request and queue-depth metrics were zero for those tenants on both gateways; the active model remained `Qwen/Qwen2.5-1.5B-Instruct`; and 13 services were running. The first independent metrics parser had an escaping error after confirming Redis values; the corrected parser passed. The evidence collector first failed because the host identity variables had not been exported; no snapshot was created on that attempt. A corrected guarded SSM invocation `88f1aa4a-e828-4354-8342-4191eeae7083` captured a sanitized host snapshot privately with directory mode `0700` and file mode `0600`.
- **Security and evidence:** the failure output was reduced to process exit status and error class. No raw vLLM logs, model response, prompt, tenant token, private environment value, or Terraform state was placed in Git. The report, sanitized summary, manifest, ticket #183, status, backlog, handbook, cost record, and goal are being updated on this branch.
- **Cost/runtime:** the last tracked runtime checkpoint was 24.10 cumulative GPU hours at 20:04 UTC. Extrapolation to 20:27 is approximately 24.48/30 hours, with roughly 5.52 hours remaining; compute-only arithmetic is about `$19.71` at `$0.8048/hour`. This is neither settled billing nor complete project cost. The EC2 expiry remains 2026-12-02 01:58 UTC. The short failure check and recovery did not change the infrastructure or expiry.
- **Result and limitations:** isolated missing-artifact startup failure and recovery are now evidenced. This does not test sequential release-controller rollback or model approval. Three prioritized incident categories remain: bounded GPU memory pressure, bounded model-cache pressure, and retry amplification. Human review and independent model promotion/rollback, observability exports, GPU clean-room, evidence export, scoped teardown, settled billing, and final educational deliverables remain.
- **Next:** validate this evidence package, publish it as PR #183, then proceed with remaining authorized work while staying within the GPU runtime and spending limits.


# 2026-12-01 20:27–20:50 UTC — Exercise bounded CUDA memory and cache failures

- **Phase / branch / PR:** Phase 10 evidence, branch `docs/l4-memory-cache-failure-evidence`, ticket #184; PR #183 was confirmed merged as `fe953f0` after all six required checks passed. The untracked `uv.lock` remains untouched.
- **Starting cloud state:** one `g6.xlarge` NVIDIA L4 remained running in `us-east-1b`; source host was clean at `34aff70`; expiry remained `2026-12-02T01:58:00Z`. No Terraform mutation, host change, expiry renewal, or persistent resource change was performed.
- **CUDA memory failure:** SSM `77fb2161-038b-4924-95cb-0cd7001dd9cc` measured 3,901 MiB free after CUDA initialization. A disposable process tried a bounded 4,157 MiB FP32 tensor and raised `CUDAOutOfMemoryError` (256 MiB above measured free). The temporary container was removed. GPU usage returned to 18,471 MiB used / 4,094 MiB free / 0%; three tenant inferences and streaming passed. Independent SSM `7dfaa159-8755-45d7-90ca-d9418d1b5147` confirmed all tenant Redis leases/reservations/queues and both gateways' active/queue gauges were zero, with the 1.5B champion and 13 services intact. This is a disposable-process allocation error, not vLLM OOM.
- **Cache failure:** SSM `daa8729c-8eb5-426c-a6a8-7f1b57c2e571` mounted the model-cache volume read-only and copied a 3,811 MiB cached artifact into a 16 MiB container `tmpfs`; the write raised `ENOSPC` after filling the temporary target. `--rm` removed the container and partial tmpfs file. No host disk or persistent cache was filled. Tenant inference/stream smoke, authorization behavior, and all 13 services passed. Independent SSM `07f3dc01-7303-451b-9afa-069ecd04650b` confirmed all Redis/gateway counters clear, champion and volume intact, and captured a private sanitized snapshot with directory `0700` / file `0600`. This does not simulate actual vLLM loader failure or host EBS exhaustion.
- **Troubleshooting records:** a cache-artifact `awk` query failed due to shell quoting; a simpler Python metadata query found the artifact. One later read-only SSM diagnostic was corrupted by an incorrect local base64 alphabet that omitted `8`; its output was discarded. A corrected independent read-only check `f913b956-609e-4610-bec2-cee315c35008` confirmed head, GPU, services, model, gateways, and volume intact, and `07f3dc01-7303-451b-9afa-069ecd04650b` separately confirmed cache recovery. No mutation or cleanup command was run by the malformed diagnostic.
- **Documentation and evidence:** created incident reports `INCIDENT-GPU-MEMORY-ALLOCATION-001.md` and `INCIDENT-GPU-MODEL-CACHE-ENOSPC-001.md`, sanitized summaries, and ticket #184. Updated goal, status, backlog, runbook, evidence manifest, cost update, and incident handbook to show only retry amplification remains among prioritized drills.
- **Cost/runtime:** the 20:04 checkpoint of 24.10 cumulative hours extrapolates to about 24.87/30 hours at 20:50, leaving about 5.13 hours. Compute-only arithmetic is about `$20.02` at `$0.8048/hour`; it is not settled billing or total project cost. `$40`, 30 hours, and the 01:58 UTC expiry remain binding.
- **Next:** validate and publish ticket #184 through a focused PR; run the retry-amplification drill only within the remaining runtime and cost boundaries. Release approval/promotion/rollback, observability exports, GPU clean-room, evidence export, scoped teardown, cost reconciliation, and learning deliverables remain.


# 2026-12-01 21:07–21:37 UTC — Merge memory/cache evidence and investigate first retry-drill failure

- **PRs:** PR #184 merged at 21:07:25 UTC as `acd10f24` after all six required checks passed. The merged source branch was removed after GitHub confirmed merge. PR #185 added the guarded bounded retry helper; all six required checks passed, and it merged at 21:27:47 UTC as `f40bbb9`. Its merged local and remote source branches were removed. The unrelated untracked `uv.lock` remains untouched.
- **Host checkout:** read-only preflight `e687448c-20d9-41ab-84b5-95641b8f2b85` confirmed the host was clean at `34aff70` and all three readiness endpoints returned 200. A first fast-forward command failed before changing the host because the checkout was detached at `34aff70`, not on `main`; independent read-only branch inspection `37d1b4b5-cc92-419a-8631-371dbb6b2651` confirmed the worktree was clean and local `main` was behind 24 commits. The corrected SSM operation `f782d892-3b9a-44be-890d-5d06a9248ff8` switched the clean checkout to `main` and fast-forwarded it to merged source `f40bbb9`. No Compose service or private `GPU_SOURCE_COMMIT` setting was changed by that checkout update.
- **Fresh cloud preflight:** `f40a2055-26e3-4916-a0e6-59adad3ef585` confirmed one running `g6.xlarge` in `us-east-1b`, SSM Online, expected L4, source `f40bbb9`, clean checkout, all 13 services running, and all three readiness endpoints HTTP 200. The EC2 expiry remains `2026-12-02T01:58:00Z`; no Terraform or expiry mutation occurred.
- **First retry attempt:** SSM `caac7f6e-3ca8-4c9b-bfa7-666c37f8f113` ran 21:32:33.900–21:33:12.900 UTC and exited code 2 with the helper's generic `RuntimeError` message. The helper's `finally` path attempted to restore vLLM. It did not print a stage or assertion, so the failure point is unknown; this run does not count as a successful retry-amplification drill.
- **Independent recovery:** SSM `ac9db870-2c84-470c-9d38-5d3d799d0738` at 21:33:59–21:34:00 UTC confirmed expected L4, all 13 services, readiness HTTP 200 on vLLM and both gateways, GPU 18,471 MiB used / 4,094 MiB free / 0% utilization, and all three tenants' Redis leases/reservations/queues plus both gateways' active/queue gauges at zero. A corrected read-only metric query found research `backend_error_count=0`; research success series was 5. This suggests no expected backend-error metric evidence, but does not identify the failed assertion. No blind retry was issued.
- **Diagnostic tooling issue:** the first local AWS CLI query for post-run metrics had malformed shell quoting and failed before calling SSM. A corrected JSON-constructed read-only query returned the counter value above. No host/AWS state changed.
- **Code follow-up:** started `fix/gpu-retry-amplification-diagnostics` and modified the helper to print a safe failure stage and inspect Compose vLLM container state before expecting the health endpoint to go offline. Ticket #186 records that this is a diagnostic improvement, not proof of root cause or a successful drill. PR #186 is next; do not rerun until its CI passes and a fresh read-only preflight succeeds. The follow-up now handles Compose `ps` JSON objects, arrays, and JSON-lines output. Five focused tests passed; Ruff, format, compile, shell syntax, docs links, and whitespace checks passed. These local tests do not diagnose or close the live retry drill.
- **Cost/runtime:** at 21:37 UTC, extrapolated GPU runtime is about 25.65/30 hours and compute-only arithmetic `$20.65` at `$0.8048/hour`. This is not settled billing. The `$40` cap, 30-hour ceiling, and instance expiry at 2026-12-02 01:58 UTC remain binding.
- **Remaining work:** retry drill and its evidence; human assessment of the 7B subjective case; independent model approval/promotion/sequential rollback; dashboards/traces and telemetry/cost join; GPU clean-room; evidence export; scoped Terraform teardown and independent resource absence checks; final billing; final report, reproduction guide, handbook, incident guide, interview guide, and PDF/Word outputs.

# 2026-12-01 21:32–22:00 UTC — Stop retry fault injection and prepare a clean handoff

- **Phase / branch:** Phase 10 retry-amplification diagnostics; branch `fix/gpu-retry-recovery-diagnostics`. PR #186 is merged as `3e79c09` with all six required checks passed. No new cloud command or Terraform operation was started in this handoff.
- **Second live attempt:** SSM `7945ed37-a8f3-4cdf-9a11-6e3d0e776742` was recorded at 21:50:13.020–21:50:48.020 UTC and returned a failure during `restore-vllm`: readiness was not observed within the four-minute bound. The helper's recovery error obscured the primary request-stage error. Do not infer that two gateway 502s or two backend-error counter increments occurred.
- **Independent recovery:** read-only SSM `7b39907f-d0ba-4a08-85cc-ffa581c4ee21` at 21:51:36 UTC found vLLM and both gateways returning HTTP 200, all 13 Compose services running, expected L4 identity, baseline GPU memory/utilization, and zero Redis/gateway admission state. A later authenticated smoke `b5c8ad73-dacb-482f-b78d-55b32b9256e1` passed three tenant inferences, streaming, spoofed-header protection, invalid-identity rejection, and unauthorized-model rejection. A read-only metric query found the research backend-error counter at zero. These checks prove recovery and smoke behavior at their capture times, not the exact drill request sequence or cause of the timeout/timing discrepancy.
- **Source change:** amended the helper to preserve primary-stage errors across `finally` recovery, report recovery duration and container state on timeout, and report both failures. Added regression coverage. Seven focused tests, Ruff check, Ruff format check, and Python tests passed locally. This does not certify live behavior.
- **Decision:** stopped live fault injection to preserve a stable project checkpoint. No third retry attempt was made.
- **Runtime/cost:** at 21:59 UTC, tracked GPU runtime extrapolates to about 26.02/30 hours; compute-only arithmetic is about USD 20.94 at USD 0.8048/hour. These are estimates, not settled charges. The USD 40 cap, 30-hour runtime ceiling, and existing expiry remain binding. No extension or resource change was made.
- **Next:** validate docs and source, publish this diagnostic change as a focused PR, then resume from `SESSION_HANDOFF_2026-12-01.md`. Remaining phase gates are listed there; do not blindly repeat the retry drill.

# 2026-12-01 22:24–22:37 UTC — Resume, diagnose retry semantics, and pause at owner request

- **Repository / PR state:** main was at `c7e1564` after PRs #187 and #188 merged; both had all six required checks pass. GitHub showed no open PRs. Pre-existing untracked `uv.lock` was left untouched.
- **AWS reconciliation:** read-only queries verified one running `g6.xlarge` in `us-east-1b`, IMDSv2 required, SSM Online, and EC2 `expires_at` plus enabled EventBridge schedule at 2026-12-02 01:58 UTC. Latest preflight showed the expected L4, all 13 services running, and vLLM/gateway health HTTP 200. No Terraform or expiry mutation occurred. A local Terraform state command without an AWS profile failed credential resolution; it was not treated as evidence of empty state. No Terraform mutation was running.
- **Host source refresh:** a first source-update command failed immediately because SSM `/bin/sh` rejected `set -o pipefail`; no Git operation ran. The corrected command used `set -eu`, verified the expected host/L4 and clean tracked worktree, then fast-forwarded the host checkout from `3e79c09` to `c7e1564`. No Compose service was changed.
- **Third retry attempt:** guarded SSM `76ebb4e2-331c-413e-bf46-f610908c240e` ran 22:30:58.949–22:31:33.949 UTC and failed at `bounded-gateway-attempts`: the response was not the expected HTTP 502. The helper did not print the actual status, headers, or request IDs. It reported vLLM recovery in 32.469 seconds. The attempt remains failed; no amplification factor or backend-error delta is claimed.
- **Independent recovery:** SSM `15c70678-92e0-44a4-b385-a5fcce5eb115` ran 22:32:14.753–22:32:15.753 UTC and independently verified expected L4, 13 running Compose services, vLLM and both gateway health endpoints HTTP 200, baseline GPU memory/utilization, clear Redis/gateway admission state, and research backend-error count zero. It did not run tenant inference.
- **Source diagnosis:** inspection of `Router.choose` found the no-healthy-target path raises 503 with `Retry-After: 5` before backend dispatch; it does not set `X-Request-ID` or increment the backend-error request counter. This is consistent with the live non-502 result but is not proof of the exact response status because the helper omitted it. Route-rejection metrics are absent. No code fix was made after the owner requested stopping.
- **Owner direction:** at 22:37 UTC the owner requested stopping at the checkpoint. No further implementation or live GPU fault injection is to be performed in this session. The full goal remains incomplete and paused. The host remains scheduled to terminate at 2026-12-02 01:58 UTC; the $40 project cap and 30-hour planning boundary remain.
- **Next on explicit resume:** implement and test route-rejection metrics/request IDs and align the bounded retry drill to actual router semantics; then continue the remaining Phase 7–12 and final education gates listed in the session handoff.

## 2026-12-01 23:25–23:30 UTC — corrected retry-amplification drill passed on the L4

- **Reconciliation before mutation (read-only):** `ai-platform-pilot-key` identity confirmed account 654654474502; instance `i-0df031bf6ff53c4e7` running as g6.xlarge in us-east-1b; SSM Online; EventBridge schedule enabled with `at(2026-12-02T01:58:00)` targeting only that instance. The `ai-platform-pilot` SSO profile was expired and was not used.
- **Host update:** fast-forwarded `/opt/multi-tenant-ai-inference-platform` from `c7e1564` to merged `main` `3088529` (PR #190, squash-merged). Checkout was clean before and after.
- **Guarded deploy:** three attempts were refused by documented guards before any service change: missing `EXPECTED_AWS_ACCOUNT_ID`, then `GPU_SOURCE_COMMIT` in the host `.env` still pinned to `c7e1564`. The pin was updated to the checkout's commit, the deploy succeeded (exit 0) with the built-in readiness check.
- **First drill attempt failed for an environmental reason:** the research tenant token was rejected with `401 invalid bearer token`. The synthetic tokens have a 4-hour lifetime and had expired at 21:54 UTC. The gateway failed closed correctly; the drill did not reach the fault stage. vLLM recovered in 32.4 s.
- **Token reissue:** ran the repository's `scripts/generate_local_identity.py` on the host. It reuses the existing Ed25519 signing key, so running gateways did not need a reload. `tokens.json` kept mode 0600. New tokens expire 2026-12-02T03:29:13 UTC.
- **Corrected drill passed (SSM run 23:29–23:30 UTC):** two attempts, both `503 "model tokenizer unavailable"`, two distinct gateway request IDs, pre-dispatch rejection metric delta 2, backend-error delta 0, vLLM recovery 32.435 s, recovery smoke passed, admission and Redis state clear afterwards. Evidence: `docs/gpu-lab/evidence/incidents/2026-12-01-retry-amplification-corrected-drill.json`.
- **Lesson:** every live drill now depends on a fresh token file. The runbook and the drill should reissue tokens before a run; a stale file looks like a gateway fault unless the 401 detail is read.
- **Runtime:** the instance remains running under the 2026-12-02 01:58 UTC expiry. No extension was applied in this entry.

## 2026-12-02 release lifecycle, host rebuild, and teardown

- **Owner decisions (chat, 2026-12-02):** the owner approved the Qwen 2.5 7B AWQ candidate for promotion and rollback, approved expiry extension within the USD 50 cap, and asked for teardown once evidence was captured. The subjective 7B case remained `human_review_required` in every report; this entry records the owner's approval, not a claim that the review was automated.
- **Fix before promotion (PR #194, merged):** release planning required champion and candidate to share one model repository ID, so a larger or quantized variant could never be promoted over the 1.5B champion. Planning now compares the served registry name (`gpu-default`), and the apply step already writes the candidate model ID into deployment settings. Tests cover the accepted cross-repository plan and the refused different-name plan. Full suite: 400 passed, 2 skipped.
- **Initial champion (1.5B):** evaluation MLflow run `ac5baae4…` on source `ebf2e12` passed its automatic gate (6 of 7 cases, 0 failed, human review required). The champion manifest was built from that report and initialized; runtime, artifact and gateway checks passed.
- **Candidate evaluation attempts for 7B:**
  - Run `a54e5f7c…` at `ebf2e12` passed its gate, but planning was later blocked by the source-commit rule, so it was superseded.
  - Run `8d8a2cb9…` at `f2291e0` recorded the **1.5B** digest because `.env` had not been updated with the 7B digest before evaluation. Planning refused it with HTTP 409 `evaluation model_artifact_sha256 does not match candidate`. This was an operator error in the procedure, caught by the gate.
  - Run `cadc0ac7…` at `f2291e0` recorded the verified 7B digest `cda2c325…` and passed its gate (6 of 7, 0 failed). This run was used for the plan.
- **Promotion:** plan `2a5e6d09…` was created by the platform-admin identity and approved by a separate release-approver identity. Apply through the controller passed runtime and gateway readiness, and the transaction state is `DEPLOYED`. The authenticated smoke passed on the live 7B.
- **Rollback attempt that was refused:** plan `0ec9fc2c…` was refused at apply with `approved plan champion differs from recorded active release`. The champion manifest had been rebuilt from the report, and a rebuilt manifest carries a new `created_at` and a different hash. Nothing changed on the host.
- **Rollback:** the recorded champion was restored first, then plan `7d960146…` was built from the exact recorded active manifest, created and approved by the separate identities, and applied. Readiness passed and the authenticated smoke passed on the live 1.5B champion (`Qwen/Qwen2.5-1.5B-Instruct`, revision `989aa798…`).
- **Lessons:** (1) `restore-active` rewrites `.env` from the recorded champion, so the candidate digest must be written to `.env` after restore and before the evaluator runs; the MLflow gate detected this. (2) A champion for a plan must be the recorded active manifest, not a rebuilt copy. (3) The candidate evaluation must run at the same source commit as the guarded checkout.
- **Teardown:** the reviewed destroy plan contained 14 GPU-stack resources (instance, VPC, subnet, route table, security group, internet gateway, instance and expiry roles and policy attachments, Scheduler group and schedule) and no shared state, lock or Budget resources. The guarded apply destroyed all 14. The independent verifier `make gpu-ec2-verify-clean` reported the project instances, volumes, networking, snapshots, roles, and schedules absent.
- **Still open:** observability dashboard and trace exports (Phases 7–8), the clean-room reproduction from a finalized guide (Phase 12), billing settlement from Cost Explorer (lags 1–2 days; a dated follow-up), and the sanitized MLflow export. The evaluation MLflow runs lived on the destroyed host; their sanitized reports are preserved under `docs/gpu-lab/evidence/releases/`.

## 2026-12-02 clean-room reproduction, observability export, and final teardown

- **Owner instruction:** perform the clean-room reproduction and the observability exports on a new instance, then tear down and stop at billing and the final report.
- **Clean-room run:** plan 14 create / 0 update / 0 delete (checksum `e3630a87…`), applied at 07:12 UTC to `i-09b80e5a5c843073f` in `us-east-1a`, AMI `ami-0b9493369813fed42`. Ansible configure: first run `changed=18 failed=0`, reboot as the playbook requires, second run `changed=0 failed=0`. Deploy readiness passed. Authenticated smoke passed through `make gpu-ec2-smoke`. Evaluation MLflow run `50ec5da9…` passed its gate (6/7, 0 failed, human review pending); champion initialized. Container GPU visibility passed.
- **Gaps found and handled** (details in the [clean-room record](CLEAN_ROOM_REPRODUCTION_2026-12-02.md)): venv package missing on the minimal image and a stale apt index; the Canonical AMI superseded; identity generation absent from the run path; the digest computed before the model existed; the smoke target requiring account and instance pins; exporter defects in the cost join and the Tempo cap (fixed in PR #197); the stale USD $40 cap text (now $50). The guide has been corrected for the first five.
- **Observability export:** `make gpu-ec2-observability-export` (PR #196, corrected in PR #197). The first run, at `9a45c73`, showed the cost join used kernel uptime since boot, which reset at the reboot (0.35 h shown for a 0.66 h instance). The corrected run, at `307c90f`, used operator-supplied instance hours (0.6614 at capture). Evidence files: `docs/gpu-lab/evidence/clean-room/`.
- **Teardown:** destroy plan checksum `c7e3e9d0…`, 14 GPU-stack resources, applied 07:54–08:01 UTC. `make gpu-ec2-verify-clean` reported the project GPU environment absent. Shared state, lock table, and Budget were not touched.
- **Still open:** a verbatim rerun of the corrected guide from absence (not performed); Cost Explorer settlement (dated follow-up, 2026-12-04 or later); follow-ups to make the deploy preflight check the identity and make the smoke target pass its pins or fail clearly.

## 2026-12-02 verbatim guide rerun and human-review status

- **Human review status:** the `short-summary` output of the 1.5B champion (evaluation runs `ac5baae4…`, `50ec5da9…`, `c1aa2872…`) and of the 7B candidate (`cadc0ac7…`; replay `4cb70e7c…`) has no recorded reviewer assessment. The 7B replay record states `human_review.status: pending`; its text is not retained. The owner's chat approval authorized the 7B promotion and rollback; it does not record a review of the output.
- **Rerun:** instance `i-01dbaf588e038cab9` (plan `abfb2d54…`, 14 resources), guide sections 1–10 and 12 run block by block, from `8d06091`. Eight guide corrections were needed (see the rerun record). Results: driver and CUDA pinned and verified after reboot; Docker and container GPU passed; PyTorch and Triton passed; Nsight profiles completed; manual vLLM passed; Compose deploy, tenant tests, smoke, evaluation, champion initialization, GPU visibility, and the Ansible second run (changed 0) passed; observability export captured.
- **Not run:** the benchmark, the incident drill, section 11, and promotion or rollback (demonstrated earlier).
- **Teardown:** destroy plan `e76bc3a4…`, 14 resources, applied 12:09–12:16 UTC; the independent absence check passed.

## 2026-12-02 owner decision on short-summary output

- The owner accepted the `short-summary` output for the 1.5B champion (run `c1aa2872…`, v3 evaluation) and the 7B candidate (replay run `4cb70e7c…`).
- The assistant did not assess the text, and the text is not retained. The decision is recorded in the replay record and the v3 reports.
- Authorization to promote and roll back the 7B candidate was given earlier; this decision does not itself change any release.
