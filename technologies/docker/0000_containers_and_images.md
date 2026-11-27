# Docker: Containers, Images and Registries

What containers are, the Docker terms, image names, registries, and the commands that run and manage containers.

Pages in this guide, in reading order:

1. Containers, images and registries (this page)
2. [Dockerfiles and layers](0001_dockerfiles_and_layers.md)
3. [Volumes and networks](0002_volumes_and_networks.md)

Background: [Intro to Docker](100_intro_to_docker.md), course notes from *Docker & Kubernetes: The Practical Guide*.

## Container vs virtual machine

| | Virtual machine (VM) | Container |
|---|---|---|
| Runs on | A hypervisor | The host OS kernel, shared with other containers |
| Contains | A full guest OS | The app, its runtime and libraries. No kernel |
| Isolation | Hardware-level | Process-level. Weaker: a kernel bug can affect every container on the host |
| Start time, size | Slow, large | Fast, small |

Containers are **ephemeral**: data written inside one is lost when it is removed. Keep data in a volume. See [volumes and networks](0002_volumes_and_networks.md).

## Terms

| Term | Meaning |
|---|---|
| **Image** | Read-only template: files, environment variables, start command. Built from layers |
| **Container** | A running (or stopped) instance of an image. Gets its own writable layer |
| **Registry** | Server that stores images. `docker pull` downloads, `docker push` uploads |
| **Repository** | One image name in a registry, with many tags (`dotnet/runtime`) |
| **Tag** | Label for one version of an image (`10.0`, `latest`). Tags can move |
| **Digest** | `sha256:...` hash of one exact image. Never moves |
| **Dockerfile** | Text file of instructions that builds an image. See [Dockerfiles and layers](0001_dockerfiles_and_layers.md) |
| **Docker Engine** | The daemon (`dockerd`) that builds and runs containers, plus its API |
| **Docker client** | The `docker` CLI. It sends commands to the daemon |
| **Docker Desktop** | GUI app for Windows, macOS and Linux. Bundles the Engine, CLI, Compose and BuildKit. On Linux, the Engine alone is enough |
| **Docker Compose** | Runs multi-container apps from a YAML file. A separate CLI plugin (`docker compose`) |

Image → container is like class → object.

## Image names

```text
REGISTRY[:PORT]/REPOSITORY[:TAG][@DIGEST]
mcr.microsoft.com/dotnet/samples:aspnetapp
```

| Part | Default if left out |
|---|---|
| Registry | Docker Hub (`docker.io`) |
| Tag | `latest` |

- Repository names must be lowercase. `docker build -t MyApp .` fails.
- A tag like `aspnetapp` or `latest` floats. In November 2026, `samples:aspnetapp` was already a .NET 11 app. Pin a version tag, or a digest, for repeatable builds.

## Registries

| Registry | Notes |
|---|---|
| Docker Hub (`docker.io`) | Default. Public and private images. Official images such as `postgres`, `redis`, `nginx` |
| Microsoft Artifact Registry (`mcr.microsoft.com`) | Microsoft's images, including .NET and SQL Server. Listed on Docker Hub, pulled from MCR |
| GitHub Container Registry (`ghcr.io`) | Works with GitHub Actions |
| Azure Container Registry, Amazon ECR | Private, paid, cloud-integrated |

## Run a container

```bash
docker run -d -p 5600:8080 --name sgdraft-web mcr.microsoft.com/dotnet/samples:aspnetapp
# 09c4c065373a9b77740f0aa7927a9ccecd5652ab9de2b806a0c9b855fbda613c
```

`docker run` pulls the image if it is missing, creates a container, and starts it. It prints the container ID.

| Flag | Meaning |
|---|---|
| `-d`, `--detach` | Run in the background |
| `-p 5600:8080`, `--publish` | Map host port `5600` to container port `8080`. Order: `host:container` |
| `-P` | Publish every `EXPOSE`d port to a random high host port |
| `--name` | Name the container. Without it, Docker picks a random name like `epic_shannon` |
| `--rm` | Remove the container when it exits |
| `-i`, `--interactive` | Keep STDIN open |
| `-t`, `--tty` | Allocate a pseudo-terminal. `-it` together for an interactive shell |
| `-e NAME=value` | Set an environment variable |
| `--entrypoint sh` | Replace the image's start command |
| Anything after the image name | Arguments for the container's command |

```bash
docker ps
# CONTAINER ID   IMAGE                                        COMMAND                  CREATED         STATUS         PORTS                                         NAMES
# 09c4c065373a   mcr.microsoft.com/dotnet/samples:aspnetapp   "./AspNetCoreRazorApp"   3 seconds ago   Up 3 seconds   0.0.0.0:5600->8080/tcp, [::]:5600->8080/tcp   sgdraft-web

curl -s -o /dev/null -w '%{http_code}\n' http://localhost:5600/
# 200
```

### Port mapping goes to the port the app listens on

`-p` only forwards. If nothing listens on the container port, the connection fails. This image listens on `8080`:

```bash
docker run -d -p 5601:80 --name sgdraft-wrongport mcr.microsoft.com/dotnet/samples:aspnetapp
curl -sS http://localhost:5601/
# curl: (56) Recv failure: Connection reset by peer
```

Fix the mapping (`-p 5601:8080`), or make the app listen on `80` (`-e ASPNETCORE_HTTP_PORTS=80` worked). Why .NET uses 8080: [Containerizing .NET apps](../../computers/languages/c_sharp/tooling/0022_containerizing_dotnet_apps.md).

### Common errors

```text
docker: Error response from daemon: Conflict. The container name "/sgdraft-web" is already in use by container "09c4c065...". You have to remove (or rename) that container to be able to reuse that name.

docker: Error response from daemon: failed to set up container networking: ... Bind for 0.0.0.0:5600 failed: port is already allocated
```

## Lifecycle commands

| Command | Does |
|---|---|
| `docker pull IMAGE` | Download an image |
| `docker images` (= `docker image ls`) | List local images |
| `docker create --name x IMAGE` | Create a container without starting it (status `Created`) |
| `docker start x` | Start a stopped container. `-ai`: attach output and input |
| `docker run ... IMAGE` | `pull` (if needed) + `create` + `start` |
| `docker ps` / `docker ps -a` | Running containers / all containers |
| `docker stop x` | Send `SIGTERM`, then `SIGKILL` after a timeout |
| `docker restart x` | Stop, then start |
| `docker logs x` | Show the container's stdout and stderr. `-f` to follow |
| `docker exec x CMD` | Run a command in a **running** container. `-it` for a shell |
| `docker rm x` | Remove a stopped container. `-f` stops it first |
| `docker rmi IMAGE` | Remove an image |
| `docker inspect x` | Full JSON: config, mounts, networks |
| `CMD --help` | Help for any command, e.g. `docker run --help` |

- `docker start` vs `docker run`: `start` reuses an existing container. `run` always makes a new one.
- `docker exec` needs the program to exist in the image. This image is Alpine, which has `sh` but no `bash`:

```text
$ docker exec sgdraft-web bash
OCI runtime exec failed: exec failed: unable to start container process: exec: "bash": executable file not found in $PATH
```

- An image used by any container, even a stopped one, cannot be removed:

```text
Error response from daemon: conflict: unable to remove repository reference "sgdraft-cmdonly" (must force) - container 1c211cdd5869 is using its referenced image c1566a0a8eb3
```

Docker 29 changed the `docker images` table:

```text
IMAGE                                        ID             DISK USAGE   CONTENT SIZE   EXTRA
mcr.microsoft.com/dotnet/samples:aspnetapp   59254e7961e7        136MB             0B
```

## Questions

> [!question]
> What makes a container lighter than a VM, and what does that cost?

> [!answer]-
> It shares the host OS kernel instead of running a full guest OS on a hypervisor. The cost is weaker isolation: a kernel vulnerability can affect every container on the host.

> [!question]
> Registry, image, container: how do they relate?

> [!answer]-
> A registry stores images. You pull an image from it. A container is a running or stopped instance of an image.

> [!question]
> `docker start` vs `docker run`?

> [!answer]-
> `start` starts an existing, stopped container. `run` pulls the image if needed, creates a new container and starts it.

> [!question]
> `docker run -p 8000:80 IMAGE` starts fine, but `curl localhost:8000` gives "Connection reset by peer". Why?

> [!answer]-
> Nothing listens on port 80 inside the container. `-p` maps `host:container`, so the container side must be the port the app listens on (8080 for .NET 8+ images).

> [!question]
> What do `--rm` and `-it` do?

> [!answer]-
> `--rm` removes the container when it exits. `-i` keeps STDIN open and `-t` allocates a terminal, so together they give an interactive session.

> [!question]
> Why pin `dotnet/runtime:10.0` or a digest instead of `latest`?

> [!answer]-
> Tags like `latest` move. A version tag limits what can change; a digest names one exact image.

## Sources

- [Docker CLI reference](https://docs.docker.com/reference/cli/docker/) (`run`, `ps`, `exec`, `start`, `rm`, `rmi`)
- [Dockerfile reference: EXPOSE](https://docs.docker.com/reference/dockerfile/#expose) (`EXPOSE` does not publish; `-P`)
- [Containerize an app with Docker (.NET)](https://learn.microsoft.com/en-us/dotnet/core/docker/build-container) (`create`, `start`, `run --rm -it`, `--entrypoint`)
- [Breaking change: default ASP.NET Core port changed from 80 to 8080](https://learn.microsoft.com/en-us/dotnet/core/compatibility/containers/8.0/aspnet-port) (same `curl: (56)` failure)
- [Containerize a .NET app reference: image naming](https://learn.microsoft.com/en-us/dotnet/core/containers/publish-configuration#container-image-naming-configuration) (`REGISTRY[:PORT]/REPOSITORY[:TAG]`, lowercase rule)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 15: containers vs VMs pp. 556–558; Docker, Kubernetes, Aspire pp. 558–559; registries pp. 560–561; terms p. 562; tools p. 563; CLI commands pp. 563–564; ports pp. 566–567; interactive mode p. 567; environment variables p. 568; running the sample image pp. 570–574.
- Run with Docker Engine 29.1.3 on Linux x64. All output above is real.
