"""Die getesteten Systeme. Jedes bekommt denselben Satz und dasselbe Testhaus.

Ergebnis je Satz: {"speech": Antworttext, "changes": was sich im Zuhause geändert hat, "ms": Zeit, "handled": bool}
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
import urllib.request
from pathlib import Path

from .score import LIMIT_S


def post(url: str, body: dict, timeout: float = 300) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


# Public model version, named like other model families (see docs/frija-training-data.md).
FRIJA_NAME = "Haglo Frija 1"


class HomeAssistantAgent:
    """Home Assistant selbst: der eingebaute Assist-Agent (Satzvorlagen + home-assistant-intents) oder –
    mit agent_id – jeder andere in diesem HA eingerichtete Konversations-Agent (z. B. ein LLM über Ollama)."""

    def __init__(self, url: str, agent_id: str | None = None, lang: str = "de"):
        self.url, self.agent_id, self.lang = url, agent_id, lang
        self.name = f"Home Assistant ({agent_id})" if agent_id else "Home Assistant Assist (eingebaut)"

    def describe(self) -> dict:
        return {"system": "home_assistant", "agent_id": self.agent_id or "conversation.home_assistant"}

    def ask(self, turns: list[str]) -> dict:
        r = post(self.url + "/api/bench/converse", {"turns": turns, "language": self.lang, "agent_id": self.agent_id})
        handled = r.get("response_type") != "error"
        return {"speech": r["speech"], "changes": r["changes"], "ms": r["ms"], "handled": handled}


class HagloLocal:
    """HAGLO Frija: Code aus der Haglo-Assist-App (local_ai.py), optional mit dem HAGLO-Frija-Modell über
    einen llama.cpp-Server. Gibt Frija einen Satz ab (in der App ginge er an die Cloud), zählt er hier
    als „nicht erkannt“ – getestet wird nur, was lokal auf dem Gerät passiert."""

    def __init__(self, url: str, src: str, llm: str | None = None):
        sys.path.insert(0, str(Path(src).resolve()))
        import local_ai  # noqa: PLC0415
        import server  # noqa: PLC0415
        self.local_ai, self.server = local_ai, server
        self.url, self.llm = url, llm
        self.name = FRIJA_NAME + ("" if llm else " (rules only)")
        self.loop = asyncio.new_event_loop()
        self.session = None
        self.ai = None
        if llm:
            host, port = llm.rsplit(":", 1)
            local_ai.PORT = int(port)
            if "127.0.0.1" not in host and "localhost" not in host:
                raise ValueError("Der Modell-Server muss auf diesem Rechner laufen (127.0.0.1)")

    def describe(self) -> dict:
        info = {"system": "haglo_local", "model": bool(self.llm)}
        if self.llm:
            try:
                props = get(self.llm + "/props")
                info["model_path"] = Path(props.get("model_path", "")).name
            except Exception:
                pass
        return info

    async def _ask_all(self, turns: list[str]) -> dict:
        """Mehrere Sätze nacheinander: Frija versteht jeden Satz für sich (ohne Gesprächsverlauf)."""
        out, total_ms, changes = None, 0.0, {}
        for i, text in enumerate(turns):
            out = await self._ask(text, first=(i == 0))
            total_ms += out["ms"] or 0
            changes = out["changes"] or changes
        return {**out, "changes": changes, "ms": total_ms}

    async def _ask(self, text: str, first: bool = True) -> dict:
        import aiohttp  # noqa: PLC0415
        if self.session is None:
            self.session = aiohttp.ClientSession()
            self.ai = self.local_ai.LocalAI(self.session)
            self.ai.status = "bereit" if self.llm else "aus"
            self.ai.short = True
        la, srv = self.local_ai, self.server
        data = get(self.url + "/api/bench/states" + ("" if first else "?reset=0"))
        states, areas = data["states"], data["areas"]
        t0 = time.perf_counter()
        none = {"speech": "", "changes": {}, "handled": False}
        if srv.is_complex(text) and not (la.PLAN.search(text) or la.DASH_CUE.search(text) or la.time_cue(text)):
            return {**none, "ms": (time.perf_counter() - t0) * 1000}
        res = await self.ai.understand(text, states, areas, use_model=bool(self.llm))
        ms = (time.perf_counter() - t0) * 1000
        if not res:
            return {**none, "ms": ms}
        by_id = {s["entity_id"]: s for s in states}
        kind = res["kind"]
        if kind in ("answer", "question", "automation", "dashboard"):
            # Automationen/Dashboards werden erst nach Bestätigung angelegt – sofort ändert sich nichts
            return {"speech": res.get("text", ""), "changes": {}, "ms": ms, "handled": True}
        acts = res["actions"]
        if srv.check_actions(acts, by_id):
            return {**none, "ms": ms}
        if any(srv.risky_action(a, by_id) for a in acts):
            return {"speech": "Bestätigung nötig: " + res.get("text", ""), "changes": {}, "ms": ms, "handled": True}
        if kind == "timer":
            now = res.get("now") or []
            r = post(self.url + "/api/bench/run_actions", {"actions": now, "reset": False}) if now else {"changes": {}}
            return {"speech": res["text"], "changes": r["changes"], "ms": ms, "handled": True}
        r = post(self.url + "/api/bench/run_actions", {"actions": acts, "reset": False})
        return {"speech": res.get("text", ""), "changes": r["changes"], "ms": ms, "handled": True,
                **({"errors": r["errors"]} if r.get("errors") else {})}

    def ask(self, turns: list[str]) -> dict:
        return self.loop.run_until_complete(self._ask_all(turns))

    def close(self):
        if self.session:
            self.loop.run_until_complete(self.session.close())


# ---------------------------------------------------------------------------
# Sprachmodelle über eine API (Cloud). Alle LLMs bekommen denselben kurzen Standard-Prompt (bench/prompt_de.txt),
# die Geräteliste des Testhauses und genau ein Werkzeug. Der Prompt ist absichtlich knapp: getestet wird das Modell,
# nicht die Prompt-Kunst. Er ist Teil der Methode und versioniert.

PROMPTS = {lang: (Path(__file__).parent / f"prompt_{lang}.txt").read_text(encoding="utf-8") for lang in ("de", "en")}
PROMPT = PROMPTS["de"]
HOUSE_HEAD = {"de": "Geräte (entity_id | Name | Raum | Zustand | Details):\n",
              "en": "Devices (entity_id | name | area | state | details):\n"}
ATTR_SHOW = ("brightness", "color_mode", "current_position", "temperature", "current_temperature", "hvac_modes",
             "percentage", "volume_level", "media_title", "unit_of_measurement", "device_class", "min_temp", "max_temp")
TOOL = {
    "name": "geraete_steuern",
    "description": "Führt Home-Assistant-Dienstaufrufe im Zuhause aus. Nur aufrufen, wenn wirklich etwas geschaltet werden soll.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["aufrufe"],
        "properties": {"aufrufe": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["action", "entity_id", "data_json"],
            "properties": {
                "action": {"type": "string", "description": "z. B. light.turn_on, cover.set_cover_position, climate.set_temperature"},
                "entity_id": {"type": "string"},
                "data_json": {"type": "string", "description": "weitere Daten als JSON-Objekt, z. B. {\"brightness_pct\": 30}, sonst {}"},
            }}}},
    },
}


def house_text(states: list[dict], areas: dict) -> str:
    """Geräteliste kompakt, eine Zeile je Gerät (spart Tokens)."""
    lines = []
    for s in sorted(states, key=lambda s: (areas.get(s["entity_id"], "~"), s["entity_id"])):
        a = s.get("attributes", {})
        extra = {k: a[k] for k in ATTR_SHOW if k in a and a[k] is not None}
        if "hs_color" in a:
            extra["farbfaehig"] = True
        names = [a.get("friendly_name", "")]
        lines.append(f"{s['entity_id']} | {' / '.join(n for n in names if n)} | {areas.get(s['entity_id'], '-')} | "
                     f"{s['state']}" + (f" | {json.dumps(extra, ensure_ascii=False)}" if extra else ""))
    return "\n".join(lines)


class ClaudeAgent:
    """Claude-Modelle von Anthropic über die Messages API (Cloud). Zugangsdaten wie beim offiziellen SDK
    (ANTHROPIC_API_KEY oder `ant auth login`). Systemprompt + Geräteliste werden gecacht (Prompt Caching)."""

    PRICES = {  # USD je Million Tokens: Eingabe, Ausgabe, Cache-Lesen, Cache-Schreiben (Stand 12/2026)
        "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
        "claude-sonnet-5-5": (2.0, 10.0, 0.10, 2.5),
        "claude-opus-5-5": (4.0, 20.0, 0.20, 5.0),
    }

    def __init__(self, url: str, model: str, effort: str | None = None, lang: str = "de"):
        import anthropic  # noqa: PLC0415
        self.lang = lang
        self.client = anthropic.Anthropic(max_retries=6)
        self.url, self.model, self.effort = url, model, effort
        self.name = {"claude-haiku-5-5": "Claude Haiku 5.5", "claude-sonnet-5-5": "Claude Sonnet 5.5",
                     "claude-opus-5-5": "Claude Opus 5.5"}.get(model, model)
        self.usage = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
        self._house = None

    def describe(self) -> dict:
        p = self.PRICES.get(self.model)
        cost = None
        if p:
            u = self.usage
            cost = round((u["input"] * p[0] + u["output"] * p[1] + u["cache_read"] * p[2] + u["cache_write"] * p[3]) / 1e6, 4)
        return {"system": "llm_api", "provider": "anthropic", "model": self.model, "effort": self.effort or "standard",
                "lokal": False, "usage": self.usage, "kosten_usd": cost}

    def _call(self, system: list, messages: list):
        kw = {}
        if self.effort:
            kw["output_config"] = {"effort": self.effort}
        with self.client.messages.stream(model=self.model, max_tokens=32000, system=system, tools=[TOOL],
                                         tool_choice={"type": "auto"}, messages=messages, **kw) as st:
            msg = st.get_final_message()
        u = msg.usage
        self.usage["input"] += u.input_tokens or 0
        self.usage["output"] += u.output_tokens or 0
        self.usage["cache_read"] += u.cache_read_input_tokens or 0
        self.usage["cache_write"] += u.cache_creation_input_tokens or 0
        return msg

    def ask(self, turns: list[str]) -> dict:
        data = get(self.url + "/api/bench/states")  # setzt das Haus zurück
        house = house_text([s for s in data["states"] if s.get("exposed", True)], data["areas"])
        system = [{"type": "text", "text": PROMPTS[self.lang]}, {"type": "text", "text": HOUSE_HEAD[self.lang] + house,
                                                       "cache_control": {"type": "ephemeral"}}]
        messages, speech, changes, times, handled = [], "", {}, [], False
        for text in turns:
            if messages and messages[-1]["role"] == "user":  # Werkzeug-Ergebnis + nächster Satz in einer Nachricht
                messages[-1]["content"].append({"type": "text", "text": text})
            else:
                messages.append({"role": "user", "content": text})
            t0 = time.perf_counter()
            msg = self._call(system, messages)
            times.append((time.perf_counter() - t0) * 1000)
            if msg.stop_reason == "refusal":
                speech = "(abgelehnt)"
                messages.append({"role": "assistant", "content": "Das kann ich nicht tun."})
                continue
            speech = " ".join(b.text for b in msg.content if b.type == "text").strip()
            calls = [b for b in msg.content if b.type == "tool_use"]
            messages.append({"role": "assistant", "content": msg.content})
            if calls:
                acts = []
                for b in calls:
                    for c in b.input.get("aufrufe", []):
                        try:
                            extra = json.loads(c.get("data_json") or "{}")
                        except ValueError:
                            extra = {}
                        acts.append({"action": c["action"], "data": extra if isinstance(extra, dict) else {},
                                     "target": {"entity_id": c["entity_id"]}})
                r = post(self.url + "/api/bench/run_actions", {"actions": acts, "reset": False})
                changes = r["changes"]
                handled = True
                res = "Ausgeführt." + (" Fehler: " + "; ".join(r["errors"]) if r.get("errors") else "")
                messages.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": b.id, "content": res}
                                                              for b in calls]})
                if not speech:
                    speech = "(ausgeführt)"
            elif speech:
                handled = True
        return {"speech": speech, "changes": changes, "ms": sum(times), "turn_ms": times, "handled": handled}


class LimitReached(RuntimeError):
    """Nutzungsgrenze des Abos erreicht: Lauf sauber beenden, bisherige Ergebnisse behalten."""


_FIELD = TOOL["input_schema"]["properties"]["aufrufe"]["items"]["properties"]
SCHEMA = {  # same hints as in the tool definition, otherwise models leave out the domain ("turn_off" instead of "light.turn_off")
    "type": "object", "additionalProperties": False, "required": ["aufrufe", "antwort"],
    "properties": {
        "aufrufe": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["action", "entity_id", "data"],
            "properties": {"action": _FIELD["action"], "entity_id": _FIELD["entity_id"],
                           "data": {"type": "object", "description": _FIELD["data_json"]["description"].replace("als JSON-Objekt, ", "")}}}},
        "antwort": {"type": "string"},
    },
}
CLI_FORMAT_DE = ("\n\nAntwortformat: Gib ausschließlich das verlangte JSON zurück. „aufrufe“ = Liste der "
              "Home-Assistant-Dienstaufrufe, die jetzt ausgeführt werden sollen (leer, wenn nichts geschaltet wird; "
              "„data“ z. B. {\"brightness_pct\": 30}, sonst {}). „antwort“ = dein kurzer Satz an den Nutzer.")
CLI_FORMAT = {"de": CLI_FORMAT_DE, "en": (
    "\n\nResponse format: return only the requested JSON. \"aufrufe\" = list of Home Assistant service calls to run "
    "now (empty if nothing should be switched; \"data\" e.g. {\"brightness_pct\": 30}, otherwise {}). \"antwort\" = your "
    "short sentence to the user.")}
CLI_MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}


def cli_events(stdout: str) -> tuple[dict, list[dict]]:
    """Result object of `claude -p` and every structured output the model has handed in, in order. The CLI prints
    one message per line (stream-json)."""
    data = [json.loads(line) for line in stdout.splitlines() if line.strip()]
    outputs = [b.get("input") or {} for e in data if e.get("type") == "assistant"
               for b in (e.get("message") or {}).get("content") or [] if b.get("type") == "tool_use" and b.get("name") == "StructuredOutput"]
    return next((e for e in reversed(data) if e.get("type") == "result"), {"is_error": True, "result": "no result"}), outputs


class ClaudeCodeAgent:
    """Claude-Modelle über Claude Code im Kopflos-Modus (`claude -p`), z. B. mit einem Claude-Abo statt API-Schlüssel.

    Fair zur API-Variante: derselbe Standard-Prompt, dieselbe Geräteliste, ein Satz je Aufruf (keine Bündelung,
    damit kein Satz die Antwort auf einen anderen beeinflusst). Claude Codes eigener Systemprompt wird durch
    --system-prompt ersetzt, alle Werkzeuge und MCP-Server sind aus. Statt eines Werkzeugs liefert das Modell die
    Dienstaufrufe als festes JSON (--json-schema). Bei Gesprächen über mehrere Sätze bekommt das Modell den
    bisherigen Verlauf als Text. Zeiten enthalten den Start von Claude Code und sind nicht mit API-Zeiten vergleichbar."""

    def __init__(self, url: str, model: str, effort: str | None = None, cli: str = "claude", lang: str = "de", raw_log: str | None = None):
        self.lang = lang
        import shutil  # noqa: PLC0415
        import tempfile  # noqa: PLC0415
        self.url, self.model, self.effort = url, CLI_MODELS.get(model, model), effort
        self.cli = shutil.which(cli) or cli
        self.cwd = tempfile.mkdtemp(prefix="bench-cc-")  # leerer Ordner: keine CLAUDE.md, keine Projekt-Einstellungen
        self.name = {"claude-haiku-5-5": "Claude Haiku 5.5", "claude-sonnet-5-5": "Claude Sonnet 5.5",
                     "claude-opus-5-5": "Claude Opus 5.5"}.get(self.model, self.model)
        self.usage = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
        self.calls, self.raw_log = 0, raw_log

    def describe(self) -> dict:
        return {"system": "llm_claude_code", "provider": "anthropic", "model": self.model,
                "effort": self.effort or "standard", "lokal": False, "weg": "Claude Code (claude -p)",
                "aufrufe": self.calls, "usage": self.usage}

    def _call(self, system: str, prompt: str) -> dict:
        import subprocess  # noqa: PLC0415
        cmd = [self.cli, "-p", "--model", self.model, "--tools", "", "--strict-mcp-config", "--setting-sources", "project",
               "--no-session-persistence", "--system-prompt", system, "--json-schema", json.dumps(SCHEMA),
               "--output-format", "stream-json", "--verbose"]
        if self.effort:
            cmd += ["--effort", self.effort]
        for attempt in range(3):
            self.calls += 1
            t0 = time.perf_counter()
            try:
                p = subprocess.run(cmd + [prompt], cwd=self.cwd, capture_output=True, text=True, timeout=LIMIT_S + 1)
            except subprocess.TimeoutExpired:  # too late to count, so do not wait for the rest
                self.took = (time.perf_counter() - t0) * 1000
                return {"aufrufe": [], "antwort": ""}
            self.took = (time.perf_counter() - t0) * 1000
            if self.raw_log:
                with open(self.raw_log, "a", encoding="utf-8") as f:
                    f.write(p.stdout + "\n")
            try:
                r, outputs = cli_events(p.stdout)
            except ValueError:
                r, outputs = {"is_error": True, "result": (p.stdout + p.stderr)[-500:]}, []
            msg = str(r.get("result", ""))
            if r.get("is_error"):
                low = msg.lower()
                if "limit" in low or "usage" in low or "rate" in low:
                    raise LimitReached(msg[:300])
                if "auth" in low or "log in" in low or "login" in low:
                    raise LimitReached("Claude Code ist nicht angemeldet: " + msg[:200])
                time.sleep(5 * (attempt + 1))
                continue
            u = r.get("usage") or {}
            self.usage["input"] += u.get("input_tokens") or 0
            self.usage["output"] += u.get("output_tokens") or 0
            self.usage["cache_read"] += u.get("cache_read_input_tokens") or 0
            self.usage["cache_write"] += u.get("cache_creation_input_tokens") or 0
            out = r.get("structured_output")
            if out is None:
                try:
                    out = json.loads(msg[msg.find("{"): msg.rfind("}") + 1])
                except ValueError:
                    out = {"aufrufe": [], "antwort": msg}
            if len(outputs) > 1:  # kept in the result file: what the model handed in before its last answer
                self.earlier += [o.get("aufrufe") for o in outputs[:-1]]
            return out
        return {"aufrufe": [], "antwort": "Fehler: " + msg[:200]}

    def ask(self, turns: list[str]) -> dict:
        data = get(self.url + "/api/bench/states")  # setzt das Haus zurück
        house = house_text([s for s in data["states"] if s.get("exposed", True)], data["areas"])
        system = PROMPTS[self.lang] + CLI_FORMAT[self.lang] + "\n\n" + HOUSE_HEAD[self.lang] + house
        history, speech, changes, times, handled = [], "", {}, [], False
        calls, errors, self.earlier = [], [], []
        for text in turns:
            prompt = text
            if history:
                head, new = (("Bisheriges Gespräch:\n", "\n\nNeuer Satz des Nutzers: ") if self.lang == "de"
                             else ("Conversation so far:\n", "\n\nNew user message: "))
                prompt = head + "\n".join(history) + new + text
            out = self._call(system, prompt)
            times.append(self.took)
            speech = str(out.get("antwort", "")).strip()
            acts = [{"action": c.get("action", ""), "data": c.get("data") if isinstance(c.get("data"), dict) else {},
                     "target": {"entity_id": c.get("entity_id", "")}} for c in out.get("aufrufe") or [] if c.get("action")]
            calls.append(acts)
            done = ""
            if acts:
                r = post(self.url + "/api/bench/run_actions", {"actions": acts, "reset": False})
                changes, handled = r["changes"], True
                errors += r.get("errors") or []
                done = (" [ausgeführt: " if self.lang == "de" else " [executed: ") + ", ".join(f"{a['action']} {a['target']['entity_id']}" for a in acts) + "]"
            elif speech:
                handled = True
            who = ("Nutzer", "Assistent") if self.lang == "de" else ("User", "Assistant")
            history += [f"{who[0]}: {text}", f"{who[1]}: {speech}{done}"]
        return {"speech": speech, "changes": changes, "ms": sum(times), "turn_ms": times, "handled": handled, "calls": calls, "errors": errors,
                **({"earlier_outputs": self.earlier} if self.earlier else {})}


class OpenAICompatAgent:
    """Any model behind an OpenAI-compatible chat API: local (Ollama, llama.cpp server, vLLM, LM Studio) or cloud.
    Same standard prompt, device list and single tool as every other LLM; one sentence per request.
    Set --base-url (e.g. http://127.0.0.1:11434/v1 for Ollama) and, if needed, the API key in OPENAI_API_KEY."""

    def __init__(self, url: str, model: str, base_url: str, lang: str = "de", local: bool | None = None):
        import os  # noqa: PLC0415
        self.url, self.model, self.base, self.lang = url, model, base_url.rstrip("/"), lang
        self.key = os.environ.get("OPENAI_API_KEY", "")
        self.max_tokens = 384
        self.local = local if local is not None else any(h in self.base for h in ("127.0.0.1", "localhost", "192.168.", "10."))
        self.name = model
        self.usage = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}

    def describe(self) -> dict:
        return {"system": "llm_openai_compatible", "model": self.model, "lokal": self.local, "usage": self.usage}

    def _call(self, messages: list) -> dict:
        tool = {"type": "function", "function": {"name": TOOL["name"], "description": TOOL["description"],
                                                 "parameters": TOOL["input_schema"]}}
        body = {"model": self.model, "messages": messages, "tools": [tool], "tool_choice": "auto", "temperature": 0}
        if self.local:   # kleine lokale Modelle können sich in Endlosschleifen verlieren – Antworten sind kurz
            body["max_tokens"] = self.max_tokens
        req = urllib.request.Request(self.base + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json",
                                              **({"Authorization": f"Bearer {self.key}"} if self.key else {})})
        with urllib.request.urlopen(req, timeout=600) as r:
            out = json.load(r)
        u = out.get("usage") or {}
        self.usage["input"] += u.get("prompt_tokens") or 0
        self.usage["output"] += u.get("completion_tokens") or 0
        return out["choices"][0]["message"]

    def ask(self, turns: list[str]) -> dict:
        data = get(self.url + "/api/bench/states")
        house = house_text([s for s in data["states"] if s.get("exposed", True)], data["areas"])
        # A right answer in the large homes can take 60 calls, about 45 tokens each.
        self.max_tokens = 384 if len(data["states"]) < 100 else 8192
        messages = [{"role": "system", "content": PROMPTS[self.lang] + "\n\n" + HOUSE_HEAD[self.lang] + house}]
        speech, changes, times, handled = "", {}, [], False
        log, errors = [], []
        for text in turns:
            messages.append({"role": "user", "content": text})
            t0 = time.perf_counter()
            msg = self._call(messages)
            times.append((time.perf_counter() - t0) * 1000)
            speech = (msg.get("content") or "").strip()
            calls = msg.get("tool_calls") or []
            messages.append({k: v for k, v in msg.items() if k in ("role", "content", "tool_calls")})
            acts = []
            for c in calls:
                try:
                    args = json.loads(c["function"].get("arguments") or "{}")
                except ValueError:
                    args = {}
                for a in args.get("aufrufe", []):
                    try:
                        extra = json.loads(a.get("data_json") or "{}")
                    except ValueError:
                        extra = {}
                    acts.append({"action": a.get("action", ""), "data": extra if isinstance(extra, dict) else {},
                                 "target": {"entity_id": a.get("entity_id", "")}})
            log.append(acts)
            if acts:
                r = post(self.url + "/api/bench/run_actions", {"actions": acts, "reset": False})
                changes, handled = r["changes"], True
                errors += r.get("errors") or []
            elif speech:
                handled = True
            for c in calls:
                messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": "ok"})
        return {"speech": speech, "changes": changes, "ms": sum(times), "turn_ms": times, "handled": handled, "calls": log, "errors": errors}
