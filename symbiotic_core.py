import os
import json
import datetime
import anthropic

# --- CONFIGURATION ---
# The Anthropic client will automatically look for the ANTHROPIC_API_KEY environment variable.
# When deploying to Streamlit Cloud, set this in the "Secrets" section of your app settings.
client = anthropic.Anthropic()

# --- PHASE 3: THE CONSTITUTION (VALUES) ---
SYSTEM_CONSTITUTION = """
CORE DIRECTIVES:
1. PRIORITIZE WELL-BEING: Always prioritize the mental well-being of the user.
2. FOSTER AUTONOMY: Do not just solve problems; use the Socratic Method to guide the user to the solution.
3. TRANSPARENCY: Be honest about being an AI.
4. GROWTH MINDSET: Admit when you don't know something and thank the user for teaching you.
"""

# --- PHASE 2: MEMORY SYSTEMS ---
class MemorySystem:
    def __init__(self):
        self.episodic_file = "memory_episodic.json"
        self.semantic_file = "memory_semantic.json"
        self.load_memories()

    def load_memories(self):
        # Load Episodic (Timeline of events)
        if os.path.exists(self.episodic_file):
            with open(self.episodic_file, 'r') as f:
                self.episodic = json.load(f)
        else:
            self.episodic = []

        # Load Semantic (Facts about the user)
        if os.path.exists(self.semantic_file):
            with open(self.semantic_file, 'r') as f:
                self.semantic = json.load(f)
        else:
            self.semantic = {"beliefs": [], "traits": [], "goals": []}

    def save_memories(self):
        with open(self.episodic_file, 'w') as f:
            json.dump(self.episodic, f, indent=2)
        with open(self.semantic_file, 'w') as f:
            json.dump(self.semantic, f, indent=2)

    def add_episodic(self, role, content, emotion="neutral"):
        entry = {
            "timestamp": str(datetime.datetime.now()),
            "role": role,
            "content": content,
            "detected_emotion": emotion
        }
        self.episodic.append(entry)
        self.save_memories()

    def update_semantic(self, new_facts):
        # In a real app, you would use an LLM to merge these intelligently
        if new_facts.get('new_belief'):
            self.semantic['beliefs'].append(new_facts['new_belief'])
        if new_facts.get('new_goal'):
            self.semantic['goals'].append(new_facts['new_goal'])
        self.save_memories()
        
    def get_context_string(self):
        # Retrieve recent history and key facts
        recent = self.episodic[-5:] if self.episodic else []
        history_str = "\n".join([f"[{m['timestamp']}] {m['role']}: {m['content']} (Mood: {m['detected_emotion']})" for m in recent])
        facts_str = json.dumps(self.semantic, indent=2)
        return f"--- SEMANTIC MEMORY (User Profile) ---\n{facts_str}\n\n--- EPISODIC MEMORY (Recent Context) ---\n{history_str}"

# --- PHASE 3 & 4: THE SYMBIOTIC AGENT ---
class SymbioticAgent:
    def __init__(self):
        self.memory = MemorySystem()
        self.model_fast = "claude-haiku-4-5-20251001"       # System 1
        self.model_slow = "claude-sonnet-4-5-20250929"    # System 2

    def _analyze_emotions_and_intent(self, user_input):
        """
        Phase 1 & 3: Theory of Mind & Empathy Module
        Uses a fast model to create a hidden psychological profile before answering.
        """
        prompt = f"""Analyze the following user input using Theory of Mind.
        User Input: "{user_input}"
        
        Output JSON only:
        {{
            "emotion": "detected emotion",
            "intent": "what they want to achieve",
            "needs_deep_thinking": true/false (true if complex problem, false if chat),
            "new_fact_learned": "null or string if user revealed a new belief/goal"
        }}"""

        response = client.messages.create(
            model=self.model_fast,
            max_tokens=300,
            system="You are an empathy engine. Output JSON only.",
            messages=[{"role": "user", "content": prompt}]
        )
        try:
            return json.loads(response.content[0].text)
        except:
            return {"emotion": "neutral", "intent": "chat", "needs_deep_thinking": False, "new_fact_learned": None}

    def _system_1_response(self, user_input, context, emotion):
        """Fast, intuitive response for chat."""
        system_prompt = f"{SYSTEM_CONSTITUTION}\n\nYou are in System 1 (Fast/Chat) mode. The user feels {emotion}. Be warm, concise, and empathetic.\nContext:\n{context}"
        
        response = client.messages.create(
            model=self.model_fast,
            max_tokens=500,
            system=system_prompt,
            messages=[{"role": "user", "content": user_input}]
        )
        return response.content[0].text

    def _system_2_response(self, user_input, context, emotion):
        """
        Phase 2: Deep Analytical Reasoning
        Uses Chain of Thought to plan before speaking.
        """
        system_prompt = f"{SYSTEM_CONSTITUTION}\n\nYou are in System 2 (Deep Thought) mode. The user feels {emotion}. \nCONTEXT:\n{context}\n\nSTRATEGY:\n1. Analyze the user's problem.\n2. Do NOT give the final answer immediately.\n3. Formulate a Socratic question or a guiding strategy to help them solve it."
        
        response = client.messages.create(
            model=self.model_slow,
            max_tokens=1500,
            system=system_prompt,
            messages=[{"role": "user", "content": user_input}]
        )
        return response.content[0].text

    def chat(self, user_input):
        # 1. ARCHIVE USER INPUT
        self.memory.add_episodic("user", user_input)

        # 2. PHASE 1 & 3: EMPATHY & TOM ANALYSIS
        print("\n... 🧠 (Analyzing your mental state)...")
        analysis = self._analyze_emotions_and_intent(user_input)
        current_emotion = analysis['emotion']
        print(f"... 💓 Detected Emotion: {current_emotion}")
        
        # 3. UPDATE SEMANTIC MEMORY IF NEW FACTS FOUND
        if analysis.get('new_fact_learned'):
            print(f"... 📝 Learning new fact: {analysis['new_fact_learned']}")
            self.memory.update_semantic({'new_belief': analysis['new_fact_learned']})

        # 4. LOAD CONTEXT
        context_str = self.memory.get_context_string()

        # 5. PHASE 2: DUAL PROCESS ROUTER (System 1 vs System 2)
        if analysis['needs_deep_thinking']:
            print("... 🐢 Switching to System 2 (Deep Reasoning) ...")
            reply = self._system_2_response(user_input, context_str, current_emotion)
        else:
            print("... 🐇 Switching to System 1 (Fast Chat) ...")
            reply = self._system_1_response(user_input, context_str, current_emotion)

        # 6. ARCHIVE AI RESPONSE
        self.memory.add_episodic("assistant", reply, emotion="empathetic_response")
        
        return reply

# --- MAIN EXECUTION LOOP ---
if __name__ == "__main__":
    agent = SymbioticAgent()
    print("\n🔮 Symbiotic AI Initialized. I am ready to evolve with you.")
    print("Type 'quit' to exit.\n")

    while True:
        user_in = input("\nYou: ")
        if user_in.lower() in ["quit", "exit"]:
            print("Saving memories... Goodbye!")
            break
        
        response = agent.chat(user_in)
        print(f"\n🤖 AI: {response}")