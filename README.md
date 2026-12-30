# ModSecurity Native Test Framework

**Language:** English | [Deutsch](README.de.md)

This independent maintenance line provides cases, runners, normalizers and
reports for the four native **C/C++ connectors**: Apache, NGINX, HAProxy HTX and
patched lighttpd. Connector product code stays in the
[native connector repository](https://github.com/Easton97-Jens/ModSecurity-native-c-cpp).
The Framework contains test and tooling languages including Python and C/C++;
there are no tracked Rust/Cargo files in the imported native source tree.

It starts from the public [original Framework master](https://github.com/Easton97-Jens/ModSecurity-test-Framework/commit/24a03c0ab1c7810ddeb93ff5536490212698f5c9).
The original public history, license and attribution are preserved. Its Rust
branches and existing Sonar project remain in that original repository. This
repository uses `master` and its own [Sonar project](https://sonarcloud.io/project/overview?id=Easton97-Jens_ModSecurity-native-test-framework).

Automatic Analysis performs the Sonar analysis. The workflow compiles all 48
native Framework sources as build evidence, then verifies the official Sonar
GitHub App's Quality Gate for the exact commit, project and PR or master branch.
The gate uses the existing GitHub workflow token with read-only checks access
and runs inline in the workflow YAML. The compilation database serves as build
evidence; Automatic Analysis uses its own configuration and ignores
`sonar-project.properties`. See [Sonar's method documentation](https://docs.sonarsource.com/sonarqube-cloud/analyzing-source-code/automatic-analysis).

Repository and CI identity migration is being validated. The imported source
commit does not establish a successful new-repository CI or runtime qualification.
MRTS remains a separate, unchanged submodule. Parent adoption uses the official
submodule-updater process after the Framework revision is verified.

The inherited CPython and common-version publishing jobs remain restricted to
the original repository. They are inactive here until an independently reviewed
native maintenance setup and its repository access are configured.

## Start here

- [Framework documentation](docs/README.md)
- [Architecture](docs/architecture.md)
- [Catalog and cases](docs/catalog-and-cases.md)
- [Framework contract API](docs/framework-contract-api.md)
- [Testing and evidence](docs/testing-and-evidence.md)
- [Connector integration](docs/connector-integration.md)
- [Development](docs/development.md)
- [Change traceability](docs/change-traceability.md)
- [Variables and placeholders](docs/reference/variables.md)
- [Glossary](docs/reference/glossary.md)

The generated [coverage summary](TEST-COVERAGE-SUMMARY.md) is a deliberate
Framework-root exception: connector and Framework checks consume it, and its
generator is the only supported writer.

## Quick validation

```sh
make setup-dev
make quick-check
make check-documentation
```

Use explicit `FRAMEWORK_ROOT`, `CONNECTOR_ROOT`, `BUILD_ROOT`, `SOURCE_ROOT`,
`TMP_ROOT`, `LOG_ROOT`, and `EVIDENCE_ROOT` values outside Git when a command
crosses repository or runtime boundaries. The reference documentation defines
their format, defaults, and safety rules.

## Scope boundary

Connector repositories own host adapters, configuration, harnesses, capability
manifests, runtime artifacts, and promotion decisions. The Framework can select
and report cases, but it does not infer host support from a starter check,
generated report, or exit code.

## License

Project-owned material is licensed under the [Apache License, Version 2.0](LICENSE).
Third-party material is subject to its applicable license terms.
