# Deployment

Not yet run on either host, and the Docker image has not been built.

## 1. API on Render
1. Push the repository to GitHub.
2. In Render, create a Blueprint from it (`render.yaml`): API and PostgreSQL.
3. Set `WHATIFI_CORS_ORIGINS` to your Vercel URL. Add `ANTHROPIC_API_KEY` only
   if you want AI explanations.
4. Check `https://YOUR-API/health`. Check Render's current plan limits first.

## 2. Web on Vercel
1. Import the same repository with **Root Directory** `web`.
2. Set `VITE_API_URL` to the API URL, without a trailing slash, and deploy.
3. Put the resulting origin into `WHATIFI_CORS_ORIGINS` and redeploy the API.

## Environment variables

| Variable | Where | Default | Purpose |
|---|---|---|---|
| `DATABASE_URL` | API, secret | SQLite file | database |
| `WHATIFI_CORS_ORIGINS` | API | `http://localhost:5173` | allowed web origins, comma separated |
| `WHATIFI_ALLOW_SIGNUP` | API | `true` | open registration |
| `WHATIFI_AUTH_PER_MINUTE` | API | `20` | login and signup per IP |
| `WHATIFI_REQUESTS_PER_MINUTE` | API | `240` | other requests |
| `ANTHROPIC_API_KEY` | API, secret | unset | enables AI |
| `WHATIFI_AI_MODEL` | API | `claude-haiku-5-5` | AI model |
| `WHATIFI_AI_DAILY_LIMIT` | API | `100` | AI calls per day |
| `PORT` | API container | `8000` | listen port |
| `VITE_API_URL` | web, **public** | `/api` | API address; never put secrets in `VITE_` |

Run one API process: locks and limits are in memory. Migrations run on the first
database request. Back up the database before upgrading.

## "I'm not a robot" checkbox

Built in and on by default; no accounts or keys. `WHATIFI_CAPTCHA_BITS` (API,
default `16`) sets how hard the puzzle is, and `0` turns it off. Deploy the web
app first, then the API, so nobody is blocked in between.
