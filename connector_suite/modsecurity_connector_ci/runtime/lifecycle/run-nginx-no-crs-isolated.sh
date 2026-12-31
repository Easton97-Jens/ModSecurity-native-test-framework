#!/bin/sh
# Run only the canonical NGINX No-CRS smoke as root, inside one private tree.
#
# The NGINX harness needs a root master and a separate unprivileged worker.
# Its path checks also reject any output directory with an ancestor that an
# unprivileged user owns. The caller therefore builds without privileges in
# VERIFIED_RUN_ROOT, the "verified" child of a fresh root-owned directory, and
# this script hands that child to root for the smoke only.
set -eu

SUDO=/usr/bin/sudo
verified=${VERIFIED_RUN_ROOT:?VERIFIED_RUN_ROOT is required}
root=${verified%/verified}
evidence=${EVIDENCE_ROOT:?EVIDENCE_ROOT is required}
caller_uid=$(/usr/bin/id -u)
caller_gid=$(/usr/bin/id -g)

case "$root" in
    /tmp/ModSecurity-conector-nginx-no-crs.[A-Za-z0-9][A-Za-z0-9][A-Za-z0-9][A-Za-z0-9][A-Za-z0-9][A-Za-z0-9]) ;;
    *) echo "FAIL: VERIFIED_RUN_ROOT is outside the NGINX No-CRS /tmp namespace" >&2; exit 1 ;;
esac
if [ -L "$root" ] || [ "$(/usr/bin/stat -c '%u:%a' "$root")" != 0:711 ]; then
    echo "FAIL: the parent of VERIFIED_RUN_ROOT must be a root-owned 0711 directory" >&2
    exit 1
fi
if [ "$verified" != "$root/verified" ] || [ -L "$verified" ] || [ ! -d "$verified" ]; then
    echo "FAIL: VERIFIED_RUN_ROOT must be an existing directory named verified" >&2
    exit 1
fi
case "$evidence/" in
    "$verified"/*) ;;
    *) echo "FAIL: EVIDENCE_ROOT must be inside VERIFIED_RUN_ROOT" >&2; exit 1 ;;
esac

return_tree() {
    status=$?
    trap - EXIT
    # The later validation and upload steps run without privileges.
    "$SUDO" -n /bin/chown -hR "$caller_uid:$caller_gid" "$verified" || status=1
    "$SUDO" -n /bin/chmod 700 "$verified" || status=1
    # The evidence reader opens every parent directory for reading. The worker
    # has stopped, and the content stays in private 0700 directories.
    "$SUDO" -n /bin/chmod 755 "$root" || status=1
    exit "$status"
}
trap return_tree EXIT

"$SUDO" -n /bin/chown -hR 0:0 "$verified"
# Search permission only: the worker reaches its own directories but cannot
# list this tree or read the private files in it.
"$SUDO" -n /bin/chmod 711 "$verified"
"$SUDO" -n /bin/mkdir -m 700 "$root/tests"
"$SUDO" -n /bin/mkdir -m 711 "$root/docroot"

# Root receives this closed list, not the caller's environment. SUDO_UID lets
# git accept the caller-owned checkout after env -i drops sudo's own value.
set --
for name in \
    ALLOW_RUNTIME_BUILDS ALLOW_RUNTIME_DOWNLOADS BUILD_ROOT CACHE_ROOT CI \
    CI_CONNECTOR_PROFILE CI_EVIDENCE_SCOPE CI_INTEGRATION_MODE \
    CI_PHASE4_MODE CI_PROFILE CI_PROTOCOL CONNECTOR \
    CONNECTOR_COMPONENT_CACHE CONNECTOR_REVISION CONNECTOR_ROOT \
    CONNECTOR_TEST_PROFILE CONNECTOR_TEST_SOURCE_PROFILE EVIDENCE_ROOT \
    FIVE_CONNECTOR_DIAGNOSTIC_ROOT FIVE_CONNECTOR_FRAMEWORK_COMMIT \
    FIVE_CONNECTOR_PARENT_COMMIT FIVE_CONNECTOR_PROFILE FRAMEWORK_REVISION \
    FRAMEWORK_ROOT LD_LIBRARY_PATH LOG_ROOT MODSECURITY_INCLUDE_DIR \
    MODSECURITY_LIB_DIR MODSECURITY_PREFIX NO_CRS_EVIDENCE_ROOT \
    NO_CRS_RUN_ID PATH PKG_CONFIG_PATH PYTHON PYTHONDONTWRITEBYTECODE \
    PYTHONNOUSERSITE PYTHONPATH PYTHONSAFEPATH RUNTIME_LOG_ROOT \
    RUNTIME_REPORT_OUTPUT_ROOT RUNTIME_RUN_ROOT SOURCE_ROOT TEST_ROOT \
    TMP_ROOT VERIFIED_BUILD_ROOT VERIFIED_COMPONENT_CACHE \
    VERIFIED_EVIDENCE_ROOT VERIFIED_RUN_ROOT; do
    value=$(/usr/bin/printenv "$name") || continue
    if [ -n "$value" ]; then
        set -- "$@" "$name=$value"
    fi
done

"$SUDO" -n /usr/bin/env -i \
    HOME=/nonexistent LC_ALL=C \
    SUDO_UID="$caller_uid" SUDO_GID="$caller_gid" \
    "$@" \
    CONNECTOR_TEST_OUTPUT_ROOT="$root/tests" \
    NGINX_DOCROOT_PROJECTION_PARENT="$root/docroot" \
    NGINX_DOCROOT_PROJECTION_ROOT="$root/docroot/case-root" \
    RUNTIME_EVIDENCE_ROOT="$evidence" \
    /bin/sh -c 'umask 066 && exec make -C "$CONNECTOR_ROOT" runtime-smoke-nginx'
