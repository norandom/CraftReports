# Public Project and Private Template Packs

## Confirmed Direction and Status

CraftReport is intended as a public project, while some templates remain private. The shared engine must work with public examples and separately supplied private packs through the same documented contracts. Public source availability does not make a deployment, its loaded packs, data, or generated reports public.

This document captures scope and proposed packaging/loading behavior. It does not publish a repository, select a software license, implement access control, or classify existing files as approved release material.

## Separation of Content

| Area | Public project material | Private or deployment-specific material |
| --- | --- | --- |
| Engine | Python core, adapters, contracts and API documentation. | No required private engine fork. |
| Templates | Public examples with redistributable content and synthetic fixtures. | Separately supplied layouts, letter/assessment templates, branding and organization-specific content. |
| Themes and policies | Public schemas and intentionally public example profiles/rules. | Private assets/profiles and organization-specific reporting rules where applicable. |
| Configuration | Documented keys and sanitized example configuration. | Local source locations, credentials and instance-specific settings. |
| Runtime | Public descriptions of artifact/evidence formats. | Inputs, snapshots, generated outputs, logs, manifests and database/volume contents according to deployment policy. |

The core must be developable, buildable and testable without access to private packs. Public CI and examples must not depend on private data or templates.

## Template Pack Contract Topics

Proposed template sources can include bundled public examples and configured external directories or separately maintained private repositories. The initial simple deployment option is an external directory mounted at runtime; a private-repository synchronization service is not required by this direction.

Each loaded pack should have a namespace/identifier, version, compatible schema/core range, declared dependencies/assets and supplied publication/license metadata. Public and private content use the same validation path. Source-specific locations and visibility stay in deployment/registry policy, rather than changing portfolio methods or app adapters.

- Resolve templates by qualified identifiers and versions, not arbitrary caller-supplied file paths.
- Report missing/incompatible packs or assets clearly; do not silently substitute a different template.
- Detect duplicate identifiers/conflicting overrides. Any precedence rule must be explicit in configuration.
- Keep templates declarative. A private pack is not implicit permission to execute arbitrary embedded Python or shell commands.
- Keep template source visibility distinct from authorization to create or distribute a rendered output. Exporting a report does not automatically publish the underlying template.
- Keep private pack contents out of public catalogs, examples, default logs and unauthenticated API responses. Exact runtime authorization and sharing policy remain requirements/design decisions.

## Repository and Build Boundary

Suggested public layout:

```text
src/craftreport/        Public engine and integration code
examples/templates/    Intentionally public templates
examples/themes/       Public example presentation packs
examples/reports/      Public declarative definitions
tests/fixtures/        Synthetic or redistributable fixtures
deploy/                Generic deployment files
docs/                  Public contracts and operator guidance
```

Private packs should live outside the public checkout and Docker build context. Include only intended public examples in the wheel/source distribution and container image. `.gitignore` and `.dockerignore` exclusions can provide additional accidental-inclusion protection, but are not runtime authorization or protection for already tracked/published material.

Docker's build context controls files available to the image build; `.dockerignore` excludes matching context entries. Treat private content as runtime input rather than copying it into public image layers. [Docker build context](https://docs.docker.com/build/concepts/context/#dockerignore-files).

## Compose Runtime Loading

Proposed deployment pattern:

1. Build the core image from public code and public examples.
2. Configure an external private template-pack root in local deployment configuration.
3. Mount that root read-only into the core service and validate/load selected packs at runtime.
4. Persist data/output/evidence separately from the mounted template source.

Read-only bind mounts are supported by Docker; they limit container writes to the mounted source. They do not make its contents invisible to the authorized service or its operator. [Docker bind mounts](https://docs.docker.com/engine/storage/bind-mounts/#use-a-read-only-bind-mount).

Exact mount paths, configuration keys, template distribution/version updates and authorization model remain design decisions. Do not hardcode personal template paths or embed credentials into the public Compose example.

## Verification Topics

- Public checkout builds and its tests execute with no private pack available.
- Public package/image contents contain only the intended public assets.
- A configured private fixture pack validates and renders without changes to the shared engine.
- Missing/incompatible private packs and duplicate IDs produce bounded, useful diagnostics.
- Private pack bodies/assets are not included in public catalogs, sanitized logs or examples.
- A report manifest records the required pack/version identity for reproducibility under the deployment's visibility policy.

These are future acceptance topics, not implemented tests or a release audit. Public-project license and the rights/publication policy for each redistributed pack remain explicit open decisions.
