#!/bin/bash
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]
if [[ -c /dev/kvm ]] && getent group kvm >/dev/null; then
    exec sudo -n --preserve-env=GITHUB_ACTIONS,RUNNER_ENVIRONMENT,RUNNER_TEMP \
        runuser -u "$(id -un)" -g kvm -- python3 "$@"
fi
exec python3 "$@"
