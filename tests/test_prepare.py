import hashlib
import json

import h5py
import numpy as np
import pytest

from prepare_lift import resolve, sha


def build(tmp_path, *, aligned=True, missing_states=False, anomalies=(1,)):
    p = tmp_path / "fixture.hdf5"
    actions = np.zeros((4, 2))
    for step in anomalies:
        actions[step, 0] = np.nan
    with h5py.File(p, "w") as handle:
        demo = handle.create_group("data/demo_1")
        demo["actions"] = actions
        if not missing_states:
            demo["states"] = np.zeros((4 if aligned else 3, 3))
        demo.attrs["model_file"] = "<mujoco/>"
        handle["data"].attrs["env_args"] = "{}"
    digest = hashlib.sha256(json.dumps([[p.name, sha(p)]], separators=(",", ":")).encode()).hexdigest()
    audit = {
        "run": {"source": {"canonicalization": "sorted-relative-path-content-sha256-v1",
                           "scope": "complete", "covered_inputs": 1, "complete": True, "digest": digest}},
        "findings": [{"metric_id": "integrity.missing_pct", "source_field": "actions",
                      "episode_id": f"{p.name}::data_demo_1", "channel": "actions_0",
                      "evidence": {"n_missing": 1, "n_samples": 4}}],
    }
    return p, audit


def test_resolves_exact_row(tmp_path):
    p, audit = build(tmp_path)
    assert resolve(p, audit)[1:4] == ("demo_1", "actions_0", 1)


def test_bad_digest(tmp_path):
    p, audit = build(tmp_path)
    audit["run"]["source"]["digest"] = "incorrect"
    with pytest.raises(ValueError, match="does not match the recording"):
        resolve(p, audit)


@pytest.mark.parametrize("count", [0, 2])
def test_wrong_finding_count(tmp_path, count):
    p, audit = build(tmp_path)
    audit["findings"] *= count
    with pytest.raises(ValueError, match="single missing-action"):
        resolve(p, audit)


def test_malformed_channel(tmp_path):
    p, audit = build(tmp_path)
    audit["findings"][0]["channel"] = "bad"
    with pytest.raises(ValueError, match="could not be mapped"):
        resolve(p, audit)


@pytest.mark.parametrize("options,error", [
    ({"missing_states": True}, "no paired actions"),
    ({"aligned": False}, "cannot be aligned"),
    ({"anomalies": (0, 1)}, "does not match the audit finding"),
])
def test_bad_source(tmp_path, options, error):
    p, audit = build(tmp_path, **options)
    with pytest.raises(ValueError, match=error):
        resolve(p, audit)
