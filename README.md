# 🌊 Spatial Analyst Assistant

AI-powered GIS assistant for spatial analysis, built with Streamlit + Google Gemini.

## Features

- 💬 **Streaming chat** with persistent session history
- 🛰️ **Image upload** — attach maps, satellite images, screenshots for analysis
- 🔧 **Structured JSON output** — extract stats, parse layers, generate analysis plans
- ⚡ **Preset prompts** per specialty (4 spatial analyst personas)
- 📊 **Token counter** with cost estimate
- 📥 **Export chat** to Markdown
- 🔑 **Secure API key input** (password field + env var support)

## Setup

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/gis-assistant.git
cd gis-assistant

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set your API key
cp .env.example .env
# Edit .env and add your GOOGLE_API_KEY
# Get it free at: https://aistudio.google.com

# 5. Run
streamlit run app.py
```

## Specialties

| Persona | Focus |
|---------|-------|
| 🌊 General Spatial Analyst | Buffers, overlays, CRS, GeoPandas workflows |
| 📊 Statistical Spatial Analyst | Moran's I, hotspot analysis, spatial regression |
| 🛰️ Remote Sensing + Spatial | NDVI, zonal stats, land cover classification |
| 🏙️ Urban Spatial Analyst | OSMnx, walkability, informal settlements |

## Structured Output Modes

| Mode | What it returns |
|------|----------------|
| 📊 Extract Spatial Statistics | Analysis type, methods, tools, expected outputs |
| 🗂️ Parse Layer & Field Names | Layer schema, geometry types, CRS suggestions |
| 📋 Generate Analysis Plan | Step-by-step workflow with code hints |

## Deploy on Streamlit Cloud

1. Push to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repo → set `app.py` as entry point
4. Add `GOOGLE_API_KEY` in the Secrets section

## Tech Stack

- [Streamlit](https://streamlit.io) — UI
- [Google Generative AI](https://ai.google.dev) — Gemini Flash / Pro
- [Pillow](https://pillow.readthedocs.io) — Image handling

## Screenshots

*(Add screenshots here after running the app)*

---

*ITI Gen AI Course · GIS Track · Day 3 Lab Assignment*
