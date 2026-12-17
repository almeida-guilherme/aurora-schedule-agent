import asyncio
import os
import queue
import threading

import sounddevice as sd
from dotenv import load_dotenv
from elevenlabs import ElevenLabs

from stt import TranscritorAoVivo
from utils import fetchAudio, writeAurora

load_dotenv()
elevenlabs = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))
fs = int(os.getenv("SAMPLING_FREQUENCY", 16000))
FIM = None


def handleQueue(currentTranscription, elevenlabs, audio_queue):
    try:
        for texto in writeAurora(currentTranscription):
            for sample in fetchAudio(elevenlabs, texto):
                audio_queue.put(sample)
    finally:
        audio_queue.put(FIM)

def falar(frase):
    """Fala uma frase fixa, sem passar pelo LLM."""
    with sd.OutputStream(samplerate=fs, channels=1, dtype="int16") as stream:
        for sample in fetchAudio(elevenlabs, frase):
            stream.write(sample)


def responder(transcricao):
    """Parte síncrona: LLM + TTS + reprodução (o produtor-consumidor de antes)."""
    audio_queue = queue.Queue()
    with sd.OutputStream(samplerate=fs, channels=1, dtype="int16") as stream:
        t = threading.Thread(target=handleQueue, args=(transcricao, elevenlabs, audio_queue))
        t.start()
        while True:
            current_audio = audio_queue.get()
            if current_audio is FIM:
                break
            stream.write(current_audio)
    t.join()

MAX_TURNOS = 10   # TEMPORÁRIO: só para os testes não rodarem para sempre


async def main():
    transcritor = await TranscritorAoVivo.conectar(os.getenv("ELEVENLABS_API_KEY"))
    silencios_seguidos = 0

    try:
        for turno in range(MAX_TURNOS):
            print("\nOuvindo...")
            transcricao = await transcritor.ouvir()

            if not transcricao:
                silencios_seguidos += 1
                if silencios_seguidos == 1:
                    await asyncio.to_thread(falar, "Você ainda está aí?")
                    continue
                await asyncio.to_thread(falar, "Como não ouvi mais nada, vou encerrar a ligação. Até logo!")
                break

            silencios_seguidos = 0
            print("Você:", transcricao)
            await asyncio.to_thread(responder, transcricao)

            # TEMPORÁRIO: no Marco 3, quem decide encerrar é o agente
            if "tchau" in transcricao.lower():
                break
    finally:
        await transcritor.fechar()


asyncio.run(main())