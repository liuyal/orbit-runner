# Container Setup

Build docker containers using build script
```
./setup.sh -b -s
```

The script creates the shared `orbit-net` network if needed. Start Orbit's
`mongodb-app` and the `orbit-landing` portal on that network. The portal
serves the dashboard at `/runner/status` and proxies `/api/v1/runner/` to
the runner backend.