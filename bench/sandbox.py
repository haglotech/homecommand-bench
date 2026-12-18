"""Startet ein echtes Home Assistant mit dem virtuellen Testhaus (nur auf 127.0.0.1)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CONFIG = """homeassistant:
  name: Bench
  language: {lang}
  country: {country}
  currency: EUR
  unit_system: metric
  time_zone: Europe/Berlin
  latitude: 48.0
  longitude: 12.0
  elevation: 450
http:
  server_host: 127.0.0.1
  server_port: {port}
conversation:
intent:
logger:
  default: warning
bench_home:
  home: {home}
"""


class Sandbox:
    def __init__(self, home: str, port: int = 8124, hass_bin: str | None = None, keep: bool = False, lang: str = "de"):
        self.home = (ROOT / "homes" / lang / f"{home}.yaml").resolve()
        self.lang = lang
        self.port = port
        self.hass_bin = hass_bin or shutil.which("hass") or str(Path(sys.executable).parent / "hass")
        self.keep = keep
        self.dir = Path(tempfile.mkdtemp(prefix="bench-ha-"))
        self.proc = None
        self.url = f"http://127.0.0.1:{port}"

    def __enter__(self):
        (self.dir / "configuration.yaml").write_text(CONFIG.format(port=self.port, home=self.home, lang=self.lang, country={"de": "DE", "en": "GB"}.get(self.lang, "US")), encoding="utf-8")
        shutil.copytree(ROOT / "sandbox" / "custom_components", self.dir / "custom_components")
        log = open(self.dir / "hass.log", "w")
        self.proc = subprocess.Popen([self.hass_bin, "-c", str(self.dir), "--skip-pip"], stdout=log,
                                     stderr=subprocess.STDOUT, env={**os.environ, "PYTHONUNBUFFERED": "1"})
        deadline = time.time() + 180
        while time.time() < deadline:
            if self.proc.poll() is not None:
                self.__exit__()
                raise RuntimeError(f"Home Assistant beendet – siehe {self.dir / 'hass.log'}")
            try:
                with urllib.request.urlopen(self.url + "/api/bench/states", timeout=3) as r:
                    if r.status == 200 and len(__import__("json").load(r)["areas"]) > 0:
                        return self
            except Exception:
                pass
            time.sleep(1)
        self.__exit__()
        raise RuntimeError(f"Home Assistant startet nicht – siehe {self.dir / 'home-assistant.log'}")

    def version(self) -> str:
        out = subprocess.run([self.hass_bin, "--version"], capture_output=True, text=True)
        return out.stdout.strip()

    def __exit__(self, *exc):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(30)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if not self.keep and not any(exc):
            shutil.rmtree(self.dir, ignore_errors=True)
