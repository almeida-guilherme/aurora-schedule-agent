from dotenv import load_dotenv
import soundfile as sf
import sounddevice as sd
import numpy as np
from elevenlabs.client import ElevenLabs
from elevenlabs.play import play
import os
from openai import OpenAI
from prompt import SYSTEM_PROMPT
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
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


def speakAurora(elevenlabs,contentText,stream):
    leftover = b""

    audio = elevenlabs.text_to_speech.stream(
        text= contentText,
        voice_id="hpp4J3VqNfWAUOO0d1Us",
        model_id="eleven_flash_v2_5",
        output_format="pcm_16000",
    )
    for chunk in audio:
        if not chunk:
            continue
        data = leftover + chunk
        usable = len(data) - (len(data) % 2)
        leftover = data[usable:]
        samples = np.frombuffer(data[:usable], dtype=np.int16)
        stream.write(samples.reshape(-1, 1))

    return None


from dotenv import load_dotenv

def writeAurora(currentTranscription):
    chunks_gathered = []
    specialText = (".", "!", "?")

    llm = ChatOpenAI(
        model="gpt-4o-mini",   
        temperature=0,
        streaming=True
    )

    agente = create_agent(
        model=llm,
        tools=[],  
        system_prompt=SYSTEM_PROMPT,
    )
    for msg, metadata in agente.stream(
        {"messages": [{"role": "user", "content": currentTranscription}]},
        stream_mode="messages",
    ):
        if msg.content:
            chunks_gathered.append(msg.content)
            if msg.content.endswith(specialText):
                text_completed = "".join(chunks_gathered)
                print(text_completed.strip())
                chunks_gathered = []
                yield text_completed.strip()