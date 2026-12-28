"""Build a self-contained, frame-indexed viewer for the cached Cell episode."""
import base64
import io
import json
from pathlib import Path

import av
from PIL import Image

from analyze_episode import RIGHT, ROOT, load_episode, summarize
from day01 import CAM


def previews(info, meta, times):
    """Match video presentation timestamps to Parquet before encoding previews."""
    key = f"videos/{CAM}"
    path = info["video_path"].format(video_key=CAM, chunk_index=meta[key + "/chunk_index"],
                                     file_index=meta[key + "/file_index"])
    start = meta[key + "/from_timestamp"]
    with av.open(str(ROOT / path)) as video:
        frames = video.decode(video=0)
        for i, t in enumerate(times):
            frame = next(frames, None)
            if frame is None or frame.time is None or abs(frame.time - start - t) > 1e-4:
                raise ValueError(f"Video timestamp mismatch at frame {i}")
            image = frame.to_image().resize((640, 400), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            image.save(buf, format="WEBP", quality=85, method=2)
            yield base64.b64encode(buf.getvalue()).decode("ascii")


def main():
    info, meta, times, tasks, names, state, action = load_episode()
    stats = summarize(state, action, names).loc[RIGHT]
    idx = [names.index(key) for key in RIGHT]
    payload = dict(t=times.tolist(), task=next(iter(tasks.values())), fps=info["fps"],
                   state=state[:, idx].T.tolist(), action=action[:, idx].T.tolist(),
                   peak=stats.peak_frame.tolist(), mae=stats.mae.tolist(),
                   images=list(previews(info, meta, times)))
    template = Path(__file__).with_name("episode.html").read_text()
    data = json.dumps(payload, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    out = ROOT / "episode-0.html"
    out.write_text(template.replace("__EPISODE__", data))
    print(f"{out} | {len(times)} matched frames | {out.stat().st_size/1e6:.2f} MB")


if __name__ == "__main__":
    main()
