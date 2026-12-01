# -*- coding: utf-8 -*-
"""Source template for the portable Vortex lite CLI (no Aaron imports needed)."""

from __future__ import annotations

LITE_CLI_SOURCE = r'''# -*- coding: utf-8 -*-
"""VortexCode lite CLI — free LLM APIs (Windows 7 / Python 3.8 compatible)."""

import json
import os
import sys

try:
    import requests
except ImportError:
    print("Установите requests: python -m pip install requests")
    raise SystemExit(1)

GITHUB = "https://github.com/otingaline71-dotcom/vortex-code"
PROVIDERS = [
    ("Kilo Code", "https://api.kilo.ai/api/gateway/chat/completions", "kilo-auto/free", ""),
    ("OVHcloud", "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions", "Qwen3.8-27B", ""),
    ("LLM7.io", "https://api.llm7.io/v1/chat/completions", "codestral-latest", "LLM7_API_KEY"),
    ("Pollinations", "https://gen.pollinations.ai/v1/chat/completions", "openai-fast", "POLLINATIONS_API_KEY"),
]


def ask(messages):
    errors = []
    for name, url, model, env_key in PROVIDERS:
        headers = {"Content-Type": "application/json", "User-Agent": "AaronVortexLite/6.1"}
        key = os.environ.get(env_key, "").strip() if env_key else ""
        if key:
            headers["Authorization"] = "Bearer " + key
        try:
            r = requests.post(
                url,
                headers=headers,
                json={"model": model, "messages": messages, "temperature": 0.2, "max_tokens": 2048, "stream": False},
                timeout=(8, 60),
            )
            if r.status_code == 200:
                data = r.json()
                choices = data.get("choices") or []
                if choices:
                    content = (choices[0].get("message") or {}).get("content") or ""
                    if content.strip():
                        return content.strip(), name
            errors.append("%s: HTTP %s" % (name, r.status_code))
        except Exception as exc:
            errors.append("%s: %s" % (name, exc))
    return "", " | ".join(errors[-4:])


def banner():
    print("=" * 68)
    print("  VORTEX LITE CLI — free LLM APIs, no subscriptions")
    print("  GitHub: " + GITHUB)
    print("  Commands: /models  /exit  /help")
    print("=" * 68)


def main():
    banner()
    history = []
    while True:
        try:
            line = input("vortex> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("")
            return 0
        if not line:
            continue
        low = line.lower()
        if low in ("/exit", "/quit", "exit", "quit"):
            return 0
        if low in ("/help", "help"):
            print("Обычный текст — запрос к бесплатному пулу. /models — список, /exit — выход.")
            continue
        if low == "/models":
            for name, url, model, env_key in PROVIDERS:
                print("%-14s %-34s key=%s" % (name, model, env_key or "none"))
            continue
        history.append({"role": "user", "content": line})
        print("...")
        answer, used = ask([{"role": "system", "content": "You are a concise helpful coding assistant. Reply in the user's language."}] + history[-16:])
        if answer:
            print(answer)
            history.append({"role": "assistant", "content": answer})
        else:
            print("[free pool error] " + used)


if __name__ == "__main__":
    raise SystemExit(main())
'''
