#!/bin/bash
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]
# Use the runner's existing device group; never change device permissions.
if [[ -c /dev/kvm ]] && getent group kvm >/dev/null; then
    exec sudo -n --preserve-env=GITHUB_ACTIONS,RUNNER_ENVIRONMENT,RUNNER_TEMP \
        runuser -u "$(id -un)" -g kvm -- python3 scripts/install-smoke.py "$@"
fi
exec python3 scripts/install-smoke.py "$@"
