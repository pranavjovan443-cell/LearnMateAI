# Deploying LearnMate AI (GitHub → Render → Vercel)

Architecture:
- **GitHub**: Source code repository (never commit `backend/.env` or `*.db` — already excluded in `.gitignore`).
- **Render**: FastAPI backend (`backend/`) + managed PostgreSQL database (`render.yaml`).
- **Vercel**: React + Vite frontend (`frontend/`).

---

## Step 1: Push to GitHub

1. Create a **new empty repository** on GitHub (e.g., `learnmate-ai`).
2. From the project root (`c:\antigravity\ai learning assistant`), run:
   ```powershell
   git init
   git add .
   git status   # Confirm backend/.env and *.db are NOT listed!
   git commit -m "Initial LearnMate AI deployment"
   git branch -M main
   git remote add origin https://github.com/<YOUR_USERNAME>/learnmate-ai.git
   git push -u origin main
   ```

---

## Step 2: Deploy Backend + Database on Render

1. Sign in to **https://render.com** with GitHub.
2. Click **New + → Blueprint**.
3. Select your `learnmate-ai` GitHub repository — Render reads [`render.yaml`](../render.yaml) automatically and provisions:
   - `learnmate-ai-db` (PostgreSQL database)
   - `learnmate-ai-backend` (FastAPI web service)
4. Fill in the prompted secret environment variables:
   - `GEMINI_API_KEY` — your Gemini API key (rotate it first in Google AI Studio if previously shared in chat)
   - `OPENAI_API_KEY` — optional (leave blank if using Gemini only)
   - `FRONTEND_URL` — set to `http://localhost:5173` temporarily, then update to your real Vercel URL after Step 3
   - `CORS_ORIGINS` — update to your real Vercel URL after Step 3
5. Wait for Render to finish deploying and note your backend URL:
   `https://learnmate-ai-backend.onrender.com`
6. Confirm health check works:
   `https://learnmate-ai-backend.onrender.com/health`

---

## Step 3: Deploy Frontend on Vercel

1. Sign in to **https://vercel.com** with GitHub.
2. Click **Add New → Project** and import your `learnmate-ai` repository.
3. Configure project settings:
   - **Root Directory**: `frontend`
   - **Framework Preset**: `Vite`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
4. Add **Environment Variable**:
   - Name: `VITE_API_ORIGIN`
   - Value: `https://learnmate-ai-backend.onrender.com` *(no trailing slash)*
5. Click **Deploy**.
6. Copy your Vercel URL, e.g. `https://learnmate-ai.vercel.app`.

---

## Step 4: Connect Vercel URL Back to Render (CORS)

1. In Render → `learnmate-ai-backend` → **Environment**:
   - Set `FRONTEND_URL` = `https://learnmate-ai.vercel.app`
   - Set `CORS_ORIGINS` = `https://learnmate-ai.vercel.app`
2. Save — Render automatically restarts.
3. Open `https://learnmate-ai.vercel.app` and test:
   - Sign in (`student@example.com` / `password123` or register a new account)
   - Ask AI Tutor a question (confirm `Engine: gemini`)
   - Upload a PDF in Knowledge Library
   - Run Python/SQL code in Coding Lab

---

## Important Free-Tier Notes
- **Render free web service** sleeps after ~15 minutes of inactivity; the first request after sleep takes ~30–60s to wake up.
- **Render ephemeral disk**: Uploaded files in `./uploads` reset on redeploy on the free tier, while database tables and extracted `document_chunks` remain persisted in PostgreSQL.
- **Code Sandbox**: Render's native Python runtime executes Python and SQL cleanly; for public multi-tenant C/C++/Java isolation, set `SANDBOX_MODE=judge0` and provide `JUDGE0_URL`.
- **Security**: Never commit `backend/.env` or expose API keys inside `VITE_*` frontend variables.
