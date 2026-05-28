# SmartForm Assistant

A conversational assistant that helps users fill Indian government forms in their own languageùvia text or voiceùand downloads a completed PDF at the end. No human agent is required; an AI guides the user one question at a time.

## Features

- **Conversational form filling** ù Step-by-step chat driven by an LLM (Sarvam AI `sarvam-m`)
- **Multilingual support** ù English, Hindi, Punjabi, Telugu, Kannada, Tamil, and Malayalam
- **Voice input** ù Record answers with the microphone; audio is transcribed via Sarvam Speech-to-Text (`saarika:v2.5`)
- **Smart validation** ù Rule-based checks (Aadhaar, mobile, PIN, dates, etc.) plus LLM extraction and transliteration to English for PDF output
- **Live preview** ù Progress bar and field summary as you answer
- **PDF export** ù Filled forms saved under `outputs/`
- **Session storage** ù Completed submissions stored in SQLite (`smartform.db`)

## Supported forms

| Form ID | Name |
|---------|------|
| `ration_card` | Ration Card Application |
| `domicile_certificate` | Domicile / Residence Certificate |
| `caste_certificate` | Caste Certificate |
| `driving_licence` | Driving Licence Application |
| `passport_application` | Passport Application |
| `scholarship_application` | Scholarship Application |

Form definitions and field questions live in [`forms/templates.json`](forms/templates.json). Blank PDF templates are in [`forms/blank/`](forms/blank/).

## Tech stack

| Layer | Technology |
|-------|------------|
| UI | [Gradio](https://gradio.app/) |
| LLM | Sarvam AI (`sarvam-m`) via LangChain OpenAI-compatible client |
| Speech-to-text | Sarvam AI (`saarika:v2.5`) |
| PDF | [PyMuPDF](https://pymupdf.readthedocs.io/) (`fitz`) |
| Database | SQLite |
| Config | `python-dotenv` |

## Prerequisites

- Python 3.10+ (project tested with 3.12)
- A [Sarvam AI](https://www.sarvam.ai/) API key (used for both chat and speech-to-text)
- Microphone access (optional, for voice input)

## Installation

1. **Clone or download** the project and open a terminal in the project root:

   ```bash
   cd SmartForm
   ```

2. **Create and activate a virtual environment** (recommended):

   ```bash
   python -m venv .venv

   # Windows
   .venv\Scripts\activate

   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

   `langchain-openai` pulls in `langchain-core` as a dependency.

4. **Configure environment variables** ù Copy `.env.example` to `.env` and set your Sarvam API key:

   ```bash
   # Windows
   copy .env.example .env

   # macOS / Linux
   cp .env.example .env
   ```

   Edit `.env` and replace the placeholder with your key from the [Sarvam AI](https://www.sarvam.ai/) dashboard. Do not commit `.env` to version control.

## Running the app

From the project root (with the virtual environment activated):

```bash
python main.py
```

Gradio will start a local web server and print a URL (typically `http://127.0.0.1:7860`). Open it in your browser.

### Usage flow

1. Choose a **government form** and your preferred **language**.
2. Click **Start Filling ?**.
3. Answer each question by **typing** or **speaking** (microphone).
4. Watch the **preview panel** for progress and entered values.
5. When all fields are complete, click **Download Filled Form (PDF)**.
6. Use **Fill Another Form** to start over.

You can ask to update a field mid-session (e.g. ùupdate my mobile numberù or ùchange my nameù).

## Project structure

```
SmartForm/
??? main.py                 # Gradio UI and app entry point
??? requirements.txt
??? .env.example            # Environment variable template (committed)
??? .env                    # API keys (copy from .env.example; not in repo)
??? smartform.db            # SQLite DB (created on first run)
??? agent/
?   ??? chains.py           # SmartFormAgent: chat, validation, extraction
?   ??? prompts.py          # LangChain prompt templates
?   ??? memory.py           # Conversation history
??? forms/
?   ??? templates.json      # Form definitions and field questions
?   ??? form_loader.py      # Load forms from JSON
?   ??? pdf_filler.py       # Write answers onto PDF templates
?   ??? blank/              # Blank PDF templates
??? services/
?   ??? sarvam.py           # Sarvam speech-to-text API
??? db/
?   ??? storage.py          # SQLite init and save/load
??? tests/                  # Manual integration and API test scripts
??? outputs/                # Generated filled PDFs
```

## How it works

```mermaid
flowchart LR
    User[User] --> UI[Gradio UI]
    UI --> Agent[SmartFormAgent]
    UI --> STT[Sarvam STT]
    STT --> Agent
    Agent --> LLM[Sarvam LLM]
    Agent --> Validate[Rule validation]
    Agent --> DB[(SQLite)]
    Agent --> PDF[PDF filler]
    PDF --> Out[outputs/]
```

1. **Start** ù `SmartFormAgent` loads the selected form template and asks the first question in the chosen language.
2. **Input** ù Text goes straight to the agent; audio is transcribed first via `services/sarvam.py`.
3. **Processing** ù The agent extracts the answer, transliterates Indic script to English where needed, validates (LLM + strict rules), and advances to the next field.
4. **Conversation** ù The LLM generates acknowledgements and the next question in the userùs language.
5. **Complete** ù Data is saved to SQLite and the user can download a PDF with values overlaid on the blank template.

## Configuration

| Variable | Description |
|----------|-------------|
| `SARVAM_API_KEY` | API key for Sarvam chat (`https://api.sarvam.ai/v1`) and speech-to-text |

The LLM is configured in [`agent/chains.py`](agent/chains.py) with model `sarvam-m`, `temperature=0`, and `max_tokens=300`.

## Adding a new form

1. Add a blank PDF under `forms/blank/`.
2. Add an entry to [`forms/templates.json`](forms/templates.json) with `form_name`, `description`, `pdf_path`, and a `fields` array (`id`, `label`, `question`).
3. Map field IDs to PDF coordinates in [`forms/pdf_filler.py`](forms/pdf_filler.py) (`field_coordinates` dict).
4. Restart the appùthe new form appears in the dropdown.

Utility scripts in `forms/` (`create_sample_form.py`, `find_coordinates.py`, `pdf_generator.py`) can help generate templates and locate field positions.

## Testing

Scripts under `tests/` exercise the agent and APIs. Most need `SARVAM_API_KEY` in `.env`. Run them from the **project root** as modules so imports and paths resolve correctly:

```bash
python -m tests.test_runner            # Basic chat flow on ration card
python -m tests.test_integration       # Broader integration checks
python -m tests.test_invalid_input     # Validation edge cases
python -m tests.test_quick_invalid     # Quick invalid-input check
python -m tests.test_response_handling # Response normalization and fallbacks
python -m tests.test_fix               # Thinking-tag stripping
python -m tests.test_llm_direct        # Direct LLM calls
python -m tests.test_sarvam            # Speech-to-text (records microphone audio)
python -m tests.test_fill              # PDF fill smoke test
python -m tests.debug_responses        # Debug empty assistant responses
```

| Script | API key required | Notes |
|--------|------------------|-------|
| `test_runner`, `test_integration`, `test_invalid_input`, `test_quick_invalid`, `test_response_handling`, `test_fix` | Yes | Agent / LLM flows |
| `test_llm_direct`, `debug_responses` | Yes | Sarvam chat API |
| `test_sarvam` | Yes | Microphone + speech-to-text |
| `test_fill` | No | Writes a filled PDF under `outputs/` |

## Outputs and data

| Location | Contents |
|----------|----------|
| `outputs/` | Filled PDFs named `{session_id}_{form_name}_filled.pdf` |
| `smartform.db` | Table `responses`: `session_id`, `submitted_at`, `form_data` (JSON) |

## Troubleshooting

| Issue | What to try |
|-------|-------------|
| Empty or error responses from the assistant | Verify `SARVAM_API_KEY` and network access to `api.sarvam.ai` |
| Voice not transcribed | Check microphone permissions; confirm language matches recording |
| PDF missing fields | Ensure field IDs in `pdf_filler.py` match `templates.json` and coordinates are correct |
| Form not in dropdown | Confirm the form ID exists in `forms/templates.json` |

## License

No license file is included in this repository. Add one if you plan to distribute or open-source the project.
