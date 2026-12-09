# Deploy LFMIS to Vercel through GitHub

This repository now includes the Vercel Python serverless entry point (`api/index.py`), routing configuration (`vercel.json`), and a root-level `requirements.txt` so Vercel can install the Flask dependencies.

## Important architecture requirements

- Vercel runs the Flask app as a serverless Python function. It does **not** provide a persistent MySQL server or persistent local disk.
- Keep MySQL hosted by a managed provider that accepts connections from Vercel (for example, a managed MySQL service). Do not use `localhost`, XAMPP, or a MySQL server running only on your PC in Vercel environment variables.
- Run `database/schema_and_seed.sql` against that hosted MySQL database before deploying.
- Add the database credentials as Vercel Project Environment Variables. Never commit `.env` or real credentials to GitHub.
- Files written to `flask_starter/static/uploads/products` are not durable on Vercel and may disappear between invocations. For production image uploads, use object storage (such as Cloudinary, Amazon S3, or a compatible service) and store the resulting public/managed URL in MySQL.
- The original ZIP is a starter skeleton. Deployment configuration does not create missing HTML templates or complete unfinished features. Finish and test the application in Antigravity before expecting all pages to work online.

## GitHub + Vercel deployment

1. Extract this project ZIP and open the `Local_Farmer_Market_Information_System_AntiGravity` folder in Antigravity.
2. Complete the application using `ANTI_GRAVITY_BUILD_PROMPT.md` and this deployment guide. Preserve `api/index.py`, `vercel.json`, and the root `requirements.txt`.
3. Create a GitHub repository and push the **contents** of this project folder to its root (so `vercel.json`, `api/`, `flask_starter/`, and `requirements.txt` are at repository root).
4. In Vercel, choose **Add New → Project**, import the GitHub repository, and deploy. The included `vercel.json` configures the Python function and sends incoming paths to Flask.
5. In Vercel Project → Settings → Environment Variables, add:

   - `SECRET_KEY` — a long, random secret value
   - `DB_HOST` — hostname supplied by your managed MySQL provider
   - `DB_PORT` — provider's MySQL port (usually `3306`)
   - `DB_USER` — database username
   - `DB_PASSWORD` — database password
   - `DB_NAME` — database name (for example `local_farmer_market`)

   Add them for Production (and Preview if needed), then redeploy after saving.
6. Confirm the hosted MySQL provider allows secure connections from your deployment. If it requires an IP allowlist, configure the provider's supported network access method for Vercel; do not assume Vercel has one fixed outbound IP.
7. Open the deployed Vercel URL and test registration, login, browsing, product actions, and admin flows. Check Vercel → Deployments → Functions/Logs if a request fails.

## Local development remains unchanged

For local development, continue using `flask_starter/.env` and run `python app.py` from `flask_starter`. Do not upload that `.env` file to GitHub.
