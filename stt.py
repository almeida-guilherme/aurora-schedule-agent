import asyncio
import base64
import collections
import os
import time

import numpy as np
import sounddevice as sd
import torch
from dotenv import load_dotenv
from elevenlabs import (AudioFormat, CommitStrategy, ElevenLabs,
                        RealtimeAudioOptions, RealtimeEvents)

from vad import (model, TAXA, TAMANHO_PEDACO, PEDACOS_INICIO, PEDACOS_FIM,
                 PEDACOS_TIMEOUT, PEDACOS_MAXIMO, PEDACOS_PRE_FALA,
                 LIMIAR_INICIO, LIMIAR_CONTINUA)

load_dotenv()
PEDACOS_POR_ENVIO = 4   # 4 x 32 ms = 128 ms por envio ao STT


def para_pcm16(pedacos):
    """Junta pedaços float32 (-1 a 1) e converte em bytes PCM int16."""
    audio = np.concatenate(pedacos)
    return (np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes()


async def enviar(connection, pedacos):
    await connection.send({
        "audio_base_64": base64.b64encode(para_pcm16(pedacos)).decode(),
        "sample_rate": TAXA,
    })

class TranscritorAoVivo:
    """Uma por ligação: registra os handlers uma vez e reinicia o estado a cada turno."""

    def __init__(self, connection):
        self.connection = connection
        self.loop = asyncio.get_running_loop()
        self.texto = None
        self.terminou = asyncio.Event()
        self.ultimo_envio = time.monotonic()

        # Registrados UMA vez, quando a conexão abre
        connection.on(RealtimeEvents.PARTIAL_TRANSCRIPT, self._on_parcial)
        connection.on(RealtimeEvents.COMMITTED_TRANSCRIPT, self._on_confirmado)

    def _on_parcial(self, data):
        print(f"\r[parcial] {data.get('text')}", end="", flush=True)

    def _on_confirmado(self, data):
        self.texto = data.get("text")
        self.loop.call_soon_threadsafe(self.terminou.set)

    async def _enviar(self, pedacos):
        await enviar(self.connection, pedacos)
        self.ultimo_envio = time.monotonic()

    async def manter_viva(self):
        """Tarefa de fundo: manda 100 ms de silêncio se ficar 5 s sem enviar nada."""
        silencio = [np.zeros(TAXA // 10, dtype=np.float32)]
        while True:
            await asyncio.sleep(1)
            if time.monotonic() - self.ultimo_envio > 5:
                await self._enviar(silencio)

    async def ouvir(self):
        # Estado novo para este turno
        self.texto = None
        self.terminou = asyncio.Event()

        fila = asyncio.Queue()

        def callback(indata, frames, time_info, status):
            self.loop.call_soon_threadsafe(fila.put_nowait, indata[:, 0].copy())

        model.reset_states()
        pre_fala = collections.deque(maxlen=PEDACOS_PRE_FALA)
        lote = []
        estado = "ESPERANDO"
        voz_seguida = silencio_seguido = pedacos_no_estado = 0

        with sd.InputStream(samplerate=TAXA, channels=1, dtype="float32",
                            blocksize=TAMANHO_PEDACO, callback=callback):
            while True:
                pedaco = await fila.get()
                prob = model(torch.from_numpy(pedaco), TAXA).item()
                pedacos_no_estado += 1

                if estado == "ESPERANDO":
                    pre_fala.append(pedaco)
                    voz_seguida = voz_seguida + 1 if prob > LIMIAR_INICIO else 0
                    if voz_seguida >= PEDACOS_INICIO:
                        estado = "FALANDO"
                        pedacos_no_estado = 0
                        await self._enviar(list(pre_fala))
                    elif pedacos_no_estado >= PEDACOS_TIMEOUT:
                        return None

                else:  # FALANDO
                    lote.append(pedaco)
                    silencio_seguido = 0 if prob > LIMIAR_CONTINUA else silencio_seguido + 1
                    if len(lote) >= PEDACOS_POR_ENVIO:
                        await self._enviar(lote)
                        lote = []
                    if silencio_seguido >= PEDACOS_FIM or pedacos_no_estado >= PEDACOS_MAXIMO:
                        break

        if lote:
            await self._enviar(lote)
        await self.connection.commit()
        await asyncio.wait_for(self.terminou.wait(), timeout=10)
        print()
        return self.texto