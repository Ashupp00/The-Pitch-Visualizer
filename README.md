# The Pitch Visualizer

The Pitch Visualizer is a Flask web application that converts a short business narrative into a multi-panel storyboard.

You paste a customer story, the app splits it into scenes, builds richer image prompts, calls Hugging Face image generation, and renders the results as a visual sequence with captions.

---

## 1) What this project does

This project solves a common sales-content problem: turning text-only case studies into visual storytelling assets quickly.

Main workflow:
1. Accept a narrative from the user.
2. Split it into logical scene segments.
3. Convert each scene into a visually descriptive image prompt.
4. Generate scene images with Hugging Face Inference.
5. Display a storyboard grid in order.

If image generation fails, the app still returns a usable storyboard by creating local fallback panels.

---

## 2) Core features

- Narrative input from a web form.
- Automatic scene segmentation (target: 3+ scenes).
- Prompt engineering (not raw sentence reuse).
- Hugging Face text-to-image generation.
- Storyboard rendering with image + caption per panel.
- Responsive modern UI.
- Prompt transparency via expandable details.
- Fallback image panels when API output is unavailable.

---

## 3) Tech stack

- **Backend:** Python, Flask
- **Template rendering:** Jinja2
- **Text segmentation:** NLTK (`sent_tokenize`) + regex fallback
- **Image generation:** Hugging Face Inference (`InferenceClient.text_to_image`)
- **Frontend:** HTML + CSS
- **Config management:** `python-dotenv`

---

## 4) Project structure

- `app.py`  
  Main Flask app, API integration, segmentation, prompt engineering, fallback generation.

- `templates/index.html`  
  Main page template (form + storyboard rendering).

- `static/styles.css`  
  Full UI styling and responsive layout.

- `static/generated/`  
  Runtime output images written by the app.

- `requirements.txt`  
  Python dependencies.

- `.env.example`  
  Sample environment configuration.

---

## 5) Prerequisites

Before running:

- Python 3.10+ installed
- Internet access for Hugging Face inference
- A valid Hugging Face API token with model access

---

## 6) Setup and run (step-by-step)

### Step 1: Open project folder

```powershell
cd "c:\Users\DELL\OneDrive\Desktop\darwix2"
```

### Step 2: Create virtual environment

```powershell
python -m venv .venv
```

### Step 3: Activate virtual environment

```powershell
.venv\Scripts\Activate.ps1
```

### Step 4: Install dependencies

```powershell
pip install -r requirements.txt
```

### Step 5: Configure environment variables

Create `.env` in project root (or copy from `.env.example`) and set:

```env
HF_TOKEN=your_huggingface_token_here
HF_PROVIDER=nscale
HF_IMAGE_MODEL=stabilityai/stable-diffusion-xl-base-1.0
HF_TIMEOUT_SECONDS=25
```

Notes:
- `HF_TOKEN` is the primary token variable used by the app.
- `HF_IMAGE_MODEL` can be changed to another text-to-image model.
- `HF_TIMEOUT_SECONDS` controls request timeout for generation.

### Step 6: Start the app

```powershell
python app.py
```

### Step 7: Open in browser

Go to:

`http://127.0.0.1:5000`

---

## 7) How to use the app (user flow)

1. Open the home page.
2. In **Narrative**, paste a 3-5 sentence customer story.
3. Keep style fixed at `cinematic` (current UI is single-style).
4. Click **Generate Storyboard**.
5. Wait for generation (can take 2+ minutes depending on queue/model load).
6. Review panels:
   - image output
   - scene caption
   - engineered prompt (expandable)

---

## 8) Internal processing flow (developer view)

When `/generate` is submitted:

1. `generate_storyboard()` reads form data.
2. `segment_narrative()` splits text:
   - NLTK sentence tokenization first
   - regex fallback if needed
3. For each segment:
   - `engineer_prompt()` creates a visual prompt with structure and style cues.
   - `generate_image_with_huggingface()` sends prompt to Hugging Face.
4. If image generation succeeds:
   - output image is saved to `static/generated/*.png`
5. If generation fails:
   - `generate_placeholder_image()` creates SVG fallback panel
6. Template renders storyboard grid in sequence.

---

## 9) Prompt engineering approach

The app enriches every scene with:

- scene summary context
- subject + setting + emotional tone framing
- composition guidance (foreground/midground/background)
- business transformation cues
- style directive (`cinematic`)
- negative constraints:
  - no text overlays
  - no logos
  - no watermarks

This improves visual coherence and reduces noisy outputs.

---

## 10) Environment variables reference

- `HF_TOKEN`  
  Hugging Face API token (required for real image generation)

- `HF_PROVIDER`  
  Provider passed to `InferenceClient` (default: `nscale`)

- `HF_IMAGE_MODEL`  
  Model ID used by `text_to_image` (default: SDXL base model)

- `HF_TIMEOUT_SECONDS`  
  Timeout for Hugging Face request (default: `25`)

---

## 11) Failure and fallback behavior

If Hugging Face generation fails for any reason (auth, quota, model loading, timeout):

- The app still returns a complete storyboard using fallback SVG panels.
- You will see a warning notice with the error context.
- Functionality remains usable for demo and UI validation.

---

## 12) Example input

`Acme Retail struggled with delayed inventory updates and frequent stockouts. After deploying our real-time analytics platform, managers gained instant visibility into demand shifts. Within six weeks, stockout incidents dropped by 40% and customer satisfaction rose sharply. The operations team now plans promotions with confidence and faster decision cycles.`

---

## 13) Troubleshooting

### A) "Missing HF_TOKEN"
- Ensure `.env` exists in project root.
- Ensure `HF_TOKEN=...` is set correctly.
- Restart the app after updating env values.

### B) "Missing dependency: huggingface-hub"
- Run:
  ```powershell
  pip install huggingface-hub pillow
  ```
- Then restart:
  ```powershell
  python app.py
  ```

### C) Image generation takes long
- This is expected for queued models.
- Keep the browser open; generation may take more than 2 minutes.
- Try a lighter model in `HF_IMAGE_MODEL` if available.

### D) No real images, only fallback
- Check token validity and model access permissions.
- Try a known working model in `HF_IMAGE_MODEL`.
- Confirm internet connectivity/firewall rules.

### E) NLTK tokenizer errors
- Run once:
  ```python
  import nltk
  nltk.download("punkt")
  ```

---

## 14) Future improvements

- Multi-style selector (currently fixed to one style in UI)
- Async generation queue with per-panel live progress
- Export storyboard as PDF/PPT
- Save and reload past storyboards
