"""Runs dbt, and says which test or model failed, so that the alert can say it too."""

import subprocess

from pipeline.places import HOME


def dbt_build():
    command = ["dbt", "build", "--target-path", "/tmp/dbt-target", "--log-path", "/tmp/dbt-logs"]
    done = subprocess.run(command, cwd=HOME / "dbt", capture_output=True, text=True)
    print(done.stdout, done.stderr)
    if done.returncode:
        bad = [" ".join(line.split()) for line in done.stdout.splitlines() if line.strip().startswith(("Failed", "[error]"))]
        raise RuntimeError("dbt build: " + "; ".join(bad[:3]))
