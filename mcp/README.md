# OpenRow2 MCP server

The server is a single-writer PyGhidra gateway for the existing OpenRow2
Ghidra project. It does not import the game binary or create a new project.

## Run on the Docker host

From this directory on moneta:

```sh
# Copy the contents of the existing OpenRow2 Ghidra project here first.
# The project is owner-supplied and must not be committed.
mkdir -p project
docker compose up --build
```

The Dockerfile downloads Ghidra 12.1.4 and verifies its SHA-256 digest. To
override the release, set `GHIDRA_VERSION`, `GHIDRA_URL`, and
`GHIDRA_SHA256` together; they are not independent version switches. The
`project/` directory is excluded from both Git and the Docker build context.
The server listens on port 8191 and uses `/project` inside the container.

To stop the container without deleting the project:

```sh
docker compose down
```

Do not run a second writer against the same Ghidra project. The server owns
the live project; use its tools rather than editing the project concurrently.
