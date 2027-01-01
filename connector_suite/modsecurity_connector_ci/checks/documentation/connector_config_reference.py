#!/usr/bin/env python3
"""Source-backed configuration inventory and Markdown renderer.

This module is deliberately shared by the generator and the checker.  It does
not use an aspirational option list: every connector-specific entry starts with
one of the parser/registration surfaces below.  Example-only host fields are
kept separate and carry their checked-in example as the source anchor.
"""

from __future__ import annotations
from modsecurity_test_framework.connector_context import connector_root
from modsecurity_connector_ci.lib.common_runtime_source import read_common_runtime

from collections import defaultdict
from pathlib import Path
import json
import re
from typing import Any, Iterable


ROOT = connector_root()
CONNECTORS = ("apache", "nginx", "haproxy", "lighttpd")
COMMON_CONFIGURATION_PATH = "examples/common/common-connector-configuration"
ENGINE_DIRECTIVES_PATH = "examples/common/modsecurity-directives"
CONNECTOR_REFERENCE_PATH = "examples/{connector}/configuration-reference"


# Reused source-backed text values.  Keeping these constants local to the
# inventory renderer preserves the emitted JSON and Markdown bytes while
# making one authoritative source explicit for each repeated literal.
DEFAULT_SOURCE_ENABLE = "common/include/msconnector/options.h:MSCONNECTOR_DEFAULT_ENABLE"
DEFAULT_NONE_OPTIONAL = "none; optional"
DEFAULT_SOURCE_PARSER_REGISTRATION = "parser registration has no default"
ALLOWED_VALUES_ON_OFF = "on | off"
VALUE_OFF = "off"
DEFAULT_SOURCE_USE_ERROR_LOG = "common/include/msconnector/options.h:MSCONNECTOR_DEFAULT_USE_ERROR_LOG"
ALLOWED_VALUES_PHASE4_MODE = "off | safe | strict"
DEFAULT_SOURCE_PHASE4_MODE = "common/include/msconnector/options.h:MSCONNECTOR_DEFAULT_PHASE4_MODE"
ALLOWED_VALUES_POSITIVE_INTEGER = "positive integer"
REMOTE_RULE_VALUE_TYPE = "registered but always rejected runtime setting"
REMOTE_RULE_ALLOWED_VALUES = "no value is accepted"
REMOTE_RULE_DEFAULT = "no usable value"
REMOTE_RULE_DEFAULT_SOURCE = "security policy: remote rule loading disabled"
REMOTE_RULE_EFFECT = "Policy A rejects remote-rule configuration before a rule loader or network operation."
REMOTE_RULE_INHERITANCE = "No remote value can be inherited or merged because every use is rejected."
REMOTE_RULE_MERGE_BEHAVIOR = "No remote value can be merged because every use is rejected before rule loading."
NGINX_CONFIGURATION_CONTEXTS = "NGX_HTTP_MAIN_CONF (http), NGX_HTTP_SRV_CONF (server), NGX_HTTP_LOC_CONF (location)"
LIGHTTPD_SERVER_SCOPE = "T_CONFIG_SCOPE_SERVER"
VALUE_TYPE_LIGHTTPD_BOOLEAN = "lighttpd boolean"
ALLOWED_VALUES_LIGHTTPD_BOOLEAN = "lighttpd boolean values; examples use enable/disable"
DEFAULT_SOURCE_LIGHTTPD_PLUGIN_DATA = "ck_calloc plugin_data allocation and default config"
LIGHTTPD_DEFAULTS_ONLY_INHERITANCE = "Only defaults are loaded; the module has no request-time conditional patch path."
LIGHTTPD_DEFAULTS_MERGE = "config_plugin_values_init populates defaults; no documented per-request merge."
ALLOWED_VALUES_COMMON_BOOLEAN = "on | off | true | false | 1 | 0 | yes | no"
DEFAULT_SOURCE_COMMON_APPLY_DEFAULTS = "common/src/config.c:msconnector_config_apply_defaults"
DEFAULT_SOURCE_RUNTIME_PARSER = "runtime parser has no default"
ALLOWED_VALUES_HEADER_NAME = "non-empty HTTP header name"
DEFAULT_SOURCE_RUNTIME_DEFAULTS = "common/runtime/msconnector_runtime.c:runtime_defaults"
ALLOWED_VALUES_BODY_MODE = "none | buffered | streaming"
VALUE_TYPE_POSITIVE_DECIMAL_BYTES = "positive decimal bytes"
DEFAULT_SOURCE_DEFAULT_BLOCK_STATUS = "common/include/msconnector/block_statuses.h:MSCONNECTOR_DEFAULT_BLOCK_STATUS"
DEFAULT_SOURCE_DEFAULT_ERROR_STATUS = "common/include/msconnector/block_statuses.h:MSCONNECTOR_DEFAULT_ERROR_STATUS"
DEFAULT_SOURCE_MAX_HEADER_COUNT = "common/include/msconnector/limits.h:MSCONNECTOR_MAX_HEADER_COUNT"
DEFAULT_SOURCE_MAX_HEADER_NAME_LENGTH = "common/include/msconnector/limits.h:MSCONNECTOR_MAX_HEADER_NAME_LENGTH"
DEFAULT_SOURCE_MAX_HEADER_VALUE_LENGTH = "common/include/msconnector/limits.h:MSCONNECTOR_MAX_HEADER_VALUE_LENGTH"
DEFAULT_SOURCE_MAX_TOTAL_HEADER_BYTES = "common/include/msconnector/limits.h:MSCONNECTOR_MAX_TOTAL_HEADER_BYTES"
DEFAULT_SOURCE_MAX_EVENT_JSON_BYTES = "common/include/msconnector/limits.h:MSCONNECTOR_MAX_EVENT_JSON_BYTES"
VALUE_TYPE_POSITIVE_DECIMAL_COUNT = "positive decimal count"
ALLOWED_VALUES_RULE_ENGINE = "On | Off | DetectionOnly"
DEFAULT_NO_EXAMPLE = "No default is inferred from examples."
ALLOWED_VALUES_TITLE_CASE_ON_OFF = "On | Off"
ALLOWED_VALUES_LIMIT_ACTION = "ProcessPartial | Reject"
ALLOWED_VALUES_POSITIVE_BYTE_COUNT = "positive byte count"
HOST_DEFINED_NOT_IMPLEMENTED = "Host-defined; not implemented by this connector."
VALIDATE_APACHE = "apachectl -t"
VALIDATE_NGINX = "nginx -t"
VALIDATE_HAPROXY = "haproxy -c -f <config>"
VALIDATE_LIGHTTPD = "lighttpd -tt -f <config>"
LAYER_HOST_CONNECTOR = "Host / Connector"
MARKDOWN_THREE_COLUMN_SEPARATOR = "| --- | --- | --- |"
MARKDOWN_OPTION_HEADER = "| Option | Layer | Type | Required | Default | Context | Short description |"
MARKDOWN_OPTION_SEPARATOR = "| --- | --- | --- | --- | --- | --- | --- |"
GERMAN_OPTION_DETAILS_HEADER = "## Optionsdetails"
ENGLISH_OPTION_DETAILS_HEADER = "## Option details"
APACHE_RULE_EXPRESSION = 'SecRule RESPONSE_BODY "@contains response-attack" \\'
APACHE_RULE_ACTIONS = '    "id:1100301,phase:4,deny,log,status:403"'
MARKDOWN_APACHE_FENCE = "```apache"
HAPROXY_FILTER_NAME = "modsecurity-htx"
NGINX_DIRECTIVE_SYNTAX = {
    "modsecurity": "modsecurity on | off;",
    "modsecurity_use_error_log": "modsecurity_use_error_log on | off;",
    "modsecurity_phase4_mode": "modsecurity_phase4_mode off | safe | strict;",
    "modsecurity_rules_remote": "modsecurity_rules_remote <key> <url>;",
}


def _read(root: Path, relative: str) -> str:
    return (root / relative).read_text(encoding="utf-8")


def _slug(value: str) -> str:
    value = value.lower().replace("@", "").replace("_", "-")
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value or "configuration"


def _language_switch(name: str, german: bool) -> str:
    if german:
        return f"**Sprache:** [English]({name}.md) | Deutsch"
    return f"**Language:** English | [Deutsch]({name}.de.md)"


def _option_identity(identity: tuple[str, ...]) -> tuple[str, str, str, str, str]:
    if len(identity) != 5:
        raise ValueError("configuration option identity must have five fields")
    return identity  # type: ignore[return-value]


def _option(*identity: str, **details: Any) -> dict[str, Any]:
    """Create the stable JSON schema from one compact identity and metadata."""
    connector, name, layer, source_file, source_symbol = _option_identity(identity)
    defaults = {
        "example_value": "",
        "example_unavailable": False,
        "implemented": True,
        "compatibility_only": False,
        "deprecated": False,
    }
    values = {**defaults, **details}
    option = {
        "connector": connector,
        "name": name,
        "configuration_layer": layer,
        "source_file": source_file,
        "source_symbol": source_symbol,
        "implemented": values["implemented"],
        "selected_integration_mode": integration_mode(connector),
        "documented_in": documented_path(connector, False),
        "german_documented_in": documented_path(connector, True),
        "syntax": values["syntax"],
        "value_type": values["value_type"],
        "allowed_values": values["allowed_values"],
        "default": values["default"],
        "default_source": values["default_source"],
        "required": values["required"],
        "contexts": values["contexts"],
        "inheritance": values["inheritance"],
        "merge_behavior": values["merge_behavior"],
        "validation": values["validation"],
        "phase_relevance": values["phase_relevance"],
        "security_relevance": values["security_relevance"],
        "runtime_effect": values["runtime_effect"],
        "example_file": values["example_file"],
        "example_value": values["example_value"],
        "compatibility_only": values["compatibility_only"],
        "deprecated": values["deprecated"],
        "description": values["description"],
    }
    if values["example_unavailable"]:
        option["example_unavailable"] = True
    return option


def integration_mode(connector: str) -> str:
    return {
        "apache": "native-httpd-module",
        "nginx": "native-nginx-http-module",
        "haproxy": "native-htx-filter",
        "lighttpd": "patched-native-lighttpd",
        "common": "connector-neutral-common-runtime",
        "engine": "libmodsecurity-engine",
    }[connector]


def documented_path(connector: str, german: bool) -> str:
    suffix = ".de.md" if german else ".md"
    if connector == "common":
        return f"{COMMON_CONFIGURATION_PATH}{suffix}"
    if connector == "engine":
        return f"{ENGINE_DIRECTIVES_PATH}{suffix}"
    return f"{CONNECTOR_REFERENCE_PATH.format(connector=connector)}{suffix}"


def directive_macros(root: Path) -> dict[str, str]:
    text = _read(root, "common/include/msconnector/directives.h")
    return dict(re.findall(r"#define\s+(MSCONNECTOR_DIRECTIVE_[A-Z0-9_]+)\s+\"([^\"]+)\"", text))


DIRECTIVE_DETAILS: dict[str, dict[str, str]] = {
    "modsecurity": {
        "type": "boolean",
        "values": "on | off (the shared parser additionally accepts true/false/1/0/yes/no where the host passes it through)",
        "default": VALUE_OFF,
        "default_source": DEFAULT_SOURCE_ENABLE,
        "effect": "Gates connector transaction creation; it is not SecRuleEngine.",
        "security": "off bypasses connector P1–P4 processing even if a rule file is configured.",
    },
    "modsecurity_rules": {
        "type": "string",
        "values": "one inline ModSecurity rule/configuration string",
        "default": DEFAULT_NONE_OPTIONAL,
        "default_source": DEFAULT_SOURCE_PARSER_REGISTRATION,
        "effect": "Loads inline content through libmodsecurity during configuration loading.",
        "security": "Inline rules are executable policy; restrict who may alter host configuration.",
    },
    "modsecurity_rules_file": {
        "type": "path",
        "values": "readable ModSecurity configuration/rules file path",
        "default": DEFAULT_NONE_OPTIONAL,
        "default_source": DEFAULT_SOURCE_PARSER_REGISTRATION,
        "effect": "Loads a local rule file through libmodsecurity during configuration loading.",
        "security": "Keep the file and parent directories non-writable by untrusted identities.",
    },
    "modsecurity_rules_remote": {
        "type": "registered but always rejected directive",
        "values": "no key/URL pair is accepted",
        "default": REMOTE_RULE_DEFAULT,
        "default_source": REMOTE_RULE_DEFAULT_SOURCE,
        "effect": REMOTE_RULE_EFFECT,
        "phase_relevance": "No rule-loader or network path is reachable through this directive.",
        "security": "Remote loading is technically disabled for every connector; do not rely on a remote URL or key.",
    },
    "modsecurity_transaction_id": {
        "type": "string/expression",
        "values": "non-empty host-specific transaction identifier",
        "default": "none; connector creates a fallback identifier",
        "default_source": "connector transaction creation path",
        "effect": "Supplies the engine and event correlation identifier for a transaction.",
        "security": "Do not put credentials or sensitive request data in a correlation identifier.",
    },
    "modsecurity_transaction_id_expr": {
        "type": "Apache string expression",
        "values": "one non-empty Apache expression",
        "default": "none",
        "default_source": "Apache parser registration has no default",
        "effect": "Evaluates an Apache expression per request for the transaction identifier.",
        "security": "Treat expression inputs as metadata; avoid exposing secrets in logs.",
    },
    "modsecurity_use_error_log": {
        "type": "boolean",
        "values": ALLOWED_VALUES_ON_OFF,
        "default": "on",
        "default_source": DEFAULT_SOURCE_USE_ERROR_LOG,
        "effect": "Controls forwarding of libmodsecurity messages to the host error log; it does not switch rule evaluation.",
        "security": "Error logs can contain security metadata; protect and rotate them.",
    },
    "modsecurity_phase4_mode": {
        "type": "enum",
        "values": ALLOWED_VALUES_PHASE4_MODE,
        "default": VALUE_OFF,
        "default_source": DEFAULT_SOURCE_PHASE4_MODE,
        "effect": "Selects the late P4 intervention policy. off preserves native connector handling without disabling ModSecurity response inspection; safe selects the non-disruptive late path; strict selects the connector-specific abort path where supported.",
        "security": "strict must not be described as a guaranteed later 403; host-specific abort evidence is required.",
    },
    "modsecurity_phase4_log": {
        "type": "path",
        "values": "one connector JSONL event/intervention-log path",
        "default": "none",
        "default_source": DEFAULT_SOURCE_PARSER_REGISTRATION,
        "effect": "Sets a connector event path; current Apache and NGINX paths also use it for earlier rule/intervention metadata, not only P4.",
        "security": "Treat JSONL metadata as sensitive operational data and set safe ownership/rotation.",
    },
}


APACHE_PHASE4_SOURCE_CONTRACT_ERROR = "Apache Phase-4 output-filter source contract is unknown"


RESOURCE_LIMIT_SECURITY = "Limits bound resource use. "
PHASE4_STREAM_RESULT = (
    "safe delivers the complete response and records log_only; strict and off end it"
)
PHASE4_STREAM_RESULT_GERMAN = (
    "safe liefert die vollständige Response aus und zeichnet log_only auf; strict und off beenden sie"
)
PHASE4_STREAM_EFFECTS = {
    "apache": (
        "Apache holds no response back. It forwards each part of the body once it was inspected. A P4 decision that "
        "falls before the response has started replaces it in every mode. Afterwards the mode decides: "
        f"{PHASE4_STREAM_RESULT} with a closed HTTP/1 connection or an HTTP/2 stream reset."
    ),
    "haproxy": (
        "The HTX filter holds no response back. It forwards the headers after P3 and each part of the body once it "
        "was inspected, so a P4 decision always falls after the response has started. The mode decides: "
        f"{PHASE4_STREAM_RESULT} with a closed HTTP/1 connection or an HTTP/2 or HTTP/3 stream reset."
    ),
}
PHASE4_STREAM_SECURITY = (
    "Matching data can already have reached the client, and the status of a started response can no longer change. "
    "Only rules of P1 to P3 always act before the response starts."
)
PHASE4_STREAM_PHASE = (
    "P4 only. The mode does not turn response inspection off. SecResponseBodyMimeType selects the inspected media types."
)

def phase4_mode_details(connector: str) -> dict[str, str]:
    """Return the mode description of Apache or HAProxy."""
    effect = PHASE4_STREAM_EFFECTS[connector]
    return {
        "runtime_effect": effect,
        "description": effect,
        "phase_relevance": PHASE4_STREAM_PHASE,
        "security_relevance": PHASE4_STREAM_SECURITY,
    }


def assert_apache_phase4_output_path(root: Path) -> None:
    """Document the mode only for a complete recognized Parent output path."""
    source = _read(root, "connectors/apache/src/msc_filters.c")
    # Preserve string/character literals while discarding C comments. A token
    # mentioned in a comment cannot admit a partial or reordered implementation.
    source = re.sub(
        r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*.*?\*/|//[^\n]*',
        lambda match: "" if match.group().startswith(("/*", "//")) else match.group(),
        source,
        flags=re.S,
    )
    functions = re.findall(
        r"^apr_status_t\s+output_filter\s*\([^)]*\)\s*\{(.*?)^\}",
        source,
        flags=re.M | re.S,
    )
    if len(functions) != 1:
        raise ValueError(APACHE_PHASE4_SOURCE_CONTRACT_ERROR)
    body = re.sub(r"\s+", "", functions[0])
    prepare = (
        "rc=apache_output_filter_prepare_response_brigade(msr,conf,f,&bb_in,&eos_bucket);"
        "if(rc!=APR_SUCCESS){returnrc;}"
    )
    empty = "if(APR_BRIGADE_EMPTY(bb_in)){returnAPR_SUCCESS;}"
    streamed = (
        "if(eos_bucket==NULL){if(apache_phase4_backend_body_complete(msr,r)){"
        "rc=apache_phase4_decide(msr,conf,f,bb_in);if(rc!=APR_SUCCESS){returnrc;}}"
        "returnapache_phase4_release_response_brigade(msr,f,bb_in,0);}"
        "returnapache_output_filter_finish_response(msr,conf,f,bb_in,bb_in);"
    )
    if body.count(prepare) != 1 or not body.endswith(prepare + empty + streamed):
        raise ValueError(APACHE_PHASE4_SOURCE_CONTRACT_ERROR)


def _directive_option(
    connector: str,
    name: str,
    source_file: str,
    source_symbol: str,
    syntax: str,
    contexts: str,
    inheritance: str,
    merge: str,
    validation: str,
    example: str,
) -> dict[str, Any]:
    detail = DIRECTIVE_DETAILS[name]
    return _option(
        connector,
        name,
        "host_connector_directive",
        source_file,
        source_symbol,
        syntax=syntax,
        value_type=detail["type"],
        allowed_values=detail["values"],
        default=detail["default"],
        default_source=detail["default_source"],
        required=False,
        contexts=contexts,
        inheritance=inheritance,
        merge_behavior=merge,
        validation=validation,
        phase_relevance=detail.get(
            "phase_relevance",
            "P1 controls integration; rules and P4 controls affect the stated phase only.",
        ),
        security_relevance=detail["security"],
        runtime_effect=detail["effect"],
        example_file=example,
        description=detail["effect"],
        compatibility_only=detail.get("compatibility_only", False),
        deprecated=detail.get("deprecated", False),
    )


APACHE_ARGUMENTS = {
    "modsecurity": "On | Off",
    "modsecurity_phase4_mode": ALLOWED_VALUES_PHASE4_MODE,
    "modsecurity_transaction_id_expr": "<apache-string-expression>",
}


def extract_apache(root: Path) -> list[dict[str, Any]]:
    source = "connectors/apache/src/msc_config.c"
    text = _read(root, source)
    macros = directive_macros(root)
    assert_apache_phase4_output_path(root)
    expected = re.findall(
        r"AP_INIT_(TAKE[12])\s*\(\s*(MSCONNECTOR_DIRECTIVE_[A-Z0-9_]+)\s*,\s*(?:&\s*)?(msc_[a-z0-9_]+)",
        text,
        flags=re.S,
    )
    if len(expected) != 9:
        raise ValueError(f"Apache command_rec extractor found {len(expected)}, expected 9")
    result: list[dict[str, Any]] = []
    for take, macro, handler in expected:
        name = macros[macro]
        if name not in DIRECTIVE_DETAILS:
            raise ValueError(f"Apache directive lacks reference metadata: {name}")
        syntax = f"{name} " + APACHE_ARGUMENTS.get(
            name, {"TAKE1": "<value>", "TAKE2": "<key> <url>"}[take])
        example = "examples/apache/safe/httpd.conf"
        if name in {"modsecurity", "modsecurity_rules_file", "modsecurity_use_error_log"}:
            example = "examples/apache/off/httpd.conf"
        option = _directive_option(
            "apache", name, source, f"module_directives[] / {handler}", syntax,
            "Apache RSRC_CONF | ACCESS_CONF (server/vhost and per-directory contexts supported by Apache's context rules)",
            "Parent value is available to the child unless a child value is set; see the Apache directory-config merge function.",
            "Common scalar values use child-over-parent merge; rule sets are merged through msc_rules_merge. Transaction-id expression/static-id are mutually exclusive.",
            f"{handler} returns an Apache configuration error for its documented invalid input; validate the installed configuration with apachectl -t.",
            example,
        )
        if name == "modsecurity_phase4_mode":
            option.update(phase4_mode_details("apache"))
        if name == "modsecurity_rules_remote":
            option.update(
                inheritance=REMOTE_RULE_INHERITANCE,
                merge_behavior=REMOTE_RULE_MERGE_BEHAVIOR,
                validation=(
                    f"{handler} rejects every key/URL pair during apachectl -t before a rule loader or network operation."
                ),
                example_file=source,
                example_unavailable=True,
            )
        result.append(option)
    return result


def extract_nginx(root: Path) -> list[dict[str, Any]]:
    source = "connectors/nginx/src/ngx_http_modsecurity_module.c"
    text = _read(root, source)
    macros = directive_macros(root)
    table = text[text.index("static ngx_command_t ngx_http_modsecurity_commands"):text.index("ngx_null_command", text.index("static ngx_command_t ngx_http_modsecurity_commands"))]
    expected = re.findall(
        r"ngx_string\((MSCONNECTOR_DIRECTIVE_\w+)\),[ \t]*\n"
        r"[ \t]*([^,\n]+),[ \t]*\n[ \t]*(\w+),",
        table,
        flags=re.ASCII,
    )
    if len(expected) != 8:
        raise ValueError(f"NGINX ngx_command_t extractor found {len(expected)}, expected 8")
    result: list[dict[str, Any]] = []
    for macro, context_flags, handler in expected:
        name = macros[macro]
        if name not in DIRECTIVE_DETAILS:
            raise ValueError(f"NGINX directive lacks reference metadata: {name}")
        syntax = NGINX_DIRECTIVE_SYNTAX.get(name, f"{name} <value>;")
        option = _directive_option(
            "nginx", name, source, f"ngx_http_modsecurity_commands[] / {handler}", syntax,
            NGINX_CONFIGURATION_CONTEXTS,
            "http → server → location; a child inherits if it does not set a value.",
            "ngx_conf_merge_* combines scalar/pointer configuration, while msc_rules_merge combines parent and child rules.",
            f"{handler} rejects invalid values during nginx -t; {context_flags.strip()} is the registered context mask.",
            "examples/nginx/off/nginx.conf" if name in {"modsecurity", "modsecurity_rules_file"} else "examples/nginx/safe/nginx.conf",
        )
        if name == "modsecurity_rules_file":
            # The registration only proves the directive shape.  Keep the
            # path, loader, and Include semantics tied to the native setter
            # instead of borrowing assumptions from Apache or a host manual.
            effect = (
                "During NGINX configuration loading, ngx_conf_set_rules_file passes the supplied "
                "path to libmodsecurity's msc_rules_add_file. The NGINX setter neither "
                "canonicalizes nor requires an absolute path; use an absolute path to avoid "
                "a process-working-directory dependency. A missing, unreadable, or invalid "
                "top-level rule file returns the libmodsecurity loader error and fails the "
                "configuration check/reload. Include and IncludeOptional inside that file are "
                "then interpreted by libmodsecurity, not expanded by the NGINX parser. Unlike "
                "modsecurity_rules, which sends one inline configuration string to msc_rules_add, "
                "this directive sends a file path to msc_rules_add_file; both contribute to the "
                "configured rule set and its normal parent/child merge."
            )
            option.update(
                allowed_values=(
                    "one readable libmodsecurity configuration/rules path; absolute paths are "
                    "recommended, while relative-path resolution is delegated to libmodsecurity"
                ),
                runtime_effect=effect,
                description=effect,
                validation=(
                    "ngx_conf_set_rules_file calls msc_rules_add_file while nginx -t/configuration "
                    "loading runs. A missing, unreadable, or syntactically invalid top-level rule "
                    "file (including an engine Include failure) returns the loader error and rejects "
                    "the NGINX configuration."
                ),
                security_relevance=(
                    "Keep the file, its parent directories, and any engine-included files "
                    "non-writable by untrusted identities. Prefer an absolute path so a changed "
                    "working directory cannot select unintended policy."
                ),
            )
        elif name == "modsecurity_use_error_log":
            effect = (
                "`off` suppresses regular and native libModSecurity callback messages in the "
                "NGINX error log. It does not disable WAF evaluation or alter Event JSONL emission."
            )
            option.update(runtime_effect=effect, description=effect)
        elif name == "modsecurity_phase4_mode":
            effect = (
                "off preserves NGINX's native intervention handling without disabling ModSecurity "
                "response-body inspection. safe applies an intervention while the response is still "
                "changeable and records a late disruptive decision without inventing a new status. "
                "strict uses the native abort_connection path after commit. Response MIME selection "
                "belongs to ModSecurity through SecResponseBodyMimeType."
            )
            option.update(
                allowed_values=ALLOWED_VALUES_PHASE4_MODE,
                phase_relevance=(
                    "P4 only. Response bytes continue to be offered to ModSecurity subject to engine "
                    "configuration; independent technical safeguards remain. The mode controls intervention handling, "
                    "not MIME inspection scope."
                ),
                runtime_effect=effect,
                description=effect,
                validation=(
                    "ngx_conf_set_phase4_mode accepts only off|safe|strict during nginx -t; minimal "
                    "and unknown values are rejected."
                ),
                security_relevance=(
                    "off is the compatibility default, safe avoids a fabricated late status rewrite, "
                    "and strict may terminate an already-started response through the native abort path."
                ),
            )
        elif name == "modsecurity_phase4_log":
            effect = (
                "Opens a connector-owned native NGINX event sink through the Common Runtime's secure "
                "no-follow descriptor helper."
            )
            option.update(
                value_type="path",
                allowed_values="one absolute or relative path to a safe regular file",
                default="not configured",
                default_source="connector configuration",
                inheritance="http → server → location; a child inherits the parent sink when unset.",
                merge_behavior="The effective context owns one connector descriptor; inherited configuration is not reopened by the generic NGINX file registry.",
                phase_relevance=(
                    "P4 event records are appended to the configured connector-owned descriptor."
                ),
                runtime_effect=effect,
                description=effect,
                validation=(
                    "ngx_conf_set_phase4_log opens the path with the Common no-follow helper and fails closed "
                    "unless the resolved leaf is a regular file below a safe parent. The descriptor is "
                    "connector-owned and opened private (0600); configuration reload creates a new safe "
                    "descriptor for the new cycle."
                ),
                security_relevance=(
                    "The helper rejects symlink traversal, non-regular leaves, unsafe ownership or writable "
                    "parents, and insecure modes. Generic NGINX USR1 file reopening is not a supported "
                    "rotation mechanism; use a validated configuration reload."
                ),
                example_file=source,
            )
        elif name == "modsecurity_rules_remote":
            option.update(
                inheritance=REMOTE_RULE_INHERITANCE,
                merge_behavior=REMOTE_RULE_MERGE_BEHAVIOR,
                validation=(
                    "ngx_conf_set_rules_remote rejects every key/URL pair during nginx -t before a rule loader "
                    "or network operation."
                ),
                example_file=source,
                example_unavailable=True,
            )
        result.append(option)
    return result


def extract_haproxy(root: Path) -> list[dict[str, Any]]:
    source = "connectors/haproxy/htx-overlay/haproxy_modsecurity_htx_filter.c"
    text = _read(root, source)
    required = (HAPROXY_FILTER_NAME, "rules-file", "phase4-mode")
    if any(token not in text for token in required):
        raise ValueError("HAProxy HTX parser surface is incomplete")
    common = {
        "contexts": "The selected and checked-in native use is a HAProxy frontend. The local parser does not assert additional host scopes.",
        "inheritance": "No connector-local inheritance callback is registered; each filter declaration owns one filter configuration.",
        "merge_behavior": "No connector-local merge; filter arguments initialise a per-filter common configuration.",
        "example": "examples/haproxy/safe/haproxy-htx.cfg",
    }
    result = [
        _option("haproxy", f"filter {HAPROXY_FILTER_NAME}", "host_connector_directive", source,
                "haproxy_modsecurity_htx_filter_keywords / haproxy_modsecurity_htx_filter_parse",
                syntax="filter modsecurity-htx rules-file <path> [phase4-mode off|safe|strict]",
                value_type="HAProxy filter declaration", allowed_values="one required rules-file argument; optional phase4-mode",
                default="not applicable; a filter is active only when declared", default_source="native HTX keyword parser",
                required=True, contexts=common["contexts"], inheritance=common["inheritance"], merge_behavior=common["merge_behavior"],
                validation="The patched HAProxy parser rejects missing/unknown arguments; validate with haproxy -c -f <config>.",
                phase_relevance="P1–P4 native HTX callbacks are attached only when this filter is declared.",
                security_relevance="A stock HAProxy binary does not provide this keyword; do not silently substitute SPOE.",
                runtime_effect="Registers the repository's native HTX filter and creates the config passed to the lifecycle callbacks.",
                example_file=common["example"], description="Native HTX full-lifecycle filter declaration."),
        _option("haproxy", "rules-file", "host_connector_directive", source,
                "haproxy_modsecurity_htx_filter_parse / msc_rules_add_file",
                syntax="rules-file <path>", value_type="path", allowed_values="one readable rules/configuration path",
                default="none; required", default_source="native HTX parser requires rules-file",
                required=True, contexts=common["contexts"], inheritance=common["inheritance"], merge_behavior=common["merge_behavior"],
                validation="Missing argument or rule-load failure fails native filter initialisation.",
                phase_relevance="Rules can evaluate P1–P4 through the declared HTX filter.",
                security_relevance="Protect policy-file ownership and permissions.", runtime_effect="Loads rules with msc_rules_add_file during filter initialisation.",
                example_file=common["example"], description="Required native HTX rule-file argument."),
        _option("haproxy", "phase4-mode", "host_connector_directive", source,
                "haproxy_modsecurity_htx_filter_parse / msconnector_parse_phase4_mode",
                syntax="phase4-mode off | safe | strict", value_type="enum", allowed_values=ALLOWED_VALUES_PHASE4_MODE,
                default=VALUE_OFF, default_source=DEFAULT_SOURCE_PHASE4_MODE,
                required=False, contexts=common["contexts"], inheritance=common["inheritance"], merge_behavior=common["merge_behavior"],
                validation="Unknown mode fails parsing. The selected host uses haproxy -c -f <config>.",
                phase_relevance="P4 only. off preserves native HTX intervention handling; safe uses the non-disruptive late path; strict requests the supported host abort path.",
                security_relevance="strict records an abort policy request but the native HTX path currently records host action not_attempted; it is not an abort guarantee.",
                runtime_effect="Initialises common_config.phase4_mode for the filter.", example_file=common["example"], description="Native HTX late-P4 policy argument."),
    ]
    result[-1].update(phase4_mode_details("haproxy"))
    return result


def extract_lighttpd(root: Path) -> list[dict[str, Any]]:
    source = "connectors/lighttpd/module/mod_msconnector.c"
    text = _read(root, source)
    keys = re.findall(
        r'CONST_STR_LEN\("(msconnector\.[^"\n]+)"\),[ \t]*\n'
        r'[ \t]*(T_CONFIG_[A-Z]+),[ \t]*\n[ \t]*(T_CONFIG_SCOPE_[A-Z]+)',
        text,
    )
    if keys != [
        ("msconnector.enabled", "T_CONFIG_BOOL", LIGHTTPD_SERVER_SCOPE),
        ("msconnector.config-file", "T_CONFIG_STRING", LIGHTTPD_SERVER_SCOPE),
        (
            "msconnector.expose-host-transaction-id",
            "T_CONFIG_BOOL",
            LIGHTTPD_SERVER_SCOPE,
        ),
        (
            "msconnector.request-body-gate",
            "T_CONFIG_STRING",
            LIGHTTPD_SERVER_SCOPE,
        ),
    ]:
        raise ValueError(f"lighttpd plugin key extractor found unexpected keys: {keys!r}")
    values: list[dict[str, Any]] = []
    values.extend([
        _option(
            "lighttpd", "msconnector.enabled", "host_connector_directive", source,
            "mod_msconnector_set_defaults / config_plugin_values_init",
            syntax='msconnector.enabled = "enable" | "disable"', value_type=VALUE_TYPE_LIGHTTPD_BOOLEAN, allowed_values=ALLOWED_VALUES_LIGHTTPD_BOOLEAN,
            default=VALUE_OFF, default_source=DEFAULT_SOURCE_LIGHTTPD_PLUGIN_DATA, required=False,
            contexts=LIGHTTPD_SERVER_SCOPE, inheritance=LIGHTTPD_DEFAULTS_ONLY_INHERITANCE,
            merge_behavior=LIGHTTPD_DEFAULTS_MERGE,
            validation="When enabled, lighttpd validates the runtime file during set-defaults; validate host syntax with lighttpd -tt -f <config>.",
            phase_relevance="off disables the module P1/P3 callbacks and any patched P2/P4 callbacks.",
            security_relevance="Disabling the module bypasses connector processing even if a rule file exists.",
            runtime_effect="Selects whether mod_msconnector initialises Common Runtime.", example_file="examples/lighttpd/patched/safe/lighttpd.conf",
            description="Enables the native lighttpd plugin."),
        _option(
            "lighttpd", "msconnector.config-file", "host_connector_directive", source,
            "mod_msconnector_set_defaults / msconnector_runtime_config_check",
            syntax='msconnector.config-file = "<runtime-key-value-file>"', value_type="path", allowed_values="non-empty readable Common Runtime key=value file",
            default="none", default_source="plugin config_file defaults to NULL", required=True,
            contexts=LIGHTTPD_SERVER_SCOPE, inheritance="Only defaults are loaded; no documented conditional request-time override.",
            merge_behavior="Plugin defaults retain the configured string.",
            validation="Required only when msconnector.enabled is true; missing, unreadable, or invalid runtime configuration returns HANDLER_ERROR during startup.",
            phase_relevance="The referenced Common Runtime file chooses body modes and P1–P4 policy.",
            security_relevance="The runtime file contains executable rule paths and limits; use trusted ownership and permissions.",
            runtime_effect="Loads and creates the connector-neutral runtime before requests are served.", example_file="examples/lighttpd/patched/safe/lighttpd.conf",
            description="Path to the Common Runtime configuration used by the native plugin."),
        _option(
            "lighttpd", "msconnector.expose-host-transaction-id", "host_connector_directive", source,
            "mod_msconnector_set_defaults / mod_msconnector_emit_host_transaction_id",
            syntax='msconnector.expose-host-transaction-id = "enable" | "disable"', value_type=VALUE_TYPE_LIGHTTPD_BOOLEAN, allowed_values=ALLOWED_VALUES_LIGHTTPD_BOOLEAN,
            default=VALUE_OFF, default_source=DEFAULT_SOURCE_LIGHTTPD_PLUGIN_DATA, required=False,
            contexts=LIGHTTPD_SERVER_SCOPE, inheritance=LIGHTTPD_DEFAULTS_ONLY_INHERITANCE,
            merge_behavior=LIGHTTPD_DEFAULTS_MERGE,
            validation="lighttpd parses this server-scoped setting as a boolean during set-defaults; validate host syntax with lighttpd -tt -f <config>.",
            phase_relevance="P3 response headers only; it does not select or alter Common Runtime transaction-ID input.",
            security_relevance="When enabled, a server-generated correlation identifier is exposed in a response header. It never reflects a request header; enable it only for trusted runtime evidence.",
            runtime_effect="Opt-in harness evidence plumbing emits the server-generated host transaction ID as X-Msconnector-Host-Transaction-Id after response-header processing.",
            example_file="connectors/lighttpd/harness/prepare_native_smoke.sh",
            example_value='msconnector.expose-host-transaction-id = "enable"',
            description="Opt-in response-header evidence for the server-generated host transaction ID."),
        _option(
            "lighttpd", "msconnector.request-body-gate", "host_connector_directive", source,
            "mod_msconnector_set_defaults / mod_msconnector_prepare_request_body",
            syntax='msconnector.request-body-gate = "pre-upstream"', value_type="enum",
            allowed_values="pre-upstream when request_body_mode=streaming; absent otherwise",
            default="none", default_source="plugin request_body_gate defaults to NULL", required=False,
            contexts=LIGHTTPD_SERVER_SCOPE, inheritance=LIGHTTPD_DEFAULTS_ONLY_INHERITANCE,
            merge_behavior=LIGHTTPD_DEFAULTS_MERGE,
            validation="The patched module rejects a missing/other gate value when request_body_mode=streaming and rejects a configured gate for non-streaming request bodies.",
            phase_relevance="P2 only. The gate keeps the bounded request body from reaching an upstream before the Phase-2 decision completes.",
            security_relevance="pre-upstream is required for patched streaming P2 so body-bearing requests cannot bypass Common Runtime enforcement before the bounded EOS decision.",
            runtime_effect="Enables the patched-host pre-upstream request-body gate; stock lighttpd does not select it.",
            example_file="examples/lighttpd/patched/safe/lighttpd.conf",
            example_value='msconnector.request-body-gate = "pre-upstream"',
            description="Patched-host P2 gate that retains a bounded request body before upstream release."),
    ])
    return values


COMMON_DETAILS: dict[str, dict[str, str]] = {
    "enabled": ("boolean", ALLOWED_VALUES_COMMON_BOOLEAN, VALUE_OFF, DEFAULT_SOURCE_COMMON_APPLY_DEFAULTS, "Enables the Common Runtime; enabled runtime requires an inline or local-file rule source."),
    "use_error_log": ("boolean", ALLOWED_VALUES_COMMON_BOOLEAN, "on", DEFAULT_SOURCE_USE_ERROR_LOG, "Stores the Common logging preference. A connector must consume it before a host logging effect can be claimed."),
    "rules_inline": ("string", "one inline rule/configuration string", "none", DEFAULT_SOURCE_RUNTIME_PARSER, "Adds inline rule configuration."),
    "rules_file": ("path", "one readable rule/configuration file", "none", DEFAULT_SOURCE_RUNTIME_PARSER, "Loads rules from a local file."),
    "rules_remote_key": (REMOTE_RULE_VALUE_TYPE, REMOTE_RULE_ALLOWED_VALUES, REMOTE_RULE_DEFAULT, REMOTE_RULE_DEFAULT_SOURCE, REMOTE_RULE_EFFECT),
    "rules_remote_url": (REMOTE_RULE_VALUE_TYPE, REMOTE_RULE_ALLOWED_VALUES, REMOTE_RULE_DEFAULT, REMOTE_RULE_DEFAULT_SOURCE, REMOTE_RULE_EFFECT),
    "transaction_id": ("string", "non-empty text", "none", DEFAULT_SOURCE_RUNTIME_PARSER, "Sets a static runtime transaction identifier."),
    "transaction_id_header": ("header name", ALLOWED_VALUES_HEADER_NAME, "x-request-id", DEFAULT_SOURCE_RUNTIME_DEFAULTS, "Selects the fallback correlation-header name."),
    "phase4_mode": ("enum", ALLOWED_VALUES_PHASE4_MODE, VALUE_OFF, DEFAULT_SOURCE_PHASE4_MODE, "Stores the late P4 policy. Common alone owns no host abort primitive."),
    "event_path": ("path", "path without a parent-directory segment", "none", DEFAULT_SOURCE_RUNTIME_PARSER, "Appends metadata-only JSONL events when configured."),
    "phase4_event_log": ("path alias", "same grammar as event_path", "none", DEFAULT_SOURCE_RUNTIME_PARSER, "Alias for event_path."),
    "request_body_mode": ("enum", ALLOWED_VALUES_BODY_MODE, "buffered", DEFAULT_SOURCE_RUNTIME_DEFAULTS, "Selects the Common request-body handling mode; a particular host may support only a subset."),
    "response_body_mode": ("enum", ALLOWED_VALUES_BODY_MODE, "none", DEFAULT_SOURCE_RUNTIME_DEFAULTS, "Selects the Common response-body handling mode; a particular host may support only a subset."),
    "late_intervention_timeout": ("non-negative decimal milliseconds", "0 or positive integer", "0", DEFAULT_SOURCE_COMMON_APPLY_DEFAULTS, "Stores an optional late-intervention budget; Common owns no timer/cancellation primitive."),
    "default_block_status": ("HTTP status", "allowed blocking status", "403", DEFAULT_SOURCE_DEFAULT_BLOCK_STATUS, "Fallback status for supported pre-commit block actions."),
    "default_error_status": ("HTTP error status", "valid HTTP error status", "500", DEFAULT_SOURCE_DEFAULT_ERROR_STATUS, "Fallback status for runtime errors."),
    "max_header_count": (VALUE_TYPE_POSITIVE_DECIMAL_COUNT, ALLOWED_VALUES_POSITIVE_INTEGER, "256", DEFAULT_SOURCE_MAX_HEADER_COUNT, "Bounds accepted header count."),
    "max_header_name_size": (VALUE_TYPE_POSITIVE_DECIMAL_BYTES, ALLOWED_VALUES_POSITIVE_INTEGER, "256", DEFAULT_SOURCE_MAX_HEADER_NAME_LENGTH, "Bounds each header-name size."),
    "max_header_value_size": (VALUE_TYPE_POSITIVE_DECIMAL_BYTES, ALLOWED_VALUES_POSITIVE_INTEGER, "8192", DEFAULT_SOURCE_MAX_HEADER_VALUE_LENGTH, "Bounds each header-value size."),
    "max_total_header_bytes": (VALUE_TYPE_POSITIVE_DECIMAL_BYTES, ALLOWED_VALUES_POSITIVE_INTEGER, "65536", DEFAULT_SOURCE_MAX_TOTAL_HEADER_BYTES, "Bounds total header bytes."),
    "max_event_json_bytes": (VALUE_TYPE_POSITIVE_DECIMAL_BYTES, ALLOWED_VALUES_POSITIVE_INTEGER, "16384", DEFAULT_SOURCE_MAX_EVENT_JSON_BYTES, "Bounds serialized metadata event size."),
}


# Keys that a Parent parser introduces together. A Parent revision before
# them has none of the group; a parser with only part of a group is drift.


COMMON_LIMIT_MACROS = {
    "max_header_count": "MSCONNECTOR_MAX_HEADER_COUNT",
    "max_header_name_size": "MSCONNECTOR_MAX_HEADER_NAME_LENGTH",
    "max_header_value_size": "MSCONNECTOR_MAX_HEADER_VALUE_LENGTH",
    "max_total_header_bytes": "MSCONNECTOR_MAX_TOTAL_HEADER_BYTES",
    "max_event_json_bytes": "MSCONNECTOR_MAX_EVENT_JSON_BYTES",
}


def common_runtime_limits(root: Path) -> dict[str, int]:
    """Extract the enforced Common Runtime caps from the owning C header."""
    text = _read(root, "common/include/msconnector/limits.h")
    values: dict[str, int] = {}
    for key, macro in COMMON_LIMIT_MACROS.items():
        match = re.search(rf"#define\s+{macro}\s+(\d+)U?\b", text)
        if not match:
            raise ValueError(f"Common Runtime limit extractor missing {macro}")
        values[key] = int(match.group(1))
    return values

COMMON_REMOTE_OPTION_OVERRIDE: dict[str, Any] = {
    "inheritance": REMOTE_RULE_INHERITANCE,
    "merge_behavior": REMOTE_RULE_MERGE_BEHAVIOR,
    "validation": (
        "Common Runtime rejects any remote key or URL during configuration validation before a rule "
        "loader or network operation."
    ),
    "phase_relevance": "No rule-loader or network path is reachable through this runtime setting.",
    "security_relevance": (
        "Policy A technically disables remote rule loading for every connector. A configured remote value "
        "cannot cause network access or partial rule activation."
    ),
    "example_file": "common/src/config.c",
    "example_unavailable": True,
}


COMMON_OPTION_OVERRIDES: dict[str, dict[str, Any]] = {
    "enabled": {
        "security_relevance": (
            "Disabling Common Runtime bypasses Common Runtime processing even when an inline or local-file "
            "rule source is configured."
        ),
    },
    "rules_remote_key": COMMON_REMOTE_OPTION_OVERRIDE,
    "rules_remote_url": COMMON_REMOTE_OPTION_OVERRIDE,
    "max_header_count": {
        "allowed_values": "1 through 256",
        "validation": "Runtime configuration rejects zero, non-decimal values, and values above the hard cap of 256.",
        "security_relevance": "The hard cap of 256 headers bounds parser iteration and per-transaction metadata allocation.",
    },
    "max_header_name_size": {
        "allowed_values": "1 through 256 bytes",
        "validation": "Runtime configuration rejects zero, non-decimal values, and values above the 256-byte hard cap.",
        "security_relevance": "The 256-byte hard cap bounds header-name storage and validation work.",
    },
    "max_header_value_size": {
        "allowed_values": "1 through 8192 bytes",
        "validation": "Runtime configuration rejects zero, non-decimal values, and values above the 8192-byte hard cap.",
        "security_relevance": "The 8192-byte hard cap bounds header-value storage and validation work.",
    },
    "max_total_header_bytes": {
        "allowed_values": "1 through 65536 bytes",
        "validation": "Runtime configuration rejects zero, non-decimal values, and values above the 65536-byte hard cap.",
        "security_relevance": "The 65536-byte hard cap bounds aggregate header storage and overflow-safe accounting.",
    },
    "max_event_json_bytes": {
        "allowed_values": "1 through 16384 bytes",
        "validation": "Runtime configuration rejects zero, non-decimal values, and values above the 16384-byte hard cap.",
        "security_relevance": "The 16384-byte hard cap bounds a metadata-only event record before JSONL serialization.",
    },
}


def common_runtime_parser_keys(text: str) -> list[str]:
    """Extract and validate the exact keys accepted by the runtime parser."""
    rejection = re.search(
        r'if\s*\(strcmp\(key, "request_body_limit"\) == 0\s*\|\|\s*'
        r'strcmp\(key, "response_body_limit"\) == 0\s*\|\|\s*'
        r'strcmp\(key, "body_limit_action"\) == 0\)\s*\{'
        r'(?P<body>.*?)\n    \}\n    result = assign_boolean_config_value',
        text, re.DOTALL,
    )
    if (rejection is None or not rejection["body"].rstrip().endswith("return 0;")
            or "was removed" not in rejection["body"]
            or "SecRequestBodyLimit/SecRequestBodyLimitAction" not in rejection["body"]
            or "SecResponseBodyLimit/SecResponseBodyLimitAction" not in rejection["body"]):
        raise ValueError("Common Runtime must explicitly reject retired connector body policy")
    text = text[:rejection.start()] + text[rejection.end():]
    keys = re.findall(r'strcmp\(key, "([a-z0-9_]+)"\)', text)
    keys = list(dict.fromkeys(keys))
    missing = set(COMMON_DETAILS) - set(keys)
    unexpected = set(keys) - set(COMMON_DETAILS)
    if missing or unexpected:
        raise ValueError(f"Common Runtime parser/schema drift: missing={sorted(missing)}, unexpected={sorted(unexpected)}")
    return keys


def common_runtime_profile_keys(root: Path) -> set[str]:
    profile_keys: set[str] = set()
    for connector in ("lighttpd",):
        for config in (root / "examples" / connector).glob("**/*.conf"):
            if config.name not in {"msconnector-runtime.conf"}:
                continue
            for line in config.read_text(encoding="utf-8").splitlines():
                match = re.match(r"\s*([a-z0-9_]+)=", line)
                if match:
                    profile_keys.add(match.group(1))
    return profile_keys


def common_runtime_option(name: str, source: str) -> dict[str, Any]:
    value_type, allowed, default, default_source, effect = COMMON_DETAILS[name]
    option = _option(
        "common", name, "common_runtime", source, f"assign_config_value(key={name})",
        syntax=f"{name}=<value>", value_type=value_type, allowed_values=allowed,
        default=default, default_source=default_source, required=False,
        contexts="Common Runtime key=value file", inheritance="No file-level inheritance; host integrations may merge their own configuration before starting Common Runtime.",
        merge_behavior="When a host uses msconnector_config, scalar child values override parent values; runtime files are parsed as one concrete configuration.",
        validation="Unknown keys, empty values, malformed assignments, and key-specific invalid values fail the runtime configuration check.",
        phase_relevance="See runtime effect; body modes affect P2 and P4, header limits affect P1 and P3.",
        security_relevance=(RESOURCE_LIMIT_SECURITY + effect), runtime_effect=effect,
        example_file="examples/lighttpd/patched/safe/msconnector-runtime.conf", description=effect,
    )
    option.update(COMMON_OPTION_OVERRIDES.get(name, {}))
    return option


def extract_common_runtime(root: Path) -> list[dict[str, Any]]:
    # This is a parser-branch extractor, not a scan of a documentation list.
    # The runtime is one file or a main file with modules; both expand to the
    # same text, so the parser branches keep their original order.
    keys = common_runtime_parser_keys(read_common_runtime(root))
    profile_keys = common_runtime_profile_keys(root)
    undocumented_profile_keys = profile_keys - set(COMMON_DETAILS)
    if undocumented_profile_keys:
        raise ValueError(f"Common Runtime profile uses undocumented parser keys: {sorted(undocumented_profile_keys)}")
    limits = common_runtime_limits(root)
    options = []
    for name in keys:
        option = common_runtime_option(name, "common/runtime/msconnector_runtime.c")
        if name in limits:
            cap = limits[name]
            # Keep the explicit unit/security wording from the shared
            # metadata while deriving the numeric cap from limits.h.
            option["allowed_values"] = option.get("allowed_values") or f"1 through {cap}"
            unit = " bytes" if "bytes" in option["value_type"] else ""
            cap_description = f"{cap}{unit}"
            option["validation"] = (
                f"Unknown keys, empty values, malformed assignments, zero, non-decimal values, "
                f"and values above the hard cap of {cap_description} "
                "fail the runtime configuration check."
            )
        options.append(option)
    return options


ENGINE_DETAILS: dict[str, tuple[str, str, str, str]] = {
    "SecRuleEngine": ("SecRuleEngine On | Off | DetectionOnly", ALLOWED_VALUES_RULE_ENGINE, "The used examples select On; no repository source establishes a global engine default.", "Controls rule execution/disruptive action inside libmodsecurity, independently of the host connector switch."),
    "SecRequestBodyAccess": ("SecRequestBodyAccess On | Off", ALLOWED_VALUES_TITLE_CASE_ON_OFF, DEFAULT_NO_EXAMPLE, "On makes request-body input available to engine P2 only when the host supplies it; Off leaves P1 headers available but removes body input from P2. Request inspection limits and actions belong to SecRequestBodyLimit, SecRequestBodyNoFilesLimit, and SecRequestBodyLimitAction. Incremental connector working buffers do not set a total-body limit; separate host authorization-buffer constraints remain documented limitations."),
    "SecRequestBodyLimit": ("SecRequestBodyLimit <bytes>", ALLOWED_VALUES_POSITIVE_BYTE_COUNT, DEFAULT_NO_EXAMPLE, "Exclusively sets the engine request-body inspection limit; the connector has no corresponding option, default, or second enforcement logic."),
    "SecRequestBodyNoFilesLimit": ("SecRequestBodyNoFilesLimit <bytes>", ALLOWED_VALUES_POSITIVE_BYTE_COUNT, DEFAULT_NO_EXAMPLE, "Sets the engine limit for request-body data excluding uploaded files; this independent native constraint also applies to non-file request data."),
    "SecRequestBodyLimitAction": ("SecRequestBodyLimitAction ProcessPartial | Reject", ALLOWED_VALUES_LIMIT_ACTION, DEFAULT_NO_EXAMPLE, "Exclusively selects the native request-limit action. The connector preserves actual engine results, including DetectionOnly behavior, without choosing rejection or a prefix."),
    "SecResponseBodyAccess": ("SecResponseBodyAccess On | Off", ALLOWED_VALUES_TITLE_CASE_ON_OFF, DEFAULT_NO_EXAMPLE, "On makes P4 possible only when the host supplies response bytes that are in scope; Off removes response-body input from P4. It does not widen SecResponseBodyMimeType, override SecResponseBodyLimit/SecResponseBodyLimitAction, or force a status change after headers commit. With the selected safe late-intervention policy, a post-commit disruptive result is recorded as log_only rather than a promised later 403; response capture can add bounded memory, CPU, and sensitive-data exposure."),
    "SecResponseBodyMimeType": ("SecResponseBodyMimeType <type/subtype> [...]", "one or more MIME types", DEFAULT_NO_EXAMPLE, "Scopes engine response-body inspection by MIME type."),
    "SecResponseBodyLimit": ("SecResponseBodyLimit <bytes>", ALLOWED_VALUES_POSITIVE_BYTE_COUNT, DEFAULT_NO_EXAMPLE, "Exclusively sets the response-body inspection limit; the connector has no corresponding option, default, or second enforcement logic."),
    "SecResponseBodyLimitAction": ("SecResponseBodyLimitAction ProcessPartial | Reject", ALLOWED_VALUES_LIMIT_ACTION, DEFAULT_NO_EXAMPLE, "Exclusively selects Reject or ProcessPartial when the engine inspection limit is exceeded; the connector forwards native results and interventions."),
    "SecAuditEngine": ("SecAuditEngine RelevantOnly", "engine audit mode", DEFAULT_NO_EXAMPLE, "Enables the selected audit-log policy."),
    "SecAuditLogType": ("SecAuditLogType Serial", "audit log type", DEFAULT_NO_EXAMPLE, "Sets the selected audit-log write mode."),
    "SecAuditLogParts": ("SecAuditLogParts <parts>", "audit part letters", DEFAULT_NO_EXAMPLE, "Selects audit-log parts."),
    "SecAuditLog": ("SecAuditLog <path>", "path", DEFAULT_NO_EXAMPLE, "Sets the engine audit-log path."),
    "IncludeOptional": ("IncludeOptional <path-or-glob>", "path or glob", DEFAULT_NO_EXAMPLE, "Loads optional engine configuration/rules if present."),
    "SecRule": ("SecRule VARIABLE \"OPERATOR\" \"id:<id>,phase:<n>,actions\"", "rule expression", DEFAULT_NO_EXAMPLE, "Defines a rule from a variable, operator, and comma-separated actions. The local illustration uses RESPONSE_BODY, @contains, id, phase, deny, log, and status; redirect and transformations are separate action forms whose validity and observable effect remain engine/host- and commit-boundary dependent."),
}


# The common section renderer supplies standard fields for every engine
# directive.  These overrides retain the cross-directive relationships that a
# reader needs for the body-access switches and rule action syntax without
# inventing a libmodsecurity default that is not established by this repo.
ENGINE_RUNTIME_OVERRIDES: dict[str, dict[str, str]] = {
    "SecRequestBodyAccess": {
        "phase_relevance": (
            "P2. On permits body inspection only after the connector has supplied request bytes; "
            "body mode selects input availability, while native request-limit directives govern engine inspection."
        ),
        "validation": (
            "The host/libmodsecurity rejects invalid engine syntax when loading the rule file. "
            "A syntactically valid On still cannot create P2 input when the selected host path "
            "does not expose a request body."
        ),
        "security_relevance": (
            "Request bodies may contain credentials or personal data. Configure native engine body limits, "
            "appropriate MIME/parser policy, and protected audit/debug logs; no performance "
            "quantity is inferred here."
        ),
    },
    "SecResponseBodyAccess": {
        "phase_relevance": (
            "P4. On is necessary but not sufficient: the connector must expose response bytes, "
            "the MIME type must be in SecResponseBodyMimeType scope, and SecResponseBodyLimit/SecResponseBodyLimitAction apply. Technical frame and storage controls remain independent."
        ),
        "validation": (
            "The host/libmodsecurity rejects invalid engine syntax when loading the rule file. "
            "At runtime, an engine-excluded response MIME type, disabled host body path, or exceeded limit "
            "can leave P4 without the expected complete body input."
        ),
        "security_relevance": (
            "Response bodies can be large and sensitive. Keep MIME scope and response limits narrow, "
            "protect logs, and do not equate safe post-commit evidence with a client-visible later 403."
        ),
    },
    "SecRule": {
        "phase_relevance": (
            "The phase action selects the evaluation point; the local RESPONSE_BODY example uses P4. "
            "A disruptive action can affect the visible HTTP result only while the host can still intervene."
        ),
        "validation": (
            "The host/libmodsecurity rejects malformed variable/operator/action syntax, duplicate or "
            "invalid identifiers, and invalid action combinations when loading the rule file."
        ),
        "security_relevance": (
            "Rules are executable security policy. Give each rule a stable id, keep transformations "
            "explicit and minimal, protect rule-file ownership, and verify disruptive/redirect behavior "
            "on the selected host before relying on it."
        ),
    },
}


def extract_engine_directives(root: Path) -> list[dict[str, Any]]:
    seen: dict[str, str] = {}
    for path in sorted((root / "examples").glob("*/rules/*.conf")):
        for line in path.read_text(encoding="utf-8").splitlines():
            match = re.match(r"\s*(Sec[A-Za-z0-9]+|Include[A-Za-z0-9]+)\b", line)
            if match:
                seen.setdefault(match.group(1), path.relative_to(root).as_posix())
    if set(seen) != set(ENGINE_DETAILS):
        raise ValueError(f"ModSecurity directive extractor/schema drift: {sorted(seen)}")
    result: list[dict[str, Any]] = []
    for name in sorted(seen):
        syntax, values, default, effect = ENGINE_DETAILS[name]
        override = ENGINE_RUNTIME_OVERRIDES.get(name, {})
        result.append(_option(
            "engine", name, "modsecurity_engine", seen[name], "used engine directive in checked-in rule examples",
            syntax=syntax, value_type="ModSecurity engine directive", allowed_values=values, default=default,
            default_source="not inferred; only checked-in example usage is documented", required=False,
            contexts="Loaded ModSecurity configuration/rule file", inheritance="Engine-specific; not a host connector merge setting.",
            merge_behavior="Engine-specific; include order and rule configuration determine effective behavior.",
            validation=override.get("validation", "The host/libmodsecurity rejects invalid engine syntax when loading the rule file."),
            phase_relevance=override.get("phase_relevance", "See directive runtime effect."),
            security_relevance=override.get("security_relevance", "Engine policy can inspect, log, detect, or disrupt traffic; protect rule and audit-log paths."),
            runtime_effect=effect, example_file=seen[name], description=effect,
        ))
    return result


def _host_example_option(connector: str, name: str, example_file: str, validation: str) -> dict[str, Any]:
    return _option(
        connector, name, "host_example_field", example_file, f"checked-in {connector} example field",
        syntax=f"{name} <host-specific-value>", value_type="host-owned configuration field", allowed_values="the explicit value in the selected checked-in example",
        default="No connector default; this host field is explicit in the example.", default_source="active example configuration", required=False,
        contexts="The context shown in the checked-in example; consult the pinned host documentation for all host-specific contexts.",
        inheritance=HOST_DEFINED_NOT_IMPLEMENTED, merge_behavior=HOST_DEFINED_NOT_IMPLEMENTED, validation=validation,
        phase_relevance="Host setup/routing/logging; it does not itself configure ModSecurity rule-engine phases.",
        security_relevance="Network addresses, paths, and logging destinations must be selected and access-controlled by the operator.",
        runtime_effect="Provides surrounding host setup used by the selected connector example.", example_file=example_file,
        description="Host-owned setting appearing in the checked-in example; it is not a connector directive.",
    )


def _apache_example_names(root: Path) -> list[str]:
    names: set[str] = set()
    for path in sorted((root / "examples" / "apache").glob("*/httpd.conf")):
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("<"):
                continue
            names.add(line.split()[0])
    return sorted(names)


def _nginx_example_names(root: Path) -> list[str]:
    names: set[str] = set()
    for path in sorted((root / "examples" / "nginx").glob("*/nginx.conf")):
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or not line.endswith(";"):
                continue
            names.add(line.split()[0].rstrip(";"))
    return sorted(names)


def _haproxy_example_names(root: Path) -> list[str]:
    names: set[str] = set()
    for path in sorted((root / "examples" / "haproxy").glob("*/haproxy-htx.cfg")):
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith(("global", "defaults", "frontend", "backend")):
                continue
            names.add(" ".join(line.split()[:2]) if line.startswith("timeout ") else line.split()[0])
    return sorted(names)


def _lighttpd_example_names(root: Path) -> list[str]:
    names: set[str] = set()
    profile_dirs = {"off", "safe", "strict"}
    for path in sorted((root / "examples" / "lighttpd").glob("patched/*/lighttpd.conf")):
        if path.parent.name not in profile_dirs or not path.name.startswith("lighttpd"):
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            match = re.match(r"\s*([A-Za-z0-9_.-]+)\s*=", line)
            if match:
                names.add(match.group(1))
    return sorted(names)


def extract_host_example_fields(root: Path, existing: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    existing_by_connector: dict[str, set[str]] = defaultdict(set)
    for option in existing:
        existing_by_connector[option["connector"]].add(option["name"])
    result: list[dict[str, Any]] = []
    groups = {
        "apache": (_apache_example_names(root), "examples/apache/safe/httpd.conf", VALIDATE_APACHE),
        "nginx": (_nginx_example_names(root), "examples/nginx/safe/nginx.conf", VALIDATE_NGINX),
        "haproxy": (_haproxy_example_names(root), "examples/haproxy/safe/haproxy-htx.cfg", VALIDATE_HAPROXY),
        "lighttpd": (_lighttpd_example_names(root), "examples/lighttpd/patched/safe/lighttpd.conf", VALIDATE_LIGHTTPD),
    }
    for connector, (names, example, validation) in groups.items():
        for name in names:
            if name in existing_by_connector[connector] or name in {"filter", "modsecurity-htx"}:
                continue
            result.append(_host_example_option(connector, name, example, validation))
    return result


def _assert_common_source_defaults(root: Path) -> None:
    """Reject drift in the C constants that own shared documentation defaults."""
    options_header = _read(root, "common/include/msconnector/options.h")
    config_header = _read(root, "common/include/msconnector/block_statuses.h")
    limits_header = _read(root, "common/include/msconnector/limits.h")
    expected_tokens = {
        "MSCONNECTOR_DEFAULT_ENABLE MSCONNECTOR_BOOL_OFF": "common enabled default",
        "MSCONNECTOR_DEFAULT_USE_ERROR_LOG MSCONNECTOR_BOOL_ON": "common error-log default",
        "MSCONNECTOR_DEFAULT_PHASE4_MODE MSCONNECTOR_PHASE4_MODE_OFF": "common phase4 default",
    }
    for token, label in expected_tokens.items():
        if token not in options_header:
            raise ValueError(f"{label} source constant changed: expected {token!r}")
    for token in ("MSCONNECTOR_DEFAULT_BLOCK_STATUS 403", "MSCONNECTOR_DEFAULT_ERROR_STATUS 500"):
        if token not in config_header:
            raise ValueError(f"block-status default source constant changed: expected {token!r}")
    for token in (
        "MSCONNECTOR_MAX_HEADER_COUNT 256U", "MSCONNECTOR_MAX_HEADER_NAME_LENGTH 256U",
        "MSCONNECTOR_MAX_HEADER_VALUE_LENGTH 8192U", "MSCONNECTOR_MAX_TOTAL_HEADER_BYTES 65536U",
        "MSCONNECTOR_MAX_EVENT_JSON_BYTES 16384U",
    ):
        if token not in limits_header:
            raise ValueError(f"resource-limit default source constant changed: expected {token!r}")


def _assert_documented_defaults(by_key: dict[tuple[str, str], str]) -> None:
    """Reject source-backed inventory defaults that no longer render exactly."""
    expected_defaults = {
        ("common", "enabled"): VALUE_OFF, ("common", "use_error_log"): "on", ("common", "phase4_mode"): VALUE_OFF,
        ("common", "late_intervention_timeout"): "0",
        ("common", "default_block_status"): "403", ("common", "default_error_status"): "500",
        ("common", "max_header_count"): "256", ("common", "max_header_name_size"): "256",
        ("common", "max_header_value_size"): "8192", ("common", "max_total_header_bytes"): "65536",
        ("common", "max_event_json_bytes"): "16384",
        ("apache", "modsecurity"): VALUE_OFF, ("apache", "modsecurity_use_error_log"): "on",
        ("apache", "modsecurity_phase4_mode"): VALUE_OFF,
        ("nginx", "modsecurity"): VALUE_OFF, ("nginx", "modsecurity_use_error_log"): "on",
        ("nginx", "modsecurity_phase4_mode"): VALUE_OFF,
        ("haproxy", "phase4-mode"): VALUE_OFF,
    }
    for key, expected in expected_defaults.items():
        actual = by_key.get(key)
        if actual != expected:
            raise ValueError(f"documented default drift for {key[0]}:{key[1]}: {actual!r} != {expected!r}")


def _assert_source_default_contracts(root: Path, options: Iterable[dict[str, Any]]) -> None:
    """Reject generated defaults that no longer match source constants.

    This makes a default change fail the source-to-documentation check even if
    no parser name changed.  Values intentionally described as ``none`` or
    host-defined are not guessed here.
    """
    by_key = {(item["connector"], item["name"]): item["default"] for item in options}
    _assert_common_source_defaults(root)
    _assert_documented_defaults(by_key)


def build_inventory(root: Path = ROOT) -> list[dict[str, Any]]:
    """Build the complete source-backed, deterministic inventory."""
    options: list[dict[str, Any]] = []
    options.extend(extract_apache(root))
    options.extend(extract_nginx(root))
    options.extend(extract_haproxy(root))
    options.extend(extract_lighttpd(root))
    options.extend(extract_common_runtime(root))
    options.extend(extract_engine_directives(root))
    options.extend(extract_host_example_fields(root, options))
    # JSON inventory order is stable and deliberately puts primary/native rows
    # before compatibility rows when names compare equally.
    options = sorted(options, key=lambda option: (option["connector"], option["compatibility_only"], option["name"]))
    _assert_source_default_contracts(root, options)
    return options


def inventory_json(root: Path = ROOT) -> str:
    return json.dumps({"schema_version": 1, "options": build_inventory(root)}, indent=2, sort_keys=False) + "\n"


def _local_options(options: Iterable[dict[str, Any]], connector: str) -> list[dict[str, Any]]:
    return [option for option in options if option["connector"] == connector]


def _table_row(option: dict[str, Any], german: bool) -> str:
    if german:
        option = _german_option(option)
    description = option["description"]
    return "| [`{name}`](#{anchor}) | {layer} | {type} | {required} | {default} | {contexts} | {description} |".format(
        name=option["name"], anchor=_slug(option["name"]), layer=layer_name(option["configuration_layer"], german),
        type=_table_cell(option["value_type"]), required=required_label(bool(option["required"]), german),
        default=_table_cell(option["default"]), contexts=_table_cell(option["contexts"]), description=_table_cell(description),
    )


def required_label(required: bool, german: bool) -> str:
    labels = ("ja", "nein") if german else ("yes", "no")
    return labels[0] if required else labels[1]


def _table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", "<br>")


def _inline_literal(value: str) -> str:
    delimiter = "``" if "`" in value else "`"
    return f"{delimiter}{value}{delimiter}"


GERMAN_TEXT: dict[str, str] = {
    # Types.  Identifiers, enum members, syntax, paths, and literal example
    # values deliberately stay unchanged; their surrounding explanations do
    # not.  Keeping this table at the rendering boundary leaves the JSON
    # inventory stable for machine consumers while making the German
    # companions genuinely German.
    "boolean": "Boolescher Wert",
    "string": "Zeichenkette",
    "string/expression": "Zeichenkette/Ausdruck",
    "registered but always rejected directive": "registrierte, aber stets abgewiesene Direktive",
    REMOTE_RULE_VALUE_TYPE: "registrierte, aber stets abgewiesene Runtime-Einstellung",
    "Apache string expression": "Apache-Zeichenausdruck",
    "path": "Pfad",
    "one absolute or relative path to a safe regular file": "ein absoluter oder relativer Pfad zu einer sicheren regulären Datei",
    "not configured": "nicht konfiguriert",
    "connector configuration": "Connector-Konfiguration",
    "path alias": "Pfad-Alias",
    "enum": "Aufzählung",
    "header name": "Headername",
    VALUE_TYPE_POSITIVE_DECIMAL_BYTES: "positive dezimale Byteanzahl",
    VALUE_TYPE_POSITIVE_DECIMAL_COUNT: "positive dezimale Anzahl",
    "non-negative decimal milliseconds": "nichtnegative dezimale Millisekundenanzahl",
    "HAProxy filter declaration": "HAProxy-Filterdeklaration",
    VALUE_TYPE_LIGHTTPD_BOOLEAN: "lighttpd-Boolean",
    "host-owned configuration field": "hosteigenes Konfigurationsfeld",
    "ModSecurity engine directive": "ModSecurity-Engine-Direktive",
    "HTTP status": "HTTP-Status",
    "HTTP error status": "HTTP-Fehlerstatus",

    # Allowed values and defaults.
    "0 or positive integer": "0 oder positive Ganzzahl",
    "allowed blocking status": "zulässiger Sperrstatus",
    "audit log type": "Audit-Log-Typ",
    "audit part letters": "Audit-Log-Teilbuchstaben",
    "engine audit mode": "Engine-Auditmodus",
    "no key/URL pair is accepted": "kein Schlüssel/URL-Paar wird akzeptiert",
    REMOTE_RULE_ALLOWED_VALUES: "kein Wert wird akzeptiert",
    REMOTE_RULE_DEFAULT: "kein verwendbarer Wert",
    ALLOWED_VALUES_LIGHTTPD_BOOLEAN: "lighttpd-Boolean-Werte; die Beispiele verwenden enable/disable",
    ALLOWED_VALUES_HEADER_NAME: "nichtleerer HTTP-Headername",
    "non-empty host-specific transaction identifier": "nichtleere hostspezifische Transaktionskennung",
    "non-empty readable Common Runtime key=value file": "nichtleere lesbare Common-Runtime-key=value-Datei",
    "non-empty text": "nichtleerer Text",
    "one connector JSONL event/intervention-log path": "ein Pfad für das Connector-JSONL-Ereignis-/Interventionslog",
    "one inline ModSecurity rule/configuration string": "eine Inline-Zeichenkette für ModSecurity-Regel/Konfiguration",
    "one inline rule/configuration string": "eine Inline-Zeichenkette für Regel/Konfiguration",
    "one non-empty Apache expression": "ein nichtleerer Apache-Ausdruck",
    "one or more MIME types": "ein oder mehrere MIME-Typen",
    "one readable rule/configuration file": "eine lesbare Regel-/Konfigurationsdatei",
    "1 through 256 bytes": "1 bis 256 Byte",
    "1 through 8192 bytes": "1 bis 8192 Byte",
    "1 through 65536 bytes": "1 bis 65536 Byte",
    "1 through 16384 bytes": "1 bis 16384 Byte",
    "one readable rules/configuration path": "ein lesbarer Regel-/Konfigurationspfad",
    "one required rules-file argument; optional phase4-mode": "ein erforderliches rules-file-Argument; phase4-mode ist optional",
    "path or glob": "Pfad oder Glob",
    "path without a parent-directory segment": "Pfad ohne übergeordnetes Verzeichnissegment",
    ALLOWED_VALUES_POSITIVE_BYTE_COUNT: "positive Byteanzahl",

    "readable ModSecurity configuration/rules file path": "lesbarer ModSecurity-Konfigurations-/Regeldateipfad",
    "rule expression": "Regelausdruck",
    "same grammar as event_path": "gleiche Grammatik wie event_path",
    "the explicit value in the selected checked-in example": "der explizite Wert im ausgewählten eingecheckten Beispiel",
    "valid HTTP error status": "gültiger HTTP-Fehlerstatus",

    "No connector default; this host field is explicit in the example.": "Kein Connector-Standardwert; dieses Hostfeld ist im Beispiel explizit gesetzt.",
    DEFAULT_NO_EXAMPLE: "Aus den Beispielen wird kein Standardwert abgeleitet.",
    "The used examples select On; no repository source establishes a global engine default.": "Die verwendeten Beispiele wählen On; keine Repository-Quelle legt einen globalen Engine-Standardwert fest.",
    "none; connector creates a fallback identifier": "kein Wert; der Connector erzeugt eine Ersatzkennung",
    DEFAULT_NONE_OPTIONAL: "kein Wert; optional",
    "none; required": "kein Wert; erforderlich",
    REMOTE_RULE_DEFAULT_SOURCE: "Sicherheitspolicy: Laden entfernter Regeln deaktiviert",
    "not applicable; a filter is active only when declared": "nicht anwendbar; ein Filter ist nur aktiv, wenn er deklariert ist",

    # Context, inheritance, and merge semantics.
    "Apache RSRC_CONF | ACCESS_CONF (server/vhost and per-directory contexts supported by Apache's context rules)": "Apache RSRC_CONF | ACCESS_CONF (Server-/VHost- und Verzeichnis-Kontexte gemäß den Apache-Kontextregeln)",
    "Common Runtime key=value file": "Common-Runtime-key=value-Datei",

    "Loaded ModSecurity configuration/rule file": "geladene ModSecurity-Konfigurations-/Regeldatei",
    "The context shown in the checked-in example; consult the pinned host documentation for all host-specific contexts.": "Der im eingecheckten Beispiel gezeigte Kontext; für alle hostspezifischen Kontexte ist die festgelegte Hostdokumentation maßgeblich.",
    "The selected and checked-in native use is a HAProxy frontend. The local parser does not assert additional host scopes.": "Die ausgewählte und eingecheckte native Nutzung ist ein HAProxy-Frontend. Der lokale Parser legt keine weiteren Host-Geltungsbereiche fest.",


    "Engine-specific; not a host connector merge setting.": "Engine-spezifisch; keine Merge-Einstellung des Hostconnectors.",
    "No connector-local inheritance callback is registered; each filter declaration owns one filter configuration.": "Es ist kein Connector-lokaler Vererbungs-Callback registriert; jede Filterdeklaration besitzt eine Filterkonfiguration.",
    "No file-level inheritance; host integrations may merge their own configuration before starting Common Runtime.": "Keine Vererbung auf Dateiebene; Hostintegrationen können ihre eigene Konfiguration vor dem Start der Common Runtime zusammenführen.",
    "Only defaults are loaded; no documented conditional request-time override.": "Es werden nur Standardwerte geladen; keine dokumentierte bedingte Überschreibung zur Request-Zeit.",
    LIGHTTPD_DEFAULTS_ONLY_INHERITANCE: "Es werden nur Standardwerte geladen; das Modul besitzt keinen bedingten Patch-Pfad zur Request-Zeit.",
    "Parent value is available to the child unless a child value is set; see the Apache directory-config merge function.": "Der Elternwert steht dem Kind zur Verfügung, sofern kein Kindwert gesetzt ist; siehe die Apache-Merge-Funktion für Verzeichniskonfigurationen.",
    REMOTE_RULE_INHERITANCE: "Kein Remote-Wert kann geerbt oder zusammengeführt werden, weil jede Verwendung abgewiesen wird.",
    "http → server → location; a child inherits the parent sink when unset.": "http → server → location; ein Kind erbt den Eltern-Sink, wenn es nicht gesetzt ist.",
    "The effective context owns one connector descriptor; inherited configuration is not reopened by the generic NGINX file registry.": "Der wirksame Kontext besitzt einen Connector-Deskriptor; geerbte Konfiguration wird nicht durch die generische NGINX-Dateiregistrierung erneut geöffnet.",
    "http → server → location; a child inherits if it does not set a value.": "http → server → location; ein Kind erbt, wenn es keinen Wert setzt.",

    "Common scalar values use child-over-parent merge; rule sets are merged through msc_rules_merge. Transaction-id expression/static-id are mutually exclusive.": "Common-Skalarwerte verwenden einen Kind-vor-Eltern-Merge; Regelsätze werden über msc_rules_merge zusammengeführt. Transaktions-ID-Ausdruck und statische ID schließen sich gegenseitig aus.",
    REMOTE_RULE_MERGE_BEHAVIOR: "Kein Remote-Wert kann zusammengeführt werden, weil jede Verwendung vor dem Laden von Regeln abgewiesen wird.",
    "Engine-specific; include order and rule configuration determine effective behavior.": "Engine-spezifisch; Include-Reihenfolge und Regelkonfiguration bestimmen das wirksame Verhalten.",
    HOST_DEFINED_NOT_IMPLEMENTED: "Hostdefiniert; nicht durch diesen Connector implementiert.",
    "No connector-local merge; filter arguments initialise a per-filter common configuration.": "Kein Connector-lokaler Merge; Filterargumente initialisieren eine Common-Konfiguration pro Filter.",
    "Plugin defaults retain the configured string.": "Plugin-Standardwerte behalten die konfigurierte Zeichenkette.",
    "When a host uses msconnector_config, scalar child values override parent values; runtime files are parsed as one concrete configuration.": "Wenn ein Host msconnector_config verwendet, überschreiben Skalarkindwerte Elternwerte; Runtime-Dateien werden als eine konkrete Konfiguration geparst.",
    LIGHTTPD_DEFAULTS_MERGE: "config_plugin_values_init belegt Standardwerte; kein dokumentierter Merge pro Request.",
    "ngx_conf_merge_* combines scalar/pointer configuration, while msc_rules_merge combines parent and child rules.": "ngx_conf_merge_* führt Skalar-/Zeigerkonfiguration zusammen, während msc_rules_merge Eltern- und Kindregeln zusammenführt.",

    # Explicitly retained protocol literals and the remaining source-backed
    # value explanations.  Identity mappings make the no-fallback audit below
    # distinguish deliberately unchanged protocol vocabulary from prose that
    # still needs a translation.
    ALLOWED_VALUES_TITLE_CASE_ON_OFF: ALLOWED_VALUES_TITLE_CASE_ON_OFF,
    ALLOWED_VALUES_RULE_ENGINE: ALLOWED_VALUES_RULE_ENGINE,
    ALLOWED_VALUES_LIMIT_ACTION: ALLOWED_VALUES_LIMIT_ACTION,
    ALLOWED_VALUES_PHASE4_MODE: ALLOWED_VALUES_PHASE4_MODE,
    ALLOWED_VALUES_BODY_MODE: ALLOWED_VALUES_BODY_MODE,
    ALLOWED_VALUES_ON_OFF: ALLOWED_VALUES_ON_OFF,
    "on | off (the shared parser additionally accepts true/false/1/0/yes/no where the host passes it through)": "on | off (der gemeinsame Parser akzeptiert zusätzlich true/false/1/0/yes/no, sofern der Host diese Werte durchreicht)",
    ALLOWED_VALUES_COMMON_BOOLEAN: ALLOWED_VALUES_COMMON_BOOLEAN,
    "one readable libmodsecurity configuration/rules path; absolute paths are recommended, while relative-path resolution is delegated to libmodsecurity": "ein lesbarer libmodsecurity-Konfigurations-/Regelpfad; absolute Pfade werden empfohlen, während die Auflösung relativer Pfade libmodsecurity überlassen wird",

    "0": "0",
    "16384": "16384",
    "256": "256",
    "403": "403",
    "500": "500",
    "65536": "65536",
    "8192": "8192",
    "buffered": "buffered",
    "none": "none",
    VALUE_OFF: VALUE_OFF,
    "on": "on",
    "x-request-id": "x-request-id",

    # Source anchors are normally code paths and stay recognizable.  Natural
    # language qualifiers around them are translated.
    "Apache parser registration has no default": "Die Apache-Parserregistrierung hat keinen Standardwert",
    "active example configuration": "aktive Beispielkonfiguration",
    DEFAULT_SOURCE_LIGHTTPD_PLUGIN_DATA: "ck_calloc-Allocation von plugin_data und Standardkonfiguration",
    "connector transaction creation path": "Connector-Pfad zur Transaktionserzeugung",
    "native HTX keyword parser": "nativer HTX-Schlüsselwortparser",
    "native HTX parser requires rules-file": "nativer HTX-Parser verlangt rules-file",
    "not inferred; only checked-in example usage is documented": "nicht abgeleitet; dokumentiert ist nur die Nutzung in eingecheckten Beispielen",
    DEFAULT_SOURCE_PARSER_REGISTRATION: "Parserregistrierung hat keinen Standardwert",
    "plugin config_file defaults to NULL": "plugin config_file hat den Standardwert NULL",
    DEFAULT_SOURCE_RUNTIME_PARSER: "Runtime-Parser hat keinen Standardwert",
    DEFAULT_SOURCE_DEFAULT_BLOCK_STATUS: DEFAULT_SOURCE_DEFAULT_BLOCK_STATUS,
    DEFAULT_SOURCE_DEFAULT_ERROR_STATUS: DEFAULT_SOURCE_DEFAULT_ERROR_STATUS,
    DEFAULT_SOURCE_MAX_EVENT_JSON_BYTES: DEFAULT_SOURCE_MAX_EVENT_JSON_BYTES,
    DEFAULT_SOURCE_MAX_HEADER_COUNT: DEFAULT_SOURCE_MAX_HEADER_COUNT,
    DEFAULT_SOURCE_MAX_HEADER_NAME_LENGTH: DEFAULT_SOURCE_MAX_HEADER_NAME_LENGTH,
    DEFAULT_SOURCE_MAX_HEADER_VALUE_LENGTH: DEFAULT_SOURCE_MAX_HEADER_VALUE_LENGTH,
    DEFAULT_SOURCE_MAX_TOTAL_HEADER_BYTES: DEFAULT_SOURCE_MAX_TOTAL_HEADER_BYTES,
    DEFAULT_SOURCE_ENABLE: DEFAULT_SOURCE_ENABLE,
    DEFAULT_SOURCE_PHASE4_MODE: DEFAULT_SOURCE_PHASE4_MODE,
    DEFAULT_SOURCE_USE_ERROR_LOG: DEFAULT_SOURCE_USE_ERROR_LOG,
    DEFAULT_SOURCE_RUNTIME_DEFAULTS: DEFAULT_SOURCE_RUNTIME_DEFAULTS,
    DEFAULT_SOURCE_COMMON_APPLY_DEFAULTS: DEFAULT_SOURCE_COMMON_APPLY_DEFAULTS,


    # Validation descriptions.  The command itself stays unchanged.
    "msc_config_load_rules_remote rejects every key/URL pair during apachectl -t before a rule loader or network operation.": "msc_config_load_rules_remote weist jedes Schlüssel/URL-Paar während apachectl -t vor einem Regellader- oder Netzwerkvorgang ab.",
    "ngx_conf_set_phase4_log opens the path with the Common no-follow helper and fails closed unless the resolved leaf is a regular file below a safe parent. The descriptor is connector-owned and opened private (0600); configuration reload creates a new safe descriptor for the new cycle.": "ngx_conf_set_phase4_log öffnet den Pfad mit dem Common-No-Follow-Helper und schlägt fail-closed fehl, sofern das aufgelöste Blatt keine reguläre Datei unter einem sicheren Elternverzeichnis ist. Der Deskriptor gehört dem Connector und wird privat (0600) geöffnet; ein Konfigurations-Reload erzeugt für den neuen Zyklus einen neuen sicheren Deskriptor.",
    "Opens a connector-owned native NGINX event sink through the Common Runtime's secure no-follow descriptor helper.": "Öffnet über den sicheren No-Follow-Deskriptor-Helper der Common Runtime einen nativen NGINX-Ereignis-Sink im Besitz des Connectors.",
    "P4 event records are appended to the configured connector-owned descriptor.": "P4-Ereignisdatensätze werden an den konfigurierten, dem Connector gehörenden Deskriptor angehängt.",
    "The helper rejects symlink traversal, non-regular leaves, unsafe ownership or writable parents, and insecure modes. Generic NGINX USR1 file reopening is not a supported rotation mechanism; use a validated configuration reload.": "Der Helper weist Symlink-Durchquerung, nicht reguläre Blätter, unsichere Eigentümer oder beschreibbare Elternverzeichnisse sowie unsichere Modi ab. Das generische NGINX-USR1-Erneutöffnen ist kein unterstützter Rotationsmechanismus; ein validiertes Konfigurations-Reload verwenden.",
    "ngx_conf_set_rules_remote rejects every key/URL pair during nginx -t before a rule loader or network operation.": "ngx_conf_set_rules_remote weist jedes Schlüssel/URL-Paar während nginx -t vor einem Regellader- oder Netzwerkvorgang ab.",
    "Common Runtime rejects any remote key or URL during configuration validation before a rule loader or network operation.": "Die Common Runtime weist jeden Remote-Schlüssel oder jede Remote-URL während der Konfigurationsvalidierung vor einem Regellader- oder Netzwerkvorgang ab.",

    "Missing argument or rule-load failure fails native filter initialisation.": "Ein fehlendes Argument oder ein Fehler beim Laden der Regeln lässt die native Filterinitialisierung fehlschlagen.",
    "Required only when msconnector.enabled is true; missing, unreadable, or invalid runtime configuration returns HANDLER_ERROR during startup.": "Nur bei msconnector.enabled=true erforderlich; eine fehlende, unlesbare oder ungültige Runtime-Konfiguration liefert beim Start HANDLER_ERROR.",

    "The host/libmodsecurity rejects invalid engine syntax when loading the rule file.": "Der Host/libmodsecurity weist ungültige Engine-Syntax beim Laden der Regeldatei ab.",
    "The patched HAProxy parser rejects missing/unknown arguments; validate with haproxy -c -f <config>.": "Der gepatchte HAProxy-Parser weist fehlende/unbekannte Argumente ab; mit haproxy -c -f <config> validieren.",
    "Unknown keys, empty values, malformed assignments, and key-specific invalid values fail the runtime configuration check.": "Unbekannte Schlüssel, leere Werte, fehlerhafte Zuweisungen und schlüsselspezifisch ungültige Werte lassen die Runtime-Konfigurationsprüfung fehlschlagen.",
    "Unknown mode fails parsing. The selected host uses haproxy -c -f <config>.": "Ein unbekannter Modus lässt das Parsen fehlschlagen. Der ausgewählte Host verwendet haproxy -c -f <config>.",


    "When enabled, lighttpd validates the runtime file during set-defaults; validate host syntax with lighttpd -tt -f <config>.": "Bei Aktivierung validiert lighttpd die Runtime-Datei während set-defaults; Hostsyntax mit lighttpd -tt -f <config> validieren.",
    "lighttpd parses this server-scoped setting as a boolean during set-defaults; validate host syntax with lighttpd -tt -f <config>.": "lighttpd parst diese serverspezifische Einstellung während set-defaults als Boolean; Hostsyntax mit lighttpd -tt -f <config> validieren.",
    VALIDATE_APACHE: VALIDATE_APACHE,
    VALIDATE_HAPROXY: VALIDATE_HAPROXY,
    VALIDATE_LIGHTTPD: VALIDATE_LIGHTTPD,


    # P1–P4 explanations.
    "Host setup/routing/logging; it does not itself configure ModSecurity rule-engine phases.": "Hosteinrichtung/Routing/Logging; konfiguriert selbst keine Phasen der ModSecurity-Regel-Engine.",
    "P1 controls integration; rules and P4 controls affect the stated phase only.": "P1 steuert die Integration; Regeln und P4-Steuerungen betreffen nur die genannte Phase.",
    "P3 response headers only; it does not select or alter Common Runtime transaction-ID input.": "Nur P3-Response-Header; dies wählt oder verändert keine Common-Runtime-Transaktions-ID-Eingabe.",
    "P1–P4 native HTX callbacks are attached only when this filter is declared.": "Native HTX-Callbacks für P1–P4 werden nur angehängt, wenn dieser Filter deklariert ist.",
    "Rules can evaluate P1–P4 through the declared HTX filter.": "Regeln können P1–P4 über den deklarierten HTX-Filter auswerten.",
    "See directive runtime effect.": "Siehe Laufzeitwirkung der Direktive.",
    "The referenced Common Runtime file chooses body modes and P1–P4 policy.": "Die referenzierte Common-Runtime-Datei wählt Body-Modi und die P1–P4-Policy.",
    "off disables the module P1/P3 callbacks and any patched P2/P4 callbacks.": "off deaktiviert die P1/P3-Callbacks des Moduls und alle gepatchten P2/P4-Callbacks.",

    # Detailed runtime effects.  These are intentionally complete sentences:
    # configuration references must explain the actual lifecycle behavior,
    # rather than merely replace English headings with German headings.
    "Adds inline rule configuration.": "Fügt eine Inline-Regelkonfiguration hinzu.",
    "Alias for event_path.": "Alias für event_path.",
    "Appends metadata-only JSONL events when configured.": "Hängt bei Konfiguration JSONL-Ereignisse an, die nur Metadaten enthalten.",
    "`off` suppresses regular and native libModSecurity callback messages in the NGINX error log. It does not disable WAF evaluation or alter Event JSONL emission.": "`off` unterdrückt reguläre und native libModSecurity-Callback-Meldungen im NGINX-Fehlerlog. WAF-Auswertung und Event-JSONL-Ausgabe werden dadurch nicht deaktiviert oder verändert.",
    "Bounds accepted header count.": "Begrenzt die akzeptierte Headeranzahl.",
    "Bounds each header-name size.": "Begrenzt die Größe jedes Headernamens.",
    "Bounds each header-value size.": "Begrenzt die Größe jedes Headerwerts.",
    "Bounds serialized metadata event size.": "Begrenzt die Größe serialisierter Metadatenereignisse.",
    "Bounds total header bytes.": "Begrenzt die gesamte Header-Byteanzahl.",
    "Exclusively sets the response-body inspection limit; the connector has no corresponding option, default, or second enforcement logic.": "Legt ausschließlich das Response-Body-Inspection-Limit fest; der Connector besitzt dafür keine Option, keinen Default und keine zweite Durchsetzungslogik.",
    "Controls forwarding of libmodsecurity messages to the host error log; it does not switch rule evaluation.": "Steuert die Weiterleitung von libmodsecurity-Meldungen an das Host-Fehlerlog; die Regelauswertung wird dadurch nicht umgeschaltet.",
    "Opt-in harness evidence plumbing emits the server-generated host transaction ID as X-Msconnector-Host-Transaction-Id after response-header processing.": "Opt-in-Nachweisverdrahtung des Harnesses gibt die servergenerierte Host-Transaktions-ID nach der Verarbeitung der Response-Header als X-Msconnector-Host-Transaction-Id aus.",
    "Controls rule execution/disruptive action inside libmodsecurity, independently of the host connector switch.": "Steuert Regelausführung/disruptive Aktion innerhalb von libmodsecurity, unabhängig vom Hostconnector-Schalter.",
    "Exclusively selects Reject or ProcessPartial when the engine inspection limit is exceeded; the connector forwards native results and interventions.": "Wählt ausschließlich Reject oder ProcessPartial beim Überschreiten des Engine-Inspection-Limits; der Connector verarbeitet native Ergebnisse und Interventionen weiter.",
    "During NGINX configuration loading, ngx_conf_set_rules_file passes the supplied path to libmodsecurity's msc_rules_add_file. The NGINX setter neither canonicalizes nor requires an absolute path; use an absolute path to avoid a process-working-directory dependency. A missing, unreadable, or invalid top-level rule file returns the libmodsecurity loader error and fails the configuration check/reload. Include and IncludeOptional inside that file are then interpreted by libmodsecurity, not expanded by the NGINX parser. Unlike modsecurity_rules, which sends one inline configuration string to msc_rules_add, this directive sends a file path to msc_rules_add_file; both contribute to the configured rule set and its normal parent/child merge.": "Beim Laden der NGINX-Konfiguration übergibt ngx_conf_set_rules_file den bereitgestellten Pfad an msc_rules_add_file von libmodsecurity. Der NGINX-Setter kanonisiert den Pfad nicht und verlangt keinen absoluten Pfad; ein absoluter Pfad vermeidet eine Abhängigkeit vom Arbeitsverzeichnis des Prozesses. Eine fehlende, unlesbare oder ungültige Regeldatei der obersten Ebene liefert den Loader-Fehler von libmodsecurity und lässt Konfigurationsprüfung/Reload fehlschlagen. Include und IncludeOptional in dieser Datei werden anschließend von libmodsecurity interpretiert, nicht durch den NGINX-Parser expandiert. Anders als modsecurity_rules, das eine Inline-Konfigurationszeichenkette an msc_rules_add sendet, übergibt diese Direktive einen Dateipfad an msc_rules_add_file; beide tragen zum konfigurierten Regelsatz und seinem normalen Eltern-/Kind-Merge bei.",
    "Enables the selected audit-log policy.": "Aktiviert die ausgewählte Audit-Log-Policy.",
    "Evaluates an Apache expression per request for the transaction identifier.": "Wertet pro Request einen Apache-Ausdruck für die Transaktionskennung aus.",
    "Fallback status for runtime errors.": "Fallback-Status für Runtime-Fehler.",
    "Fallback status for supported pre-commit block actions.": "Fallback-Status für unterstützte Sperraktionen vor dem Commit.",
    "Gates connector transaction creation; it is not SecRuleEngine.": "Schaltet die Erstellung von Connector-Transaktionen frei; dies ist nicht SecRuleEngine.",
    "Loads a local rule file through libmodsecurity during configuration loading.": "Lädt während des Konfigurationsladens eine lokale Regeldatei über libmodsecurity.",
    "Loads and creates the connector-neutral runtime before requests are served.": "Lädt und erzeugt die connectorneutrale Runtime, bevor Requests bedient werden.",
    "Loads inline content through libmodsecurity during configuration loading.": "Lädt während des Konfigurationsladens Inline-Inhalt über libmodsecurity.",
    "Loads optional engine configuration/rules if present.": "Lädt optionale Engine-Konfiguration/Regeln, sofern vorhanden.",
    "Loads rules from a local file.": "Lädt Regeln aus einer lokalen Datei.",
    "Loads rules with msc_rules_add_file during filter initialisation.": "Lädt bei der Filterinitialisierung Regeln mit msc_rules_add_file.",

    "Provides surrounding host setup used by the selected connector example.": "Stellt die umgebende Hosteinrichtung bereit, die vom ausgewählten Connector-Beispiel verwendet wird.",
    "Registers the repository's native HTX filter and creates the config passed to the lifecycle callbacks.": "Registriert den nativen HTX-Filter des Repositorys und erzeugt die an die Lebenszyklus-Callbacks übergebene Konfiguration.",
    "Scopes engine response-body inspection by MIME type.": "Beschränkt die Engine-Response-Body-Inspektion nach MIME-Typ.",
    "Selects audit-log parts.": "Wählt Audit-Log-Teile aus.",
    "Selects the Common request-body handling mode; a particular host may support only a subset.": "Wählt den Common-Modus zur Request-Body-Verarbeitung; ein bestimmter Host unterstützt möglicherweise nur eine Teilmenge.",
    "Selects the Common response-body handling mode; a particular host may support only a subset.": "Wählt den Common-Modus zur Response-Body-Verarbeitung; ein bestimmter Host unterstützt möglicherweise nur eine Teilmenge.",
    "Selects the fallback correlation-header name.": "Wählt den Fallback-Namen des Korrelations-Headers.",
    "Selects whether mod_msconnector initialises Common Runtime.": "Wählt, ob mod_msconnector die Common Runtime initialisiert.",
    "Opt-in response-header evidence for the server-generated host transaction ID.": "Opt-in-Response-Header-Nachweis für die servergenerierte Host-Transaktions-ID.",
    "Sets a connector event path; current Apache and NGINX paths also use it for earlier rule/intervention metadata, not only P4.": "Setzt einen Connector-Ereignispfad; aktuelle Apache- und NGINX-Pfade verwenden ihn auch für frühere Regel-/Interventionsmetadaten, nicht nur für P4.",
    "Sets a static runtime transaction identifier.": "Setzt eine statische Runtime-Transaktionskennung.",
    "Sets the engine audit-log path.": "Setzt den Engine-Audit-Log-Pfad.",
    "Sets the selected audit-log write mode.": "Setzt den ausgewählten Schreibmodus für das Audit-Log.",
    "Stores an optional late-intervention budget; Common owns no timer/cancellation primitive.": "Speichert ein optionales Budget für späte Interventionen; Common besitzt keine Timer-/Abbruchprimitive.",
    "Stores the Common logging preference. A connector must consume it before a host logging effect can be claimed.": "Speichert die Common-Logging-Präferenz. Ein Connector muss sie verwenden, bevor eine Logging-Wirkung beim Host behauptet werden kann.",
    "Stores the late P4 policy. Common alone owns no host abort primitive.": "Speichert die späte P4-Policy. Common allein besitzt keine Host-Abbruchprimitive.",

    "Supplies the engine and event correlation identifier for a transaction.": "Liefert die Engine- und Ereigniskorrelationskennung für eine Transaktion.",

    # Security and operational guidance.
    REMOTE_RULE_EFFECT: "Policy A weist Remote-Rule-Konfiguration ab, bevor ein Regellader- oder Netzwerkvorgang stattfindet.",
    "Enables the Common Runtime; enabled runtime requires an inline or local-file rule source.": "Aktiviert die Common Runtime; die aktivierte Runtime erfordert eine Inline- oder lokale Regeldateiquelle.",
    "Disabling Common Runtime bypasses Common Runtime processing even when an inline or local-file rule source is configured.": "Das Deaktivieren der Common Runtime umgeht deren Verarbeitung, auch wenn eine Inline- oder lokale Regeldateiquelle konfiguriert ist.",
    "No rule-loader or network path is reachable through this directive.": "Über diese Direktive ist kein Regellader- oder Netzwerkpfad erreichbar.",
    "Remote loading is technically disabled for every connector; do not rely on a remote URL or key.": "Das Laden entfernter Regeln ist für jeden Connector technisch deaktiviert; nicht auf eine Remote-URL oder einen Schlüssel vertrauen.",
    "No rule-loader or network path is reachable through this runtime setting.": "Über diese Runtime-Einstellung ist kein Regellader- oder Netzwerkpfad erreichbar.",
    "Policy A technically disables remote rule loading for every connector. A configured remote value cannot cause network access or partial rule activation.": "Policy A deaktiviert das Laden entfernter Regeln für jeden Connector technisch. Ein konfigurierter Remote-Wert kann keinen Netzwerkzugriff oder eine partielle Regelaktivierung verursachen.",
    "The hard cap of 256 headers bounds parser iteration and per-transaction metadata allocation.": "Die harte Obergrenze von 256 Headern begrenzt Parser-Iteration und Metadatenallokation pro Transaktion.",
    "The 256-byte hard cap bounds header-name storage and validation work.": "Die harte Obergrenze von 256 Byte begrenzt Headernamen-Speicher und Validierungsarbeit.",
    "The 8192-byte hard cap bounds header-value storage and validation work.": "Die harte Obergrenze von 8192 Byte begrenzt Headerwert-Speicher und Validierungsarbeit.",
    "The 65536-byte hard cap bounds aggregate header storage and overflow-safe accounting.": "Die harte Obergrenze von 65536 Byte begrenzt aggregierten Header-Speicher und überlaufsichere Bilanzierung.",
    "The 16384-byte hard cap bounds a metadata-only event record before JSONL serialization.": "Die harte Obergrenze von 16384 Byte begrenzt einen reinen Metadaten-Ereignisdatensatz vor der JSONL-Serialisierung.",
    "A stock HAProxy binary does not provide this keyword; do not silently substitute SPOE.": "Ein ungepatchtes HAProxy-Binärprogramm bietet dieses Schlüsselwort nicht; SPOE nicht stillschweigend ersetzen.",
    "Disabling the module bypasses connector processing even if a rule file exists.": "Das Deaktivieren des Moduls umgeht die Connector-Verarbeitung, auch wenn eine Regeldatei existiert.",
    "Do not put credentials or sensitive request data in a correlation identifier.": "Keine Zugangsdaten oder sensiblen Request-Daten in eine Korrelationskennung aufnehmen.",
    "Engine policy can inspect, log, detect, or disrupt traffic; protect rule and audit-log paths.": "Die Engine-Policy kann Traffic inspizieren, protokollieren, erkennen oder unterbrechen; Regel- und Audit-Log-Pfade schützen.",
    "Error logs can contain security metadata; protect and rotate them.": "Fehlerlogs können Sicherheitsmetadaten enthalten; sie schützen und rotieren.",
    "Inline rules are executable policy; restrict who may alter host configuration.": "Inline-Regeln sind ausführbare Policy; einschränken, wer die Hostkonfiguration ändern darf.",
    "Keep the file and parent directories non-writable by untrusted identities.": "Die Datei und ihre übergeordneten Verzeichnisse für nicht vertrauenswürdige Identitäten nicht schreibbar halten.",
    "Keep the file, its parent directories, and any engine-included files non-writable by untrusted identities. Prefer an absolute path so a changed working directory cannot select unintended policy.": "Die Datei, ihre übergeordneten Verzeichnisse und alle von der Engine eingebundenen Dateien für nicht vertrauenswürdige Identitäten nicht schreibbar halten. Einen absoluten Pfad bevorzugen, damit ein geändertes Arbeitsverzeichnis keine unbeabsichtigte Policy wählen kann.",
    "When enabled, a server-generated correlation identifier is exposed in a response header. It never reflects a request header; enable it only for trusted runtime evidence.": "Bei Aktivierung wird eine servergenerierte Korrelationskennung in einem Response-Header ausgegeben. Sie spiegelt niemals einen Request-Header wider; nur für vertrauenswürdige Laufzeitnachweise aktivieren.",
    "Limits bound resource use. Adds inline rule configuration.": "Limits begrenzen den Ressourcenverbrauch. Fügt eine Inline-Regelkonfiguration hinzu.",
    "Limits bound resource use. Alias for event_path.": "Limits begrenzen den Ressourcenverbrauch. Alias für event_path.",
    "Limits bound resource use. Appends metadata-only JSONL events when configured.": "Limits begrenzen den Ressourcenverbrauch. Hängt bei Konfiguration JSONL-Ereignisse an, die nur Metadaten enthalten.",
    "Limits bound resource use. Fallback status for runtime errors.": "Limits begrenzen den Ressourcenverbrauch. Fallback-Status für Runtime-Fehler.",
    "Limits bound resource use. Fallback status for supported pre-commit block actions.": "Limits begrenzen den Ressourcenverbrauch. Fallback-Status für unterstützte Sperraktionen vor dem Commit.",
    "Limits bound resource use. Loads rules from a local file.": "Limits begrenzen den Ressourcenverbrauch. Lädt Regeln aus einer lokalen Datei.",
    "Limits bound resource use. Selects the Common request-body handling mode; a particular host may support only a subset.": "Limits begrenzen den Ressourcenverbrauch. Wählt den Common-Modus zur Request-Body-Verarbeitung; ein bestimmter Host unterstützt möglicherweise nur eine Teilmenge.",
    "Limits bound resource use. Selects the Common response-body handling mode; a particular host may support only a subset.": "Limits begrenzen den Ressourcenverbrauch. Wählt den Common-Modus zur Response-Body-Verarbeitung; ein bestimmter Host unterstützt möglicherweise nur eine Teilmenge.",
    "Limits bound resource use. Selects the fallback correlation-header name.": "Limits begrenzen den Ressourcenverbrauch. Wählt den Fallback-Namen des Korrelations-Headers.",
    "Limits bound resource use. Sets a static runtime transaction identifier.": "Limits begrenzen den Ressourcenverbrauch. Setzt eine statische Runtime-Transaktionskennung.",
    "Limits bound resource use. Stores an optional late-intervention budget; Common owns no timer/cancellation primitive.": "Limits begrenzen den Ressourcenverbrauch. Speichert ein optionales Budget für späte Interventionen; Common besitzt keine Timer-/Abbruchprimitive.",
    "Limits bound resource use. Stores the Common logging preference. A connector must consume it before a host logging effect can be claimed.": "Limits begrenzen den Ressourcenverbrauch. Speichert die Common-Logging-Präferenz. Ein Connector muss sie verwenden, bevor eine Logging-Wirkung beim Host behauptet werden kann.",
    "Limits bound resource use. Stores the late P4 policy. Common alone owns no host abort primitive.": "Limits begrenzen den Ressourcenverbrauch. Speichert die späte P4-Policy. Common allein besitzt keine Host-Abbruchprimitive.",
    "Network addresses, paths, and logging destinations must be selected and access-controlled by the operator.": "Netzwerkadressen, Pfade und Logging-Ziele müssen durch den Betreiber gewählt und zugriffsgesteuert werden.",
    "Protect policy-file ownership and permissions.": "Eigentümerschaft und Berechtigungen der Policy-Datei schützen.",
    "The runtime file contains executable rule paths and limits; use trusted ownership and permissions.": "Die Runtime-Datei enthält ausführbare Regelpfade und Limits; vertrauenswürdige Eigentümerschaft und Berechtigungen verwenden.",
    "Treat JSONL metadata as sensitive operational data and set safe ownership/rotation.": "JSONL-Metadaten als sensible Betriebsdaten behandeln und sichere Eigentümerschaft/Rotation festlegen.",
    "Treat expression inputs as metadata; avoid exposing secrets in logs.": "Ausdruckseingaben als Metadaten behandeln; Geheimnisse nicht in Logs offenlegen.",
    "off bypasses connector P1–P4 processing even if a rule file is configured.": "off umgeht die Connector-Verarbeitung P1–P4, auch wenn eine Regeldatei konfiguriert ist.",

    "See runtime effect; body modes affect P2 and P4, header limits affect P1 and P3.": "Siehe Runtime-Wirkung; Body-Modi betreffen P2 und P4, Header-Limits P1 und P3.",
    "P2. On permits body inspection only after the connector has supplied request bytes; body mode selects input availability, while native request-limit directives govern engine inspection.": "P2. On erlaubt Body-Inspektion erst, nachdem der Connector Request-Bytes bereitgestellt hat; der Body-Modus bestimmt die Verfügbarkeit der Eingabe, während native Request-Limitdirektiven die Engine-Inspektion steuern.",
    "Request bodies may contain credentials or personal data. Configure native engine body limits, appropriate MIME/parser policy, and protected audit/debug logs; no performance quantity is inferred here.": "Request-Bodys können Zugangsdaten oder personenbezogene Daten enthalten. Native Engine-Body-Limits, passende MIME-/Parser-Policy und geschützte Audit-/Debug-Logs konfigurieren; hier wird keine Leistungskennzahl abgeleitet.",
    "On makes request-body input available to engine P2 only when the host supplies it; Off leaves P1 headers available but removes body input from P2. Request inspection limits and actions belong to SecRequestBodyLimit, SecRequestBodyNoFilesLimit, and SecRequestBodyLimitAction. Incremental connector working buffers do not set a total-body limit; separate host authorization-buffer constraints remain documented limitations.": "On stellt der Engine P2 eine Request-Body-Eingabe nur bereit, wenn der Host sie liefert; Off lässt P1-Header verfügbar, entfernt aber die Body-Eingabe aus P2. Request-Inspektionslimits und Aktionen gehören zu SecRequestBodyLimit, SecRequestBodyNoFilesLimit und SecRequestBodyLimitAction. Inkrementelle Connector-Arbeitspuffer setzen kein Gesamtbody-Limit; separate Grenzen der Host-Autorisierungspuffer bleiben dokumentierte Einschränkungen.",
    "Exclusively sets the engine request-body inspection limit; the connector has no corresponding option, default, or second enforcement logic.": "Setzt ausschließlich das Request-Body-Inspektionslimit der Engine; der Connector besitzt keine entsprechende Option, keinen Default und keine zweite Durchsetzungslogik.",
    "Sets the engine limit for request-body data excluding uploaded files; this independent native constraint also applies to non-file request data.": "Setzt das Engine-Limit für Request-Body-Daten ohne hochgeladene Dateien; diese eigenständige native Grenze gilt auch für Request-Daten ohne Datei-Uploads.",
    "Exclusively selects the native request-limit action. The connector preserves actual engine results, including DetectionOnly behavior, without choosing rejection or a prefix.": "Wählt ausschließlich die native Request-Limitaktion. Der Connector bewahrt tatsächliche Engine-Ergebnisse einschließlich DetectionOnly-Verhalten, ohne selbst Ablehnung oder ein Präfix auszuwählen.",

    # Further source-backed Engine details.  These are kept alongside the
    # connector metadata so updates to the actual rule examples cannot leave
    # their German companion with an English explanation.
    NGINX_CONFIGURATION_CONTEXTS: NGINX_CONFIGURATION_CONTEXTS,
    LIGHTTPD_SERVER_SCOPE: LIGHTTPD_SERVER_SCOPE,

    VALIDATE_NGINX: VALIDATE_NGINX,
    "ngx_conf_set_phase4_mode accepts only off|safe|strict during nginx -t; minimal and unknown values are rejected.": "ngx_conf_set_phase4_mode akzeptiert während nginx -t nur off|safe|strict; minimal und unbekannte Werte werden abgewiesen.",
    "ngx_conf_set_rules_file calls msc_rules_add_file while nginx -t/configuration loading runs. A missing, unreadable, or syntactically invalid top-level rule file (including an engine Include failure) returns the loader error and rejects the NGINX configuration.": "ngx_conf_set_rules_file ruft msc_rules_add_file während nginx -t/des Konfigurationsladens auf. Eine fehlende, unlesbare oder syntaktisch ungültige Regeldatei der obersten Ebene (einschließlich eines fehlgeschlagenen Engine-Include) liefert den Loader-Fehler und weist die NGINX-Konfiguration ab.",
    "The host/libmodsecurity rejects invalid engine syntax when loading the rule file. A syntactically valid On still cannot create P2 input when the selected host path does not expose a request body.": "Der Host/libmodsecurity weist beim Laden der Regeldatei ungültige Engine-Syntax ab. Ein syntaktisch gültiges On kann dennoch keine P2-Eingabe erzeugen, wenn der ausgewählte Hostpfad keinen Request-Body bereitstellt.",
    "The host/libmodsecurity rejects malformed variable/operator/action syntax, duplicate or invalid identifiers, and invalid action combinations when loading the rule file.": "Der Host/libmodsecurity weist beim Laden der Regeldatei fehlerhafte Variablen-/Operator-/Action-Syntax, doppelte oder ungültige Kennungen und ungültige Action-Kombinationen ab.",
    "P4. On is necessary but not sufficient: the connector must expose response bytes, the MIME type must be in SecResponseBodyMimeType scope, and SecResponseBodyLimit/SecResponseBodyLimitAction apply. Technical frame and storage controls remain independent.": "P4. On ist notwendig, aber nicht hinreichend: Der Connector muss Response-Bytes bereitstellen, der MIME-Typ muss im Geltungsbereich von SecResponseBodyMimeType liegen, und SecResponseBodyLimit/SecResponseBodyLimitAction gelten. Technische Frame- und Speicherkontrollen bleiben unabhängig.",
    "The phase action selects the evaluation point; the local RESPONSE_BODY example uses P4. A disruptive action can affect the visible HTTP result only while the host can still intervene.": "Die Phasen-Action wählt den Auswertungspunkt; das lokale RESPONSE_BODY-Beispiel verwendet P4. Eine disruptive Action kann das sichtbare HTTP-Ergebnis nur beeinflussen, solange der Host noch eingreifen kann.",
    "Response bodies can be large and sensitive. Keep MIME scope and response limits narrow, protect logs, and do not equate safe post-commit evidence with a client-visible later 403.": "Response-Bodys können groß und sensibel sein. MIME-Geltungsbereich und Response-Limits eng halten, Logs schützen und sichere Nachweise nach dem Commit nicht mit einer für Clients sichtbaren späteren 403 gleichsetzen.",
    "Rules are executable security policy. Give each rule a stable id, keep transformations explicit and minimal, protect rule-file ownership, and verify disruptive/redirect behavior on the selected host before relying on it.": "Regeln sind ausführbare Sicherheits-Policy. Jeder Regel eine stabile id geben, Transformationen explizit und minimal halten, Eigentümerschaft der Regeldatei schützen und disruptives/Redirect-Verhalten auf dem ausgewählten Host prüfen, bevor man sich darauf verlässt.",
    "Defines a rule from a variable, operator, and comma-separated actions. The local illustration uses RESPONSE_BODY, @contains, id, phase, deny, log, and status; redirect and transformations are separate action forms whose validity and observable effect remain engine/host- and commit-boundary dependent.": "Definiert eine Regel aus Variable, Operator und durch Komma getrennten Actions. Die lokale Illustration verwendet RESPONSE_BODY, @contains, id, phase, deny, log und status; redirect und Transformationen sind separate Action-Formen, deren Gültigkeit und beobachtbare Wirkung von Engine/Host und Commit-Grenze abhängen.",
    "On makes P4 possible only when the host supplies response bytes that are in scope; Off removes response-body input from P4. It does not widen SecResponseBodyMimeType, override SecResponseBodyLimit/SecResponseBodyLimitAction, or force a status change after headers commit. With the selected safe late-intervention policy, a post-commit disruptive result is recorded as log_only rather than a promised later 403; response capture can add bounded memory, CPU, and sensitive-data exposure.": "On ermöglicht P4 nur, wenn der Host Response-Bytes im Geltungsbereich bereitstellt; Off entfernt die Response-Body-Eingabe aus P4. Es erweitert SecResponseBodyMimeType nicht, überschreibt SecResponseBodyLimit/SecResponseBodyLimitAction nicht und erzwingt keine Statusänderung nach dem Header-Commit. Mit der ausgewählten sicheren Late-Intervention-Policy wird ein disruptives Ergebnis nach dem Commit als log_only statt als versprochene spätere 403 protokolliert; das Erfassen der Response kann begrenzte Speicher-, CPU- und Sensitivdaten-Exposition hinzufügen.",
    "Enables the native lighttpd plugin.": "Aktiviert das native lighttpd-Plugin.",
    "Host-owned setting appearing in the checked-in example; it is not a connector directive.": "Hosteigenes Feld im eingecheckten Beispiel; keine Connector-Direktive.",
    "Native HTX full-lifecycle filter declaration.": "Native HTX-Filterdeklaration für den vollständigen Lebenszyklus.",
    "Path to the Common Runtime configuration used by the native plugin.": "Pfad zur Common-Runtime-Konfiguration, die das native Plugin verwendet.",
    "Required native HTX rule-file argument.": "Erforderliches rules-file-Argument des nativen HTX.",

    PHASE4_STREAM_EFFECTS["apache"]: f"Apache hält keine Response zurück. Jeder Teil des Bodys wird nach der Prüfung weitergeleitet. Eine P4-Entscheidung vor dem Beginn der Response ersetzt sie in jedem Modus. Danach entscheidet der Modus: {PHASE4_STREAM_RESULT_GERMAN}, bei HTTP/1 mit dem Ende der Verbindung und bei HTTP/2 mit einem Stream-Reset.",
    PHASE4_STREAM_EFFECTS["haproxy"]: f"Der HTX-Filter hält keine Response zurück. Er leitet die Header nach P3 und jeden Teil des Bodys nach der Prüfung weiter; eine P4-Entscheidung fällt deshalb immer nach dem Beginn der Response. Der Modus entscheidet: {PHASE4_STREAM_RESULT_GERMAN}, bei HTTP/1 mit dem Ende der Verbindung und bei HTTP/2 oder HTTP/3 mit einem Stream-Reset.",
    PHASE4_STREAM_SECURITY: "Passende Daten können den Client schon erreicht haben, und der Status einer begonnenen Response lässt sich nicht mehr ändern. Nur Regeln aus P1 bis P3 wirken immer vor dem Beginn der Response.",
    PHASE4_STREAM_PHASE: "Nur P4. Der Modus schaltet die Response-Inspektion nicht ab. SecResponseBodyMimeType wählt die geprüften Medientypen.",

    # Patched-lighttpd parameters.
    "pre-upstream when request_body_mode=streaming; absent otherwise": "pre-upstream bei request_body_mode=streaming; andernfalls nicht gesetzt",
    "plugin request_body_gate defaults to NULL": "plugin request_body_gate hat den Standardwert NULL",
    "The patched module rejects a missing/other gate value when request_body_mode=streaming and rejects a configured gate for non-streaming request bodies.": "Das gepatchte Modul weist bei request_body_mode=streaming einen fehlenden oder anderen Gate-Wert zurück und weist ein konfiguriertes Gate bei nicht-streamenden Request-Bodys zurück.",
    "P2 only. The gate keeps the bounded request body from reaching an upstream before the Phase-2 decision completes.": "Nur P2. Das Gate verhindert, dass der begrenzte Request-Body einen Upstream erreicht, bevor die Phase-2-Entscheidung abgeschlossen ist.",
    "pre-upstream is required for patched streaming P2 so body-bearing requests cannot bypass Common Runtime enforcement before the bounded EOS decision.": "pre-upstream ist für gepatchtes streamendes P2 erforderlich, damit Request-Bodys die Durchsetzung der Common Runtime nicht vor der begrenzten EOS-Entscheidung umgehen können.",
    "Enables the patched-host pre-upstream request-body gate; stock lighttpd does not select it.": "Aktiviert das Pre-upstream-Request-Body-Gate des gepatchten Hosts; ungepatchtes lighttpd wählt es nicht.",
    "Patched-host P2 gate that retains a bounded request body before upstream release.": "P2-Gate des gepatchten Hosts, das einen begrenzten Request-Body vor der Upstream-Freigabe zurückhält.",
    "The host/libmodsecurity rejects invalid engine syntax when loading the rule file. At runtime, an engine-excluded response MIME type, disabled host body path, or exceeded limit can leave P4 without the expected complete body input.": "Der Host beziehungsweise libmodsecurity weist ungültige Engine-Syntax beim Laden der Regeldatei ab. Zur Laufzeit können ein durch die Engine ausgeschlossener Response-MIME-Typ, ein deaktivierter Host-Body-Pfad oder ein überschrittenes Limit dazu führen, dass P4 nicht die erwartete vollständige Body-Eingabe erhält.",
    "P4 only. Response bytes continue to be offered to ModSecurity subject to engine configuration; independent technical safeguards remain. The mode controls intervention handling, not MIME inspection scope.": "Nur P4. Response-Bytes werden ModSecurity unter Beachtung der Engine-Konfiguration weiterhin angeboten; unabhängige technische Schutzmechanismen bleiben erhalten. Der Modus steuert die Interventionsbehandlung, nicht den MIME-Inspektionsbereich.",
    "off is the compatibility default, safe avoids a fabricated late status rewrite, and strict may terminate an already-started response through the native abort path.": "off ist der Kompatibilitätsstandard, safe vermeidet eine vorgetäuschte nachträgliche Statusumschreibung und strict kann eine bereits gestartete Antwort über den nativen Abbruchpfad beenden.",
    "off preserves NGINX's native intervention handling without disabling ModSecurity response-body inspection. safe applies an intervention while the response is still changeable and records a late disruptive decision without inventing a new status. strict uses the native abort_connection path after commit. Response MIME selection belongs to ModSecurity through SecResponseBodyMimeType.": "off bewahrt die native Interventionsbehandlung von NGINX, ohne die ModSecurity-Response-Body-Inspektion zu deaktivieren. safe wendet eine Intervention an, solange die Antwort noch geändert werden kann, und protokolliert eine späte disruptive Entscheidung, ohne einen neuen Status zu erfinden. strict verwendet nach dem Commit den nativen abort_connection-Pfad. Die Response-MIME-Auswahl gehört über SecResponseBodyMimeType zu ModSecurity.",
}


def _german_text(value: str) -> str:
    """Return the German rendering of explanatory metadata.

    Technical values that must remain byte-for-byte recognizable (for example
    ``safe``, ``STREAMED``, a source symbol, or a configuration path) are not
    explicitly identity-mapped.  Parameterized parser diagnostics use a
    small set of grammar-preserving templates so a changed handler name does
    not silently reintroduce English prose.
    """
    if value in GERMAN_TEXT:
        return GERMAN_TEXT[value]
    apache = re.fullmatch(
        r"([a-z0-9_]+) returns an Apache configuration error for its documented invalid input; "
        r"validate the installed configuration with apachectl -t\.",
        value,
    )
    if apache:
        return (
            f"{apache.group(1)} liefert für die dokumentierte ungültige Eingabe "
            "einen Apache-Konfigurationsfehler; die installierte Konfiguration "
            "mit apachectl -t validieren."
        )
    nginx = re.fullmatch(
        r"([a-z0-9_]+) rejects invalid values during nginx -t; (.+) is the registered context mask\.",
        value,
    )
    if nginx:
        return (
            f"{nginx.group(1)} weist ungültige Werte während nginx -t ab; "
            f"{nginx.group(2)} ist die registrierte Kontextmaske."
        )
    return value


def _has_german_rendering(value: str) -> bool:
    """Whether ``value`` has an explicit or parameterized German rendering."""
    return value in GERMAN_TEXT or _german_text(value) != value


def _common_runtime_german_text(option: dict[str, Any], field: str) -> str | None:
    """Translate the two structured Common Runtime metadata exceptions."""
    if option.get("connector") != "common" or option.get("configuration_layer") != "common_runtime":
        return None
    value = option[field]
    if field == "allowed_values":
        match = re.fullmatch(r"1 through (\d+)", value)
        if match:
            return f"1 bis {match.group(1)}"
    if field != "validation":
        return None
    match = re.fullmatch(
        r"Unknown keys, empty values, malformed assignments, zero, non-decimal values, and values above the hard cap of (\d+)( bytes)?( \(10 MiB hard security cap\))? fail the runtime configuration check\.",
        value,
    )
    if not match:
        return None
    unit = " Byte" if match.group(2) else ""
    cap = f"{match.group(1)}{unit}"
    if match.group(3):
        cap += " (harte Sicherheitsobergrenze 10 MiB)"
    return f"Unbekannte Schlüssel, leere Werte, fehlerhafte Zuweisungen, null, nichtdezimalen Werte und Werte oberhalb der harten Obergrenze von {cap} weist die Runtime-Konfigurationsprüfung zurück."


def _german_option_text(option: dict[str, Any], field: str) -> str:
    """Localize one field."""
    value = option[field]
    common_runtime_text = _common_runtime_german_text(option, field)
    if common_runtime_text is not None:
        return common_runtime_text
    if _has_german_rendering(value):
        return _german_text(value)
    return value


def _has_german_option_rendering(option: dict[str, Any], field: str) -> bool:
    """Check explicit translations."""
    if option.get("connector") == "common" and option.get("configuration_layer") == "common_runtime":
        value = option[field]
        if field == "allowed_values" and re.fullmatch(r"1 through \d+", value):
            return True
        if field == "validation" and re.fullmatch(
            r"Unknown keys, empty values, malformed assignments, zero, non-decimal values, and values above the hard cap of \d+( bytes)?( \(10 MiB hard security cap\))? fail the runtime configuration check\.",
            value,
        ):
            return True
    return _has_german_rendering(option[field])


GERMAN_OPTION_FIELDS = (
    "value_type",
    "allowed_values",
    "default",
    "default_source",
    "contexts",
    "inheritance",
    "merge_behavior",
    "validation",
    "phase_relevance",
    "security_relevance",
    "runtime_effect",
    "description",
)


def german_translation_errors(options: Iterable[dict[str, Any]]) -> list[str]:
    """Report English metadata that has no deliberate German rendering.

    This is a source-to-documentation guard, not a heuristic language checker:
    every free-text value emitted into a German option section must either have
    a translation or be explicitly listed as an unchanged technical literal.
    """
    errors: list[str] = []
    for option in options:
        for field in GERMAN_OPTION_FIELDS:
            if not _has_german_option_rendering(option, field):
                errors.append(f"{option['connector']}:{option['name']}:{field}: missing German rendering")
    return errors


def _german_option(option: dict[str, Any]) -> dict[str, Any]:
    """Localize free prose without changing source-derived technical values."""
    translated = dict(option)
    missing = [field for field in GERMAN_OPTION_FIELDS if not _has_german_option_rendering(option, field)]
    if missing:
        raise ValueError(
            f"German rendering missing for {option['connector']}:{option['name']}: {', '.join(missing)}"
    )
    for field in GERMAN_OPTION_FIELDS:
        translated[field] = _german_option_text(option, field)
    return translated


def layer_name(layer: str, german: bool) -> str:
    names = {
        "host_connector_directive": (LAYER_HOST_CONNECTOR, LAYER_HOST_CONNECTOR),
        "host_example_field": ("Host", "Host"),
        "common_runtime": ("Common Runtime", "Common Runtime"),
        "modsecurity_engine": ("ModSecurity Engine", "ModSecurity Engine"),
    }
    return names[layer][1 if german else 0]


def option_render_labels(german: bool) -> dict[str, str]:
    return {
        "short": "Kurzbeschreibung" if german else "Short description",
        "syntax": "Syntax",
        "contexts": "Gültige Kontexte" if german else "Valid contexts",
        "values": "Werte" if german else "Values",
        "default": "Standardwert" if german else "Default",
        "inheritance": "Vererbung und Zusammenführung" if german else "Inheritance and merge",
        "effect": "Phasen und Laufzeitwirkung" if german else "Phases and runtime effect",
        "validation": "Validierung und Fehler" if german else "Validation and errors",
        "example": "Beispiel" if german else "Example",
        "safety": "Sicherheit und Betrieb" if german else "Safety and operations",
    }


def rendered_phase(option: dict[str, Any], german: bool) -> str:
    return "P1–P4-Relevanz: " + option["phase_relevance"] if german else option["phase_relevance"]


def selected_example_line(option: dict[str, Any], german: bool) -> str:
    if option.get("example_unavailable"):
        return (
            "Es gibt kein akzeptiertes Beispiel: Jeder konfigurierte Wert wird durch die Sicherheitspolicy abgewiesen."
            if german
            else "There is no accepted example: every configured value is rejected by security policy."
        )
    if not option.get("example_value"):
        return "Ausgewählter Wert: Syntax oben und quellenbasierte Datei unten verwenden." if german else "Selected value: use the syntax above and the source-backed file below."
    literal = _inline_literal(option["example_value"])
    return f"Ausgewählter Beispielwert: {literal}." if german else f"Selected example value: {literal}."


def source_example_line(option: dict[str, Any], german: bool) -> str:
    source_example_label = "Quellenbasiertes Beispiel" if german else "Source-backed example"
    source_path = option["example_file"]
    source_example = f"[{source_path}](../../{source_path})" if source_path.startswith("examples/") else f"`{source_path}`"
    return f"{source_example_label}: {source_example}."


def rendered_option_sections(option: dict[str, Any], labels: dict[str, str], german: bool) -> list[str]:
    phase = rendered_phase(option, german)
    example_value_line = selected_example_line(option, german)
    source_line = source_example_line(option, german)
    return [
        f'<a id="{_slug(option["name"])}"></a>',
        f"## `{option['name']}`",
        "",
        f"### {labels['short']}",
        "",
        option["description"],
        "",
        f"### {labels['syntax']}",
        "",
        "```text",
        option["syntax"],
        "```",
        "",
        f"### {labels['contexts']}",
        "",
        f"- {option['contexts']}",
        "",
        f"### {labels['values']}",
        "",
        "| Typ | Zulässige Werte | Erforderlich |" if german else "| Type | Allowed values | Required |",
        MARKDOWN_THREE_COLUMN_SEPARATOR,
        f"| {_table_cell(option['value_type'])} | {_table_cell(option['allowed_values'])} | {required_label(bool(option['required']), german)} |",
        "",
        f"### {labels['default']}",
        "",
        option["default"],
        "",
        f"{'Quelle' if german else 'Source'}: `{option['default_source']}`.",
        "",
        f"### {labels['inheritance']}",
        "",
        option["inheritance"],
        "",
        f"{'Zusammenführung' if german else 'Merge'}: {option['merge_behavior']}",
        "",
        f"### {labels['effect']}",
        "",
        phase,
        "",
        option["runtime_effect"],
        "",
        f"### {labels['validation']}",
        "",
        option["validation"],
        "",
        f"### {labels['example']}",
        "",
        example_value_line,
        "",
        source_line,
        "",
        f"### {labels['safety']}",
        "",
        option["security_relevance"],
        "",
    ]


def _render_option(option: dict[str, Any], german: bool) -> list[str]:
    rendered_option = _german_option(option) if german else option
    return rendered_option_sections(rendered_option, option_render_labels(german), german)


def localized(german: bool, english: str, deutsch: str) -> str:
    return deutsch if german else english


def connector_reference_title(connector: str, german: bool) -> str:
    titles = {
        "apache": ("Apache configuration reference", "Apache-Konfigurationsreferenz"),
        "nginx": ("NGINX configuration reference", "NGINX-Konfigurationsreferenz"),
        "haproxy": ("HAProxy configuration reference", "HAProxy-Konfigurationsreferenz"),
        "lighttpd": ("lighttpd configuration reference", "lighttpd-Konfigurationsreferenz"),
    }
    return titles[connector][1 if german else 0]


def connector_reference_intro(mode: str, german: bool) -> list[str]:
    return [
        localized(german, "## Scope and source of truth", "## Geltungsbereich und maßgebliche Quellen"),
        "",
        localized(
            german,
            f"Selected integration mode: `{mode}`. This file is generated from registered parsers, configuration structures, checked service contracts, and active examples.",
            f"Ausgewählter Integrationsmodus: `{mode}`. Diese Datei wird aus registrierten Parsern, Konfigurationsstrukturen, geprüften Service-Verträgen und aktiven Beispielen erzeugt.",
        ),
        localized(
            german,
            "Compatibility entries are explicitly labelled and are not part of the selected core path.",
            "Kompatibilitätseinträge sind ausdrücklich als solche markiert und gehören nicht zum ausgewählten Kernpfad.",
        ),
    ]


def layer_separation_section(german: bool) -> list[str]:
    return [
        "",
        localized(german, "## Layer separation", "## Trennung der Ebenen"),
        "",
        *(
            [
                "Host-/Connector-Schalter binden oder konfigurieren die Hostintegration. Sie sind nicht identisch mit `SecRuleEngine`.",
                "",
                "- [Common-Runtime-Konfiguration](../common/common-connector-configuration.de.md) beschreibt nur die `key=value`-Runtime-Datei und wird nicht als nicht registrierte Hostdirektive ausgegeben.",
                "- [ModSecurity-Engine-Direktiven](../common/modsecurity-directives.de.md) beschreibt die `Sec*`-Direktiven der geladenen Regeldatei.",
                "- [Regelbeispiele](../common/rule-examples.de.md) erklären DetectionOnly und das Abschalten der Engine.",
            ]
            if german
            else [
                "Host/connector switches bind or configure host integration. They are not the same setting as `SecRuleEngine`.",
                "",
                "- [Common Runtime configuration](../common/common-connector-configuration.md) covers only the `key=value` runtime file and is not presented as an unregistered host directive.",
                "- [ModSecurity Engine directives](../common/modsecurity-directives.md) covers `Sec*` directives in the loaded rule file.",
                "- [Rule examples](../common/rule-examples.md) explains DetectionOnly and engine Off.",
            ]
        ),
    ]


def connector_runtime_keys(connector: str) -> tuple[str, ...]:
    # lighttpd parses the whole Common key=value surface.
    return {
        "apache": (), "nginx": (), "haproxy": (),
        "lighttpd": tuple(COMMON_DETAILS),
    }[connector]


def common_runtime_section(connector: str, german: bool) -> list[str]:
    keys = connector_runtime_keys(connector)
    lines = ["", localized(german, "## Common Runtime relevance", "## Common-Runtime-Relevanz"), ""]
    if not keys:
        lines.append(localized(german, "The selected native path does not parse a Common Runtime `key=value` file; shared model fields are exposed only through registered host directives.", "Der ausgewählte native Pfad parst keine Common-Runtime-`key=value`-Datei; gemeinsame Modellfelder werden nur über registrierte Hostdirektiven angeboten."))
        return lines
    reference = localized(german, "../common/common-connector-configuration.md", "../common/common-connector-configuration.de.md")
    lines.extend([localized(german, "| Key | Local use | Detailed reference |", "| Schlüssel | Lokale Verwendung | Detailreferenz |"), MARKDOWN_THREE_COLUMN_SEPARATOR])
    local_use = localized(german, "Selected runtime profile key", "Schlüssel des ausgewählten Runtime-Profils")
    lines.extend(f"| `{key}` | {local_use} | [{key}]({reference}#{_slug(key)}) |" for key in keys)
    return lines


def profile_rows(connector: str, german: bool) -> list[str]:
    files = {
        "apache": ("off/httpd.conf", "safe/httpd.conf", "strict/httpd.conf", "detection-only/httpd.conf", "disabled/httpd.conf"),
        "nginx": ("off/nginx.conf", "safe/nginx.conf", "strict/nginx.conf", "detection-only/nginx.conf", "disabled/nginx.conf"),
        "haproxy": ("off/haproxy-htx.cfg", "safe/haproxy-htx.cfg", "strict/haproxy-htx.cfg", "detection-only/haproxy-htx.cfg", "disabled/haproxy-htx.cfg"),
        "lighttpd": ("patched/off/lighttpd.conf", "patched/safe/lighttpd.conf", "patched/strict/lighttpd.conf"),
    }[connector]
    labels = ("Off / compatibility", "Safe full lifecycle", "Strict", "DetectionOnly", "Disabled")
    statuses = (
        "Active starter configuration", "Selected bounded reference", "Parser-supported or explicitly optional boundary", "Engine evaluates/logs without disruptive action", "Connector or engine path disabled",
    )
    if german:
        labels = ("Off / Kompatibilität", "Sicherer vollständiger Lebenszyklus", "Strikt", "DetectionOnly", "Deaktiviert")
        statuses = (
            "Aktive Startkonfiguration", "Ausgewählte begrenzte Referenz", "Parserunterstützte oder ausdrücklich optionale Grenze", "Engine wertet aus/protokolliert ohne disruptive Aktion", "Connector- oder Engine-Pfad deaktiviert",
        )
    return [f"| {label} | [{profile_file_link(filename, german)}]({profile_file_link(filename, german)}) | {status} |" for label, filename, status in zip(labels, files, statuses)]


def profile_file_link(filename: str, german: bool) -> str:
    if filename == "README":
        return "README.de.md#strict-profilgrenze" if german else "README.md#strict-profile-boundary"
    if filename.endswith("/README"):
        return filename + (".de.md" if german else ".md")
    return filename


def profiles_section(connector: str, german: bool) -> list[str]:
    return [
        "", localized(german, "## Profiles", "## Profile"), "",
        localized(german, "| Profile | File | Status |", "| Profil | Datei | Status |"),
        MARKDOWN_THREE_COLUMN_SEPARATOR,
        *profile_rows(connector, german),
    ]


def combination_rows(german: bool) -> list[tuple[str, str, str, str, str]]:
    if german:
        return [
            (VALUE_OFF, "On", "beliebig", "beliebig", "Keine Connector-Transaktion; die Engine-Einstellung wird nicht erreicht."),
            ("on", "Off", "beliebig", "beliebig", "Der Connector erreicht die Engine, aber deren Regelauswertung ist deaktiviert."),
            ("on", "DetectionOnly", "aktiviert", "aktiviert", "Regeln können ohne disruptive Durchsetzung treffen/protokollieren."),
            ("on", "On", "Off", "On", "Der P2-Body steht der Engine nicht zur Verfügung; P4 bleibt host-/fähigkeitsabhängig."),
            ("on", "On", "On", "Off", "Der P4-Body steht der Engine nicht zur Verfügung."),
            ("on", "On", "On", "On + safe", "Späte P4-Ergebnisse nach dem Commit werden ohne zugesagte spätere Statusänderung aufgezeichnet."),
            ("on", "On", "On", "On + strict", "Ein hostspezifisches strict-Ergebnis nur verwenden, wenn Quelle/Nachweis es stützen; keine künstliche spätere 403."),
            ("on", "On", "über Limit + process_partial", "über Limit + reject", "Die Body-Policy bestimmt die begrenzte Engine-Eingabe; die genaue Host-Response-Behandlung bleibt connectorspezifisch."),
        ]
    return [
        (VALUE_OFF, "On", "any", "any", "No connector transaction; engine setting is not reached."),
        ("on", "Off", "any", "any", "Connector reaches the engine, but engine rule processing is disabled."),
        ("on", "DetectionOnly", "enabled", "enabled", "Rules can match/log without disruptive enforcement."),
        ("on", "On", "Off", "On", "P2 body is unavailable to the engine; P4 remains host/capability dependent."),
        ("on", "On", "On", "Off", "P4 body is unavailable to the engine."),
        ("on", "On", "On", "On + safe", "Late post-commit P4 results are recorded without a promised later status change."),
        ("on", "On", "On", "On + strict", "Only use a host-specific strict outcome where source/evidence supports it; no synthetic late 403."),
        ("on", "On", "over limit + process_partial", "over limit + reject", "The body policy determines bounded engine input; exact host response handling remains connector-specific."),
    ]


def configuration_combinations_section(german: bool) -> list[str]:
    return [
        "", localized(german, "## Configuration combinations", "## Konfigurationskombinationen"), "",
        localized(german, "| Connector | Engine | Request body | Response body | Result |", "| Connector | Engine | Request-Body | Response-Body | Ergebnis |"),
        "| --- | --- | --- | --- | --- |",
        *("| " + " | ".join(row) + " |" for row in combination_rows(german)),
    ]


def _engine_reference_section(german: bool) -> list[str]:
    engine_reference = "../common/modsecurity-directives.de.md" if german else "../common/modsecurity-directives.md"
    return [
        "", localized(german, "## Engine directives used by profiles", "## Von Profilen verwendete Engine-Direktiven"), "",
        localized(
            german,
            "The local rule profiles use `SecRuleEngine` for On, DetectionOnly, and Off. Where body inspection is selected, `SecRequestBodyAccess`, `SecResponseBodyAccess`, MIME scope, limits, and `SecRule` remain ModSecurity Engine directives.",
            "Die lokalen Regelprofile verwenden `SecRuleEngine` für On, DetectionOnly und Off. Wo Body-Inspektion gewählt wird, bleiben `SecRequestBodyAccess`, `SecResponseBodyAccess`, MIME-Scope, Limits und `SecRule` ModSecurity-Engine-Direktiven.",
        ),
        "",
        f"{'Siehe' if german else 'See'} [{ 'Engine reference' if not german else 'Engine-Referenz'}]({engine_reference}).",
    ]


def _validation_section(connector: str, german: bool) -> list[str]:
    validation = {
        "apache": VALIDATE_APACHE, "nginx": VALIDATE_NGINX, "haproxy": VALIDATE_HAPROXY,
          "lighttpd": VALIDATE_LIGHTTPD,
    }[connector]
    target_text = localized(
        german,
        f"Repository targets: `make check-config-{connector}` and `make check-config-all-connectors`.",
        f"Repository-Ziele: `make check-config-{connector}` und `make check-config-all-connectors`.",
    )
    return ["", localized(german, "## Validation", "## Validierung"), "", "```sh", validation, "```", "", target_text, ""]


def render_connector_reference(options: list[dict[str, Any]], connector: str, german: bool) -> str:
    local = _local_options(options, connector)
    title = connector_reference_title(connector, german)
    lines = [f"# {title}", "", _language_switch("configuration-reference", german), ""]
    lines.extend(connector_reference_intro(integration_mode(connector), german))
    lines.extend(["", localized(german, "## Configuration inventory", "## Konfigurationsinventar"), "", MARKDOWN_OPTION_HEADER, MARKDOWN_OPTION_SEPARATOR])
    lines.extend(_table_row(option, german) for option in local)
    lines.extend(layer_separation_section(german))
    lines.extend(common_runtime_section(connector, german))
    lines.extend(_engine_reference_section(german))
    lines.extend(profiles_section(connector, german))
    lines.extend(configuration_combinations_section(german))
    lines.extend(_validation_section(connector, german))
    lines.extend([ENGLISH_OPTION_DETAILS_HEADER if not german else GERMAN_OPTION_DETAILS_HEADER, ""])
    for option in local:
        lines.extend(_render_option(option, german))
    return "\n".join(lines).rstrip() + "\n"


def render_common_configuration(options: list[dict[str, Any]], german: bool) -> str:
    local = _local_options(options, "common")
    title = "Common connector configuration" if not german else "Gemeinsame Connector-Konfiguration"
    lines = [f"# {title}", "", _language_switch("common-connector-configuration", german), "", "## Scope" if not german else "## Geltungsbereich", ""]
    lines.extend([
        "This is the complete current `key=value` parser surface of `common/runtime/msconnector_runtime.c`. It is not a claim that every host exposes every key as a host directive." if not german else "Dies ist die vollständige aktuelle `key=value`-Parseroberfläche von `common/runtime/msconnector_runtime.c`. Daraus folgt nicht, dass jeder Host jeden Schlüssel als Hostdirektive anbietet.",
        "",
        MARKDOWN_OPTION_HEADER, MARKDOWN_OPTION_SEPARATOR,
    ])
    lines.extend(_table_row(option, german) for option in local)
    lines.extend(["", ENGLISH_OPTION_DETAILS_HEADER if not german else GERMAN_OPTION_DETAILS_HEADER, ""])
    for option in local:
        lines.extend(_render_option(option, german))
    return "\n".join(lines).rstrip() + "\n"


def render_engine_directives(options: list[dict[str, Any]], german: bool) -> str:
    local = _local_options(options, "engine")
    title = "ModSecurity engine directives used by examples" if not german else "Von Beispielen verwendete ModSecurity-Engine-Direktiven"
    lines = [f"# {title}", "", _language_switch("modsecurity-directives", german), "", "## Scope" if not german else "## Geltungsbereich", ""]
    lines.extend([
        "Only directives actually used in checked-in example rule files are listed. They belong to libmodsecurity, not to an Apache, NGINX, HAProxy, or lighttpd host parser." if not german else "Aufgeführt werden nur Direktiven, die tatsächlich in eingecheckten Beispielregeldateien verwendet werden. Sie gehören zu libmodsecurity und nicht zu einem Apache-, NGINX-, HAProxy- oder lighttpd-Hostparser.",
        "",
        MARKDOWN_OPTION_HEADER, MARKDOWN_OPTION_SEPARATOR,
    ])
    lines.extend(_table_row(option, german) for option in local)
    lines.extend(["", "## Rule syntax walkthrough" if not german else "## Regel-Syntax im Detail", "", MARKDOWN_APACHE_FENCE, APACHE_RULE_EXPRESSION, APACHE_RULE_ACTIONS, "```", ""])
    if german:
        lines.extend([
            "`RESPONSE_BODY` ist die Variable, `@contains` der Operator und `response-attack` dessen Argument. Die Actions setzen eine eindeutige `id`, wählen `phase:4`, verlangen `deny`, schreiben mit `log` ein Ereignis und wünschen `status:403` vor dem Host-Commit.",
            "Nach dem Response-Commit kann ein Connector die sichtbare Statuszeile nicht zuverlässig ersetzen. `SecResponseBodyAccess On` und eine P4-Regel bedeuten daher keine garantierte spätere 403-Antwort.",
            "`VARIABLE` wählt die zu prüfenden Daten, `OPERATOR` bestimmt den Vergleich und `ACTIONS` ist die durch Kommas getrennte Steuerliste. `id` identifiziert die Regel eindeutig, `phase` legt den Auswertungszeitpunkt fest, `deny` fordert eine disruptive Entscheidung an und `log` zeichnet den Treffer auf. `status` gilt nur, solange der Host den HTTP-Status noch ändern kann; `redirect` benötigt zusätzlich ein Ziel und ist an dieselbe Commit-Grenze gebunden. Transformationen sind explizite Actions, die Eingaben vor dem Operator verändern; sie sollten sparsam und nachvollziehbar eingesetzt werden. Das gezeigte Beispiel verwendet keine Redirect- oder Transformations-Action.",
        ])
    else:
        lines.extend([
            "`RESPONSE_BODY` is the variable, `@contains` is the operator, and `response-attack` is its argument. Actions assign a unique `id`, select `phase:4`, request `deny`, record `log`, and request `status:403` before host commit.",
            "After response commit a connector cannot reliably replace the visible status line. `SecResponseBodyAccess On` and a P4 rule therefore do not guarantee a later 403 response.",
            "`VARIABLE` selects the data to inspect, `OPERATOR` defines the comparison, and `ACTIONS` is the comma-separated control list. `id` uniquely identifies the rule, `phase` selects evaluation timing, `deny` requests a disruptive decision, and `log` records the match. `status` applies only while the host can still change the HTTP status; `redirect` additionally needs a target and has the same commit-boundary constraint. Transformations are explicit actions that alter input before the operator, so keep them minimal and reviewable. The illustrated rule does not use redirect or a transformation action.",
        ])
    lines.extend(["", ENGLISH_OPTION_DETAILS_HEADER if not german else GERMAN_OPTION_DETAILS_HEADER, ""])
    for option in local:
        lines.extend(_render_option(option, german))
    return "\n".join(lines).rstrip() + "\n"


def render_common_readme(german: bool) -> str:
    title = "Common example configuration reference" if not german else "Gemeinsame Beispiel-Konfigurationsreferenz"
    lines = [f"# {title}", "", _language_switch("README", german), ""]
    if german:
        lines.extend([
            "Diese zentrale Referenz trennt vier Ebenen: Host-/Connector-Konfiguration, Common Runtime, ModSecurity Engine und Beispielplatzhalter. Die vier nativen Connector-Referenzen verlinken hierher, ohne Common-Schlüssel als nicht registrierte Hostdirektiven auszugeben.",
            "",
            "| Material | Ebene | Zweck |",
            MARKDOWN_THREE_COLUMN_SEPARATOR,
            "| [Common-Runtime-Konfiguration](common-connector-configuration.de.md) | Common Runtime | Vollständige aktuelle `key=value`-Parseroptionen. |",
            "| [ModSecurity-Engine-Direktiven](modsecurity-directives.de.md) | ModSecurity Engine | Tatsächlich in Beispielregeldateien verwendete `Sec*`-Direktiven. |",
            "| [Regelbeispiele](rule-examples.de.md) | ModSecurity Engine | On, DetectionOnly, Off sowie P1/P4-Erklärung. |",
            "| [Zentrale Variablenreferenz](../../docs/reference/variables.de.md) | Umgebung/Laufzeit | Repository- und Harness-Variablen. |",
            "",
            "## Umgebungs- und Laufzeitwerte",
            "",
            "`BUILD_ROOT`, `NO_CRS_RUN_ID`, `EVIDENCE_ROOT`, `CACHE_ROOT` und connector-spezifische Materializerwerte gehören zur Laufzeit/CI, nicht in Hostdirektiven. Generierte Dateien müssen außerhalb des Checkouts liegen.",
        ])
    else:
        lines.extend([
            "This central reference separates four layers: host/connector configuration, Common Runtime, ModSecurity Engine, and example placeholders. The four native connector references link here without presenting Common keys as unregistered host directives.",
            "",
            "| Material | Layer | Purpose |",
            MARKDOWN_THREE_COLUMN_SEPARATOR,
            "| [Common Runtime](common-connector-configuration.md) | Common Runtime | Complete current `key=value` parser options. |",
            "| [ModSecurity Engine](modsecurity-directives.md) | ModSecurity Engine | `Sec*` directives actually used by example rule files. |",
            "| [Rule examples](rule-examples.md) | ModSecurity Engine | On, DetectionOnly, Off, plus P1/P4 explanation. |",
            "| [Central variables reference](../../docs/reference/variables.md) | Environment/runtime | Repository and harness variables. |",
            "",
            "## Environment and runtime values",
            "",
            "`BUILD_ROOT`, `NO_CRS_RUN_ID`, `EVIDENCE_ROOT`, `CACHE_ROOT`, and connector-specific materializer inputs belong to runtime/CI, not host directives. Generated files must remain outside the checkout.",
        ])
    return "\n".join(lines).rstrip() + "\n"


def render_rule_examples(german: bool) -> str:
    title = "ModSecurity rule examples" if not german else "ModSecurity-Regelbeispiele"
    comments = (
        "# Enforce an eligible pre-commit deny.",
        "# Match and log without a disruptive action.",
        "# Do not evaluate rules after they are loaded.",
    )
    if german:
        comments = (
            "# Einen zulässigen deny vor dem Commit durchsetzen.",
            "# Ohne disruptive Action treffen und protokollieren.",
            "# Regeln nach dem Laden nicht auswerten.",
        )
    lines = [f"# {title}", "", _language_switch("rule-examples", german), "", "## Rule-engine modes" if not german else "## Regel-Engine-Modi", "", MARKDOWN_APACHE_FENCE, comments[0], "SecRuleEngine On", "", comments[1], "SecRuleEngine DetectionOnly", "", comments[2], "SecRuleEngine Off", "```", ""]
    if german:
        lines.extend([
            "`DetectionOnly` lädt und bewertet Regeln, protokolliert Treffer, führt disruptive Actions aber nicht durch. `Off` deaktiviert die Engine-Regelauswertung; ein Connector-Schalter kann dabei weiterhin aktiv sein. Umgekehrt erreicht `SecRuleEngine On` keinen Verkehr, wenn der Hostconnector abgeschaltet ist.",
            "",
            "## P1–P4-Beispiel",
            "",
            MARKDOWN_APACHE_FENCE,
            "SecRequestBodyAccess On",
            "SecRequestBodyLimit 1048576",
            "SecRequestBodyNoFilesLimit 1048576",
            "SecRequestBodyLimitAction Reject",
            "SecResponseBodyAccess On",
            "SecResponseBodyMimeType text/plain text/html application/json",
            "SecResponseBodyLimit 1048576",
            "SecResponseBodyLimitAction ProcessPartial",
            APACHE_RULE_EXPRESSION,
            APACHE_RULE_ACTIONS,
            "```",
            "",
            "P1 sind Request-Header, P2 der Request-Body, P3 Response-Header und P4 der Response-Body. Die P4-Regel wünscht vor Commit eine 403; nach Commit bleibt der sichtbare Status hostabhängig und darf nicht als garantiert dokumentiert werden.",
        ])
    else:
        lines.extend([
            "`DetectionOnly` loads and evaluates rules and logs matches without applying disruptive actions. `Off` disables engine rule evaluation; a connector switch may still be active. Conversely, `SecRuleEngine On` reaches no traffic when the host connector is disabled.",
            "",
            "## P1–P4 example",
            "",
            MARKDOWN_APACHE_FENCE,
            "SecRequestBodyAccess On",
            "SecRequestBodyLimit 1048576",
            "SecRequestBodyNoFilesLimit 1048576",
            "SecRequestBodyLimitAction Reject",
            "SecResponseBodyAccess On",
            "SecResponseBodyMimeType text/plain text/html application/json",
            "SecResponseBodyLimit 1048576",
            "SecResponseBodyLimitAction ProcessPartial",
            APACHE_RULE_EXPRESSION,
            APACHE_RULE_ACTIONS,
            "```",
            "",
            "P1 is request headers, P2 request body, P3 response headers, and P4 response body. The P4 rule requests a 403 before commit; after commit the visible status remains host-dependent and must not be documented as guaranteed.",
        ])
    return "\n".join(lines).rstrip() + "\n"


def rendered_files(root: Path = ROOT) -> dict[Path, str]:
    options = build_inventory(root)
    outputs: dict[Path, str] = {}
    for connector in CONNECTORS:
        outputs[root / f"examples/{connector}/configuration-reference.md"] = render_connector_reference(options, connector, False)
        outputs[root / f"examples/{connector}/configuration-reference.de.md"] = render_connector_reference(options, connector, True)
    outputs[root / "examples/common/README.md"] = render_common_readme(False)
    outputs[root / "examples/common/README.de.md"] = render_common_readme(True)
    outputs[root / "examples/common/common-connector-configuration.md"] = render_common_configuration(options, False)
    outputs[root / "examples/common/common-connector-configuration.de.md"] = render_common_configuration(options, True)
    outputs[root / "examples/common/modsecurity-directives.md"] = render_engine_directives(options, False)
    outputs[root / "examples/common/modsecurity-directives.de.md"] = render_engine_directives(options, True)
    outputs[root / "examples/common/rule-examples.md"] = render_rule_examples(False)
    outputs[root / "examples/common/rule-examples.de.md"] = render_rule_examples(True)
    outputs[root / "reports/connector-configuration-inventory.json"] = inventory_json(root)
    return outputs


def generated_file_paths(root: Path = ROOT) -> list[Path]:
    return sorted(rendered_files(root))


def write_rendered_files(root: Path = ROOT) -> list[Path]:
    outputs = rendered_files(root)
    changed: list[Path] = []
    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
            changed.append(path)
    return changed
