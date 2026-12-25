"""Decode each recording and validate timing and counts against its CSV."""
import csv
from pathlib import Path
import av
import numpy as np


def check(directory, group):
    rows = []
    for name in group:
        with (directory / (name+".csv")).open() as stream:
            log = list(csv.DictReader(stream))
        bc = "frames" in log[0]
        if bc:
            counts = [int(r["frames"]) for r in log]
            assert all(k == int(r["steps"])+1 for k,r in zip(counts,log))
            fps = 20
        else:
            counts = [(int(r["steps"])+4)//5+1 for r in log]
            fps = 10
        with av.open(str(directory / (name+".mp4"))) as video:
            channel = video.streams.video[0]
            assert float(channel.average_rate) == fps
            assert (channel.width,channel.height) == ((336,384) if bc else (384,336))
            means, changes, previous = [], [], None
            for i, frame in enumerate(video.decode(channel)):
                assert abs(float(frame.pts * frame.time_base) - i / fps) < 0.0001
                gray = frame.to_ndarray(format="gray")[24:-24:4,::4].astype(float)
                assert np.isfinite(gray).all() and gray.std() > 2
                means.append(float(gray.mean()))
                if previous is not None:
                    changes.append(np.abs(gray-previous).mean())
                previous = gray
            assert len(means)==sum(counts) and max(changes)>0
        print(name, len(means), fps, round(len(means)/fps,2), flush=True)
        for row,count in zip(log,counts):
            rows.append([name,row["trial"],row["seed"],row["success"],fps,count,
                         sum(counts[:int(row["trial"])-1])/fps])
    with (directory/"video_index.tsv").open("w", newline="") as stream:
        writer=csv.writer(stream,delimiter="\t")
        writer.writerow(["video","trial","seed","success","fps","frames","start_s"])
        writer.writerows(rows)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    check(root/"sprint4"/"measurements",["small","best","last","expert"])
    check(root/"sprint3"/"results",["baseline","baseline_noise","max_iters_500","max_iters_500_noise",
                                    "box_target_strong","qpos_strong","box_target_zero"])
