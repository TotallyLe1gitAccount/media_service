# HTTPS demo on one hostname

Use `compose.public.yaml` on its own. It has separate project-scoped volumes and requires an explicit environment file. Do not combine it with the local Compose files. The existing HTTP development setup is documented in [the main README](../README.MD).

## Prerequisites

- Docker Compose v2 with Linux containers, Node.js 24 and npm. Start from the repository root.
- A DNS name pointing at the server, a matching trusted certificate and incoming TCP 443 for an external demo. Nginx terminates TLS itself. No HTTP listener or certificate issuance is included.
- Copy the certificate chain and its matching private key to `deploy/tls/fullchain.pem` and `deploy/tls/privkey.pem`. Keep that directory private. Renew the files and reload the gateway before expiration.
- Copy `.env.public.example` to `.env.public` once. Set the following values outside version control. Do not reuse the development environment or credentials. Keep a protected backup of the secrets for the lifetime of the volumes.

| Variable | Value |
| --- | --- |
| PUBLIC_AUTHORITY | Lowercase external hostname such as `demo.example.org`, without scheme, slash or default port. For a nonstandard port include it, e.g. `demo.example.org:8443`. |
| HTTPS_BIND | Defaults to `127.0.0.1` for preflight. For an external demo set the server's listening interface address, or `0.0.0.0` with an appropriate firewall. |
| HTTPS_PORT | Host TCP port, normally 443. Match the externally reachable port unless using TCP forwarding. |
| EDGE_PREFIX | First three octets of an unused private /24 network. The gateway uses .253. Change this value if the Docker network overlaps another network. |
| PUBLIC_JWT_SECRET, PUBLIC_DB_PASSWORD, PUBLIC_MINIO_PASSWORD | Use three independent, randomly generated 64-character hex values. Hex avoids URL escaping in the database connection string. |
| PUBLIC_MINIO_USER | A separate random 20-character alphanumeric identifier. |

## Build and launch

Run the following PowerShell commands after preparing the environment and certificate. The web server mounts the production assets read-only. Rebuild them when changing the frontend.

```powershell
Push-Location frontend
npm.cmd ci
npm.cmd run lint
npm.cmd run build
Pop-Location

$demo = @('compose','--env-file','.env.public','-f','compose.public.yaml')
docker @demo config --quiet
docker @demo build app
docker @demo up -d --wait --no-build
docker @demo exec -T gateway nginx -t
docker @demo ps
```

The app and worker share a single built image. Only the gateway should publish a host port. Use `docker @demo stop` to stop the stack without dropping data. After replacing a certificate, run `docker @demo exec -T gateway nginx -s reload`. Recreate the gateway after changing its template.

## Acceptance checks

1. Open the configured HTTPS URL from a separate network. Verify the certificate and the exact hostname. Register a disposable account, sign out, sign in, upload an H.264 MP4 and wait for processing.
2. Reload the library and player. Confirm the same item, playback and seeking. Check that the poster and video use the same HTTPS authority as the page. A video range request should return 206. Do not share signed query strings, session data or environment output.
3. Guest list requests should return 401. A different signed-in account should see its own list, get 404 for another user's metadata and playback, and 403 on a delete attempt. Use only a newly created test clip. Verify the owner's cancellation and confirmed deletion.
4. Verify `/debug/check` and `/docs` are unavailable through the gateway. Check that only HTTPS is reachable externally.

## Boundaries

The profile uses PROD, a private MinIO bucket, and a single gateway trusted by Uvicorn for proxy headers. Nginx preserves the signed Host and request URI, and only forwards reads for processed video and thumbnails to storage. Direct media requests do not forward app credentials. Anyone with a valid signed URL can use it for up to 15 minutes while the object exists.

This is a demo with open registration. Nginx limits bursts per IP and caps upload bodies at 102 MiB including multipart overhead. The application allows 100 MiB per file. There are no per-account storage quotas or automated TLS renewals. Restrict access to invited viewers at the network boundary when appropriate, monitor disk space and stop the demo after use.
