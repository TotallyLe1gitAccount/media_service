# Media Service Frontend

A web client built with React and Vite. After you sign in, My Videos shows uploads from FastAPI and updates their status until processing finishes. Processed videos play through a temporary link. The demo catalog and Open Locally feature work without FastAPI.

To delete one of your uploads, open it in My Videos and select **Удалить видео** on the playback page. FastAPI exposes the full API at [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). The web client uses the owner-specific library. The list and detail routes require the owner’s session. Development diagnostic routes are only enabled in DEV. See [the HTTPS deployment guide](../deploy/README.md) for a separate public profile.

## Getting started

From the repository root, start the API, PostgreSQL, Redis, MinIO, and Celery. If you don't have an `.env` file yet, create one from `.env.example` and fill in the required values.

```powershell
docker compose -f docker-compose.yaml -f compose.local.yaml up -d --build --wait
```

With Node.js 24 installed, run these commands in PowerShell from `frontend/`.

```powershell
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1
```

Open [127.0.0.1:5173](http://127.0.0.1:5173/). If the port is in use, open the URL printed in the terminal. Press `Ctrl+C` to stop the server.

Vite forwards `/auth` and `/videos` to `http://127.0.0.1:8000`. If your API runs at a different address, set `MEDIA_SERVICE_API_ORIGIN` in `frontend/.env.local` and restart Vite. When deploying the static build, serve these paths on the same origin as the frontend and forward them to FastAPI. The browser also needs access to the S3 endpoint in the signed URL. The local Compose configuration exposes MinIO at `127.0.0.1:9000`.

Run `npm.cmd run lint` to lint the code, `npm.cmd run build` to build the site into `dist/`, and `npm.cmd run preview` to preview the build locally.
