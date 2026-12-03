# ViralClip AI — ready-to-run project

A local web app that analyzes a YouTube video, transcribes speech, asks an AI model to select engaging moments, and exports selected moments as vertical MP4 clips.

## Important
- Only process videos you own or have explicit permission to download, edit and republish.
- Follow YouTube's Terms of Service and applicable copyright rules.
- This project does not promise that a clip will go viral.
- OpenAI API usage is paid separately. You need your own API key.
- The current crop is a centered 9:16 crop. Smart speaker face tracking and burned-in captions are not included in this starter version.

## Requirements
- Python 3.10+
- FFmpeg and FFprobe installed and available in PATH
- OpenAI API key with API billing enabled
- Internet connection

## Windows setup
1. Install Python from https://www.python.org/downloads/ and enable "Add Python to PATH".
2. Install FFmpeg (for example, using `winget install Gyan.FFmpeg`) and reopen Command Prompt.
3. Extract this ZIP.
4. In the project folder, copy `.env.example` to `.env` and put your OpenAI API key after `OPENAI_API_KEY=`.
5. Open Command Prompt in this folder and run:

   `python -m venv .venv`

   `.venv\\Scripts\\activate`

   `pip install -r requirements.txt`

   `python app.py`

6. Open http://127.0.0.1:5000

## macOS / Linux
Install FFmpeg with your package manager, then:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your API key
python app.py
```

Open http://127.0.0.1:5000

## Notes
- Video processing can take several minutes and uses disk space in `uploads/` and `clips/`.
- This starter stores generated files locally; it is not yet a public hosted service or multi-user application.
- Do not expose this development server directly to the public internet.
