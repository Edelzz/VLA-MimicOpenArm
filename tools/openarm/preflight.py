"""Read-only environment summary. Run with the target Python interpreter."""
import argparse
import importlib.metadata as metadata
import platform
import shutil
import sys
from pathlib import Path


def check_lerobot_cpu():
    """Exercise the dataset imports without opening or downloading an episode."""
    import torch
    from lerobot.datasets.lerobot_dataset import LeRobotDataset
    from torchcodec.decoders import VideoDecoder

    for name in ("torchvision", "torchcodec", "datasets", "numpy", "pyarrow"):
        print(name, metadata.version(name))
    print("Imports OK:", LeRobotDataset.__name__, VideoDecoder.__name__)
    if torch.version.cuda is not None:
        raise SystemExit("Expected a CPU-only PyTorch build")
    vector = torch.arange(8, dtype=torch.float32, device="cpu")
    torch.testing.assert_close(vector.sum(), torch.tensor(28.0))
    print("CPU tensor test passed, torch.version.cuda =", torch.version.cuda)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lerobot-cpu", action="store_true", help="Test the CPU dataset stack")
    args = parser.parse_args()
    print(platform.platform(), platform.machine())
    print("Python", sys.version.split()[0], sys.executable)
    print("Free GiB", round(shutil.disk_usage(Path.cwd()).free / 2**30, 1))
    for tool in ("git", "uv", "ffmpeg", "openarm-dataset-validate", "openarm-dataset-convert"):
        print(tool, shutil.which(tool) or "not on PATH")
    for name in ("lerobot", "torch", "mujoco", "openarm-mujoco", "openarm-dataset"):
        try:
            print(name, metadata.version(name))
        except metadata.PackageNotFoundError:
            print(name, "not found in this interpreter")
    if args.lerobot_cpu:
        check_lerobot_cpu()
