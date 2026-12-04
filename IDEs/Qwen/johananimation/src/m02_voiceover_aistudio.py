"""m02_voiceover_aistudio: Persistent Playwright automation for Google AI Studio TTS (+ --login & --mock modes)."""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path
from typing import Optional

import numpy as np
import soundfile as sf

DEFAULT_PROFILE_DIR = Path("auth/browser_profile")
AISTUDIO_URL = "https://aistudio.google.com/generate-speech"


def _normalize_to_48k_mono_wav(input_path: Path, output_wav: Path) -> Path:
    """Transcode any audio file to clean 48kHz mono PCM16 WAV via FFmpeg."""
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-ac",
        "1",
        "-ar",
        "48000",
        "-c:a",
        "pcm_s16le",
        str(output_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return output_wav


def launch_login_session(profile_dir: Path = DEFAULT_PROFILE_DIR) -> None:
    """Open a headed persistent Chromium session to Google AI Studio for one-time manual login."""
    from playwright.sync_api import sync_playwright

    profile_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            viewport={"width": 1280, "height": 900},
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(AISTUDIO_URL, wait_until="domcontentloaded")
        print(
            "\n[OPVE] Google AI Studio opened in persistent browser profile.\n"
            "Please sign in manually, then close the browser window to save session state.\n"
        )
        try:
            page.wait_for_event("close", timeout=0)
        except Exception:
            pass
        context.close()


def _synthesize_sapi_windows(script_text: str, raw_wav: Path) -> bool:
    """Attempt local Windows SAPI TTS synthesis for realistic offline English speech."""
    if sys.platform != "win32":
        return False
    escaped = script_text.replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = 0; "
        f"$s.SetOutputToWaveFile('{str(raw_wav)}'); "
        f"$s.Speak('{escaped}'); "
        "$s.Dispose();"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
        )
        return raw_wav.exists() and raw_wav.stat().st_size > 1024
    except Exception:
        return False


def _synthesize_procedural_speech_cadence(script_text: str, output_wav: Path) -> Path:
    """Deterministic CPU speech-cadence synthesizer (formant-like pulses per word) as cross-platform fallback."""
    sr = 48000
    words = [w for w in script_text.strip().split() if w]
    if not words:
        words = ["obsidian"]

    segments: list[np.ndarray] = []
    # 0.25s lead-in silence
    segments.append(np.zeros(int(0.25 * sr), dtype=np.float32))

    for idx, word in enumerate(words):
        syllable_est = max(1, min(4, len(word) // 3 + 1))
        dur = 0.14 + 0.08 * syllable_est
        n = int(dur * sr)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)

        # Fundamental pitch contour (115Hz - 135Hz baritone) + 2 formants
        f0 = 122.0 - 8.0 * (idx % 3) + 6.0 * np.sin(2.0 * math.pi * 1.5 * t)
        phase = 2.0 * math.pi * np.cumsum(f0) / sr
        carrier = (
            0.55 * np.sin(phase)
            + 0.28 * np.sin(2.0 * phase)
            + 0.14 * np.sin(3.2 * phase)
        )
        # Syllable envelope
        env = np.sin(math.pi * t / dur) ** 0.7
        syllable_mod = 0.65 + 0.35 * np.abs(np.sin(math.pi * syllable_est * t / dur))
        segments.append((carrier * env * syllable_mod * 0.45).astype(np.float32))

        pause_dur = 0.22 if word.endswith((".", "!", "?")) else 0.07
        segments.append(np.zeros(int(pause_dur * sr), dtype=np.float32))

    segments.append(np.zeros(int(0.35 * sr), dtype=np.float32))
    audio = np.concatenate(segments)
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output_wav), audio, sr, subtype="PCM_16")
    return output_wav


def synthesize_voiceover_mock(script_text: str, output_wav: Path) -> Path:
    """Generate a clean 48kHz mono WAV voiceover locally without network or login."""
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_sapi = output_wav.with_name(output_wav.stem + "_sapi_raw.wav")
    if _synthesize_sapi_windows(script_text, raw_sapi):
        try:
            _normalize_to_48k_mono_wav(raw_sapi, output_wav)
            return output_wav
        finally:
            if raw_sapi.exists():
                raw_sapi.unlink(missing_ok=True)
    return _synthesize_procedural_speech_cadence(script_text, output_wav)


def _select_aistudio_option(page, trigger_locators: list[str], option_text: str) -> bool:
    """Try opening a dropdown/combobox in Google AI Studio and clicking an option matching `option_text`."""
    for sel in trigger_locators:
        loc = page.locator(sel).first
        try:
            if loc.count() > 0 and loc.is_visible(timeout=1500):
                loc.click()
                page.wait_for_timeout(400)
                opt = page.locator(
                    f"[role='option']:has-text('{option_text}'), "
                    f"mat-option:has-text('{option_text}'), "
                    f"button:has-text('{option_text}'), "
                    f"li:has-text('{option_text}')"
                ).first
                if opt.count() > 0 and opt.is_visible(timeout=2000):
                    opt.click()
                    page.wait_for_timeout(300)
                    return True
                page.keyboard.press("Escape")
        except Exception:
            continue
    return False


def synthesize_voiceover_aistudio(
    script_text: str,
    output_wav: Path,
    profile_dir: Path = DEFAULT_PROFILE_DIR,
    headless: bool = True,
    timeout_ms: int = 90000,
    tts_model: str = "2.5 Pro Preview",
    voice_name: str = "Charon",
) -> Path:
    """Drive Google AI Studio TTS using persistent Playwright context and capture 48kHz mono WAV."""
    from playwright.sync_api import sync_playwright

    if not profile_dir.exists():
        raise RuntimeError(
            f"Persistent browser profile not found at {profile_dir}. "
            "Run `python -m src.cli login` first or pass `--mock`."
        )

    output_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_download = output_wav.with_name(output_wav.stem + "_aistudio_raw.wav")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=headless,
            accept_downloads=True,
            viewport={"width": 1280, "height": 900},
            args=["--disable-blink-features=AutomationControlled"],
        )
        try:
            page = context.pages[0] if context.pages else context.new_page()
            captured_audio: list[bytes] = []

            def on_response(resp) -> None:
                ctype = resp.headers.get("content-type", "")
                if any(k in ctype for k in ("audio/", "wav", "mpeg", "ogg")):
                    try:
                        captured_audio.append(resp.body())
                    except Exception:
                        pass

            page.on("response", on_response)
            target_url = AISTUDIO_URL
            if "2.5" in tts_model and "pro" in tts_model.lower():
                target_url = f"{AISTUDIO_URL}?model=gemini-2.5-pro-preview-tts"
            page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.wait_for_timeout(4000)

            if "accounts.google.com" in page.url:
                raise RuntimeError(
                    "Google AI Studio session in auth/browser_profile is not signed in. "
                    "Run `.venv\\Scripts\\python.exe -m src.cli login` and sign in inside the opened Chromium window."
                )

            # Open editor from gallery if "Create new dialog" is shown
            create_btn = page.locator("text=Create new dialog").first
            try:
                if create_btn.count() > 0 and create_btn.is_visible(timeout=3000):
                    create_btn.click()
                    page.wait_for_timeout(2500)
            except Exception:
                pass

            # Select Voice (e.g., Charon) from Speaker settings or Speaker 1 dropdown
            voice_opened = False
            for trigger_sel in [
                "button:has-text('Zephyr')",
                "button:has-text('Speaker 1')",
                "text=Zephyr",
            ]:
                trig = page.locator(trigger_sel).first
                try:
                    if trig.count() > 0 and trig.is_visible(timeout=2000):
                        trig.click()
                        page.wait_for_timeout(800)
                        voice_opened = True
                        break
                except Exception:
                    continue

            if voice_opened:
                charon_opt = page.locator(
                    f".cdk-overlay-container :text('{voice_name}'), "
                    f"[role='option']:has-text('{voice_name}'), "
                    f"button:has-text('{voice_name}')"
                ).first
                try:
                    if charon_opt.count() > 0 and charon_opt.is_visible(timeout=3000):
                        charon_opt.click()
                        page.wait_for_timeout(400)
                except Exception:
                    pass
                # Ensure any lingering Material overlay/backdrop is closed before clicking Run
                if page.locator(".cdk-overlay-backdrop").count() > 0:
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(300)

            # Locate Speech block textarea in Google AI Studio
            textarea = page.locator("textarea[aria-label='Speech block text']").first
            if textarea.count() == 0:
                textarea = page.locator("textarea").last
            textarea.wait_for(state="visible", timeout=20000)
            textarea.fill(script_text)

            # Trigger Run / Generate button
            run_btn = page.locator("button:has-text('Run')").first
            run_btn.wait_for(state="visible", timeout=10000)
            run_btn.click()

            # Wait for audio element or download button
            audio_el = page.locator("audio").first
            audio_el.wait_for(state="attached", timeout=timeout_ms)

            src = audio_el.get_attribute("src") or ""
            if src.startswith("blob:") or src.startswith("data:"):
                b64_data = page.evaluate(
                    """async (url) => {
                        const r = await fetch(url);
                        const buf = await r.arrayBuffer();
                        const bytes = new Uint8Array(buf);
                        let bin = '';
                        for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
                        return btoa(bin);
                    }""",
                    src,
                )
                import base64

                raw_download.write_bytes(base64.b64decode(b64_data))
            elif captured_audio:
                raw_download.write_bytes(captured_audio[-1])
            else:
                raise RuntimeError("Google AI Studio produced an audio element but audio bytes could not be captured.")

            _normalize_to_48k_mono_wav(raw_download, output_wav)
            return output_wav
        finally:
            if raw_download.exists():
                raw_download.unlink(missing_ok=True)
            context.close()


def generate_voiceover(
    script_text: str,
    output_wav: Path,
    mock: bool = False,
    profile_dir: Path = DEFAULT_PROFILE_DIR,
    tts_model: str = "2.5 Pro Preview",
    voice_name: str = "Charon",
    headless: bool = True,
) -> Path:
    """Entry point for Track A voiceover generation."""
    if mock:
        return synthesize_voiceover_mock(script_text, output_wav)
    return synthesize_voiceover_aistudio(
        script_text,
        output_wav,
        profile_dir=profile_dir,
        headless=headless,
        tts_model=tts_model,
        voice_name=voice_name,
    )
