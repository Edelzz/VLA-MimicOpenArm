"""Read-only environment summary. Run with the target Python interpreter."""
import importlib.metadata as metadata
import platform
import shutil
import sys
from pathlib import Path

if __name__ == "__main__":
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
