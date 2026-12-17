# Run the CLI in a container

The current CLI runs commands with the permissions you give it. A container can limit the files it sees.
It doesn't make a writable mount read-only or keep secrets out of command output. For untrusted work, use
a disposable VM and a copy of the inputs.

## Build an OCI image

Save this `Containerfile` in an empty build directory. The source URL is this fork, not a package registry.

```Containerfile
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends bash git ca-certificates
RUN pip install --no-cache-dir git+https://github.com/agent-frontier/otto.git
WORKDIR /work
ENV HOME=/tmp/otto-user
ENTRYPOINT ["otto"]
```

Build with rootless Podman and verify the command without network access:

```sh
podman build -t localhost/otto .
podman run --rm --network=none --userns=keep-id localhost/otto --version
```

## Choose the project explicitly

Set `PROJECT` to the absolute path of a **disposable copy**, not the folder containing the Containerfile.
Review it first. A writable mount lets commands edit its files, including any Git metadata.

```sh
test -d "${PROJECT:?Set PROJECT to a disposable project directory}" &&
podman run --rm -it --userns=keep-id -v "$PROJECT:/work:Z" localhost/otto
```

An interactive model session needs network access and a supported sign-in. The container's account data is
temporary. Never mount your real home, credential store, SSH agent or container engine socket. Work inside
the container can use anything you pass in. Review the output before copying it back.

This runs the **whole** CLI in a container. [Otto's proposed worker spaces](wiggum.md) are different: the
model connection stays outside and only a worker's approved inputs and outputs cross the boundary.
