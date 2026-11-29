from utils import recordAudio, transcribeAudio,speakAurora,writeAurora
from elevenlabs.client import ElevenLabs
from elevenlabs.play import play

from dotenv import load_dotenv
import os
load_dotenv()

elevenlabs = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))

writeAurora("Oii Aurora")

# recordAudio()
# currentTranscription = transcribeAudio()
# currentContent = writeAurora(currentTranscription)
# speakAurora(currentContent)
# print(currentTranscription)

#print("Com Stream")

#speakAurora(elevenlabs,"Meu nome é Aurora e eu trabalho no restaurante vermelhinho. Um beijo para o Muca")
