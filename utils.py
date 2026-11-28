import sounddevice as sd
import soundfile as sf
from dotenv import load_dotenv
import os
load_dotenv()

#SetVariables
fs = int(os.getenv("SAMPLING_FREQUENCY",16000))
duration = int(os.getenv("DURATION",3))


def recordAudio():
    #Recording
    audio = sd.rec(int(duration * fs), samplerate=fs, channels=1, device='default', dtype='float32')
    sd.wait()

    #If Debug==True, it'll reproduce the audio
    if os.getenv("DEBUG","False") =="True":
        sd.play(audio, samplerate=fs, device='default')
        sd.wait()

    return sf.write("user_audio.wav", audio, fs)