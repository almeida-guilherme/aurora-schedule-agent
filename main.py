from utils import transcribeAudio,writeAurora, fetchAudio
from vad import gravar_com_vad
import soundfile as sf
from elevenlabs.client import ElevenLabs
import sounddevice as sd
import threading
import queue

from dotenv import load_dotenv
import os
load_dotenv()
elevenlabs = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))
fs = int(os.getenv("SAMPLING_FREQUENCY",16000))

def handleQueue(currentTranscription, elevenlabs,audio_queue):
    try:
        currentContent = writeAurora(currentTranscription)
        for texto in currentContent:
            for sample in fetchAudio(elevenlabs,texto):
                audio_queue.put(sample)
    finally:
        audio_queue.put(FIM)

audio = gravar_com_vad()
if audio is None:
    print("Nenhuma fala detectada.")
    raise SystemExit

sf.write("user_audio.wav", audio, fs)

FIM = None
audio_queue = queue.Queue()
currentTranscription = transcribeAudio()

with sd.OutputStream(samplerate=fs, channels=1, dtype="int16") as stream:
    t = threading.Thread(target=handleQueue, args=(currentTranscription, elevenlabs,audio_queue))
    t.start()
    while True:
        current_audio = audio_queue.get()
        if current_audio is FIM:
            break
        stream.write(current_audio)


t.join()