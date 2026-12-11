# Contributing

Open an issue before proposing a new recording format. Include the format, whether it provides saved simulator states, and a small, shareable description of the desired workflow.

Run `python -m pip install '.[test]'` and `python -m pytest -q` in a Python 3.12 virtual environment. When touching the viewer, also try `kalanos-studio examples/quickstart` and verify **Jump to finding** and **Back to start**. Use generated fixtures for tests. Do not upload private recordings or reports.
