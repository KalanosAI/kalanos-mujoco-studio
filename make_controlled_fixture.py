"""Copy three demos from the pinned public Lift file and plant one missing value."""
import argparse
import hashlib
from pathlib import Path

import h5py
import numpy as np

SOURCE_SHA256 = "2067777cb8b532e9263dd09fd6448c41cc31224bb27be4a3b734010ae13eb540"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("original", type=Path)
    p.add_argument("copy", type=Path)
    a = p.parse_args()
    with a.original.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SOURCE_SHA256:
            p.error("Original file does not match the pinned source")
    with h5py.File(a.original, "r") as source, h5py.File(a.copy, "x") as target:
        data = target.create_group("data")
        for key, value in source["data"].attrs.items():
            data.attrs[key] = value
        for n in range(3):
            source["data"].copy(f"demo_{n}", data)
        data.attrs["total"] = sum(len(data[key]["actions"]) for key in data)
        actions = data["demo_1"]["actions"]
        if not np.isfinite(actions[17, 0]):
            raise ValueError("Expected a finite original action")
        actions[17, 0] = np.nan


if __name__ == "__main__":
    main()
