# Airflow as its makers ship it, with the two programs that this course adds.
FROM apache/airflow:3.4.1

# DuckDB for our tasks. Naming Airflow again keeps pip from changing its version.
RUN pip install --no-cache-dir "apache-airflow==3.4.1" "duckdb==2.0.1"

# dbt in an environment of its own, so that its packages cannot disturb those of Airflow.
ENV DO_NOT_TRACK=1
RUN python -m venv /home/airflow/dbt \
 && /home/airflow/dbt/bin/pip install --no-cache-dir "dbt==2.0.20" \
 && ln -s /home/airflow/dbt/bin/dbt /home/airflow/.local/bin/dbt

# dbt fetches its DuckDB driver the first time it connects. Do that now, while the image is built.
RUN mkdir /tmp/first && cd /tmp/first \
 && printf 'name: first\nversion: "1.0.0"\nprofile: first\n' > dbt_project.yml \
 && printf 'first:\n  target: dev\n  outputs:\n    dev:\n      type: duckdb\n      path: first.duckdb\n' > profiles.yml \
 && dbt debug && rm -rf /tmp/first && chmod -R g=u /home/airflow/.cache

# For the tests of module 9.
RUN pip install --no-cache-dir "pytest==9.2.0"
