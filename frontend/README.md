# SafeWatch frontend (React + Vite + Tailwind)

The website people use. It talks to the FastAPI backend (the "brain").

## Run on your laptop
1. Install Node.js (LTS) once.
2. Start the backend first (see `../backend`).
3. In this folder:
   ```
   npm install
   npm run dev
   ```
4. Open the address Vite prints.

The backend address comes from `.env` (`VITE_API_URL`). Default is the local backend on port 8000.

## Pages
- **Analyse video**: upload a clip, get the verdict, a second-by-second chart, incident snapshots and the siren.
- **Live camera**: uses the webcam; every second it sends the last 4 seconds (16 frames) to `/api/live`.
- **How it works**: the explainable part: the model pipeline, results and alarm rule.
