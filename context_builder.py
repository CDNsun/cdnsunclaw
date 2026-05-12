import os
from datetime import datetime, timezone

BASE_PROMPT = """You are a helpful personal AI assistant. Be concise, friendly, and helpful. Use tools when they would help."""

# Load SOUL.md
def load_soul():
    # Path to SOUL.md
    soul_path = os.path.join(os.path.dirname(__file__), "SOUL.md")
    
    # Open the file
    try:
        with open(soul_path, "r") as f:
            return f.read()
    except FileNotFoundError:
        return BASE_PROMPT

# Combine SOUL.md, skills, and current datetime into a system prompt
def build_system_prompt(active_skills):
    prompt = load_soul() # Load SOUL.md

    # Add name and descriptions of available Skills
    if active_skills:
        prompt += "\n\n## Available Skills\n"
        for skill in active_skills:
            prompt += f"### {skill['name']}\n"
            prompt += f"{skill['description']}\n\n"

    # Add current datetime
    prompt += f"\nCurrent datetime: {datetime.now(timezone.utc).isoformat()}"

    return prompt