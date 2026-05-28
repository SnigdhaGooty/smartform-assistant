from langchain_core.messages import HumanMessage, AIMessage

class SimpleMemory:
    def __init__(self):
        self.history = []

    def load_memory_variables(self):
        return self.history

    def save_context(self, user_input, ai_output):
        self.history.append(HumanMessage(content=user_input))
        self.history.append(AIMessage(content=ai_output))

def create_memory():
    return SimpleMemory()