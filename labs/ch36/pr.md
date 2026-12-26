Title: Evaluate the priority weight once per new task instance

Creating a Dag run evaluates the weight rule twice for every task: once in
the TaskInstance constructor, and once more in `insert_mapping`. The default
rule visits all downstream tasks, so long chains are slow to schedule.

Creating one run of a chain of 2,000 tasks took 2.15 s before this change and
1.18 s after it (SQLite, median of 7).

The constructor now calls `refresh_from_task` last. Until now, only the
second evaluation could see `ti.id`, `ti.max_tries` and `ti.dag_version_id`,
so a custom rule that reads them would break without this move. It also makes
them visible when a `task_instance_mutation_hook` is set, because task
instances are then created one by one.

The docs now say when `get_weight` is called.

Checked: `test_taskinstance.py`, `test_dagrun.py`, `test_dag.py`,
`test_mappedoperator.py` and `test_cleartasks.py` on SQLite, static checks.
Not checked: PostgreSQL, MySQL, Breeze.

##### Was generative AI tooling used to co-author this PR?

- [X] Yes (please specify the tool below)

Generated-by: Claude Code (Opus 5.6) following [the guidelines](https://github.com/apache/airflow/blob/main/contributing-docs/05_pull_requests.rst#gen-ai-assisted-contributions)
