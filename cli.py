"""cli.py — Simple command-line chatbot for local testing.

    python ui/cli.py

Commands:
    /exit   quit
    /reset  clear the chat history (no memory yet, placeholder)
    /help   show this help
"""
from __future__ import annotations

import sys
from pathlib import Path

# Allow running from anywhere
sys.path.insert(0, str(Path(__file__).parent.parent))

from api.rag import RAGEngine


BANNER = """
╔════════════════════════════════════════════════════════════════╗
║   Lead Petroleum — AI Product Assistant (local CLI)           ║
║   Ask about any product, spec, or get a recommendation.       ║
║   Commands: /exit  /reset  /help                              ║
╚════════════════════════════════════════════════════════════════╝
"""

HELP = """
Example questions:
  • What oil should I use for my diesel truck with API CK-4 requirement?
  • Tell me about LEAD YOTTA 15000
  • Compare MEGA 7000 and GIGA 10000
  • What's the pour point of YOTTA 15000?
  • What products do you have for motorcycles?
  • What certifications does Lead Petroleum hold?
"""


def main() -> int:
    print(BANNER)
    print("Loading engine (first call may take a few seconds)...\n")
    engine = RAGEngine()

    while True:
        try:
            query = input("\n🧑  You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return 0

        if not query:
            continue

        if query.startswith("/"):
            cmd = query.lower()
            if cmd in ("/exit", "/quit"):
                print("Goodbye.")
                return 0
            if cmd == "/help":
                print(HELP)
                continue
            if cmd == "/reset":
                print("(History reset — this version is stateless)")
                continue
            print(f"Unknown command: {query}")
            continue

        print("\n🤖  Assistant: ", end="", flush=True)
        try:
            for token in engine.stream(query):
                print(token, end="", flush=True)
            print()  # newline after streaming
        except Exception as e:
            print(f"\n\n⚠️  Error: {e}")
            print("Is Ollama running?  Start it with:  ollama serve")
            print(f"Did you pull the model?  ollama pull {engine.llm.model if hasattr(engine.llm, 'model') else 'llama3.2:3b'}")


if __name__ == "__main__":
    sys.exit(main())
