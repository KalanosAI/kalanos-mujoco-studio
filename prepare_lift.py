"""Build a manifest from the controlled robomimic Lift audit and source file."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import h5py
import numpy as np


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def resolve(recording, report):
    """Verify report provenance and resolve the recorded row (no simulator needed)."""
    recording_sha = sha(recording)
    evidence = report.get("run", {}).get("source", {})
    canonical = json.dumps([[recording.name, recording_sha]], separators=(",", ":"))
    if (evidence.get("canonicalization") != "sorted-relative-path-content-sha256-v1"
            or evidence.get("scope") != "complete" or evidence.get("covered_inputs") != 1
            or not evidence.get("complete")
            or evidence.get("digest") != hashlib.sha256(canonical.encode()).hexdigest()):
        raise ValueError("Audit does not match the recording; use --hash-source")
    matches = [f for f in report.get("findings", []) if f["metric_id"] == "integrity.missing_pct"
               and f.get("source_field") == "actions"]
    if len(matches) != 1:
        raise ValueError("Lift pilot expects a single missing-action finding")
    f = matches[0]
    key = re.fullmatch(re.escape(recording.name) + r"::data_(demo_\d+)", f["episode_id"])
    channel = re.fullmatch(r"actions_(\d+)", f["channel"])
    if not key or not channel:
        raise ValueError("Audit episode or channel could not be mapped")
    demo = key[1]
    col = int(channel[1])
    with h5py.File(recording, "r") as h:
        g = h.get(f"data/{demo}")
        if g is None or "actions" not in g or "states" not in g:
            raise ValueError("Episode has no paired actions and saved states")
        a, states = g["actions"], g["states"][:]
        if a.ndim != 2 or states.ndim != 2 or len(a) != len(states) or col >= a.shape[1]:
            raise ValueError("Action and saved-state rows cannot be aligned")
        rows = np.flatnonzero(np.isnan(a[:, col]))
        if len(rows) != 1 or f["evidence"] != {"n_missing": 1, "n_samples": len(a)}:
            raise ValueError("The source does not match the audit finding")
        xml = g.attrs["model_file"]
        meta = json.loads(h["data"].attrs["env_args"])
    return recording_sha, demo, f["channel"], int(rows[0]), states, xml, meta


def main():
    import robosuite

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recording", type=Path)
    p.add_argument("report", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    report = json.loads(args.report.read_text())
    recording_sha, demo, channel, row_index, states, xml, meta = resolve(args.recording, report)
    kw = meta["env_kwargs"]
    hz = float(kw["control_freq"])
    kw.update(has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False)
    env = robosuite.make(meta["env_name"], **kw)
    try:
        normalized = env.edit_model_xml(xml)
        env.reset_from_xml_string(normalized)
        for row in states:
            env.sim.set_state_from_flattened(row)
            env.sim.forward()
            np.testing.assert_array_equal(env.sim.get_state().flatten(), row)
    finally:
        env.close()
    if sha(args.recording) != recording_sha:
        raise ValueError("Recording changed during preparation")
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    model, archive = output / "model.xml", output / "states.npz"
    model.write_text(normalized)
    np.savez_compressed(archive, states=states)
    m = {"schema": "kalanos.studio.replay.v1", "model_sha256": sha(model),
         "states_sha256": sha(archive), "source_sha256": recording_sha,
         "episode": demo, "channel": channel, "step": row_index, "hz": hz,
         "camera": "agentview", "finding": "Missing action value", "context": "Controlled test copy; advisory",
         "row_provenance": "Derived from the audited actions column; zero-based saved state row."}
    (output / "finding.json").write_text(json.dumps(m, indent=2) + "\n")
    print(f"{demo} step {m['step']}, {len(states)} exact source rows, {hz:g} Hz nominal")


if __name__ == "__main__":
    main()
