# Deprecated: DavDeploy handoff

**Status:** superseded by the owner's 2026-11-29 direction to finish the project
through repository-managed deployment. Do not use this checklist or configure
DavDeploy for this project. The file is retained as a historical pointer; no
historical journal or ticket has been rewritten.

Use these current procedures instead:

- [GPU batch runbook](GPU_BATCH_RUNBOOK.md) for guarded AWS setup, one bounded GPU
  execution window, evidence export, and cleanup.
- [Ansible host configuration](../../infrastructure/ansible/README.md) for repeatable
  Ubuntu and GPU host setup.
- [Single-GPU Compose profile](../../deployments/single-gpu/README.md) for the
  application services.
- `make gpu-ec2-configure` and `make gpu-ec2-deploy` for the guarded host operations.

The repository-owned path is prepared in source but has not been run on an AWS L4.
The $25 project ceiling, private Budget recipient, exact saved-plan review, bounded
expiry, teardown verification, and separate apply authorization still apply. Quota
approval and this documentation change do not authorize AWS resource creation.
