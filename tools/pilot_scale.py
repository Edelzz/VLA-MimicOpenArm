"""One isolated Day 16 webcam pilot. Keep the official recorder unchanged."""
import argparse
import sys

from openarm import record_episode as recorder

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", type=float, choices=(0.5, 0.7, 0.8), default=0.8)
    scale = parser.parse_args().scale
    class Pilot(recorder.Episode):
        def begin(self, data):
            super().begin(data)
            if self.info["official"] or not self.info["pilot"]:
                raise RuntimeError("Only pilot mode is supported")
            self.info.update(motion_scale=scale)

    recorder.Episode = Pilot
    sys.argv[1:] = ["--webcam-neutral"]
    recorder.main()


if __name__ == "__main__":
    main()
