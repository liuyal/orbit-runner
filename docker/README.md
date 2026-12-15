# Container Setup

Build docker containers using build script
```
./setup.sh -b -s
```

The script creates the shared `orbit-net` network if needed. Start Orbit's
`mongodb-app` and the `orbit-landing` portal on that network. The portal
serves the dashboard at `/runners/status` and proxies `/api/v1/runners/` to
the runner backend.