# Containerizing .NET Apps

Microsoft's .NET container images, chiseled images, what the images set up for you, and building an image with a Dockerfile or with `dotnet publish` alone.

Docker basics (images, `run`, ports, Dockerfile syntax, layers) are in the Docker guide: [containers and images](../../../../technologies/docker/0000_containers_and_images.md), [Dockerfiles and layers](../../../../technologies/docker/0001_dockerfiles_and_layers.md). Publish modes (framework-dependent, self-contained, AOT) are in [Publishing and native AOT](0000_publishing_and_aot.md).

## Image repositories

All on `mcr.microsoft.com/dotnet/`. Sizes: `10.0` tags on Linux x64, November 2026.

| Image | Contains | Use for | Size |
|---|---|---|---|
| `sdk` | SDK, runtime, ASP.NET Core | Building (first stage) | 881 MB (10.0.101) |
| `aspnet` | .NET runtime + ASP.NET Core | Running web apps | 230 MB |
| `runtime` | .NET runtime | Running console apps | 203 MB |
| `runtime-deps` | Only the native libraries .NET needs | Self-contained and native AOT apps | 14.2 MB (`-noble-chiseled`) |
| `samples` | Demo apps, e.g. `samples:aspnetapp` | Trying Docker out | 136 MB |

## Tags and variants

```text
mcr.microsoft.com/dotnet/runtime:10.0-noble-chiseled-extra
                                 │    │     │        └ feature: -extra, -aot
                                 │    │     └ variant: -chiseled, -distroless
                                 │    └ OS: noble (Ubuntu 24.04), alpine, azurelinux...
                                 └ .NET version
```

| Tag | OS | `runtime` size |
|---|---|---|
| `10.0` | Ubuntu 24.04 (Noble). Since .NET 10 the default tags are Ubuntu, and no Debian images ship | 203 MB |
| `10.0-alpine` | Alpine | 94 MB |
| `10.0-noble-chiseled` | Ubuntu chiseled | 96.9 MB |
| `10.0-noble-chiseled-extra` | Chiseled + ICU and tzdata | 135 MB (as an app image) |

Alpine and chiseled images have no ICU or tzdata. They set `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=true`, so they suit apps built with:

```xml
<InvariantGlobalization>true</InvariantGlobalization>
```

Apps that need cultures or time zones use `-extra`. There are no `sdk` images for chiseled or distroless.

## Chiseled images

Ubuntu images cut down to what .NET needs:

- No shell, no package manager. Fewer packages means fewer CVEs (published vulnerabilities, IDs like `CVE-2025-12345`) to patch.
- Run as the non-root user `app` (UID 1654) by default.
- About 106 MB smaller than `runtime:10.0` here (96.9 vs 203 MB).

```bash
docker run --rm sgdraft-aboutmyenv:chiseled | head -1   # User:         app
docker run --rm --entrypoint sh sgdraft-aboutmyenv:chiseled
# docker: Error response from daemon: ... exec: "sh": executable file not found in $PATH
```

No shell also means no `docker exec -it ... sh` for debugging.

## What the images set for you

```text
$ docker image inspect mcr.microsoft.com/dotnet/runtime:10.0 --format '{{.Config.User}} | {{range .Config.Env}}{{.}} {{end}}'
 | PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin APP_UID=1654 ASPNETCORE_HTTP_PORTS=8080 DOTNET_RUNNING_IN_CONTAINER=true DOTNET_VERSION=10.0.15
```

| Setting | Effect |
|---|---|
| `ASPNETCORE_HTTP_PORTS=8080` | ASP.NET Core listens on **8080**, not 80 (.NET 8+). So `-p 5600:8080`, not `:80`, or override it: `-e ASPNETCORE_HTTP_PORTS=80`. Port 80 needs privileges; 8080 lets the app run as non-root |
| `APP_UID=1654` | The `app` user exists in every image. Only chiseled images switch to it by default; `runtime:10.0` runs as `root` (`User` is empty above) |
| `DOTNET_RUNNING_IN_CONTAINER=true` | Your code can check it: `Environment.GetEnvironmentVariable("DOTNET_RUNNING_IN_CONTAINER") is not null` |

Run a regular image as non-root by adding `USER $APP_UID` before `ENTRYPOINT`. That changed the app's `User:` line from `root` to `app`.

## With a Dockerfile

The multi-stage Dockerfile, `.dockerignore` and cache order are in [Dockerfiles and layers](../../../../technologies/docker/0001_dockerfiles_and_layers.md#multi-stage-build). .NET choices in it:

| Choice | Options |
|---|---|
| Final base image | `runtime` (console), `aspnet` (web), `runtime-deps` (self-contained or AOT). Same major version as the `TargetFramework` |
| Start command | `ENTRYPOINT ["dotnet", "App.dll"]`, or the apphost `ENTRYPOINT ["./App"]`. Both worked |
| User | Add `USER $APP_UID`, or use a chiseled base |

Visual Studio's "Enable container support" option generates a Dockerfile for a new project (book p. 585; not checked here).

## Without a Dockerfile: `dotnet publish /t:PublishContainer`

The SDK builds the image itself. It needs no Dockerfile and no Docker for the build. By default it loads the result into the local Docker (or Podman).

```text
$ dotnet publish -t:PublishContainer -p:ContainerRepository=sgdraft-sdkpub -p:ContainerImageTags=v1
  AboutMyEnvironment -> .../bin/Release/net10.0/publish/
  Building image 'sgdraft-sdkpub' with tags 'v1' on top of base image 'mcr.microsoft.com/dotnet/runtime:10.0'.
  Pushed image 'sgdraft-sdkpub:v1' to local registry via 'docker'.
```

`-t:` and `/t:` are the same switch. The image runs as UID 1654 (non-root), with `ENTRYPOINT ["dotnet", "/app/AboutMyEnvironment.dll"]` and working directory `/app/`.

Base image the SDK picks:

| Project | Base image |
|---|---|
| Console app | `runtime:<TFM version>` |
| ASP.NET Core (`Sdk.Web`) | `aspnet:<TFM version>`. `dotnet new web` gave `aspnet:10.0`, port 8080 exposed |
| Self-contained or native AOT | `runtime-deps` |
| `ContainerFamily=noble-chiseled` | `runtime:10.0-noble-chiseled-extra` without `InvariantGlobalization`, `runtime:10.0-noble-chiseled` with it |

Properties, as `-p:Name=Value` or in the `.csproj`:

| Property | Default | Sets |
|---|---|---|
| `ContainerRepository` | `AssemblyName` | Image name (lowercase) |
| `ContainerImageTag` / `ContainerImageTags` | `latest` (.NET 8+) | One tag / `;`-separated tags |
| `ContainerFamily` | (none) | Variant appended to the tag: `alpine`, `noble-chiseled` |
| `ContainerBaseImage` | inferred, as above | Full base image name. `ContainerFamily` is ignored when set |
| `ContainerRegistry` | local Docker/Podman | Push to a registry instead, e.g. `ghcr.io` |
| `ContainerArchiveOutputPath` | (none) | Write a `.tar.gz` instead of loading it |
| `ContainerUser` | `app` (UID) | `root` to run as root |
| `ContainerPort` (item) | from `ASPNETCORE_HTTP_PORTS` etc. | Exposed ports |
| `ContainerLabel`, `ContainerEnvironmentVariable` (items) | | Labels, environment variables |

The book's CI example uses these:

```bash
dotnet publish $PROJECT_PATH --os linux --arch arm64 /t:PublishContainer /p:ContainerImageTags=$CI_JOB_DATE -c Release
```

`--os linux --arch arm64` sets the RID `linux-arm64`, so the image is for 64-bit Arm Linux.

Limit: there is no `RUN`. To install OS packages, make a custom base image and point `ContainerBaseImage` at it, or use a Dockerfile.

## Questions

> [!question]
> Which base image for a console app, a web app, and a native AOT app?

> [!answer]-
> `runtime`, `aspnet`, and `runtime-deps`. Build in `sdk`.

> [!question]
> What OS is behind `mcr.microsoft.com/dotnet/runtime:10.0`?

> [!answer]-
> Ubuntu 24.04 (Noble). Since .NET 10 the default tags use Ubuntu, and Debian images are not shipped.

> [!question]
> Name three ways chiseled images differ from the regular Ubuntu images.

> [!answer]-
> No shell, no package manager, and they run as the non-root `app` user. They are also smaller (96.9 vs 203 MB for `runtime`) and have fewer CVEs.

> [!question]
> An app formats dates for `fr-FR`. Why might it misbehave on `10.0-noble-chiseled`, and what fixes it?

> [!answer]-
> Chiseled (and Alpine) images have no ICU or tzdata and set invariant globalization mode. Use the `-extra` variant.

> [!question]
> A .NET 10 web container is run with `-p 8000:80`. Why does it not answer, and what are two fixes?

> [!answer]-
> .NET 8+ images set `ASPNETCORE_HTTP_PORTS=8080`, so the app listens on 8080. Map `-p 8000:8080`, or set `-e ASPNETCORE_HTTP_PORTS=80`.

> [!question]
> Does `mcr.microsoft.com/dotnet/runtime:10.0` run your app as root?

> [!answer]-
> Yes, by default. The `app` user (`APP_UID=1654`) exists, but you must add `USER $APP_UID`. Chiseled images and SDK-built images (`PublishContainer`) use the non-root user by default.

> [!question]
> What does `dotnet publish -t:PublishContainer` need, and what can't it do?

> [!answer]-
> No Dockerfile, and no Docker for the build itself; it loads the image into local Docker or Podman, or pushes to `ContainerRegistry`. It cannot run `RUN` steps.

## Sources

- [.NET container images](https://learn.microsoft.com/en-us/dotnet/core/docker/container-images) (repositories, tag scheme, size-optimized images lack ICU/tzdata, `-extra`, `-aot`, no chiseled SDK images)
- [Breaking change: default .NET container tags use Ubuntu](https://learn.microsoft.com/en-us/dotnet/core/compatibility/containers/10.0/default-images-use-ubuntu) (.NET 10; no Debian images)
- [Breaking change: default ASP.NET Core port changed from 80 to 8080](https://learn.microsoft.com/en-us/dotnet/core/compatibility/containers/8.0/aspnet-port) (`ASPNETCORE_HTTP_PORTS`, reason: non-root)
- [Containerize a .NET app with dotnet publish](https://learn.microsoft.com/en-us/dotnet/core/containers/sdk-publish) and [reference](https://learn.microsoft.com/en-us/dotnet/core/containers/publish-configuration) (base image inference, `ContainerFamily`, properties and defaults, `ContainerUser` `app`, no `RUN`, `LocalRegistry`)
- [Announcing .NET chiseled containers](https://devblogs.microsoft.com/dotnet/announcing-dotnet-chiseled-containers/)
- [CVE ID syntax (archived)](https://www.cve.org/Resources/Media/Archives/OldWebsite/cve/identifiers/syntaxchange.html) (sequence part has 4 or more digits)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 15: .NET images and invariant globalization pp. 569–570; CVEs and chiseled Ubuntu p. 570; example Dockerfile pp. 574–575; image layers and `ENV APP_UID ... ASPNETCORE_HTTP_PORTS=8080` p. 577; console app in a container pp. 578–585; ASP.NET Core project and `PublishContainer` pp. 585–588.
- Run on .NET SDK 10.0.115 and Docker Engine 29.1.3, Linux x64. Image sizes, `inspect` output, the chiseled `sh` error, `USER $APP_UID`, apphost entrypoint, and all `PublishContainer` base images and output are real.
