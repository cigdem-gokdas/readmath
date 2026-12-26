"""Screenshots with a Chrome-family browser that is already installed. Nothing to download."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

PLACES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge",
          "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
          "/Applications/Chromium.app/Contents/MacOS/Chromium", "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
          r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def browser():
    for p in [os.environ.get("READMATH_BROWSER"), *PLACES]:
        if p and (shutil.which(p) or Path(p).exists()): return shutil.which(p) or p
    raise SystemExit("No Chrome, Edge or Chromium found. Set READMATH_BROWSER to its path.")


def shoot(url, out, w=1280, h=800, wait=4000, scale=2, dark=False, still=False):
    """url: a web address or a local file. wait: virtual milliseconds, so animations finish without real waiting.
    still: ask for reduced motion. Pictures inside <img> ignore the virtual clock, this shows their finished state."""
    if "://" not in str(url): url = Path(url).resolve().as_uri()
    out = Path(out).resolve(); out.parent.mkdir(parents=True, exist_ok=True); out.unlink(missing_ok=True)
    profile = tempfile.mkdtemp(prefix="readmath-")
    try:
        cmd = [browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", f"--user-data-dir={profile}",
               f"--window-size={w},{h}", f"--force-device-scale-factor={scale}", f"--virtual-time-budget={wait}", f"--screenshot={out}"]
        if still: cmd.append("--force-prefers-reduced-motion")
        if dark: cmd.append("--blink-settings=preferredColorScheme=0")
        if dark or str(url).endswith("-dark.svg"): cmd.append("--default-background-color=0d1117ff")  # GitHub's dark page, behind transparent pictures
        try: subprocess.run([*cmd, url], capture_output=True, timeout=90)
        except subprocess.TimeoutExpired: pass
    finally: shutil.rmtree(profile, ignore_errors=True)
    if not out.exists(): raise SystemExit(f"no screenshot of {url}")
    print(out); return out
