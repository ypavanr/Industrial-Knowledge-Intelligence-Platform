# docker/

Reserved for build assets shared across multiple service images (e.g. a
common base image, wait-scripts, or init SQL) if/when they're needed. Each
service currently owns its own `Dockerfile` under `backend/services/*` and
`backend/gateway/`, built with `backend/` as the build context so they can
also `COPY` the shared `backend/shared/` package.
