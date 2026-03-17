import os
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline
import torch
import io
from gtts import gTTS

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

#add cors middleware to allow requests from any origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#configuration
MODEL_NAME = "facebook/nllb-200-distilled-600M"
#use cuda if available
DEVICE = 0 if torch.cuda.is_available() else -1

print(f"Loading translation model: {MODEL_NAME} on device {'GPU' if DEVICE == 0 else 'CPU'}...")
#initialize the translation pipeline
try:
    translator = pipeline("translation", model=MODEL_NAME, device=DEVICE)
    print("Model loaded successfully.")
except Exception as e:
    print(f"Error loading model: {e}")
    translator = None

#state language mapping
STATE_LANG_MAP = {
    "Assam": "asm_Beng", "Bihar": "hin_Deva", "Chhattisgarh": "hin_Deva",
    "Goa": "kok_Deva", "Gujarat": "guj_Gujr", "Haryana": "hin_Deva",
    "Himachal Pradesh": "hin_Deva", "Jammu and Kashmir": "urd_Arab",
    "Jharkhand": "hin_Deva", "Karnataka": "kan_Knda", "Kerala": "mal_Mlym",
    "Madhya Pradesh": "hin_Deva", "Maharashtra": "mar_Deva", "Manipur": "mni_Beng",
    "Meghalaya": "eng_Latn", "Mizoram": "lus_Latn", "Nagaland": "eng_Latn",
    "Odisha": "ory_Orya", "Punjab": "pan_Guru", "Rajasthan": "hin_Deva",
    "Sikkim": "npi_Deva", "Tamil Nadu": "tam_Taml", "Telangana": "tel_Telu",
    "Tripura": "ben_Beng", "Uttar Pradesh": "hin_Deva", "Uttarakhand": "hin_Deva",
    "West Bengal": "ben_Beng", "Andhra Pradesh": "tel_Telu", "Arunachal Pradesh": "hin_Deva"
}

#pydantic model for translation request
class TranslationRequest(BaseModel):
    text: str
    location: str

#pydantic model for tts request
class TTSRequest(BaseModel):
    text: str
    lang: str

#pydantic model for fine-tuning request
class FineTuneRequest(BaseModel):
    original_text: str
    corrected_translation: str
    language_code: str

#api endpoint for translation
@app.post("/translate")
async def translate_text(request: TranslationRequest):
    print(f"Received translation request for: {request.location}")
    if not translator:
        print("Error: Model not loaded")
        raise HTTPException(status_code=503, detail="Translation model not loaded.")
    
    #extract state logic
    target_lang_code = "hin_Deva" 
    found_state = False
    for state, code in STATE_LANG_MAP.items():
        if state.lower() in request.location.lower():
            target_lang_code = code
            found_state = True
            break
            
    print(f"Target Language: {target_lang_code} (State found: {found_state})")

    try:
        print(f"Starting inference with text length: {len(request.text)}")
        #nllb inference
        output = translator(request.text, src_lang="eng_Latn", tgt_lang=target_lang_code, max_length=400)
        print("Inference complete.")
        translated_text = output[0]['translation_text']
        
        return {
            "translated_text": translated_text,
            "target_language": target_lang_code,
            "state_detected": found_state
        }
    except Exception as e:
        print(f"Translation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


#api endpoint for text to speech
@app.post("/tts")

#generates audio for the given text using gtts
async def text_to_speech(request: TTSRequest):
    print(f"Received TTS request for lang: {request.lang}")
    try:
        #convert nllb codes to gtts codes
        lang_code = request.lang.split('-')[0].lower()
        
        #mapping checks for specific cases
        if "kok" in request.lang: lang_code = "hi" #konkani fallback
        
        #allow languages that might not be in gtts internal list
        tts = gTTS(text=request.text, lang=lang_code, slow=False, lang_check=False)
        
        #save to in-memory bytes
        mp3_fp = io.BytesIO()
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        
        return StreamingResponse(mp3_fp, media_type="audio/mpeg")
    except Exception as e:
        print(f"TTS Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

#api endpoint for fine-tuning
@app.post("/finetune")

#simulated fine-tuning endpoint
async def save_correction(request: FineTuneRequest):
    #save the correction to a csv file
    with open("corrections_log.csv", "a", encoding="utf-8") as f:
        f.write(f'"{request.original_text}","{request.corrected_translation}","{request.language_code}"\n')
    return {"status": "Correction saved for future fine-tuning."}

#mount static files to serve the frontend
app.mount("/", StaticFiles(directory=".", html=True), name="static")

if __name__ == "__main__":
    uvicorn.run("translation_service:app", host="127.0.0.1", port=8000, reload=True)
