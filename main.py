import uuid
import gradio as gr
from agent.chains import SmartFormAgent
from db.storage import init_db, save_form
from forms.form_loader import get_all_forms
from forms.pdf_filler import fill_pdf
from services.sarvam import transcribe_audio

init_db()

agent = None
session_id = None
current_form_id = None
current_form_name = None

def get_form_choices():
    forms = get_all_forms()
    return [(v["form_name"], k) for k, v in forms.items()]

def extract_text_from_message(message):
    """Safely extract text from a Gradio message regardless of format."""
    if isinstance(message, dict):
        content = message.get("content", "")
    elif isinstance(message, (list, tuple)):
        content = ""
        for item in message:
            if isinstance(item, str) and item.strip():
                content = item
                break
    else:
        content = str(message)

    if not isinstance(content, str):
        content = str(content) if content else ""

    if content.startswith("🎤 "):
        content = content.removeprefix("🎤 ")
    elif content.startswith("🎤"):
        content = content[1:].lstrip()

    return content.strip()

def get_welcome_text(form_name, language):
    greetings = {
        "English": f"Namaste! 🙏 I'll help you fill the **{form_name}** in English — one simple question at a time.",
        "Hindi": f"नमस्ते! 🙏 मैं आपकी **{form_name}** हिंदी में भरने में मदद करूंगा — एक सरल प्रश्न एक बार में।",
        "Punjabi": f"ਸਤ ਸ੍ਰੀ ਅਕਾਲ! 🙏 ਮੈਂ ਤੁਹਾਡੇ **{form_name}** ਪੰਜਾਬੀ ਵਿੱਚ ਭਰਨ ਵਿੱਚ ਮਦਦ ਕਰਾਂਗਾ — ਇੱਕ ਆਸਾਨ ਸਵਾਲ ਇਕ ਵਾਰੀ ਵਿੱਚ।",
        "Telugu": f"నమస్కారం! 🙏 నేను మీ **{form_name}** తెలుగులో నింపడంలో సహాయపడతాను — ఒక్క సరళ ప్రశ్న ఒక్కో సారి.",
        "Kannada": f"ನಮಸ್ಕಾರ! 🙏 ನಾನು ನಿಮ್ಮ **{form_name}** ಕನ್ನಡದಲ್ಲಿ ಭರ್ತಿಯಲ್ಲಿ ಸಹಾಯ ಮಾಡುತ್ತೇನೆ — ಒಂದೇ ಸರಳ ಪ್ರಶ್ನೆ ಒಂದೇ ಸಮಯದಲ್ಲಿ.",
        "Tamil": f"வணக்கம்! 🙏 நான் உங்கள் **{form_name}** தமிழில் நிரப்ப உதவுகிறேன் — ஒரு எளிய கேள்வி ஒரே முறையே.",
        "Malayalam": f"നമസ്കാരം! 🙏 ഞാൻ നിങ്ങളുടെ **{form_name}** മലയാളത്തിൽ പൂരിപ്പിക്കാൻ സഹായിക്കും — ഒരു ലളളിതമായ ചോദ്യം ഒരു തവണ മാത്രം.",
    }
    return greetings.get(language, greetings["English"])


def translate_question_text(field, language):
    translations = {
        "full_name": {
            "Hindi": "आपके आधार कार्ड के अनुसार आपका पूरा नाम क्या है?",
            "Punjabi": "ਤੁਹਾਡੇ ਆਧਾਰ ਕਾਰਡ ਮੁਤਾਬਕ ਤੁਹਾਡਾ ਪੂਰਾ ਨਾਮ ਕੀ ਹੈ?",
            "Telugu": "మీ ఆధార్ కార్డ్ ప్రకారం మీ పూర్తి పేరు ఏమిటి?",
            "Kannada": "ನಿಮ್ಮ ಆಧಾರ್ ಕಾರ್ಡ್ ಪ್ರಕಾರ ನಿಮ್ಮ ಪೂರ್ಣ ಹೆಸರು ಏನು?",
            "Tamil": "உங்கள் ஆதார் கார்டின் படி உங்கள் முழு பெயர் என்ன?",
            "Malayalam": "നിങ്ങളുടെ ആധാർ കാർഡിന്റെ അനുസരണം നിങ്ങളുടെ മുഴുവൻ പേര് എന്താണ്?"
        },
        "date_of_birth": {
            "Hindi": "आपकी जन्मतिथि क्या है? (DD/MM/YYYY)",
            "Punjabi": "ਤੁਹਾਡੀ ਜਨਮ ਤਾਰੀਖ ਕੀ ਹੈ? (DD/MM/YYYY)",
            "Telugu": "మీ జననం తేదీ ఏమిటి? (DD/MM/YYYY)",
            "Kannada": "ನಿಮ್ಮ ಜನನದ ದಿನಾಂಕ ಏನು? (DD/MM/YYYY)",
            "Tamil": "உங்கள் பிறந்த தேதி என்ன? (DD/MM/YYYY)",
            "Malayalam": "താങ്കളുടെ പിറവിയുടെ തീയതി എന്താണ്? (DD/MM/YYYY)"
        }
    }
    return translations.get(field["id"], {}).get(language, field["question"])


def start_form(form_choice, language_choice):
    global agent, session_id, current_form_id, current_form_name
    if not form_choice:
        return (
            [],
            "Please select a valid form first.",
            gr.update(visible=False),
            gr.update(visible=False),
            gr.update(visible=False),
            gr.update(visible=False),
            gr.update(visible=False),
            gr.update(visible=True)
        )

    current_form_id = form_choice
    forms = get_all_forms()
    current_form_name = forms[form_choice]["form_name"]
    agent = SmartFormAgent(form_choice, language_choice)
    session_id = str(uuid.uuid4())

    opening = (
        f"{get_welcome_text(current_form_name, language_choice)}\n\n"
        f"{translate_question_text(agent.fields[0], language_choice)}"
    )
    agent.memory.save_context("Hello", opening)
    return (
        [{"role": "assistant", "content": opening}],
        format_preview({}, current_form_name),
        gr.update(visible=True),
        gr.update(visible=True),
        gr.update(visible=True),
        gr.update(visible=True),
        gr.update(visible=True),
        gr.update(visible=False)
    )

def user_message(user_input, chat_history):
    if not user_input.strip():
        return "", chat_history
    chat_history.append({"role": "user", "content": user_input})
    return "", chat_history

def bot_response(chat_history):
    if agent is None:
        return chat_history, "Please select a form first.", gr.update(visible=False)

    if not chat_history:
        return chat_history, "Please select a form first.", gr.update(visible=False)

    last_message = chat_history[-1]
    user_input = ""
    if last_message.get("role") == "user":
        user_input = extract_text_from_message(last_message)

    if not user_input:
        return chat_history, format_preview(agent.form_state if agent else {}, current_form_name), gr.update(visible=False)

    reply, form_state = agent.chat(user_input)

    pdf_visible = False
    if agent.is_complete():
        save_form(session_id, form_state)
        pdf_visible = True

    chat_history.append({"role": "assistant", "content": reply})
    return chat_history, format_preview(form_state, current_form_name), gr.update(visible=pdf_visible)

def handle_audio(audio_path, chat_history, language_choice):
    if audio_path is None:
        return chat_history, ""

    transcript = transcribe_audio(audio_path, language_choice)

    if not transcript:
        chat_history.append({
            "role": "assistant",
            "content": "⚠️ Sorry, I could not understand the audio. Please try again or type your answer."
        })
        return chat_history, ""

    chat_history.append({"role": "user", "content": f"🎤 {transcript}"})
    return chat_history, transcript

def download_pdf():
    if agent and agent.is_complete():
        path = fill_pdf(
            agent.template["pdf_path"],
            agent.form_state,
            session_id,
            current_form_name
        )
        return path
    return None

def reset_form():
    global agent, session_id
    agent = None
    session_id = None
    return (
        [],
        "Select a form above to begin.",
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(value=None)
    )

def format_preview(form_state, form_name=""):
    if not form_state:
        return f"### 📄 {form_name}\n\n*Your answers will appear here as you fill the form.*"

    total = len(agent.fields) if agent else len(form_state)
    filled = len(form_state)
    percent = int((filled / total) * 100)
    filled_blocks = int(percent / 10)
    progress_bar = "🟩" * filled_blocks + "⬜" * (10 - filled_blocks)

    lines = [
        f"### 📄 {form_name}\n",
        f"**Progress:** {progress_bar} {percent}%\n",
        "---"
    ]
    for field_id, value in form_state.items():
        label = field_id.replace("_", " ").title()
        lines.append(f"**{label}:** {value}")

    if agent and agent.is_complete():
        lines.append("\n\n✅ **Form Complete! Download your PDF below.**")

    return "\n\n".join(lines)

with gr.Blocks(title="SmartForm Assistant", css=".gradio-container { max-width: 1200px !important; margin: auto !important; }") as demo:

    gr.Markdown("# 📋 SmartForm Assistant\n*Fill government forms in your own language — no agent needed.*")

    with gr.Row():
        form_dropdown = gr.Dropdown(
            choices=get_form_choices(),
            label="Select a Government Form to Fill",
            interactive=True,
            scale=3
        )
        language_dropdown = gr.Dropdown(
            choices=[
                ("English", "English"),
                ("Hindi", "Hindi"),
                ("Punjabi", "Punjabi"),
                ("Telugu", "Telugu"),
                ("Kannada", "Kannada"),
                ("Tamil", "Tamil"),
                ("Malayalam", "Malayalam")
            ],
            value="English",
            label="Select your preferred language for voice/text input",
            interactive=True,
            scale=2
        )
        start_btn = gr.Button("Start Filling →", variant="primary", scale=1)

    with gr.Row():
        with gr.Column(scale=3):
            chatbot = gr.Chatbot(
                label="Conversation",
                height=430,
                type="messages"
            )

            with gr.Row():
                text_input = gr.Textbox(
                    placeholder="Type your answer here and press Enter...",
                label="", lines=1, scale=5, container=False,
                visible=False
            )
            submit_btn = gr.Button("Send 📨", variant="primary", scale=1, visible=False)

            with gr.Row():
                audio_input = gr.Audio(
                    sources=["microphone"],
                    type="filepath",
                    label="🎤 Speak your answer in your selected language",
                    format="wav",
                    scale=5,
                    visible=False
                )
                clear_audio_btn = gr.Button("🔄\nRe-record", scale=1, variant="secondary", visible=False)

            with gr.Row():
                reset_btn = gr.Button("🔄 Fill Another Form", variant="stop", visible=False)
            form_preview = gr.Markdown("Select a form above to begin.")
            download_btn = gr.DownloadButton(
                "⬇️ Download Filled Form (PDF)",
                visible=False,
                variant="primary"
            )

    # Wire text input
    text_input.submit(
        user_message, [text_input, chatbot], [text_input, chatbot]
    ).then(
        bot_response, [chatbot], [chatbot, form_preview, download_btn]
    )

    submit_btn.click(
        user_message, [text_input, chatbot], [text_input, chatbot]
    ).then(
        bot_response, [chatbot], [chatbot, form_preview, download_btn]
    )

    # Wire voice — auto submit when audio changes
    audio_input.change(
        handle_audio, [audio_input, chatbot, language_dropdown], [chatbot, text_input]
    ).then(
        bot_response, [chatbot], [chatbot, form_preview, download_btn]
    )

    # Clear audio for re-recording
    clear_audio_btn.click(
        lambda: None,
        outputs=[audio_input]
    )

    # Wire download
    download_btn.click(download_pdf, outputs=[download_btn])

    # Wire reset
    reset_btn.click(
        reset_form,
        outputs=[chatbot, form_preview, submit_btn, text_input, audio_input, clear_audio_btn, reset_btn, download_btn, start_btn, form_dropdown]
    )

    # Wire form start
    start_btn.click(
        start_form,
        inputs=[form_dropdown, language_dropdown],
        outputs=[chatbot, form_preview, submit_btn, text_input, audio_input, clear_audio_btn, reset_btn, start_btn]
    )

demo.launch()