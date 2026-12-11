# Kalanos for MuJoCo Studio

**Jump from a robotics dataset audit finding to the exact recorded pose.**

If an audit flags a demonstration, you shouldn't have to scrub the entire recording to find the relevant moment. This community plugin adds a **Recording Audit** panel to the [MuJoCo Studio Web Viewer](https://mujoco.readthedocs.io/en/4.1.0/studio/web_viewers.html). Click **Jump to finding** to restore the saved simulator state at that step. **Back to start** makes it easy to compare.

`Kalanos audit → verified recording row → saved pose in Studio`

The replay runs locally. It does not execute recorded actions, step physics, change the source dataset, or require changes to MuJoCo or robomimic.

## Run the Lift example

**Requirements:** Python 3.12, Git, curl, and a WebGL-capable browser. Tested with MuJoCo Studio 4.1.0's Web Viewer on Apple silicon macOS in Chrome.

### 1. Clone and install

The preparation, grading, and viewer environments stay separate so Studio can use its newer MuJoCo runtime.

```bash
git clone https://github.com/KalanosAI/kalanos-mujoco-studio.git
cd kalanos-mujoco-studio

python3.12 -m venv .prep
.prep/bin/python -m pip install 'mujoco==3.3.1' 'robosuite==1.5.1' h5py

python3.12 -m venv .grade
.grade/bin/python -m pip install 'kalanos[hdf5]==0.11.0'

python3.12 -m venv .studio
.studio/bin/python -m pip install 'mujoco==4.1.0'
```

### 2. Download, grade, and prepare the recording

This downloads the [pinned public robomimic Lift PH dataset](https://huggingface.co/datasets/amandlek/robomimic/blob/74fa018461f479cd9fd15b924a16103012096203/v1.5/lift/ph/low_dim_v15.hdf5). The fixture script copies three demonstrations into a new file and deliberately inserts **one missing action** so there's a known finding to replay. It does not alter the download.

```bash
curl --fail --location --output low_dim_v15.hdf5 \
  https://huggingface.co/datasets/amandlek/robomimic/resolve/74fa018461f479cd9fd15b924a16103012096203/v1.5/lift/ph/low_dim_v15.hdf5

.prep/bin/python make_controlled_fixture.py low_dim_v15.hdf5 lift-3-nan.hdf5
.grade/bin/kalanos grade lift-3-nan.hdf5 \
  --profile numeric-core-v1 --tier standard --hash-source --report audit.json
.prep/bin/python prepare_lift.py lift-3-nan.hdf5 audit.json replay
```

### 3. Jump to the finding in Studio

```bash
.studio/bin/python kalanos_studio_replay.py replay
```

Open [http://127.0.0.1:8768/](http://127.0.0.1:8768/) and click **Jump to finding**. The panel moves from step **0** to **17** in `demo_1`, for channel `actions_0`. **0.85 s** is calculated from the declared 20 Hz control rate, not a measured capture timestamp.

Use `--port 8769` if port 8768 is busy. Press **Ctrl+C** in the terminal to stop the local viewer.

## Verify the result

```bash
.studio/bin/python test_replay.py replay
```

The check restores each of the 58 saved states and verifies an exact match, then tests that invalid target steps and an altered state archive are rejected.

## Compatibility and limits

- The example handles **one missing-action finding in a robomimic Lift HDF5 recording with saved simulator states**. Arbitrary reports or recordings without simulator states aren't supported yet.
- Kalanos identifies the episode and channel. The preparation script matches the audit's source digest and finds the exact row by scanning the flagged action channel. That row is not supplied by the grader for this check.
- The prepared model references assets from `.prep`. Keep that environment installed while replaying, and regenerate the bundle when moving to another machine. Open only trusted replay bundles and model assets.
- The tested entry point is the local **Studio Web Viewer**, not the native Studio app or classic `mujoco.viewer`. No dataset files or third-party model assets are distributed here.

Maintained by [Kalanos AI](https://kalanos.ai/) as an independent community plugin. [Kalanos Grader](https://github.com/KalanosAI/kalanos) · [Studio Python plugin API](https://mujoco.readthedocs.io/en/4.1.0/studio/python_plugins.html) · [Apache 2.0 license](LICENSE)
