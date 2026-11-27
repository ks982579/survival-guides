# Docker: Volumes and Networks

Keeping data after a container is removed, sharing host files with a container, and letting containers reach each other by name.

## Storage types

| Type | Flag | Data lives | Removed when |
|---|---|---|---|
| Container's writable layer | (none) | Inside the container | The container is removed |
| **Named volume** | `-v pgdata:/var/lib/postgresql/data` | Managed by Docker (`/var/lib/docker/volumes/pgdata/_data` on Linux) | `docker volume rm pgdata` |
| **Anonymous volume** | `-v /data`, or a `VOLUME` in the image | Managed by Docker, random name | `docker rm -v`, or the container was run with `--rm` |
| **Bind mount** | `-v "$PWD":/data` | A host directory you choose | Never by Docker |

`-v` decides by the left side: a name means a volume, a path means a bind mount. `--mount` is the explicit long form:

```bash
docker run --rm --mount type=bind,src="$PWD",dst=/data,readonly postgres:16-alpine sh -c 'cat /data/hello.txt; touch /data/x'
# from host
# touch: /data/x: Read-only file system
```

## Named volume: data outlives the container

```bash
docker volume create sgdraft-pgdata
docker run -d --name sgdraft-db --network sgdraft-net -e POSTGRES_PASSWORD=pass123 \
  -v sgdraft-pgdata:/var/lib/postgresql/data postgres:16-alpine
docker exec sgdraft-db psql -U postgres -c "create table notes(t text); insert into notes values('kept');"
docker rm -f sgdraft-db                       # container gone

docker run -d --name sgdraft-db --network sgdraft-net -e POSTGRES_PASSWORD=pass123 \
  -v sgdraft-pgdata:/var/lib/postgresql/data postgres:16-alpine
# reading notes from the new container prints "kept" (query shown under Networks below)
```

The `postgres` image declares `VOLUME /var/lib/postgresql/data`. Without `-v`, each container gets an **anonymous** volume. `docker rm -f` left it behind. `--rm` removed it.

| Command | Does |
|---|---|
| `docker volume create NAME` | Create a named volume (`docker run -v NAME:...` also creates it) |
| `docker volume ls` | List volumes |
| `docker volume inspect NAME` | Driver and mount point |
| `docker volume rm NAME` | Remove. Fails while a container, even a stopped one, uses it: `Error response from daemon: remove sgdraft-pgdata: volume is in use - [d22fe714...]` |

## Networks

| Driver | Containers can reach each other by name? | Use |
|---|---|---|
| `bridge` (the default network) | No, only by IP | What `docker run` uses without `--network` |
| `bridge` (user-defined, `docker network create`) | **Yes**, Docker's DNS resolves container names | Several containers that talk to each other |
| `host` | n/a: shares the host's network stack, `-p` is ignored | Max network performance |
| `none` | n/a: no network | Isolation |
| `overlay` | Yes, across hosts | Docker Swarm |

The database from the volume example ran with `--network sgdraft-net` (created first with `docker network create sgdraft-net`):

```bash
# Client on the same network: the name resolves
docker run --rm --network sgdraft-net -e PGPASSWORD=pass123 postgres:16-alpine \
  psql -h sgdraft-db -U postgres -c 'select * from notes;'
#   t
# ------
#  kept

# Client on the default bridge: no DNS for names
docker run --rm -e PGPASSWORD=pass123 postgres:16-alpine psql -h sgdraft-db -U postgres -c 'select 1;'
# psql: error: could not translate host name "sgdraft-db" to address: Name does not resolve
```

- Inside a network, containers use the **container port** (`5432`). `-p` is only for traffic from the host.
- `localhost` inside a container means that container, not the host or another container.

| Command | Does |
|---|---|
| `docker network create NAME` | Create a user-defined bridge network |
| `docker network ls` | List. Always has `bridge`, `host`, `none` |
| `docker network connect NAME CONTAINER` | Attach a running container. It can be on several networks |
| `docker network disconnect NAME CONTAINER` | Detach |
| `docker network rm NAME` | Remove |

## Docker Compose

Compose describes containers, networks and volumes in one YAML file (`compose.yaml`) and starts them with `docker compose up`. Compose puts the services on one network, so they reach each other by service name. It is a separate CLI plugin; this machine's Engine install did not have it (`docker: unknown command: docker compose`), so no Compose example is shown here. For .NET, Aspire does a similar job in C#: [Aspire basics](../../computers/languages/c_sharp/tooling/0023_aspire_basics.md).

## Questions

> [!question]
> A database container is removed and recreated from the same image. When is the data still there?

> [!answer]-
> Only if the data directory was on a named volume (or bind mount) and the new container mounts the same one. Data in the container's own writable layer, or in an anonymous volume the new container does not reuse, is not there.

> [!question]
> `-v pgdata:/data` vs `-v "$PWD":/data`?

> [!answer]-
> `pgdata` is a name, so it is a named volume managed by Docker. `$PWD` is a path, so it is a bind mount of that host directory.

> [!question]
> Two containers on the default bridge network. Can one reach the other by container name?

> [!answer]-
> No. Name resolution needs a user-defined network (`docker network create`). On the default bridge the lookup failed with "Name does not resolve".

> [!question]
> An API container talks to `sgdraft-db` on the same user-defined network. The DB was started with `-p 5632:5432`. Which port does the API use?

> [!answer]-
> 5432, the container port. `-p` maps a host port and only matters for traffic from the host.

> [!question]
> Why can't you `docker volume rm` a volume right after `docker stop`?

> [!answer]-
> A stopped container still uses it. Remove the container first (`docker rm`), then the volume.

## Sources

- [Volumes](https://docs.docker.com/engine/storage/volumes/) and [Bind mounts](https://docs.docker.com/engine/storage/bind-mounts/) (`-v` vs `--mount`, anonymous volumes, `--rm` removes anonymous volumes)
- [Networking overview](https://docs.docker.com/engine/network/) and [Bridge network driver](https://docs.docker.com/engine/network/drivers/bridge/) (user-defined bridges resolve container names; the default bridge does not)
- [docker volume](https://docs.docker.com/reference/cli/docker/volume/) and [docker network](https://docs.docker.com/reference/cli/docker/network/) CLI references
- [Docker Compose overview](https://docs.docker.com/compose/)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 15: persistent storage downside p. 558; volume, network and Compose terms pp. 562–563; network and volume commands p. 564.
- Run with Docker Engine 29.1.3 on Linux x64, image `postgres:16-alpine`. Volume persistence, the `--rm` and `rm -f` anonymous-volume results, the read-only error, `volume is in use`, and the DNS failure are real output.
