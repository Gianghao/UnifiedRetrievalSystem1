"""Step 0: check that PyTorch can use the GPU (RTX 50-series needs a cu128+ build)."""
import torch


def main():
    print("torch:", torch.__version__)
    print("built for CUDA:", torch.version.cuda)  # None means a CPU-only build
    available = torch.cuda.is_available()
    print("GPU available:", available)
    if not available:
        print("No usable GPU. Reinstall torch from https://download.pytorch.org/whl/cu128")
        return

    props = torch.cuda.get_device_properties(0)
    print("GPU:", props.name)
    print(f"memory: {props.total_memory / 1024**3:.1f} GB")

    # is_available() can be True on an unsupported build, so do real maths on the GPU.
    x = torch.ones(2, 2, device="cuda")
    assert (x @ x).sum().item() == 8.0
    print("GPU maths test: OK")


if __name__ == "__main__":
    main()
