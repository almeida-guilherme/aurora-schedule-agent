import collections
import queue

import numpy as np
import sounddevice as sd
import soundfile as sf
import torch
from silero_vad import load_silero_vad

# --- Configuração ---
TAXA = 16000
TAMANHO_PEDACO = 512
MS_POR_PEDACO = TAMANHO_PEDACO / TAXA * 1000   # 32 ms

def ms_para_pedacos(ms):
    return int(ms / MS_POR_PEDACO)

PEDACOS_INICIO = ms_para_pedacos(160)      # voz seguida para começar
PEDACOS_FIM = ms_para_pedacos(1200)         # silêncio seguido para terminar
PEDACOS_TIMEOUT = ms_para_pedacos(5000)    # ninguém falou
PEDACOS_MAXIMO = ms_para_pedacos(15000)    # fala longa demais
PEDACOS_PRE_FALA = ms_para_pedacos(320)    # áudio guardado antes da confirmação

LIMIAR_INICIO = 0.5     # mais difícil começar...
LIMIAR_CONTINUA = 0.35  # ...do que continuar (histerese)

model = load_silero_vad(onnx=True)


def gravar_com_vad():
    model.reset_states()
    fila = queue.Queue()

    def callback(indata, frames, time_info, status):
        if status:
            print(status)
        fila.put(indata[:, 0].copy())

    pre_fala = collections.deque(maxlen=PEDACOS_PRE_FALA)
    gravados = []
    estado = "ESPERANDO"
    voz_seguida = 0
    silencio_seguido = 0
    pedacos_no_estado = 0

    with sd.InputStream(samplerate=TAXA, channels=1, dtype="float32",
                        blocksize=TAMANHO_PEDACO, callback=callback):
        while True:
            pedaco = fila.get()
            prob = model(torch.from_numpy(pedaco), TAXA).item()
            pedacos_no_estado += 1

            if estado == "ESPERANDO":
                pre_fala.append(pedaco)
                e_voz = prob > LIMIAR_INICIO
                voz_seguida = voz_seguida + 1 if e_voz else 0
                print("█" if e_voz else ".", end="", flush=True)

                if voz_seguida >= PEDACOS_INICIO:
                    print(" [FALANDO] ", end="", flush=True)
                    gravados = list(pre_fala)      # começa com o áudio de antes
                    estado = "FALANDO"
                    pedacos_no_estado = 0
                elif pedacos_no_estado >= PEDACOS_TIMEOUT:
                    print("\n[TIMEOUT: ninguém falou]")
                    return None

            else:  # FALANDO
                gravados.append(pedaco)            # guarda tudo, até o silêncio
                e_voz = prob > LIMIAR_CONTINUA
                silencio_seguido = 0 if e_voz else silencio_seguido + 1
                print("█" if e_voz else ".", end="", flush=True)

                if silencio_seguido >= PEDACOS_FIM:
                    print("\n[TERMINOU]")
                    break
                if pedacos_no_estado >= PEDACOS_MAXIMO:
                    print("\n[LIMITE MÁXIMO]")
                    break

    return np.concatenate(gravados)