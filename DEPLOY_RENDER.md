# Render API deployment

`render.yaml` defines a Free Python service and Free PostgreSQL database. It provisions the API and database; the frontend was deployed separately as a Render Static Site. The current deployment is live and hosted browser checks passed.

1. Push the API source to `https://github.com/kevingerard2819/Stack-Line-API`.
2. In an authenticated Render workspace eligible for free resources, create a Blueprint from this repository. The configuration explicitly selects Free compute/database plans. Do not provide a payment card or purchase an upgrade for this assessment.
3. Set `CORS_ALLOWED_ORIGINS` to the frontend's exact origin. If the frontend is not deployed yet, initially use `http://127.0.0.1:5173` and replace it with the real HTTPS frontend origin after deployment. Restart the API after changing it.
4. The initial build installs dependencies, applies migrations and seeds the three demo users. Secrets and the three different demo passwords are generated privately by Render. Obtain them from the service's Environment settings for the submission form; keep them out of source and logs. Subsequent manual builds refresh demo password hashes and revoke existing sessions while preserving warehouse stock. Ordinary restarts do not seed.
5. Use the returned API HTTPS origin as the frontend's build-time `API_BASE_URL`. Deploy the frontend with `npm ci && npm run build`, publishing `dist`. Set the API's exact CORS origin to the returned frontend URL.
6. Verify `/health/`, log in as each role, load/unload a pallet, inspect the dashboard, and check that data survives a service restart. Do not submit until these hosted checks pass.

The blueprint disables automatic deploys so changes after the submitted commit do not silently replace the evaluated version. Trigger later deployments deliberately. Do not set `SQLITE_PATH` on the hosted service; it deliberately overrides `DATABASE_URL` for local evaluation.

This blueprint follows Render's [Blueprint reference](https://render.com/docs/blueprint-spec) and [Django deployment guidance](https://render.com/docs/deploy-django). Local validation against Render's official JSON Schema passed on December 1, 2026. Render accepted the Blueprint in the target workspace, created the Free resources, and the hosted browser workflows and restart-persistence check passed.

Render's [Free instance documentation](https://render.com/docs/free) describes sleep, usage limits and a 30-day free database expiry. Keep the demo available for the required 14 days after submission where the provider permits. Preserve the source and contact the coordinator if access expires or the provider fails; do not buy an upgrade.
