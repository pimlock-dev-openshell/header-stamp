# Extension template

Template for a new OpenShell extension repository. It holds a working Python supervisor middleware that adds the header `x-extension-template: hello` to every request its policy covers, so a repository created from it passes CI from its first commit.

## Starting a new extension

1. Create the repository from this template in the organization. Use the extension's name as the repository name.
2. Replace `extension-template` with the extension's name in `extension.toml`, `pyproject.toml`, `middleware.py`, `deploy/`, and `test/`.
3. Set `.github/CODEOWNERS` to the extension's maintainers team, such as `* @pimlock-dev-openshell/<name>-maintainers`.
4. Change `middleware.py`, its tests, and `test/compat.sh`.
5. Ask the sponsor to add the extension to the [community index](https://github.com/pimlock-dev-openshell/community).

The template is Python. A Rust extension follows the same [repository contract](https://github.com/pimlock-dev-openshell/workflows#extension-repository-contract); [content-guard](https://github.com/pimlock-dev-openshell/content-guard) is one.

## Layout

| Path | Purpose |
| --- | --- |
| `middleware.py` | What the extension does to each request. Change this file. |
| `server.py` | The gRPC service, the `Describe` handshake, and the HTTP hook stream. |
| `protos.py` | Loads the stubs that `make protos` generates from `proto/` into `gen/`. |
| `extension.toml` | Metadata the shared workflows read. |
| `.openshell-version` | The OpenShell release the extension builds and tests against. |
| `proto/` | Protos copied from that release. Don't edit them. |
| `deploy/` | The gateway registration and a sample policy. |
| `test/compat.sh` | Checks that run against a released gateway in CI. |

## Development

```shell
make check    # lint and unit tests
```

Clone [workflows](https://github.com/pimlock-dev-openshell/workflows) next to this repository to run the compatibility check, which needs Docker:

```shell
../workflows/actions/compat/compat.sh
```

## Releasing

Run the **Release** workflow from the Actions tab. It releases `vX.Y.N`, where `X.Y` is the minor line of `.openshell-version`, and pushes the image to `ghcr.io/pimlock-dev-openshell/<name>:X.Y.N` and `:X.Y`.

## Running it

Run the image, add `deploy/registration.toml` to the gateway configuration with `grpc_endpoint` set to the service address, restart the gateway, and attach the service in a sandbox policy as `deploy/policy.yaml` shows.
