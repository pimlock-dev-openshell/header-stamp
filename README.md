# Header stamp

Example supervisor middleware that adds configured headers, and optionally the sandbox name, to every HTTP request its policy covers. It runs before OpenShell adds credentials and never sees request bodies.

This is an **Example** extension in the [community index](https://github.com/pimlock-dev-openshell/community#extensions). It shows how to write a small middleware in Python. Base your own extension on it, but don't run it as is: it gets no support and no security fixes.

## Configuration

Attach it in a policy as [deploy/policy.yaml](deploy/policy.yaml) shows. Its `config` block takes:

| Field | Meaning |
| --- | --- |
| `headers` | Header names and values to write. Each replaces any values the request already has. |
| `sandbox_header` | Header that carries the name of the sandbox that sent the request. |

Header names must be lowercase HTTP tokens. Set `headers`, `sandbox_header`, or both. OpenShell rejects a policy whose configuration fails these rules.

## Running it

For OpenShell 0.1.x:

```shell
docker run -d -p 50051:50051 ghcr.io/pimlock-dev-openshell/header-stamp:0.1
```

Add [deploy/registration.toml](deploy/registration.toml) to the gateway configuration with `grpc_endpoint` set to the service address, and restart the gateway.

## Development

```shell
make check
../workflows/actions/compat/compat.sh   # needs Docker and a clone of the workflows repository
```

`middleware.py` holds the logic. `server.py` comes unchanged from [extension-template](https://github.com/pimlock-dev-openshell/extension-template).
