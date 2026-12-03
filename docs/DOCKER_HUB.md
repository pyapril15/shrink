# Docker Hub images

The public `latest` images are published here:

- [Backend: `ypapril15/shrink-backend`](https://hub.docker.com/r/ypapril15/shrink-backend)
- [Frontend: `ypapril15/shrink-frontend`](https://hub.docker.com/r/ypapril15/shrink-frontend)

Pull them with Docker:

```powershell
docker pull ypapril15/shrink-backend:latest
docker pull ypapril15/shrink-frontend:latest
```

Docker Hub distributes the images; it does not run the application or provide
a public site URL. To let people visit the app through a link, the containers
must run on an internet-accessible host with a domain, HTTPS, persistent
storage, and production configuration. This project remains local-first and
does not include deployment or CI/CD.

For local development, follow [LOCAL_SETUP](LOCAL_SETUP.md). Do not place
`.env`, API keys, or other credentials in a Docker image. Backend and frontend
build contexts exclude `.env`; configure secrets at runtime.
