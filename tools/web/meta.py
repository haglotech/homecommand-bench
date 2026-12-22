"""Facts about the measured systems that are not in the result files. Everything here is stated by the provider and
linked, nothing is measured by us. A system without an entry still works: it gets the colour of its vendor."""

# key = file name of the result file without .json
SYSTEMS = {
    "claude-opus-5-5": dict(
        slug="claude-opus-5-5", name="Claude Opus 5.5", vendor="Anthropic", color="#4C1D95", params=None, weights="closed",
        released="2026-09-22", price=("$4", "$20"), url="https://platform.claude.com/docs/en/models/opus-5-5/overview"),
    "claude-sonnet-5-5": dict(
        slug="claude-sonnet-5-5", name="Claude Sonnet 5.5", vendor="Anthropic", color="#7C3AED", params=None, weights="closed",
        released="2026-09-28", price=("$2", "$10"), url="https://platform.claude.com/docs/en/models/sonnet-5-5/overview"),
    "claude-haiku-5-5": dict(
        slug="claude-haiku-5-5", name="Claude Haiku 5.5", vendor="Anthropic", color="#A47CF3", params=None, weights="closed",
        released="2026-10-07", price=("$0.10", "$0.50"), price_note=True, url="https://platform.claude.com/docs/en/models/haiku-5-5/overview"),
    "haglo-frija-1-0.6b": dict(
        slug="haglo-frija-1-0-6b", name="Haglo Frija 1", size=True, vendor="HAGLO", color="#0E9F6E", params=0.6, weights="unreleased",
        base="Qwen3-0.6B", released="2026-12-22", url="{repo}/blob/main/docs/frija-training-data.md"),
    "ha-assist-builtin": dict(
        slug="home-assistant-assist", name="Home Assistant Assist", short="HA Assist", vendor="Home Assistant", color="#0284C7", params="rules",
        weights="open-source", license="Apache-2.0", url="https://www.home-assistant.io/voice_control/"),
    "acon96-llama32": dict(
        slug="home-llama-3-2-3b", name="Home-Llama-3.2-3B", vendor="acon96", color="#9D174D", params=3, weights="open", license="Llama 3.2",
        base="Llama-3.2-3B-Instruct", prelim=True, url="https://huggingface.co/acon96/Home-Llama-3.2-3B"),
    "acon96-3b": dict(
        slug="home-3b-v3", name="Home-3B-v3", vendor="acon96", color="#DB2777", params=3, weights="open", license="Stability AI, non-commercial",
        base="StableLM-3B-Zephyr", prelim=True, url="https://huggingface.co/acon96/Home-3B-v3-GGUF"),
    "acon96-1b": dict(
        slug="home-1b-v3", name="Home-1B-v3", vendor="acon96", color="#EC6BA8", params=1, weights="open", license="Apache-2.0",
        base="TinyLlama-1.1B-Chat-v1.0", prelim=True, url="https://huggingface.co/acon96/Home-1B-v3-GGUF"),
    "acon96-functiongemma": dict(
        slug="home-functiongemma-270m", name="Home-FunctionGemma-270m", short="Home-FunctionGemma", vendor="acon96", color="#F19AC5", params=0.27,
        weights="open", license="Gemma", base="functiongemma-270m-it", prelim=True, url="https://huggingface.co/acon96/Home-FunctionGemma-270m"),
}
VENDOR_COLOR = {"HAGLO": "#0E9F6E", "Home Assistant": "#0284C7", "Anthropic": "#7C3AED", "Alibaba Qwen": "#D97706", "acon96": "#DB2777"}


def vendor(label: str) -> str:
    low = label.lower()
    for key, v in (("haglo", "HAGLO"), ("home assistant", "Home Assistant"), ("claude", "Anthropic"), ("acon96", "acon96"), ("qwen", "Alibaba Qwen")):
        if key in low:
            return v
    return "Other"


def system(stem: str, label: str) -> dict:
    m = SYSTEMS.get(stem)
    if m is None:
        v = vendor(label)
        m = dict(slug="".join(c if c.isalnum() else "-" for c in stem.lower()).strip("-"), name=label.split(" (")[0], vendor=v,
                 color=VENDOR_COLOR.get(v, "#64748B"), params=None, weights=None)
    return {"short": m["name"], "size": False, "prelim": False, **m}
