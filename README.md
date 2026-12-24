# Pipelines: the course stack

The files for the course *Data engineering 2: Pipelines and orchestration*. The course tells you when to use which.

```bash
git clone https://github.com/pherwerz-lms/data-pipelines-course-starter.git pipelines
cd pipelines
docker compose up -d --wait
```

| File or folder | What it is |
| --- | --- |
| `compose.yaml`, `stack/` | the containers: the shop's database, the delivery API, and Airflow 3.4.1 from module 5 on |
| `sources/` | the practice data. Please change nothing here |
| `world.py` | moves the practice world to a morning in July 2026 |
| `faults.py` | breaks something on purpose |
| `runs.py` | shows the runs of a Dag in the terminal |
| `check.py`, `expected.json` | compares your tables with what they should be, and collects the hand-in of the project |
| `use_step.py`, `steps/` | finished code, if yours does not work |
| `practice.py` | small helpers for the lessons |
| `pipeline/`, `dags/`, `dbt/` | your pipeline. You write most of it during the course |

You need Docker with Compose, Python 3.13, 8 GB of memory and about 7 GB of free disk space. On Windows work in Ubuntu (WSL 2) with Docker Desktop.

All people, orders, payments and companies in the data are invented. The passwords and keys in these files are for this practice world only. Do not use them anywhere else.

## Licence

The code and the invented data in this repository are under the MIT licence: see `LICENSE`. You may copy, change and publish them, as long as the notice stays.
