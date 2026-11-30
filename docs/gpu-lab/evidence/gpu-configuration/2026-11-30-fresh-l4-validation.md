# Fresh Ubuntu L4 host: manual GPU and Ansible validation

**Captured:** 2026-11-30, 19:12–19:25 UTC  
**Phase:** 3 (host configuration), with a CUDA check from Phase 4  
**Execution class:** real AWS `g6.xlarge` and NVIDIA L4 execution  
**Environment:** Ubuntu 24.04.5, `us-east-1d`, one NVIDIA L4, AWS kernel `7.0.0-1018-aws`  
**Repository source:** merged source at `1fac8a5`; the Triton lock correction is prepared locally for a follow-up PR.

## Recorded results

- `nvidia-smi` identified `NVIDIA L4`, driver `580.196.11`, and `23034 MiB` of GPU memory.
- `/usr/local/cuda-13.0/bin/nvcc --version` reported CUDA 13.0, compiler `V13.0.88`. The compiler is not on the default shell `PATH`; use the explicit path or configure `PATH` as documented.
- A CUDA 13.0.2 base container was pulled by the pinned digest `sha256:605fb0c8acf8674e164d822da8a8521f3a655056e569f0899e72ae940e1fe7dc`. Inside the container, `nvidia-smi` identified the same L4 and driver. This validates Docker GPU access for this image and host.
- The repository CUDA vector-add program passed on 1,048,576 elements, with five warm-ups and 20 repeats. Medians: CPU `0.387396 ms`; GPU kernel `0.008192 ms`; host-to-device copy `0.829856 ms`; device-to-host copy `0.401888 ms`. The program's reported effective rate was `1536.000004 GB/s`; it counts logical vector bytes and reflects cache behavior, so it is not a measurement of physical L4 memory bandwidth. Correctness passed. GPU utilization was sampled at 4% during the post-run check; that snapshot is not the utilization peak during the kernel.
- The hash-locked PyTorch environment installed `torch 2.14.0+cu130`, whose bundled runtime reported CUDA `13.0`. It found exactly one `NVIDIA L4`; a synchronized 1024×1024 GPU matrix multiplication passed. Allocated GPU memory after the check was `16,908,288` bytes. PyTorch emitted an optional-NumPy warning because NumPy is not in this isolated lock; it did not affect the tested CUDA operation.
- The first PyTorch install stopped at Triton SHA-256 verification. The official PyTorch CUDA 13.0 index published the exact wheel URL and digest returned by pip (`07a88b13e4f7e8b1769094238ab75109a5db2a8160a24ddc49c24d2efa44cb58`). That digest was added to `requirements-torch.lock`; the retry installed the packages with `--require-hashes` and passed the GPU test.
- The pinned Ansible playbook completed its check-mode pass and first real configuration pass. The first pass reported `changed=3`; the second reported `changed=0`, with zero failures or unreachable hosts. It rechecked the driver, CUDA compiler, Docker NVIDIA runtime, and PyTorch matrix operation.

## Limits

This evidence demonstrates one virtual EC2 host lifecycle only. It does not demonstrate vLLM inference, full platform deployment, multi-host reliability, a production GPU fleet, or a final invoice. The CUDA timing is a small vector-add experiment, not an inference benchmark. The effective bandwidth value is not physical bandwidth. The exact Triton hash correction remains subject to PR review and CI. No AWS account number, address, credential, secret, token, or prompt content is included.
