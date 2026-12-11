# Kalanos for MuJoCo Studio

**Jump from a robotics dataset audit finding to the exact recorded pose.**

[![Version 0.1.1](https://img.shields.io/badge/version-0.1.1-245c46)](CHANGELOG.md)
[![Studio Web 4.1.0](https://img.shields.io/badge/MuJoCo%20Studio-Web%204.1.0-387481)](#compatibility-and-limits)
[![Tests](https://github.com/KalanosAI/kalanos-mujoco-studio/actions/workflows/test.yml/badge.svg)](https://github.com/KalanosAI/kalanos-mujoco-studio/actions/workflows/test.yml)
[![Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-634cb1)](LICENSE)

If an audit flags a demonstration, **Jump to finding** takes you from the report to the saved simulator state at that step. Replay is local and read-only: no action execution, physics stepping, data upload, or changes to MuJoCo or robomimic.

[**Quickstart**](#quickstart-no-dataset-download) · [**Reproduce the Lift audit**](#run-the-lift-example) · [**Compatibility**](#compatibility-and-limits)

## See it in Studio

<p align="center">
  <a href="docs/media/jump-to-finding.mp4">
    <img src="docs/media/jump-to-finding.gif" alt="In MuJoCo Studio, click Jump to finding to move the saved robomimic Lift pose from step 0 to step 17." width="864" />
  </a>
</p>

**[Watch the captioned MP4](docs/media/jump-to-finding.mp4)** · Six seconds, from actual Studio captures. The missing action was deliberately inserted in a test copy of the Lift recording.

| Before: saved step 0 | After: saved step 17 |
| --- | --- |
| [![Studio at the start of the Lift recording](docs/media/studio-before.jpg)](docs/media/studio-before.jpg) | [![Studio at the finding after the click](docs/media/studio-after.jpg)](docs/media/studio-after.jpg) |

## Quickstart: no dataset download

**Python 3.12 only.** Python 3.13 and later are not supported yet, and pip will reject them.

Try the same viewer and jump with the included self-contained synthetic arm. It has a predefined finding, not a grader result. No HDF5 download or third-party model assets are needed.

```bash
git clone https://github.com/KalanosAI/kalanos-mujoco-studio.git
cd kalanos-mujoco-studio
python3.12 -m venv .studio
.studio/bin/python -m pip install .
.studio/bin/kalanos-studio examples/quickstart
```

Open [http://127.0.0.1:8768/](http://127.0.0.1:8768/). Click **Jump to finding** to move from step **0** to **17**, and **Back to start** to compare. Use `--port 8769` if the port is busy. Press **Ctrl+C** in the terminal to stop the viewer.

## Run the Lift example

**Requirements:** Python 3.12 only, Git, curl, and a WebGL-capable browser. Tested with MuJoCo Studio 4.1.0's Web Viewer on Apple silicon macOS in Chrome.

### 1. Install the Lift tools

Start from a clone of this repository. The Lift preparation and fixture scripts run from the clone; only the Studio viewer command is installed by pip. Use separate environments for robosuite, Kalanos, and Studio.

```bash
git clone https://github.com/KalanosAI/kalanos-mujoco-studio.git
cd kalanos-mujoco-studio

python3.12 -m venv .studio
.studio/bin/python -m pip install .

python3.12 -m venv .prep
.prep/bin/python -m pip install -r requirements/lift-prep.txt
python3.12 -m venv .grade
.grade/bin/python -m pip install -r requirements/lift-grade.txt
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
.studio/bin/kalanos-studio replay
```

Open [http://127.0.0.1:8768/](http://127.0.0.1:8768/) and click **Jump to finding**. The panel moves from step **0** to **17** in `demo_1`, for channel `actions_0`. **0.85 s** is calculated from the declared 20 Hz control rate, not a measured capture timestamp.

Use `--port 8769` if port 8768 is busy. Press **Ctrl+C** in the terminal to stop the local viewer.

## Tests

Run from the repository root after creating `.studio`. The `.[test]` extra is required; it installs pytest and h5py.

```bash
.studio/bin/python -m pip install '.[test]'
.studio/bin/python -m pytest -q
KALANOS_STUDIO_BIN=.studio/bin/kalanos-studio bash scripts/smoke_studio.sh
```

CI starts Studio with the portable example, requests the Web Viewer over loopback, and verifies Studio serves the loaded model. This is not a browser click test. Unit tests cover state restoration, mismatched source digests, ambiguous findings, unaligned rows, invalid targets, and modified assets. The full Lift example is tested separately.

## Compatibility and limits

| Path | Version / coverage |
| --- | --- |
| Quickstart viewer | MuJoCo Studio Web 4.1.0, Python 3.12; visually tested on Apple silicon macOS in Chrome |
| Automated checks | Linux GitHub runner; headless Studio launch and validation |
| Lift end-to-end | Kalanos 0.11.0 and robosuite 1.5.1; tested on Apple silicon macOS |

- The Lift recipe resolves **one missing-action finding** and requires a recording with saved simulator states. Arbitrary reports or recordings without simulator states aren't supported yet.
- Kalanos identifies the episode and channel. The preparation script matches the audit's source digest and finds the exact row by scanning the flagged action channel. That row is not supplied by the grader for this check.
- The prepared model references assets from `.prep`. Keep that environment installed while replaying, and regenerate the bundle when moving to another machine. Open only trusted replay bundles and model assets.
- Interactive browser testing has been on macOS only. Linux is tested headlessly in CI; Windows is untested.
- The tested entry point is the local **Studio Web Viewer**, not the native Studio app or classic `mujoco.viewer`. No public dataset files or third-party model assets are distributed here.

Maintained by [Kalanos AI](https://kalanos.ai/) as an independent community plugin. [Kalanos Grader](https://github.com/KalanosAI/kalanos) · [Studio Python plugin API](https://mujoco.readthedocs.io/en/4.1.0/studio/python_plugins.html) · [Apache 2.0 license](LICENSE)
