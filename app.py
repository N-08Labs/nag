import os
import tempfile
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from starlette.responses import FileResponse, JSONResponse
from gtts import gTTS

# Optional OpenAI integration
try:
    import openai
    OPENAI_AVAILABLE = True
except Exception:
    OPENAI_AVAILABLE = False

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if OPENAI_API_KEY and OPENAI_AVAILABLE:
    openai.api_key = OPENAI_API_KEY

app = FastAPI(title="nag EchoVerse Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class RewriteRequest(BaseModel):
    text: str
    tone: str = "Neutral"

class TTSRequest(BaseModel):
    text: str

def local_rewrite(text: str, tone: str) -> str:
    sentences = [s.strip() for s in text.split('.') if s.strip()]
    if not sentences:
        return text
    tone = (tone or "Neutral").lower()
    if tone == "neutral":
        return text
    if tone in ["inspiring", "motivational"]:
        return " ".join(s + " This is your moment to shine." for s in sentences)
    if tone in ["suspenseful", "dramatic"]:
        return " ".join(s + " Suddenly, everything changed..." for s in sentences)
    return text

@app.get("/")
async def root():
    return {"status": "ok", "msg": "nag EchoVerse backend running"}

@app.post("/rewrite")
async def rewrite(req: RewriteRequest):
    text = req.text or ""
    tone = req.tone or "Neutral"

    if OPENAI_API_KEY and OPENAI_AVAILABLE:
        try:
            prompt = f"Rewrite the following text in a {tone.lower()} tone:\n\n{text}"
            resp = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that rewrites text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.6,
                max_tokens=1000,
            )
            rewritten = resp.choices[0].message.content.strip()
            return JSONResponse({"rewritten": rewritten})
        except Exception as e:
            print("OpenAI error:", e)

    rewritten = local_rewrite(text, tone)
    return JSONResponse({"rewritten": rewritten})

@app.post("/tts")
async def tts(req: TTSRequest):
    text = req.text or ""
    if not text.strip():
        raise HTTPException(status_code=400, detail="Text is empty")

    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".mp3")
    os.close(tmp_fd)
    try:
        tts = gTTS(text=text, lang="en")
        tts.save(tmp_path)
        filename = f"echoverse_{uuid.uuid4().hex}.mp3"
        return FileResponse(tmp_path, media_type="audio/mpeg", filename=filename)
    except Exception as e:
        print("TTS error:", e)
        raise HTTPException(status_code=500, detail="TTS generation failed")
