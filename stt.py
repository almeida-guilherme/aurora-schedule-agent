import asyncio
import base64
import collections
import json
import time

import numpy as np
import sounddevice as sd
import torch
import websockets

from vad import (model, TAXA, TAMANHO_PEDACO, PEDACOS_INICIO, PEDACOS_TIMEOUT,
                 PEDACOS_PRE_FALA, LIMIAR_INICIO, LIMIAR_CONTINUA, ms_para_pedacos)

URL = ("wss://api.elevenlabs.io/v1/speech-to-text/realtime"
       "?model_id=scribe_v3_live&audio_format=pcm_16000"
       "&commit_strategy=turn_prediction&end_of_turn_threshold=0.9"
       "&language_code=pt")

PEDACOS_POR_ENVIO = 4                            # 128 ms por envio
PEDACOS_SEGURANCA = ms_para_pedacos(3000)        # 3 s de silêncio: força o commit
PEDACOS_MAXIMO_TURNO = ms_para_pedacos(30000)    # 30 s de fala: força o commit


def para_pcm16(pedacos):
    audio = np.concatenate(pedacos)
    return (np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes()


class TranscritorAoVivo:
    """Uma por ligação. O VAD local decide o COMEÇO da fala; o servidor decide o FIM."""

    def __init__(self, ws):
        self.ws = ws
        self.texto = None
        self.terminou = asyncio.Event()
        self.falando = False
        self.ultimo_envio = time.monotonic()
        self._tarefas = []

    @classmethod
    async def conectar(cls, api_key):
        ws = await websockets.connect(URL, additional_headers={"xi-api-key": api_key})
        transcritor = cls(ws)
        transcritor._tarefas = [
            asyncio.create_task(transcritor._receber()),
            asyncio.create_task(transcritor._manter_viva()),
        ]
        return transcritor

    async def fechar(self):
        for tarefa in self._tarefas:
            tarefa.cancel()
        await self.ws.close()

    # ---------- Tarefas de fundo ----------

    async def _receber(self):
        async for mensagem in self.ws:
            dados = json.loads(mensagem)
            tipo = dados.get("message_type", "")

            if tipo == "partial_transcript" and self.falando and dados.get("text"):
                prob = dados.get("turn_probability", 0)
                print(f"\r[{prob:.2f}] {dados['text']}", end="", flush=True)

            elif tipo == "committed_transcript" and self.falando:
                self.texto = dados.get("text")
                self.terminou.set()

            elif "error" in tipo:
                print("\n[erro do STT]", dados)
                self.terminou.set()

    async def _manter_viva(self):
        silencio = [np.zeros(TAXA // 10, dtype=np.float32)]
        while True:
            await asyncio.sleep(1)
            if time.monotonic() - self.ultimo_envio > 5:
                await self._enviar(silencio)

    async def _enviar(self, pedacos, commit=False):
        await self.ws.send(json.dumps({
            "message_type": "input_audio_chunk",
            "audio_base_64": base64.b64encode(para_pcm16(pedacos)).decode() if pedacos else "",
            "commit": commit,
            "sample_rate": TAXA,
        }))
        self.ultimo_envio = time.monotonic()

    # ---------- Um turno ----------

    async def ouvir(self):
        self.texto = None
        self.terminou = asyncio.Event()
        self.falando = False

        loop = asyncio.get_running_loop()
        fila = asyncio.Queue()

        def callback(indata, frames, time_info, status):
            loop.call_soon_threadsafe(fila.put_nowait, indata[:, 0].copy())

        model.reset_states()
        pre_fala = collections.deque(maxlen=PEDACOS_PRE_FALA)
        lote = []
        voz_seguida = silencio_seguido = pedacos_no_estado = 0

        with sd.InputStream(samplerate=TAXA, channels=1, dtype="float32",
                            blocksize=TAMANHO_PEDACO, callback=callback):
            while not self.terminou.is_set():
                pedaco = await fila.get()
                prob = model(torch.from_numpy(pedaco), TAXA).item()
                pedacos_no_estado += 1

                if not self.falando:  # ESPERANDO: só o VAD decide
                    pre_fala.append(pedaco)
                    voz_seguida = voz_seguida + 1 if prob > LIMIAR_INICIO else 0
                    if voz_seguida >= PEDACOS_INICIO:
                        self.falando = True
                        pedacos_no_estado = 0
                        await self._enviar(list(pre_fala))
                    elif pedacos_no_estado >= PEDACOS_TIMEOUT:
                        return None

                else:  # FALANDO: manda tudo e deixa o servidor decidir o fim
                    lote.append(pedaco)
                    silencio_seguido = 0 if prob > LIMIAR_CONTINUA else silencio_seguido + 1
                    if len(lote) >= PEDACOS_POR_ENVIO:
                        await self._enviar(lote)
                        lote = []
                    if silencio_seguido >= PEDACOS_SEGURANCA:
                        print("\n[segurança: 3 s de silêncio]")
                        await self._enviar([], commit=True)
                        break
                    if pedacos_no_estado >= PEDACOS_MAXIMO_TURNO:
                        print("\n[segurança: limite máximo de fala]")
                        await self._enviar([], commit=True)
                        break

        await asyncio.wait_for(self.terminou.wait(), timeout=10)
        print()
        return self.texto