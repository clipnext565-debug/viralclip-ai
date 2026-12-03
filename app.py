import os, re, json, uuid, shutil, subprocess
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_from_directory
from dotenv import load_dotenv
import yt_dlp
from openai import OpenAI

load_dotenv()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024 * 1024
BASE = Path(__file__).resolve().parent
UPLOADS, CLIPS = BASE / "uploads", BASE / "clips"
UPLOADS.mkdir(exist_ok=True); CLIPS.mkdir(exist_ok=True)

def ffmpeg_exists():
    return shutil.which("ffmpeg") is not None

def safe_id():
    return uuid.uuid4().hex[:12]

def get_video(url):
    # Use only videos you own or have permission to edit. Respect YouTube's terms.
    vid = safe_id()
    out = str(UPLOADS / f"{vid}.%(ext)s")
    opts = {
        "format": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
        "merge_output_format": "mp4",
        "outtmpl": out,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = Path(ydl.prepare_filename(info))
    # yt-dlp may merge to mp4
    mp4 = filename.with_suffix(".mp4")
    if mp4.exists(): filename = mp4
    if not filename.exists():
        candidates = list(UPLOADS.glob(f"{vid}.*"))
        if not candidates: raise RuntimeError("Downloaded video file was not found.")
        filename = candidates[0]
    return str(filename), info

def duration_of(path):
    p = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
                        "-of","default=noprint_wrappers=1:nokey=1", path],
                       capture_output=True, text=True)
    if p.returncode: raise RuntimeError("Could not read video duration. Check FFmpeg installation.")
    return float(p.stdout.strip())

def extract_audio(video, wav_path):
    cmd = ["ffmpeg","-y","-i",video,"-vn","-ac","1","-ar","16000","-b:a","64k",wav_path]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def transcribe(audio):
    key = os.getenv("OPENAI_API_KEY")
    if not key: raise RuntimeError("OPENAI_API_KEY is missing. Add your API key in the .env file.")
    client = OpenAI(api_key=key)
    with open(audio, "rb") as f:
        result = client.audio.transcriptions.create(
            model="whisper-1", file=f, response_format="verbose_json",
            timestamp_granularities=["segment"]
        )
    segments = []
    for s in (getattr(result, "segments", None) or []):
        segments.append({"start": float(s.start), "end": float(s.end), "text": s.text})
    if not segments:
        raise RuntimeError("No transcript segments returned. Try a video with clear speech.")
    return segments

def choose_highlights(segments, total_duration, count=8):
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    transcript = "\n".join(
        f"[{s['start']:.1f}-{s['end']:.1f}] {s['text']}" for s in segments
    )
    prompt = f"""You are an editor selecting engaging short-form video moments.
Pick up to {count} distinct self-contained highlights from this transcript.
Video duration: {total_duration:.1f} seconds.
Return ONLY valid JSON: {{"clips":[{{"start":12.0,"end":42.0,"title":"Short title","reason":"Why this moment works"}}]}}
Rules: each clip 15-60 seconds; start/end must fit video; prefer strong hooks, surprising points, jokes, emotional or useful moments; avoid overlapping clips where possible; do not invent moments. If transcript is short, return fewer clips.
TRANSCRIPT:
{transcript[:90000]}"""
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[{"role":"user","content":prompt}],
        temperature=0.3
    )
    raw = response.choices[0].message.content or ""
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.I).strip()
    data = json.loads(raw)
    clips = []
    for c in data.get("clips", []):
        start, end = max(0, float(c["start"])), min(total_duration, float(c["end"]))
        if 15 <= end-start <= 65:
            clips.append({"start":start,"end":end,"title":str(c.get("title","AI Highlight")),
                          "reason":str(c.get("reason",""))})
    return clips[:count]

def render_clip(source, clip, index, jobid):
    output = CLIPS / f"{jobid}_clip_{index}.mp4"
    start, length = clip["start"], clip["end"] - clip["start"]
    # Vertical 9:16 crop; center crop is a reliable baseline. Burned-in captions are not included.
    vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    cmd = ["ffmpeg","-y","-ss",str(start),"-i",source,"-t",str(length),
           "-vf",vf,"-c:v","libx264","preset","veryfast","-crf","23",
           "-c:a","aac","-b:a","128k","-movflags","+faststart",str(output)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return output.name

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/process", methods=["POST"])
def process():
    url = (request.json or {}).get("url","").strip()
    if not re.match(r"^https?://(www\\.)?(youtube\\.com|youtu\\.be)/", url):
        return jsonify(error="Please enter a valid YouTube URL."), 400
    if not ffmpeg_exists():
        return jsonify(error="FFmpeg is not installed. Follow the README setup steps."), 400
    if not os.getenv("OPENAI_API_KEY"):
        return jsonify(error="Add your OpenAI API key to the .env file before processing."), 400
    try:
        source, info = get_video(url)
        total = duration_of(source)
        audio = str(UPLOADS / f"{safe_id()}.mp3")
        extract_audio(source, audio)
        segments = transcribe(audio)
        highlights = choose_highlights(segments, total)
        if not highlights: raise RuntimeError("AI could not find suitable 15–60 second clips in this video.")
        jobid = safe_id()
        results = []
        for i, clip in enumerate(highlights, 1):
            filename = render_clip(source, clip, i, jobid)
            results.append({**clip, "filename":filename, "download":f"/download/{filename}"})
        return jsonify(success=True, title=info.get("title","Your video"),
                       duration=round(total), clips=results)
    except Exception as e:
        return jsonify(error=str(e)), 500

@app.route("/download/<path:filename>")
def download(filename):
    return send_from_directory(CLIPS, filename, as_attachment=True)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
