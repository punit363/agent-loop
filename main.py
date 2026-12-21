from provider import ask_llm

prompt = input("You: ")
answer = ask_llm(prompt)

print("Agent: ",answer)