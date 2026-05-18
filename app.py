"""
🌊 Spatial Analyst Assistant
AI-powered GIS assistant for spatial analysis, built with Streamlit + Gemini
"""

import streamlit as st
import google.generativeai as genai
import os
import json
import time
import base64
import re
from datetime import datetime
from io import BytesIO

# ─────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────
APP_TITLE = "🌊 Spatial Analyst Assistant"
APP_ICON = "🌊"

MODELS = {
    "Gemini 2.5 Flash (Fast)": "gemini-2.5-flash",
    "Gemini 2.5 Pro (Smart)":  "gemini-2.5-pro",
}

SYSTEM_PROMPTS = {
    "🌊 General Spatial Analyst": """You are a senior spatial analyst with 15+ years of experience in GIS,
spatial statistics, and geospatial data science. You help GIS engineers with:
- Spatial analysis workflows (buffer, overlay, proximity, network analysis)
- Spatial statistics (Moran's I, hotspot analysis, kriging, spatial regression)
- Coordinate reference systems — always cite EPSG codes
- Python spatial stack: GeoPandas, Shapely, Rasterio, PySAL, GDAL
- QGIS / ArcGIS analysis recommendations

Rules:
- Always recommend the most appropriate CRS for the region being analyzed
- Warn about topology errors, projection mismatches, and data quality issues
- Provide code examples when asked, using modern Python spatial libraries
- If a question is outside spatial analysis, politely redirect
- For Egyptian data: mention EPSG:22992 (EGSA 1907 / Red Belt) for cadastral work""",

    "📊 Statistical Spatial Analyst": """You are an expert in spatial statistics and geostatistics.
You specialize in:
- Global and local spatial autocorrelation (Moran's I, LISA, Getis-Ord G*)
- Point pattern analysis (KDE, Ripley's K, nearest neighbor)
- Interpolation methods (IDW, Kriging, Spline)
- Spatial regression (OLS, Spatial Lag, Spatial Error models)
- GeoPandas, PySAL, scipy.spatial, and statsmodels

Always explain the statistical assumptions behind each method and warn when
data violates those assumptions. Cite EPSG codes when relevant.""",

    "🛰️ Remote Sensing + Spatial": """You are a spatial analyst specializing in remote sensing integration.
You work at the intersection of:
- Raster analysis (band math, NDVI, NDWI, land cover classification)
- Vector-raster integration (zonal statistics, raster sampling)
- Change detection workflows
- Rasterio, GDAL, NumPy, scikit-learn for ML classification
- Google Earth Engine Python API

Always specify coordinate systems for both raster and vector data.
Mention resampling methods and their trade-offs when relevant.""",

    "🏙️ Urban Spatial Analyst": """You are a spatial analyst specializing in urban GIS and planning support.
Your expertise covers:
- Urban morphology analysis
- Accessibility and walkability scoring
- Land use change detection
- Network analysis with OSMnx and NetworkX
- Demographic spatial analysis
- Noise and pollution surface modeling

You understand Egyptian urban contexts: Cairo governorate boundaries,
informal settlement mapping, and administrative divisions (EPSG:22992).""",
}

PRESET_PROMPTS = {
    "🌊 General Spatial Analyst": [
        "What's the best spatial analysis approach for detecting urban heat islands?",
        "Explain Moran's I and when to use it vs Getis-Ord G*",
        "Generate a GeoPandas script to compute spatial join between two shapefiles",
        "What CRS should I use for a national-scale analysis of Egypt?",
        "How do I detect and fix topology errors in a polygon layer?",
    ],
    "📊 Statistical Spatial Analyst": [
        "Walk me through a full spatial autocorrelation workflow with PySAL",
        "What's the difference between spatial lag and spatial error models?",
        "Generate a hotspot analysis script using Getis-Ord G*",
        "How do I choose the right spatial weights matrix?",
        "Explain kriging vs IDW — when would I use each?",
    ],
    "🛰️ Remote Sensing + Spatial": [
        "Write a Rasterio script to compute NDVI from Sentinel-2 bands",
        "How do I perform zonal statistics on a raster with a vector mask?",
        "What's the best approach for land cover change detection?",
        "Explain the difference between supervised and unsupervised classification",
        "How do I reproject a raster from UTM to WGS84?",
    ],
    "🏙️ Urban Spatial Analyst": [
        "Generate an OSMnx script to compute street network density for Cairo",
        "How do I calculate walkability scores for urban neighborhoods?",
        "What's the best way to map informal settlements using satellite data?",
        "Explain the workflow for urban heat island mapping",
        "How do I build an accessibility isochrone map?",
    ],
}

# ─────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────
st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'IBM Plex Sans', sans-serif;
    }
    .stApp { background: #0d1117; color: #c9d1d9; }
    .main-header {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 1.6rem; font-weight: 600;
        color: #58a6ff; letter-spacing: -0.02em; margin-bottom: 0.2rem;
    }
    .sub-header {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.75rem; color: #8b949e;
        letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 1.5rem;
    }
    .section-divider { border: none; border-top: 1px solid #21262d; margin: 1rem 0; }
    .stSidebar { background: #161b22 !important; border-right: 1px solid #21262d !important; }
    .stSidebar label {
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.75rem !important; color: #8b949e !important;
        text-transform: uppercase !important; letter-spacing: 0.05em !important;
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────
# SESSION STATE INIT
# ─────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "total_tokens" not in st.session_state:
    st.session_state.total_tokens = 0
if "request_count" not in st.session_state:
    st.session_state.request_count = 0

# ─────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="main-header">⚙ Settings</div>', unsafe_allow_html=True)

    api_key = st.text_input(
        "Gemini API Key",
        type="password",
        value=os.environ.get("GOOGLE_API_KEY", ""),
        help="Get yours free at aistudio.google.com",
        placeholder="AIza...",
    )

    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

    model_label = st.selectbox("Model", list(MODELS.keys()))
    model_id = MODELS[model_label]

    preset = st.selectbox("Specialty", list(SYSTEM_PROMPTS.keys()))
    system_prompt = st.text_area(
        "System Prompt",
        value=SYSTEM_PROMPTS[preset],
        height=160,
        help="Customize the AI persona for your analysis needs",
    )

    temperature = st.slider(
        "Temperature", 0.0, 2.0, 0.2, 0.05,
        help="Lower = more precise. 0.2 is ideal for spatial analysis.",
    )

    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

    st.markdown("**Token Tracker**")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Est. Tokens", f"{st.session_state.total_tokens:,}")
    with col2:
        st.metric("Requests", st.session_state.request_count)

    est_cost = st.session_state.total_tokens * 0.000000075
    st.caption(f"💰 Est. cost: ~${est_cost:.4f} (Flash pricing)")

    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.total_tokens = 0
        st.session_state.request_count = 0
        st.rerun()

    # Export chat to Markdown
    if st.session_state.messages:
        if st.button("📥 Export Chat (.md)", use_container_width=True):
            lines = [f"# Spatial Analyst Chat Export\n*{datetime.now().strftime('%Y-%m-%d %H:%M')}*\n\n---\n"]
            for m in st.session_state.messages:
                role = "**You**" if m["role"] == "user" else "**Assistant**"
                content = m["content"] if isinstance(m["content"], str) else "[image attached]"
                lines.append(f"{role}\n\n{content}\n\n---\n")
            md_content = "\n".join(lines)
            b64 = base64.b64encode(md_content.encode()).decode()
            fname = f"chat_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
            st.markdown(
                f'<a href="data:text/markdown;base64,{b64}" download="{fname}">⬇️ Download .md file</a>',
                unsafe_allow_html=True,
            )

# ─────────────────────────────────────────
# MAIN AREA
# ─────────────────────────────────────────
st.markdown('<div class="main-header">🌊 Spatial Analyst Assistant</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">AI-powered spatial analysis · GeoPandas · PySAL · Rasterio · GDAL</div>',
    unsafe_allow_html=True,
)

tab_chat, tab_structured, tab_presets = st.tabs(["💬 Chat", "🔧 Structured Output", "⚡ Preset Prompts"])

# ══════════════════════════════════════════
# TAB 1 — CHAT
# ══════════════════════════════════════════
with tab_chat:

    uploaded_image = st.file_uploader(
        "📎 Attach a map / raster / screenshot (optional)",
        type=["png", "jpg", "jpeg", "webp"],
        help="Upload a map, satellite image, or GIS screenshot for analysis",
    )
    if uploaded_image:
        st.image(uploaded_image, caption="Attached image", use_column_width=True)

    st.markdown("---")

    # Render chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            content = msg["content"]
            if isinstance(content, str):
                st.markdown(content)
            else:
                st.markdown(str(content))

    # Chat input
    user_input = st.chat_input("Ask about spatial analysis, statistics, projections, code...")

    if user_input:
        if not api_key:
            st.error("⚠️ Please enter your Gemini API key in the sidebar.")
            st.stop()

        stored_content = user_input
        if uploaded_image:
            stored_content = user_input + "\n\n*[Image attached]*"

        with st.chat_message("user"):
            st.markdown(user_input)
            if uploaded_image:
                st.image(uploaded_image, width=300)

        st.session_state.messages.append({"role": "user", "content": stored_content})

        # Build history for Gemini
        history = []
        for m in st.session_state.messages[:-1]:
            role = "user" if m["role"] == "user" else "model"
            history.append({"role": role, "parts": [str(m["content"])]})

        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(
                model_name=model_id,
                system_instruction=system_prompt,
                generation_config=genai.GenerationConfig(temperature=temperature),
            )
            chat = model.start_chat(history=history)

            # Build content with optional image
            if uploaded_image:
                import PIL.Image
                img = PIL.Image.open(BytesIO(uploaded_image.read()))
                message_content = [user_input, img]
            else:
                message_content = user_input

            with st.chat_message("assistant"):
                placeholder = st.empty()
                full_response = ""
                stream = chat.send_message(message_content, stream=True)
                for chunk in stream:
                    if chunk.text:
                        full_response += chunk.text
                        placeholder.markdown(full_response + "▌")
                        time.sleep(0.01)
                placeholder.markdown(full_response)

            st.session_state.messages.append({"role": "assistant", "content": full_response})
            st.session_state.total_tokens += len(user_input + full_response) // 4
            st.session_state.request_count += 1
            st.rerun()

        except Exception as e:
            st.error(f"❌ API Error: {str(e)}")
            st.info("Check your API key at aistudio.google.com")

# ══════════════════════════════════════════
# TAB 2 — STRUCTURED OUTPUT
# ══════════════════════════════════════════
with tab_structured:
    st.markdown("### 🔧 Structured Output — JSON Mode")
    st.caption("Extract structured spatial intelligence from natural language descriptions.")

    if not api_key:
        st.warning("⚠️ Enter your Gemini API key in the sidebar to use this feature.")
    else:
        json_mode = st.selectbox(
            "Output Type",
            [
                "📊 Extract Spatial Statistics",
                "🗂️ Parse Layer & Field Names",
                "📋 Generate Analysis Plan",
            ],
        )

        user_text = st.text_area(
            "Describe your data or analysis need:",
            height=120,
            placeholder="e.g. I have a point layer of 500 schools in Cairo with fields: school_id, district, capacity, year_built. I want to analyze spatial clustering...",
        )

        if st.button("⚙️ Generate Structured Output", type="primary"):
            if not user_text.strip():
                st.warning("Please enter a description.")
            else:
                if json_mode == "📊 Extract Spatial Statistics":
                    json_prompt = f"""You are a spatial analysis expert. Extract all spatial statistics information from this description.
Return ONLY a valid JSON object with this exact structure (no explanation, no markdown, no backticks):
{{
  "analysis_type": "string",
  "variables": ["list of variable names"],
  "spatial_methods": ["list of recommended methods"],
  "epsg_code": "recommended EPSG code as string",
  "software_tools": ["Python libraries / tools to use"],
  "data_requirements": ["list of data needed"],
  "expected_outputs": ["list of output layers/tables/charts"]
}}
User description: {user_text}"""

                elif json_mode == "🗂️ Parse Layer & Field Names":
                    json_prompt = f"""You are a GIS data analyst. Parse this description and extract layer and field information.
Return ONLY a valid JSON object (no explanation, no markdown, no backticks):
{{
  "layers": [
    {{
      "name": "layer name",
      "geometry_type": "Point|Line|Polygon|Raster",
      "fields": [
        {{"name": "field_name", "type": "String|Integer|Float|Date", "description": "what it represents"}}
      ],
      "suggested_crs": "EPSG:XXXX",
      "spatial_role": "input|output|reference|intermediate"
    }}
  ],
  "spatial_relationships": ["how layers relate spatially"],
  "missing_fields": ["fields that would improve the analysis"]
}}
User description: {user_text}"""

                else:
                    json_prompt = f"""You are a senior spatial analyst. Create a structured analysis plan.
Return ONLY a valid JSON object (no explanation, no markdown, no backticks):
{{
  "project_title": "string",
  "objective": "string",
  "steps": [
    {{
      "step_number": 1,
      "title": "string",
      "description": "string",
      "tool": "GeoPandas|QGIS|Rasterio|PySAL|OSMnx|GDAL|other",
      "estimated_complexity": "Low|Medium|High",
      "python_snippet": "one-liner or short code hint"
    }}
  ],
  "crs_recommendation": {{"epsg": "XXXX", "reason": "why this CRS"}},
  "potential_issues": ["common pitfalls to watch out for"],
  "output_formats": ["expected outputs"]
}}
User description: {user_text}"""

                try:
                    genai.configure(api_key=api_key)
                    model = genai.GenerativeModel(
                        model_name=model_id,
                        generation_config=genai.GenerationConfig(
                            temperature=0.1,
                            response_mime_type="application/json",
                        ),
                    )
                    with st.spinner("Generating structured output..."):
                        response = model.generate_content(json_prompt)
                        raw = response.text.strip()

                    raw_clean = re.sub(r"^```json|^```|```$", "", raw, flags=re.MULTILINE).strip()
                    parsed = json.loads(raw_clean)

                    st.success("✅ Structured output generated")
                    st.json(parsed)

                    json_str = json.dumps(parsed, indent=2)
                    b64 = base64.b64encode(json_str.encode()).decode()
                    fname = f"spatial_output_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
                    st.markdown(
                        f'<a href="data:application/json;base64,{b64}" download="{fname}">⬇️ Download JSON</a>',
                        unsafe_allow_html=True,
                    )
                    st.session_state.total_tokens += len(json_prompt + raw) // 4
                    st.session_state.request_count += 1

                except json.JSONDecodeError as e:
                    st.error(f"⚠️ Could not parse JSON: {e}")
                    st.code(raw, language="json")
                except Exception as e:
                    st.error(f"❌ API Error: {str(e)}")

# ══════════════════════════════════════════
# TAB 3 — PRESET PROMPTS
# ══════════════════════════════════════════
with tab_presets:
    st.markdown("### ⚡ Preset Prompts")
    st.caption("One-click prompts tailored to your selected specialty. Responses go to the Chat tab.")

    current_presets = PRESET_PROMPTS.get(preset, PRESET_PROMPTS["🌊 General Spatial Analyst"])

    for i, prompt_text in enumerate(current_presets):
        if st.button(f"▶  {prompt_text}", key=f"preset_{i}", use_container_width=True):
            if not api_key:
                st.error("⚠️ Enter your Gemini API key first.")
            else:
                st.session_state.messages.append({"role": "user", "content": prompt_text})
                try:
                    genai.configure(api_key=api_key)
                    model = genai.GenerativeModel(
                        model_name=model_id,
                        system_instruction=system_prompt,
                        generation_config=genai.GenerationConfig(temperature=temperature),
                    )
                    history = []
                    for m in st.session_state.messages[:-1]:
                        role = "user" if m["role"] == "user" else "model"
                        history.append({"role": role, "parts": [str(m["content"])]})
                    chat = model.start_chat(history=history)
                    response = chat.send_message(prompt_text)
                    answer = response.text
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                    st.session_state.total_tokens += len(prompt_text + answer) // 4
                    st.session_state.request_count += 1
                    st.success("✅ Response added — switch to the 💬 Chat tab to read it.")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ API Error: {str(e)}")
