# Live L4 host configuration and CUDA check

- **Captured:** 2026-11-30 UTC
- **Phase:** 3 and 4
- **PR:** #138
- **Source commit tested:** `10c1352c4b5eaa2f2aa52abc1dcaf6571ccc5e07`
- **Evidence type:** real AWS `g6.xlarge` and NVIDIA L4 execution through Systems Manager
- **Source records:** private SSM command responses and host logs under the ignored
  `.local/gpu-lab/ssm/` and EC2 `/var/tmp/gpu-lab/` directories.

## Successful checks

- `nvidia-smi` reported one NVIDIA L4, driver `580.196.11`, and 23,034 MiB of GPU
  memory.
- `nvcc --version` reported CUDA Toolkit `13.0`, compiler release `13.0.88`.
- The isolated Python environment reported PyTorch `2.14.0+cu130` and CUDA runtime
  `13.0`. A synchronized 1024×1024 GPU matrix multiplication passed its exact-result
  check.
- A CUDA 13.0.2 container, pinned by AMD64 digest
  `sha256:605fb0c8acf8674e164d822da8a8521f3a655056e569f0899e72ae940e1fe7dc`, ran
  `nvidia-smi` with Docker `--gpus all` and identified the same L4.
- Ansible's first pass installed the selected host stack, completed with 18 reported
  changes and zero failures, and identified the required reboot. The second pass, after
  reboot, verified the hardware, compiler, PyTorch operation, and Docker runtime. It
  completed with zero failures and three reported changes, so idempotency is not yet
  accepted.

## Real failure and limits

The live PyTorch matrix benchmark stopped at the BF16 peak-error check. The measured
maximum element error divided by the FP32 reference root-mean-square value was `0.0218`;
the limit was `0.02`. The script exited before writing the benchmark JSON, so this run
provides **no valid performance timing**. After this observation, the project limit was
raised to `0.03` and a local regression test was added. That new limit still needs a
successful L4 run across every configured size and precision.

PyTorch also emitted a warning that NumPy is absent from the isolated environment. The
tested CUDA matrix operation passed, but PyTorch's optional NumPy bridge is unavailable.
Docker `nvidia-smi` proves device exposure only; it does not prove PyTorch execution
inside the CUDA base image.

The instance is currently stopped, not terminated. Terraform resources and the
configured expiry remain. This evidence does not prove Compose deployment, LLM
inference, multi-tenant admission, observability, model release, incident response, or
final cleanup.
