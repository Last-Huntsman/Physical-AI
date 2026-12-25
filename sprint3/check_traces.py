"""Check all archived PPO state trajectories using only NumPy."""
import csv
from pathlib import Path
import numpy as np


def main():
    folder = Path(__file__).parent / "results"
    files = sorted(folder.glob("*.csv"))
    assert len(files) == 7
    starts = {}
    for table in files:
        with table.open() as f, np.load(table.with_suffix(".npz")) as trace:
            rows = list(csv.DictReader(f))
            assert len(rows) == 10
            for i, row in enumerate(rows,1):
                q = trace[f"q_{i}"]
                v = trace[f"v_{i}"]
                pos = trace[f"targets_{i}"]
                quat = trace[f"quat_{i}"]
                goal = trace[f"goal_{i}"]
                assert all(np.isfinite(a).all() for a in (q,v,pos,quat,goal))
                assert len(q) == int(row["steps"])+1
                first = np.concatenate([q[0],v[0],pos[0],quat[0],goal])
                np.testing.assert_array_equal(starts.setdefault(i,first),first)
                error = np.linalg.norm(q[-1,9:12].astype(float)-goal)
                assert abs(float(row["end_distance_m"])-error) < 1e-6
                assert (error < .05) == bool(int(row["success"]))
                assert (max(q[:,11]) > .2) == bool(int(row["lift"]))
                assert int(row["seed"]) == 141+i
            states = [trace[f"q_{i}"] for i in range(1,11)]
            cube = [np.linalg.norm(q[:,9:12]-q[0,9:12],axis=1).max() for q in states]
            joints = [np.abs(q[:,:7]-q[0,:7]).max() for q in states]
            print(table.stem, len(rows), "verified. Median peak displacement (mm, rad):",
                  1000*np.median(cube), np.median(joints))


if __name__ == "__main__":
    main()
