import html
import os
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import List

import requests
from flask import Flask, render_template, request
from dotenv import load_dotenv

try:
    import nltk
    from nltk.tokenize import sent_tokenize
except Exception:
    nltk = None
    sent_tokenize = None

try:
    from huggingface_hub import InferenceClient
except Exception as exc:
    InferenceClient = None
    HF_IMPORT_ERROR = str(exc)
else:
    HF_IMPORT_ERROR = ""

BASE_DIR = Path(__file__).resolve().parent
GENERATED_DIR = BASE_DIR / "static" / "generated"
GENERATED_DIR.mkdir(parents=True, exist_ok=True)
# Always load .env from project root, regardless of launch directory.
load_dotenv(BASE_DIR / ".env", override=True)

app = Flask(__name__)

STYLE_PRESETS = {
    "cinematic": "cinematic lighting, dramatic composition, high detail",
}


@dataclass
class Scene:
    caption: str
    prompt: str
    image_path: str
    used_fallback: bool = False
    error: str = ""


def segment_narrative(text: str, min_segments: int = 3) -> List[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []

    sentences: List[str] = []
    if sent_tokenize:
        try:
            if nltk:
                try:
                    nltk.data.find("tokenizers/punkt")
                except LookupError:
                    nltk.download("punkt", quiet=True)
            sentences = [s.strip() for s in sent_tokenize(cleaned) if s.strip()]
        except Exception:
            sentences = []

    if not sentences:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]

    if len(sentences) >= min_segments:
        return sentences

    chunks = [chunk.strip() for chunk in re.split(r"[,;:]\s+", cleaned) if chunk.strip()]
    if len(chunks) >= min_segments:
        return chunks

    words = cleaned.split()
    if len(words) < min_segments:
        return [cleaned]

    size = max(4, len(words) // min_segments)
    return [" ".join(words[i : i + size]) for i in range(0, len(words), size)]


def engineer_prompt(segment: str, style: str) -> str:
    style_text = STYLE_PRESETS.get(style, STYLE_PRESETS["cinematic"])
    return (
        "Create a single storyboard panel based on this sales narrative moment. "
        f"Scene summary: {segment}. "
        "Depict a clear subject, setting, emotional tone, and business context. "
        "Use strong visual storytelling with foreground, midground, and background separation. "
        "Include subtle details that suggest progress, transformation, and customer success. "
        f"Art direction: {style_text}. "
        "No text overlays, no logos, no watermarks."
    )


def save_image_from_bytes(image_data: bytes, extension: str = "png") -> str:
    filename = f"{uuid.uuid4().hex}.{extension}"
    output_path = GENERATED_DIR / filename
    output_path.write_bytes(image_data)
    return f"generated/{filename}"


def generate_image_with_huggingface(prompt: str) -> tuple[str, str]:
    # Reload in case .env is edited while server is running.
    load_dotenv(BASE_DIR / ".env", override=True)

    token = os.getenv("HF_TOKEN") or os.getenv("HF_API_TOKEN")
    if not token:
        return "", "Missing HF_TOKEN."

    model = os.getenv("HF_IMAGE_MODEL", "stabilityai/stable-diffusion-xl-base-1.0")
    provider = os.getenv("HF_PROVIDER", "nscale")
    timeout_seconds = int(os.getenv("HF_TIMEOUT_SECONDS", "25"))

    if not InferenceClient:
        return "", f"Missing dependency: huggingface-hub (pip install huggingface-hub). Details: {HF_IMPORT_ERROR}"

    try:
        client = InferenceClient(provider=provider, api_key=token, timeout=timeout_seconds)
        image = client.text_to_image(prompt, model=model)
        output_path = GENERATED_DIR / f"{uuid.uuid4().hex}.png"
        image.save(output_path)
        return f"generated/{output_path.name}", ""
    except Exception as exc:
        return "", f"Hugging Face image generation failed: {exc}"


def generate_placeholder_image(segment: str, style: str) -> str:
    # Lightweight fallback image when remote generation is unavailable.
    safe_style = html.escape(style, quote=True)
    safe_segment = html.escape(segment, quote=True)[:180]
    svg = f"""<svg xmlns='http://www.w3.org/2000/svg' width='1024' height='1024'>
<rect width='100%' height='100%' fill='#111827'/>
<rect x='48' y='48' width='928' height='928' rx='24' fill='#1f2937' stroke='#60a5fa' stroke-width='4'/>
<text x='80' y='140' fill='#93c5fd' font-size='40' font-family='Arial'>Pitch Visualizer ({safe_style})</text>
<text x='80' y='220' fill='#e5e7eb' font-size='30' font-family='Arial'>Scene:</text>
<text x='80' y='290' fill='#f3f4f6' font-size='28' font-family='Arial'>{safe_segment}</text>
<text x='80' y='350' fill='#9ca3af' font-size='22' font-family='Arial'>Fallback panel shown because image API was unavailable.</text>
</svg>"""
    filename = f"{uuid.uuid4().hex}.svg"
    output_path = GENERATED_DIR / filename
    output_path.write_text(svg, encoding="utf-8")
    return f"generated/{filename}"


def generate_image(prompt: str, segment: str, style: str) -> tuple[str, bool, str]:
    hf_path, hf_error = generate_image_with_huggingface(prompt)
    if hf_path:
        return hf_path, False, ""

    fallback = generate_placeholder_image(segment, style)
    return fallback, True, hf_error


@app.get("/")
def index():
    return render_template("index.html", styles=STYLE_PRESETS.keys())


@app.post("/generate")
def generate_storyboard():
    text = request.form.get("narrative", "").strip()
    style = request.form.get("style", "cinematic")

    segments = segment_narrative(text, min_segments=3)
    segments = segments[:6]

    scenes: List[Scene] = []
    generation_notice = ""
    for segment in segments:
        prompt = engineer_prompt(segment, style)
        image_path, used_fallback, error = generate_image(prompt, segment, style)
        if used_fallback and not generation_notice:
            generation_notice = error or "Using fallback images."
        scenes.append(
            Scene(
                caption=segment,
                prompt=prompt,
                image_path=image_path,
                used_fallback=used_fallback,
                error=error,
            )
        )

    return render_template(
        "index.html",
        styles=STYLE_PRESETS.keys(),
        scenes=scenes,
        text=text,
        selected_style=style,
        generation_notice=generation_notice,
    )


if __name__ == "__main__":
    app.run(debug=True)
