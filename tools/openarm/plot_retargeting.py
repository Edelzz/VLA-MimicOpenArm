"""Plot synthetic hand motion and the corresponding mathematical target."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from retargeting import retarget, synthetic_config


def main():
    config = synthetic_config()
    scale = 0.5
    # Move right, lift, reach past the X limit, then lower the hand.
    corners = np.array([[0, 0, .5], [.2, 0, .5], [.2, -.2, .5],
                        [.2, -.2, 1], [.2, 0, 1]])
    hand = np.vstack([np.linspace(a, b, 21)[:-1] for a, b in zip(corners, corners[1:])]
                     + [corners[-1:]])
    targets = [retarget(point, .5, scale=scale, **config) for point in hand]
    robot = np.array([target.xyz_robot_m for target in targets])
    limited = np.array([bool(target.limited_axes) for target in targets])
    assert np.allclose(robot[::20], [[.4, 0, .3], [.4, -.1, .3], [.4, -.1, .4],
                                    [.6, -.1, .4], [.6, -.1, .3]])
    fig = plt.figure(figsize=(13, 7.5))
    fig.subplots_adjust(left=.04, right=.94, bottom=.15, top=.87, wspace=.18)
    fig.suptitle("Retargeting 3D  ·  Dữ liệu giả lập  ·  Scale 0,5", fontsize=17)
    for index, (points, title, axes, color) in enumerate([
        (hand, "Bàn tay trong hệ camera", ("phải", "xuống", "ra xa"), "#007567"),
        (robot, "Mục tiêu kẹp trong hệ robot", ("tiến", "trái", "lên"), "#2454aa"),
    ], start=1):
        ax = fig.add_subplot(1, 2, index, projection="3d")
        ax.set_title(title, fontsize=14)
        ax.plot(*points.T, color=color, lw=3)
        ax.scatter(*points[::20].T, color=color, s=40, depthshade=False)
        for label, point in zip("ABCDE", points[::20]):
            ax.text(*point, "  " + label, fontsize=11, weight="bold")
        ax.scatter(*points[limited].T, color="#d45014", s=14, depthshade=False)
        for axis, direction, setter in zip("XYZ", axes, (ax.set_xlabel, ax.set_ylabel, ax.set_zlabel)):
            setter(f"{axis} · {direction} (m)")
        ax.set_box_aspect((1, 1, 1), zoom=.8)
        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
        ax.view_init(elev=23, azim=-55)
    fig.text(.5, .045, "A → E theo thời gian   ·   Cam đánh dấu mẫu bị giới hạn X ở 0,60 m   ·   Hai hình dùng thang đo riêng",
             ha="center", fontsize=11)
    out = Path("results/day02/retargeting-3d.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=160)
    print(out, len(hand), "samples,", limited.sum(), "limited")


if __name__ == "__main__":
    main()
