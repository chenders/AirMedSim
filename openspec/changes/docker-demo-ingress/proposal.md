# Support host-local ingress settings for the Docker demo

Keep the development Compose default on port 9000 and keep the retired production entry disabled. When operators choose a different nginx host port, the Makefile should report and use the running binding. The dev proxy should send health requests to the API rather than the SPA fallback. Document how to configure a host-local port and trusted Vite hostname without committing site settings.

No live restart, data migration, credential changes, or production activation is included.
