from utils import recordAudio, transcribeAudio,speakAurora
from prompt import SYSTEM_PROMPT

speakAurora("Oi Gui")
# recordAudio()
# currentTranscription = transcribeAudio()
# print(currentTranscription)

# from dotenv import load_dotenv
# from langchain_openai import ChatOpenAI
# from langchain.agents import create_agent

# load_dotenv()  

# llm = ChatOpenAI(
#     model="gpt-4o-mini",   
#     temperature=0,
# )

# agente = create_agent(
#     model=llm,
#     tools=[],  
#     system_prompt=SYSTEM_PROMPT,
# )

# resultado = agente.invoke({"messages": [("human", currentTranscription)]})
# print(resultado["messages"][-1].content)

