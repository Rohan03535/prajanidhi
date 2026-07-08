# Deploying PrajaNidhi to Google Cloud Run

Gives you a **public HTTPS URL** judges can click, and makes the WhatsApp webhook
work without ngrok. Everything is scripted below — you run 4 commands.

## Prerequisites (one-time)
1. Install the **gcloud CLI**: https://cloud.google.com/sdk/docs/install
2. Log in and select the project:
   ```powershell
   gcloud auth login
   gcloud config set project jann-3cc2f
   gcloud services enable run.googleapis.com aiplatform.googleapis.com cloudbuild.googleapis.com
   ```

## Deploy (one command — builds the Dockerfile and ships it)
```powershell
gcloud run deploy prajanidhi `
  --source . `
  --region us-central1 `
  --allow-unauthenticated `
  --memory 1Gi `
  --set-env-vars "GOOGLE_CLOUD_PROJECT=jann-3cc2f,GOOGLE_CLOUD_LOCATION=us-central1,GEMINI_MODEL=gemini-2.5-flash,GOOGLE_MAPS_API_KEY=YOUR_MAPS_KEY"
```
When it finishes it prints your live URL, e.g. `https://prajanidhi-xxxx-uc.a.run.app`.

## Give the app permission to call Vertex AI
Cloud Run runs as a service account. Grant it Vertex access (once):
```powershell
$SA = gcloud run services describe prajanidhi --region us-central1 --format "value(spec.template.spec.serviceAccountName)"
gcloud projects add-iam-policy-binding jann-3cc2f --member "serviceAccount:$SA" --role roles/aiplatform.user
```
(No key file needed in the cloud — Vertex uses this runtime service account automatically.)

## Point WhatsApp at the live URL
In the Twilio WhatsApp sandbox settings, set **"When a message comes in"** to:
```
https://YOUR-RUN-URL/webhook/whatsapp   (POST)
```
No ngrok required.

## Notes / caveats
- **Secrets:** `secrets/` and `.env` are **not** shipped (see `.dockerignore`). The
  Maps key is passed via `--set-env-vars`; Vertex auth uses the runtime service account.
- **Persistence:** approve/reject + audit + live submissions are stored in local JSON
  files, which reset when Cloud Run recycles the instance. Fine for a demo. For a real
  pilot, swap `prajanidhi/store.py` for Firestore (project `jann` already has it).
- **Warm cache:** `state/extract_cache.json` is baked into the image so the first page
  load is fast and doesn't re-hit Gemini.
- **Redeploy** after code changes: rerun the `gcloud run deploy` command.
