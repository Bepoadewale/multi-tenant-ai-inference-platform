# Sanitized evidence: invalid model startup failure and recovery

- **Captured:** 2026-12-01 20:22:33–20:22:45 UTC for the fault and smoke; independent
  state verification and private host snapshot completed by 20:27 UTC.
- **Phase / incident:** Phase 5 and Phase 10;
  `INCIDENT-GPU-INVALID-MODEL-STARTUP-001`.
- **Environment:** real AWS single-L4 `g6.xlarge` in `us-east-1`; host checkout
  `34aff70`; immutable vLLM image from the host's private deployment configuration.
- **Failure:** isolated, network-disabled candidate startup exited `1` with
  `LocalEntryNotFoundError` for an intentionally unavailable model artifact.
- **Recovery:** the temporary `--rm` container was gone; the existing 1.5B champion,
  both gateways, and vLLM remained ready; all 13 Compose services remained running.
- **Tenant checks:** three signed tenant inferences and one stream returned HTTP 200;
  invalid identity returned 401; unauthorized model access returned 403; the
  spoofed tenant header did not change the signed tenant's model scope.
- **Independent cleanup checks:** Redis active leases, reservations, and queues were
  zero for all three tenants; active-request and queue-depth gauges were zero on both
  gateways. Active model remained `Qwen/Qwen2.5-1.5B-Instruct`.
- **Host snapshot:** sanitized private snapshot captured with directory mode 0700 and
  file mode 0600. Raw errors, prompts, completions, tokens, and private configuration
  were not copied into the repository.
- **Limitations:** isolated candidate failure only. It did not replace the serving
  champion or prove release-controller rollback, production alerting, GPU physical
  isolation, or high availability.
- **Source:** SSM command `f571498c-02a4-4e07-9de4-5538171192a7`; independent checks
  `6f610d6e-7cbd-4202-b066-88d952ae8c59` and
  `88f1aa4a-e828-4354-8342-4191eeae7083`.
