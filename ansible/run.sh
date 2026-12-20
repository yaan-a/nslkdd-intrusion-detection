#!/usr/bin/env bash
# Run the playbook from a container, against the running Compose stack.
# Extra arguments go to ansible-playbook, for example:  bash ansible/run.sh --check
set -euo pipefail
cd "$(dirname "$0")"
docker build -q -t nslkdd-ansible . >/dev/null
# Keep Git Bash on Windows from rewriting the socket path.
MSYS_NO_PATHCONV=1 docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  nslkdd-ansible install_monitoring.yml "$@"
