import sounddevice as sd
import soundfile as sf
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs
from elevenlabs.play import play
import os
from openai import OpenAI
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

def transcribeAudio():
    client = OpenAI()  

    with open("user_audio.wav", "rb") as f:
        transcription = client.audio.transcriptions.create(
            model="gpt-transcribe",
            file=f,
        )

    return transcription.text


def speakAurora(contentText):

    elevenlabs = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))

    audio = elevenlabs.text_to_speech.convert(
        text= contentText,
        voice_id="hpp4J3VqNfWAUOO0d1Us",
        model_id="eleven_v4",
        output_format="mp3_44100_128",
    )
    print(audio)
    return play(audio)