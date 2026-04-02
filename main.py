import os
import uuid
import time
import json
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from gtts import gTTS
import speech_recognition as sr
from playsound import playsound
from deep_translator import GoogleTranslator

try:
    from google.transliteration import transliterate_text
    HAS_TRANSLITERATION = True
except ImportError:
    HAS_TRANSLITERATION = False

# ─── Constants ───────────────────────────────────────────────────────────────

LANGUAGE_CODES = {
    "Auto Detect":        "auto",
    "English":            "en",
    "Hindi":              "hi",
    "Bengali":            "bn",
    "Spanish":            "es",
    "Chinese (Simplified)": "zh-CN",
    "Russian":            "ru",
    "Japanese":           "ja",
    "Korean":             "ko",
    "German":             "de",
    "French":             "fr",
    "Tamil":              "ta",
    "Telugu":             "te",
    "Kannada":            "kn",
    "Gujarati":           "gu",
    "Punjabi":            "pa",
    "Arabic":             "ar",
    "Portuguese":         "pt",
    "Italian":            "it",
    "Dutch":              "nl",
    "Turkish":            "tr",
    "Vietnamese":         "vi",
    "Thai":               "th",
    "Polish":             "pl",
    "Ukrainian":          "uk",
    "Malay":              "ms",
    "Swahili":            "sw",
    "Urdu":               "ur",
}

CODE_TO_NAME = {v: k for k, v in LANGUAGE_CODES.items()}

HISTORY_FILE = "translation_history.json"

# ─── Color Theme ─────────────────────────────────────────────────────────────

BG          = "#0f1117"
SURFACE     = "#1a1d27"
SURFACE2    = "#22263a"
ACCENT      = "#5865f2"
ACCENT2     = "#eb459e"
TEXT        = "#e8eaf6"
MUTED       = "#7289a0"
SUCCESS     = "#57f287"
WARNING     = "#fee75c"
DANGER      = "#ed4245"
BORDER      = "#2e3245"

FONT_HEADING = ("Segoe UI", 12, "bold")
FONT_BODY    = ("Segoe UI", 10)
FONT_SMALL   = ("Segoe UI", 9)
FONT_MONO    = ("Consolas", 10)

# ─── App ─────────────────────────────────────────────────────────────────────

class VoiceTranslatorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Voice Translator  🎙️➜🔊")
        self.root.geometry("860x680")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        self.root.minsize(700, 580)

        self.keep_running   = False
        self.is_listening   = False
        self.stop_listening = None
        self.total_count    = 0
        self.history        = self._load_history()

        self._build_ui()

    # ── UI Construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        # ── Header bar ────────────────────────────────────────────────
        header = tk.Frame(self.root, bg=SURFACE, pady=10)
        header.pack(fill="x")

        tk.Label(header, text="🎙️  Voice Translator", font=("Segoe UI", 15, "bold"),
                 fg=TEXT, bg=SURFACE).pack(side="left", padx=20)

        self.status_dot   = tk.Label(header, text="⬤", font=("Segoe UI", 14),
                                     fg=MUTED, bg=SURFACE)
        self.status_dot.pack(side="right", padx=6)
        self.status_label = tk.Label(header, text="Idle", font=FONT_SMALL,
                                     fg=MUTED, bg=SURFACE)
        self.status_label.pack(side="right", padx=0)

        self.count_label = tk.Label(header, text="Translations: 0", font=FONT_SMALL,
                                    fg=MUTED, bg=SURFACE)
        self.count_label.pack(side="right", padx=16)

        # ── Language selector row ─────────────────────────────────────
        lang_row = tk.Frame(self.root, bg=BG, pady=14)
        lang_row.pack(fill="x", padx=20)

        # Input language
        in_col = tk.Frame(lang_row, bg=BG)
        in_col.pack(side="left", fill="x", expand=True)
        tk.Label(in_col, text="Input Language", font=FONT_SMALL,
                 fg=MUTED, bg=BG).pack(anchor="w")
        self.input_lang_var = tk.StringVar(value="Auto Detect")
        self.input_lang_cb  = ttk.Combobox(in_col, textvariable=self.input_lang_var,
                                            values=list(LANGUAGE_CODES.keys()),
                                            state="readonly", font=FONT_BODY, width=22)
        self.input_lang_cb.pack(anchor="w", pady=3)
        self.input_lang_cb.bind("<<ComboboxSelected>>", lambda _: None)

        # Swap button
        mid_col = tk.Frame(lang_row, bg=BG)
        mid_col.pack(side="left", padx=14, pady=14)
        swap_btn = tk.Button(mid_col, text="⇄", font=("Segoe UI", 14, "bold"),
                             bg=SURFACE2, fg=ACCENT, relief="flat", cursor="hand2",
                             activebackground=ACCENT, activeforeground=TEXT,
                             command=self._swap_languages, width=3, pady=4)
        swap_btn.pack()

        # Output language
        out_col = tk.Frame(lang_row, bg=BG)
        out_col.pack(side="left", fill="x", expand=True)
        tk.Label(out_col, text="Output Language", font=FONT_SMALL,
                 fg=MUTED, bg=BG).pack(anchor="w")
        self.output_lang_var = tk.StringVar(value="English")
        self.output_lang_cb  = ttk.Combobox(out_col, textvariable=self.output_lang_var,
                                             values=list(LANGUAGE_CODES.keys()),
                                             state="readonly", font=FONT_BODY, width=22)
        self.output_lang_cb.pack(anchor="w", pady=3)

        # ── Text panels ───────────────────────────────────────────────
        panels = tk.Frame(self.root, bg=BG)
        panels.pack(fill="both", expand=True, padx=20, pady=4)
        panels.columnconfigure(0, weight=1)
        panels.columnconfigure(1, weight=1)
        panels.rowconfigure(1, weight=1)

        # Input panel
        tk.Label(panels, text="Recognized Speech", font=FONT_HEADING,
                 fg=TEXT, bg=BG).grid(row=0, column=0, sticky="w", pady=(0, 4))
        in_frame = tk.Frame(panels, bg=BORDER, bd=1)
        in_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self.input_text = tk.Text(in_frame, height=8, wrap="word",
                                  bg=SURFACE, fg=TEXT, insertbackground=TEXT,
                                  font=FONT_MONO, relief="flat",
                                  padx=10, pady=8, selectbackground=ACCENT)
        self.input_text.pack(fill="both", expand=True)

        in_actions = tk.Frame(panels, bg=BG)
        in_actions.grid(row=2, column=0, sticky="w", pady=4)
        self._small_btn(in_actions, "📋 Copy", lambda: self._copy_text(self.input_text)).pack(side="left", padx=2)
        self._small_btn(in_actions, "🗑 Clear", lambda: self._clear_text(self.input_text)).pack(side="left", padx=2)
        self.in_chars = tk.Label(in_actions, text="0 chars", font=FONT_SMALL,
                                 fg=MUTED, bg=BG)
        self.in_chars.pack(side="left", padx=8)
        self.input_text.bind("<KeyRelease>", lambda _: self._update_char_counts())

        # Output panel
        tk.Label(panels, text="Translated Text", font=FONT_HEADING,
                 fg=TEXT, bg=BG).grid(row=0, column=1, sticky="w", pady=(0, 4))
        out_frame = tk.Frame(panels, bg=BORDER, bd=1)
        out_frame.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        self.output_text = tk.Text(out_frame, height=8, wrap="word",
                                   bg=SURFACE, fg=SUCCESS, insertbackground=SUCCESS,
                                   font=FONT_MONO, relief="flat",
                                   padx=10, pady=8, selectbackground=ACCENT)
        self.output_text.pack(fill="both", expand=True)

        out_actions = tk.Frame(panels, bg=BG)
        out_actions.grid(row=2, column=1, sticky="w", pady=4)
        self._small_btn(out_actions, "📋 Copy",  lambda: self._copy_text(self.output_text)).pack(side="left", padx=2)
        self._small_btn(out_actions, "🗑 Clear",  lambda: self._clear_text(self.output_text)).pack(side="left", padx=2)
        self._small_btn(out_actions, "🔊 Replay", self._replay_last).pack(side="left", padx=2)
        self.out_chars = tk.Label(out_actions, text="0 chars", font=FONT_SMALL,
                                  fg=MUTED, bg=BG)
        self.out_chars.pack(side="left", padx=8)

        # ── History panel ─────────────────────────────────────────────
        hist_row = tk.Frame(self.root, bg=BG)
        hist_row.pack(fill="x", padx=20, pady=(2, 0))
        tk.Label(hist_row, text="History", font=FONT_HEADING,
                 fg=TEXT, bg=BG).pack(side="left")
        self._small_btn(hist_row, "🗑 Clear History", self._clear_history).pack(side="right")
        self._small_btn(hist_row, "💾 Export JSON", self._export_history).pack(side="right", padx=4)

        hist_frame = tk.Frame(self.root, bg=BORDER, bd=1)
        hist_frame.pack(fill="x", padx=20, pady=(4, 10))
        self.history_text = tk.Text(hist_frame, height=4, wrap="word",
                                    bg=SURFACE2, fg=MUTED, font=FONT_SMALL,
                                    relief="flat", padx=8, pady=6, state="disabled")
        hist_scroll = ttk.Scrollbar(hist_frame, orient="vertical",
                                    command=self.history_text.yview)
        self.history_text.configure(yscrollcommand=hist_scroll.set)
        self.history_text.pack(side="left", fill="both", expand=True)
        hist_scroll.pack(side="right", fill="y")

        # ── Control buttons ───────────────────────────────────────────
        btn_bar = tk.Frame(self.root, bg=SURFACE, pady=12)
        btn_bar.pack(fill="x", side="bottom")

        self.run_btn = tk.Button(btn_bar, text="▶  Start", font=FONT_HEADING,
                                 bg=ACCENT, fg=TEXT, relief="flat", cursor="hand2",
                                 activebackground="#4752c4", activeforeground=TEXT,
                                 command=self.run_translator, padx=22, pady=6)
        self.run_btn.pack(side="left", padx=16)

        self.stop_btn = tk.Button(btn_bar, text="⏹  Stop", font=FONT_HEADING,
                                  bg=DANGER, fg=TEXT, relief="flat", cursor="hand2",
                                  activebackground="#c23235", activeforeground=TEXT,
                                  command=self.kill_execution, padx=22, pady=6,
                                  state="disabled")
        self.stop_btn.pack(side="left", padx=4)

        tk.Button(btn_bar, text="ℹ  About", font=FONT_BODY,
                  bg=SURFACE2, fg=TEXT, relief="flat", cursor="hand2",
                  activebackground=ACCENT, activeforeground=TEXT,
                  command=self._open_about, padx=16, pady=6).pack(side="right", padx=16)

        # ttk style
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox",
                        fieldbackground=SURFACE2, background=SURFACE2,
                        foreground=TEXT, selectbackground=ACCENT,
                        selectforeground=TEXT, bordercolor=BORDER,
                        arrowcolor=MUTED)
        style.configure("Vertical.TScrollbar",
                        background=SURFACE2, troughcolor=SURFACE,
                        arrowcolor=MUTED, bordercolor=BORDER)

        # Populate history
        self._refresh_history_panel()
        self.last_translated_text = ""

    # ── Helper: small action button ───────────────────────────────────────────

    def _small_btn(self, parent, text, cmd):
        return tk.Button(parent, text=text, font=FONT_SMALL,
                         bg=SURFACE2, fg=TEXT, relief="flat", cursor="hand2",
                         activebackground=ACCENT, activeforeground=TEXT,
                         command=cmd, padx=8, pady=3)

    # ── Language helpers ──────────────────────────────────────────────────────

    def _get_input_code(self):
        return LANGUAGE_CODES.get(self.input_lang_var.get(), "auto")

    def _get_output_code(self):
        return LANGUAGE_CODES.get(self.output_lang_var.get(), "en")

    def _swap_languages(self):
        a, b = self.input_lang_var.get(), self.output_lang_var.get()
        # Can't swap "Auto Detect" to output
        if a == "Auto Detect":
            messagebox.showinfo("Swap", "Cannot swap Auto Detect to output.\nChoose a specific input language first.")
            return
        self.input_lang_var.set(b)
        self.output_lang_var.set(a)

    # ── Status helpers ────────────────────────────────────────────────────────

    def _set_status(self, label, color):
        self.status_dot.config(fg=color)
        self.status_label.config(text=label, fg=color)

    # ── Text helpers ──────────────────────────────────────────────────────────

    def _copy_text(self, widget):
        content = widget.get("1.0", tk.END).strip()
        if content:
            self.root.clipboard_clear()
            self.root.clipboard_append(content)

    def _clear_text(self, widget):
        widget.delete("1.0", tk.END)
        self._update_char_counts()

    def _update_char_counts(self):
        in_len  = len(self.input_text.get("1.0", tk.END).strip())
        out_len = len(self.output_text.get("1.0", tk.END).strip())
        self.in_chars.config(text=f"{in_len} chars")
        self.out_chars.config(text=f"{out_len} chars")

    # ── History ───────────────────────────────────────────────────────────────

    def _load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def _save_history(self):
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history[-200:], f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _add_to_history(self, original, translated, src_lang, tgt_lang):
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source_lang": src_lang,
            "target_lang": tgt_lang,
            "original": original,
            "translated": translated,
        }
        self.history.append(entry)
        self._save_history()
        self._refresh_history_panel()

    def _refresh_history_panel(self):
        self.history_text.config(state="normal")
        self.history_text.delete("1.0", tk.END)
        for entry in reversed(self.history[-50:]):
            src = CODE_TO_NAME.get(entry["source_lang"], entry["source_lang"])
            tgt = CODE_TO_NAME.get(entry["target_lang"], entry["target_lang"])
            line = (f"[{entry['timestamp']}]  {src} → {tgt}\n"
                    f"  ○ {entry['original']}\n"
                    f"  ● {entry['translated']}\n\n")
            self.history_text.insert(tk.END, line)
        self.history_text.config(state="disabled")
        self.history_text.see(tk.END)

    def _clear_history(self):
        if messagebox.askyesno("Clear History", "Delete all translation history?"):
            self.history.clear()
            self._save_history()
            self._refresh_history_panel()

    def _export_history(self):
        path = f"history_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)
        messagebox.showinfo("Exported", f"History saved to:\n{os.path.abspath(path)}")

    # ── Replay ────────────────────────────────────────────────────────────────

    def _replay_last(self):
        if not self.last_translated_text:
            return
        def _play():
            try:
                voice_file = os.path.abspath(f"{uuid.uuid4()}.mp3")
                voice = gTTS(self.last_translated_text, lang=self._get_output_code())
                voice.save(voice_file)
                if os.path.exists(voice_file):
                    playsound(voice_file)
                time.sleep(1)
                if os.path.exists(voice_file):
                    os.remove(voice_file)
            except Exception:
                pass
        threading.Thread(target=_play, daemon=True).start()

    # ── Background listening stream ───────────────────────────────────────────

    def start_listening_stream(self):
        r = sr.Recognizer()
        r.energy_threshold         = 300
        r.dynamic_energy_threshold = True
        r.pause_threshold          = 1.0

        mic = sr.Microphone()
        self._set_status("🎤 Live Listening...", WARNING)

        def callback(recognizer, audio):
            if not self.keep_running:
                return

            try:
                speech_text = recognizer.recognize_google(audio)

                if speech_text.strip().lower() in {"stop", "exit", "quit"}:
                    self.root.after(0, self.kill_execution)
                    return

                in_code  = self._get_input_code()
                out_code = self._get_output_code()

                # Transliteration (if available and applicable)
                if HAS_TRANSLITERATION and in_code not in ("auto", "en"):
                    try:
                        display_text = transliterate_text(speech_text, lang_code=in_code)
                    except Exception:
                        display_text = speech_text
                else:
                    display_text = speech_text

                translated = GoogleTranslator(
                    source=in_code, target=out_code
                ).translate(text=speech_text)

                # Thread-safe UI updates
                self.root.after(0, lambda: (
                    self.input_text.insert(tk.END, display_text + "\n"),
                    self.output_text.insert(tk.END, translated + "\n"),
                    self.input_text.see(tk.END),
                    self.output_text.see(tk.END),
                    self._update_char_counts(),
                    self._set_status("🎤 Live Listening...", WARNING),
                ))

                self.last_translated_text = translated

                # Non-blocking TTS
                threading.Thread(
                    target=self._speak, args=(translated, out_code), daemon=True
                ).start()

                self.total_count += 1
                self.root.after(0, lambda: self.count_label.config(
                    text=f"Translations: {self.total_count}"))

                self._add_to_history(display_text, translated, in_code, out_code)

            except sr.UnknownValueError:
                pass  # Silence or unclear audio — ignore quietly
            except sr.RequestError as e:
                self.root.after(0, lambda: self.output_text.insert(
                    tk.END, f"⚠ API error: {e}\n"))
            except Exception as e:
                print(f"[Callback error] {e}")

        # Start background listener — returns a stop callable
        self.stop_listening = r.listen_in_background(mic, callback)

    # ── TTS helper ────────────────────────────────────────────────────────────

    def _speak(self, text, lang):
        try:
            voice_file = os.path.abspath(f"{uuid.uuid4()}.mp3")
            voice = gTTS(text, lang=lang, slow=False)
            voice.save(voice_file)
            if os.path.exists(voice_file):
                playsound(voice_file)
            time.sleep(1)
            if os.path.exists(voice_file):
                os.remove(voice_file)
        except Exception as e:
            print(f"[TTS error] {e}")

    # ── Public controls ───────────────────────────────────────────────────────

    def run_translator(self):
        if self.keep_running:
            return
        if self._get_output_code() == "auto":
            messagebox.showwarning("Output Language",
                                   "Please select a specific output language (not Auto Detect).")
            return
        self.keep_running = True
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.start_listening_stream()

    def kill_execution(self):
        self.keep_running = False
        if self.stop_listening:
            self.stop_listening(wait_for_stop=False)
            self.stop_listening = None
        self._set_status("Stopped", MUTED)
        self.run_btn.config(state="normal")
        self.stop_btn.config(state="disabled")

    # ── About dialog ──────────────────────────────────────────────────────────

    def _open_about(self):
        w = tk.Toplevel(self.root)
        w.title("About")
        w.geometry("420x320")
        w.configure(bg=SURFACE)
        w.resizable(False, False)

        tk.Label(w, text="🎙️ Voice Translator", font=("Segoe UI", 14, "bold"),
                 fg=TEXT, bg=SURFACE).pack(pady=(20, 4))
        tk.Label(w, text="Enhanced Edition", font=FONT_SMALL, fg=ACCENT, bg=SURFACE).pack()

        features = (
            "✦  Real-time speech recognition & translation\n"
            "✦  26 supported languages\n"
            "✦  TTS audio playback with replay\n"
            "✦  Persistent history with JSON export\n"
            "✦  Language swap, copy & clear controls\n"
            "✦  Ambient noise auto-calibration\n"
            "✦  Voice stop commands ('stop', 'exit')\n"
            "✦  Character counters & status indicator"
        )
        tk.Label(w, text=features, font=FONT_SMALL, fg=MUTED, bg=SURFACE,
                 justify="left").pack(padx=24, pady=14)

        tk.Button(w, text="Close", font=FONT_BODY, bg=ACCENT, fg=TEXT,
                  relief="flat", command=w.destroy, padx=20, pady=6,
                  cursor="hand2").pack(pady=8)


# ─── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    root = tk.Tk()
    app  = VoiceTranslatorApp(root)
    root.mainloop()