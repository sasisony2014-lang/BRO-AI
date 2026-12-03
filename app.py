import base64
import html
import json
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components
from google import genai


# BRO AI — Streamlit starter app
# Keep API keys in Streamlit secrets; never add them to this file.
st.set_page_config(page_title="BRO AI", page_icon="✦", layout="wide")

GOLD = "#e8bd61"
st.markdown(
    f"""
    <style>
    :root {{ color-scheme: dark; }}
    .stApp {{ background:#0b0b0d; color:#f5f2eb; }}
    [data-testid="stSidebar"] {{ background:#101012; border-right:1px solid #2b2a2d; }}
    h1,h2,h3 {{ color:#f5f2eb; }}
    .bro-brand {{ color:{GOLD}; font-size:27px; font-weight:900; letter-spacing:2px; }}
    .bro-tagline {{ color:#9b9992; margin-top:-8px; }}
    .bro-hero {{ border:1px solid #67532a; border-radius:20px; padding:30px;
      background:radial-gradient(ellipse at 90% 20%,#59452255,transparent 46%),linear-gradient(115deg,#211c12,#151416 62%); }}
    .bro-gold {{ color:{GOLD}; }}
    .bro-note {{ background:#e8bd6110; border:1px solid #68552d; border-radius:10px;
      padding:12px 14px; color:#c8c0aa; }}
    div.stButton > button {{ border-radius:10px; }}
    div[data-testid="stMetric"] {{ background:#141416; border:1px solid #2b2a2d; padding:16px; border-radius:14px; }}
    </style>
    """,
    unsafe_allow_html=True,
)

if "bro_history" not in st.session_state:
    st.session_state.bro_history = []
if "bro_messages" not in st.session_state:
    st.session_state.bro_messages = []

PAGES = ["Dashboard", "AI Chatbot", "AI Image Generator", "AI Video Generator", "AI Voice", "History"]


def get_secret(name, default=""):
    """Read an optional value without crashing when secrets are not set up yet."""
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


def save_history(kind, title, details=""):
    st.session_state.bro_history.append(
        {"type": kind, "title": title[:180], "details": details, "date": datetime.now().strftime("%Y-%m-%d %H:%M")}
    )


def gemini_client():
    api_key = get_secret("GEMINI_API_KEY")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def dashboard():
    st.markdown(
        '<div class="bro-hero"><div class="bro-gold">YOUR CREATIVE WORKSPACE</div>'
        '<h1>Make something extraordinary.</h1>'
        '<p>Chat, create images when a compatible model is enabled, and explore voice tools.</p></div>',
        unsafe_allow_html=True,
    )
    st.write("")
    a, b, c = st.columns(3)
    a.metric("Saved activity", len(st.session_state.bro_history))
    b.metric("Available tools", "5")
    c.metric("Workspace", "Ready" if get_secret("GEMINI_API_KEY") else "Setup needed")
    st.subheader("Explore your tools")
    for left, right in zip(PAGES[1:5:2], PAGES[2:5:2]):
        x, y = st.columns(2)
        with x:
            st.markdown(f"### ✦ {left}")
            st.caption({"AI Chatbot": "Ask questions and explore ideas.", "AI Video Generator": "Video needs a configured video provider."}.get(left, ""))
        with y:
            st.markdown(f"### ✦ {right}")
            st.caption({"AI Image Generator": "Image generation needs a compatible model and account access.", "AI Voice": "Listen to text using your browser's built-in voice."}.get(right, ""))
    st.markdown("### ◷ History")
    st.caption("Your recent chats and creations are saved for this browser session.")


def chat_page():
    st.title("AI Chatbot")
    st.caption("A space to ask questions, shape ideas, and think out loud.")
    client = gemini_client()
    if not client:
        st.info("Gemini is not connected yet. Add GEMINI_API_KEY in Streamlit secrets to turn on chat.")
    for message in st.session_state.bro_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["text"])
    prompt = st.chat_input("Message BRO AI…")
    if prompt:
        st.session_state.bro_messages.append({"role": "user", "text": prompt})
        save_history("Chat", prompt)
        with st.chat_message("user"):
            st.markdown(prompt)
        if not client:
            answer = "Chat needs a Gemini API key. Add it to your Streamlit app's Secrets settings, then try again."
            with st.chat_message("assistant"):
                st.markdown(answer)
            st.session_state.bro_messages.append({"role": "assistant", "text": answer})
        else:
            try:
                model = get_secret("GEMINI_MODEL", "gemini-2.5-flash")
                contents = []
                for item in st.session_state.bro_messages[:-1]:
                    contents.append({"role": "user" if item["role"] == "user" else "model", "parts": [{"text": item["text"]}]})
                contents.append({"role": "user", "parts": [{"text": prompt}]})
                with st.chat_message("assistant"):
                    with st.spinner("BRO AI is thinking…"):
                        response = client.models.generate_content(model=model, contents=contents)
                        answer = response.text or "Gemini returned an empty response. Please try again."
                    st.markdown(answer)
                st.session_state.bro_messages.append({"role": "assistant", "text": answer})
            except Exception as exc:
                st.error(f"Gemini could not answer. Check your key, model access, and connection. Details: {exc}")
    if st.session_state.bro_messages and st.button("Start a new chat"):
        st.session_state.bro_messages = []
        st.rerun()


def image_page():
    st.title("AI Image Generator")
    st.caption("Generate an image only when an image capable Gemini model is enabled for your API key.")
    enabled = str(get_secret("ENABLE_IMAGE_GENERATION", "false")).lower() == "true"
    model = get_secret("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")
    if not enabled:
        st.info("Image generation is turned off until you confirm a compatible image model and account access. Add ENABLE_IMAGE_GENERATION = \"true\" and GEMINI_IMAGE_MODEL to Streamlit secrets after checking availability for your Gemini API key.")
    prompt = st.text_area("Describe your image", placeholder="A cinematic moonlit desert with golden dunes and a tiny observatory…")
    style = st.selectbox("Style", ["Creative", "Photorealistic", "Cinematic", "Illustration", "Minimal"])
    if st.button("✦ Generate image", disabled=not enabled):
        if not prompt.strip():
            st.warning("Write a description first.")
        else:
            client = gemini_client()
            if not client:
                st.error("Add GEMINI_API_KEY in Streamlit secrets first.")
            else:
                try:
                    with st.spinner("Generating image…"):
                        result = client.interactions.create(model=model, input=f"Style: {style}. {prompt.strip()}")
                    image_data = getattr(getattr(result, "output_image", None), "data", None)
                    if not image_data:
                        st.error("The selected model returned no image. Check its image generation access and model name.")
                    else:
                        raw = base64.b64decode(image_data)
                        st.image(raw, caption=prompt.strip(), use_container_width=True)
                        st.download_button("Download image", raw, file_name="bro-ai-image.png", mime="image/png")
                        save_history("Image", prompt.strip())
                except Exception as exc:
                    st.error(f"Image generation is unavailable for this model or API key. Check model access and billing. Details: {exc}")


def video_page():
    st.title("AI Video Generator")
    st.caption("Describe a scene and review your video provider setup.")
    st.text_area("Describe your video", placeholder="A slow cinematic shot of golden dunes at sunset…")
    st.selectbox("Duration", ["5 seconds", "10 seconds", "15 seconds"])
    st.info("Video is not generated by this starter app. Gemini chat models do not create video. To enable this page, connect a video capable provider (for example, a Veo API model with access) and implement its video generation workflow and credentials on the server.")


def voice_page():
    st.title("AI Voice")
    st.caption("Read text aloud with the speech voices built into your browser.")
    text = st.text_area("Text to speak", placeholder="Type or paste text to hear it spoken…")
    if st.button("♫ Speak"):
        if not text.strip():
            st.warning("Enter some text first.")
        else:
            safe_text = json.dumps(text)
            components.html(
                f"""<button onclick='speechSynthesis.cancel();speechSynthesis.speak(new SpeechSynthesisUtterance({safe_text}))' style='background:#e8bd61;border:0;border-radius:9px;padding:10px 16px;font-weight:bold'>Play voice</button>
                <button onclick='speechSynthesis.cancel()' style='background:#222;color:white;border:1px solid #555;border-radius:9px;padding:10px 16px'>Stop</button>""",
                height=55,
            )
            save_history("Voice", text.strip())
    st.caption("Voice availability and sound depend on your browser and device.")


def history_page():
    st.title("History")
    st.caption("Recent activity stored for this browser session.")
    if not st.session_state.bro_history:
        st.info("Nothing here yet. Your chats and image prompts will appear after you use a tool.")
        return
    for item in reversed(st.session_state.bro_history):
        with st.container(border=True):
            st.markdown(f"**{html.escape(item['type'])}** · {html.escape(item['date'])}")
            st.write(item["title"])
    if st.button("Clear history"):
        st.session_state.bro_history = []
        st.rerun()


with st.sidebar:
    st.markdown('<div class="bro-brand">✦ BRO AI</div><div class="bro-tagline">Creative intelligence</div>', unsafe_allow_html=True)
    page = st.radio("Navigation", PAGES, label_visibility="collapsed")
    st.divider()
    if get_secret("GEMINI_API_KEY"):
        st.success("Gemini connected")
    else:
        st.warning("Gemini setup needed")
    st.caption("Your API key stays in Streamlit secrets.")

if page == "Dashboard":
    dashboard()
elif page == "AI Chatbot":
    chat_page()
elif page == "AI Image Generator":
    image_page()
elif page == "AI Video Generator":
    video_page()
elif page == "AI Voice":
    voice_page()
else:
    history_page()
