from utils import recordAudio, transcribeAudio,speakAurora,writeAurora
from elevenlabs.client import ElevenLabs
from elevenlabs.play import play
import sounddevice as sd
import numpy as np

from dotenv import load_dotenv
import os
load_dotenv()
elevenlabs = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))

# recordAudio()
print("Inicio")
currentTranscription = transcribeAudio()
with sd.OutputStream(samplerate=16000, channels=1, dtype="int16") as stream:
    currentContent = writeAurora(currentTranscription)
    print("break")
    print(currentContent)
    for texto in currentContent:
        speakAurora(elevenlabs,texto,stream)