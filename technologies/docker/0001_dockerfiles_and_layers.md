# Docker: Dockerfiles, Layers and Multi-Stage Builds

Writing a Dockerfile, how `ENTRYPOINT` and `CMD` combine, how layers and the build cache work, and multi-stage builds.

## Instructions

A Dockerfile is a list of `INSTRUCTION arguments` lines. `#` starts a comment.

| Instruction | Does | Example |
|---|---|---|
| `FROM` | Base image. Starts a stage. Must come first (only `ARG`, comments and parser directives may precede it) | `FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build` |
| `WORKDIR` | Set (and create) the working directory for later instructions and at run time | `WORKDIR /app` |
| `COPY` | Copy files from the build context, or from another stage with `--from` | `COPY . ./` |
| `ADD` | Like `COPY`, plus remote URLs, Git repos, and auto-extraction of local tar files | `ADD app.tar.gz /app` |
| `RUN` | Run a command at **build** time. Its file changes become a layer | `RUN dotnet restore` |
| `ENV` | Set an environment variable for later steps and for the container | `ENV DOTNET_EnableDiagnostics=0` |
| `ARG` | Build-time variable, set with `docker build --build-arg` | `ARG VERSION=1.0` |
| `EXPOSE` | Document a listening port. Does **not** publish it | `EXPOSE 8080` |
| `USER` | User (or UID) for later `RUN` steps and for the container | `USER app` |
| `ENTRYPOINT` | The program the container runs | `ENTRYPOINT ["dotnet", "App.dll"]` |
| `CMD` | Default arguments for `ENTRYPOINT`, or the default command if there is no `ENTRYPOINT`. Only one counts: the last | `CMD ["--help"]` |
| `LABEL` | Metadata key/value | `LABEL org.opencontainers.image.version=1.0` |
| `VOLUME` | Mark a path as a mount point. The host directory is chosen at run time, not here | `VOLUME /var/lib/postgresql/data` |

**Exec form** `["prog", "arg"]` runs the program directly as PID 1. **Shell form** `prog arg` runs it under `/bin/sh -c`. Then the program is not PID 1 and does not receive signals such as `SIGTERM` from `docker stop`. Use exec form for `ENTRYPOINT` and `CMD`.

## `ENTRYPOINT` vs `CMD`

```dockerfile
FROM mcr.microsoft.com/dotnet/runtime:10.0-alpine
ENTRYPOINT ["echo", "entrypoint:"]
CMD ["default", "args"]
```

```bash
docker run --rm sgdraft-cmd                     # entrypoint: default args
docker run --rm sgdraft-cmd my args             # entrypoint: my args
docker run --rm --entrypoint ls sgdraft-cmd /usr/share/dotnet
# LICENSE.txt
# ThirdPartyNotices.txt
# dotnet
# host
# shared
```

With only `CMD ["echo", "cmd only"]`, the run arguments replace the whole command:

```bash
docker run --rm sgdraft-cmdonly                 # cmd only
docker run --rm sgdraft-cmdonly echo replaced   # replaced
```

| Image has | `docker run IMAGE a b` runs |
|---|---|
| `ENTRYPOINT` + `CMD` | `ENTRYPOINT a b`: arguments replace `CMD` |
| `CMD` only | `a b`: arguments replace the command |
| Either, plus `--entrypoint x` | `x a b` |

## Multi-stage build

Build with the big SDK image, ship on a small runtime image. Only what you `COPY --from` reaches the final image.

```dockerfile
# Stage 1: build with the SDK image.
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY *.csproj ./
RUN dotnet restore
COPY . ./
RUN dotnet publish -c Release -o /out --no-restore

# Stage 2: run on the smaller runtime image.
FROM mcr.microsoft.com/dotnet/runtime:10.0
WORKDIR /app
COPY --from=build /out .
ENTRYPOINT ["dotnet", "AboutMyEnvironment.dll"]
```

`.dockerignore` (same folder) keeps host build output out of the **build context**:

```text
bin/
obj/
```

```bash
docker build -t sgdraft-aboutmyenv .     # . is the build context; -f picks another Dockerfile
docker run --rm sgdraft-aboutmyenv hello world
# User:         root
# Host:         ff94d65fc99a
# OS:           Ubuntu 24.04.5 LTS
# Runtime:      .NET 10.0.15
# In container: True
# Args:         hello world
```

| | Size |
|---|---|
| `dotnet/sdk:10.0` (build stage) | 881 MB |
| `dotnet/runtime:10.0` (final base) | 203 MB |
| `sgdraft-aboutmyenv` (final image) | 203 MB |

The SDK never reaches the final image. The .NET details (which base image, chiseled images, `dotnet publish` without a Dockerfile) are in [Containerizing .NET apps](../../computers/languages/c_sharp/tooling/0022_containerizing_dotnet_apps.md).

## Layers

Each `RUN`, `COPY` and `ADD` adds a filesystem layer. Other instructions only change metadata (0 B). Layers are read-only and shared between images that use the same base. A container adds one writable layer on top.

Output trimmed; `<-` notes added:

```text
$ docker history sgdraft-aboutmyenv --format 'table {{.CreatedBy}}\t{{.Size}}'
CREATED BY                                      SIZE
/bin/sh -c #(nop)  ENTRYPOINT ["dotnet" "Abo…   0B
/bin/sh -c #(nop) COPY dir:edcc4c5f3f059d997…   95.5kB     <- our app
/bin/sh -c #(nop) WORKDIR /app                  0B
RUN /bin/sh -c ln -s /usr/share/dotnet/dotne…   24B        <- from here down: dotnet/runtime:10.0
COPY /dotnet /usr/share/dotnet # buildkit       82.8MB     <- the .NET runtime
ENV DOTNET_VERSION=10.0.15                      0B
RUN /bin/sh -c groupadd         --gid=$APP_U…   9.64kB
RUN /bin/sh -c apt-get update     && apt-get…   42MB
ENV APP_UID=1654 ASPNETCORE_HTTP_PORTS=8080 …   0B
/bin/sh -c #(nop)  CMD ["/bin/bash"]            0B         <- from here down: ubuntu
/bin/sh -c #(nop) ADD file:99999b0090aa60eb3…   78.2MB
```

### Build cache

Docker reuses a cached layer while the instruction and its inputs are unchanged. After the first changed step, every later step re-runs. After editing only `Program.cs` (trimmed):

```text
Step 3/11 : COPY *.csproj ./
 ---> Using cache
Step 4/11 : RUN dotnet restore
 ---> Using cache                              <- packages not restored again
Step 5/11 : COPY . ./                          <- Program.cs changed: cache miss
Step 6/11 : RUN dotnet publish -c Release -o /out --no-restore
 ---> Running in 82cb442ebb57
```

That is why the Dockerfile copies `*.csproj` and restores **before** copying the source. With a single `COPY . ./` first, any source edit re-runs `dotnet restore`.

| `.dockerignore` | Build context sent to the daemon |
|---|---|
| Missing (host had `bin/` and `obj/`) | 705.5 kB |
| `bin/`, `obj/` | 7.168 kB |

### Legacy builder vs BuildKit

The step-by-step output above is from Docker's **legacy builder**. Without the `buildx` plugin, `docker build` prints:

```text
DEPRECATED: The legacy builder is deprecated and will be removed in a future release.
            Install the buildx component to build images with BuildKit:
            https://docs.docker.com/go/buildx/
```

Docker Desktop includes BuildKit. Its output looks different (`=> [build 4/6] RUN dotnet restore`, `CACHED`), but layers and caching work the same way.

## Questions

> [!question]
> How do you specify the base image in a Dockerfile?

> [!answer]-
> With `FROM image:tag`. It must be the first instruction; only `ARG`, comments and parser directives may come before it. Each `FROM` starts a new stage.

> [!question]
> An image has `ENTRYPOINT ["dotnet", "App.dll"]` and `CMD ["--help"]`. What runs for `docker run IMAGE 5`?

> [!answer]-
> `dotnet App.dll 5`. Run arguments replace `CMD`, and are appended to `ENTRYPOINT`.

> [!question]
> Why use exec form (`["prog", "arg"]`) for `ENTRYPOINT`?

> [!answer]-
> Shell form runs the program under `/bin/sh -c`, so it is not PID 1 and does not receive signals like `SIGTERM` from `docker stop`.

> [!question]
> Does `EXPOSE 8080` make the app reachable from the host?

> [!answer]-
> No. It only documents the port. Publish it with `docker run -p host:8080`, or `-P` for all exposed ports.

> [!question]
> Why copy `*.csproj` and run `dotnet restore` before `COPY . ./`?

> [!answer]-
> Build cache. Layers are reused until the first changed step. Source edits then invalidate only the later `COPY` and `publish` steps; the restore layer stays cached.

> [!question]
> What is the point of a multi-stage build?

> [!answer]-
> Build with a large image (the SDK), then copy only the published output into a small runtime image. The SDK and build files are not in the final image: here 203 MB instead of 881 MB+.

## Sources

- [Dockerfile reference](https://docs.docker.com/reference/dockerfile/) (`FROM` first, `ARG` before `FROM`, one `CMD`, `EXPOSE` does not publish, `ADD` vs `COPY`, exec vs shell form and signals, `ENTRYPOINT`/`CMD` interaction, `USER`, `VOLUME`)
- [Multi-stage builds](https://docs.docker.com/build/building/multi-stage/)
- [Containerize an app with Docker (.NET)](https://learn.microsoft.com/en-us/dotnet/core/docker/build-container) (Microsoft's version of this Dockerfile, `ENTRYPOINT` options)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 15: Dockerfile instructions p. 565; example Dockerfile and multi-stage pp. 574–575; image hierarchy and layers pp. 575–578; building and running the console app pp. 581–585.
- Run with Docker Engine 29.1.3 (legacy builder, no buildx) on Linux x64. Build output, `docker history`, sizes and context sizes are real. The build stage used a local `sdk:10.0` image (SDK 10.0.101).
