# Deploy backend on Render (Postgres)

Code-only guide. **Do not commit real secrets.** No live deploy is performed by this PR.

## Architecture choice

| Environment | Database | Driver |
|-------------|----------|--------|
| Local / Docker compose | MySQL | `pymysql` (`mysql+pymysql://…`) |
| Render (production) | Postgres | `psycopg2` (`postgresql+psycopg2://…`) |

SQLAlchemy is **URL-driven**. The app normalizes Render’s `postgres://` / `postgresql://` URLs to `postgresql+psycopg2://`.

ORM models use portable types (`String`, `Text`, `Boolean`, `CHAR(36)`, `DateTime`). Migration `e2f72b1ae5f3` no longer imports `mysql.*`. Fresh Postgres DBs get tables via idempotent revision `a9b8c7d6e5f4` (no-op if tables already exist).

## Blueprint

Repo root `render.yaml`:

- Web service `rootDir: back-end`
- Build: `pip install -r requirements.txt`
- Start: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health: `GET /api/v1/health` (alias of `/health`)
- Free Postgres database linked as `DATABASE_URL`

## Required env vars (dashboard)

| Variable | Example / notes |
|----------|-----------------|
| `SECRET_KEY` | Generate in Render (never commit). Minimum 32 characters or the API will not start |
| `CLIENT_IP_HEADER` | `CF-Connecting-IP` (real visitor IP, needed by the rate limits) |
| `PYTHON_VERSION` | `3.12.13` |
| `DATABASE_URL` | From Render Postgres (`sslmode=require` recommended) |
| `CORS_ORIGINS` | `["https://jholvis123.github.io"]` (explicit list; credentials enabled) |
| `COOKIE_SECURE` | `true` on HTTPS |
| `COOKIE_SAMESITE` | `lax` (default) |
| `ALLOW_PUBLIC_REGISTER` | `false` |
| `DEBUG` | `false` |

Optional later: `COOKIE_SAMESITE=none` **only** with `COOKIE_SECURE=true` and a FE that can do CSRF cross-origin. Admin cookie auth from GitHub Pages remains **limited** with `lax` (third-party cookie / CSRF-cookie readability). Prefer public read APIs from Pages until same-site or Bearer is designed.

## Local MySQL

Keep using `.env` with `DATABASE_URL=mysql+pymysql://…` as in `.env.example`. Tests continue on SQLite via `conftest.py`.

## After first deploy

1. Confirm `GET https://<your-render-host>/api/v1/health` → `{"status":"healthy","db":"ok"}`.
2. Run `create_admin.py` against the Render DB (one-shot, with env vars) — do not re-enable public register.
3. Point Pages `apiUrl` at the Render HTTPS origin + `/api/v1` when FE is ready.

## Out of scope here

- Live Render provisioning / DNS
- Forcing `SameSite=None`
- Frontend code changes

## Portfolio project seed (one-shot)

See `SEED_PORTFOLIO.md` for the exact Render startCommand and env flag.


## Ephemeral disk / uploads (avatar & attachments)

Render **free/starter** web services use an **ephemeral filesystem**: files written under `UPLOAD_DIR` (default `uploads/`, including `uploads/avatars/`) **do not survive** deploys, restarts, or scale-to-zero when `STORAGE_TYPE=local`.

### Recommended: Cloudflare R2 for avatars (`STORAGE_TYPE=s3`)

`STORAGE_TYPE=s3` applies **only to portfolio avatars**. Attachments and writeup images remain on the local ephemeral disk (`UPLOAD_DIR`) until a separate durable-storage design is added for them.

Set these in the Render dashboard (never commit real keys):

| Variable | Example / notes |
|----------|-----------------|
| `STORAGE_TYPE` | `s3` |
| `S3_BUCKET` | Your R2 bucket name |
| `S3_ENDPOINT` | `https://<accountid>.r2.cloudflarestorage.com` |
| `S3_REGION` | `auto` |
| `S3_ACCESS_KEY` | R2 API token access key ID |
| `S3_SECRET_KEY` | R2 API token secret |

Behavior:

- `POST /api/v1/portfolio/avatar` uploads to the bucket under `avatars/{uuid}.{ext}` and still sets `profile.avatar_url` to the **relative** path `/api/v1/portfolio/avatar/file/{id}` (FE unchanged).
- `GET .../avatar/file/{id}` **proxies** object bytes from R2 (no redirect; private bucket OK). Tradeoff vs public bucket URL or signed redirect: see `docs/AVATAR_UPLOAD.md`.
- `DELETE /api/v1/portfolio/avatar` deletes the object from the bucket.
- `PUT /api/v1/portfolio/profile` still accepts an external `https://…` `avatar_url` as an alternative.

Keep `STORAGE_TYPE=local` only for local/dev. Do not rely on local disk for production avatars on Render free.
