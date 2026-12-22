"""Small PyTorch CUDA capability probe for the current local GPU profile."""
import torch


def gpu_status():
    available = torch.cuda.is_available()
    return {
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0) if available else "NONE",
        "available": available,
    }


if __name__ == "__main__":
    print(gpu_status())
