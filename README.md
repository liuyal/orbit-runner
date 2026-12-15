# Orbit Runner

Orbit Runner displays the status of GitHub Actions self-hosted runners and the
jobs they are running. It polls the GitHub API every 60 seconds, serves a
dashboard, and stores runner status history in MongoDB.

## Configure

Create `env/.env` with GitHub API access and MongoDB settings:

```dotenv
GITHUB_API_URL=https://api.github.com
GITHUB_OWNER=your-github-owner
GITHUB_REPOSITORY=your-repository
GITHUB_TOKEN=your-github-token

MONGODB_HOST=localhost
MONGODB_PORT=27017
MONGODB_USER=admin
MONGODB_PASS=password
```

`GITHUB_REPOSITORY` accepts a comma-separated list of repository names. The
token needs permission to read Actions runners and workflow runs for those
repositories. Keep the token private.

When running with Docker Compose, the MongoDB host is set to `mongodb-app`
automatically. The `MONGODB_USER` and `MONGODB_PASS` values must match the
MongoDB container configuration if you change them.

## Run with Docker

From the `docker` directory, build and start the services:

```bash
./setup.sh --build --start
```

Open the dashboard at <https://localhost/runner-status>. The application uses
a self-signed HTTPS certificate, so your browser may show a certificate
warning. The API documentation is available at
<https://localhost/api/v1/docs>.

To check container status, run `docker ps` from a terminal.

## Runner API

- `GET /api/v1/runners/status` — list runner statuses.
- `GET /api/v1/runners/status/{name}` — get a runner by name.

The API is also available directly on port `5000` when running with Docker.
