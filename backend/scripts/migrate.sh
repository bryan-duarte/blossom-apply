#!/bin/sh
set -eu

python scripts/bootstrap_roles.py
alembic -c alembic.core.ini upgrade head
alembic -c alembic.ops.ini upgrade head
python scripts/setup_checkpointer.py
python scripts/seed_core.py
python scripts/seed_policies.py
