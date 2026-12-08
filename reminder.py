"""A small, portable Windows desktop reminder. Standard library only."""

from __future__ import annotations

import ctypes
import json
import os
import sys
import time
import tkinter as tk
from ctypes import wintypes
from pathlib import Path
from tkinter import filedialog, messagebox


APP_NAME = "Interval Reminder"
DEFAULT_TITLE = "Time for a break"
DEFAULT_BODY = "Your interval is up. Click here to open the reminder."
WM_APP = 0x8000
OPEN_MESSAGE = WM_APP + 18
GWL_WNDPROC = -4
SPI_GETWORKAREA = 48
ERROR_ALREADY_EXISTS = 183

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
winmm = ctypes.WinDLL("winmm", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT,
                            wintypes.WPARAM, wintypes.LPARAM)


user32.GetParent.argtypes = [wintypes.HWND]
user32.GetParent.restype = wintypes.HWND
user32.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND,
                                    wintypes.UINT, wintypes.WPARAM,
                                    wintypes.LPARAM]
user32.CallWindowProcW.restype = LRESULT
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
user32.SetWindowLongPtrW.restype = ctypes.c_void_p
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT,
                                wintypes.WPARAM, wintypes.LPARAM]
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowW.restype = wintypes.HWND
user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT,
                                         ctypes.c_void_p, wintypes.UINT]
user32.SystemParametersInfoW.restype = wintypes.BOOL
dwmapi.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD,
                                          ctypes.c_void_p, wintypes.DWORD]
dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long
winmm.mciSendStringW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR,
                                 wintypes.UINT, wintypes.HWND]
winmm.mciSendStringW.restype = wintypes.DWORD
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL,
                                  wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


class RepeatTimer:
    """Wall-clock schedule that sends at most one alert after sleep or delay."""

    def __init__(self) -> None:
        self.period = 0
        self.deadline: float | None = None

    def start(self, seconds: int, now: float) -> None:
        if seconds < 1:
            raise ValueError("Duration must be at least one second.")
        self.period = seconds
        self.deadline = now + seconds

    def stop(self) -> None:
        self.deadline = None

    def tick(self, now: float) -> bool:
        if self.deadline is None or now < self.deadline:
            return False
        missed = int((now - self.deadline) // self.period)
        self.deadline += (missed + 1) * self.period
        return True


def format_remaining(seconds: int) -> str:
    hours, remainder = divmod(max(0, seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def parse_duration(hours: str, minutes: str, seconds: str) -> int:
    values = [int(value.strip()) for value in (hours, minutes, seconds)]
    total = values[0] * 3600 + values[1] * 60 + values[2]
    if any(value < 0 for value in values) or not 1 <= total <= 30 * 24 * 3600:
        raise ValueError("Duration must be between 1 second and 30 days.")
    return total


def settings_path() -> Path:
    app_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    return app_dir / "IntervalReminder.settings.json"


def load_settings(path: Path) -> dict[str, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {key: value for key in ("hours", "minutes", "seconds",
                                  "notification_title", "notification_body", "sound")
            if isinstance((value := data.get(key)), str)}


def save_settings(path: Path, settings: dict[str, str]) -> None:
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class ReminderApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title(APP_NAME)
        icon_file = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "clock.ico"
        if icon_file.is_file():
            self.root.iconbitmap(default=str(icon_file))
        x = max(0, (self.root.winfo_screenwidth() - 520) // 2)
        y = max(0, (self.root.winfo_screenheight() - 660) // 2)
        self.root.geometry(f"520x660+{x}+{y}")
        self.root.minsize(520, 660)
        self.root.configure(bg="#f3f6fa")
        self.root.protocol("WM_DELETE_WINDOW", self.hide)
        self.root.resizable(False, False)

        self.timer = RepeatTimer()
        self._settings_path = settings_path()
        saved = load_settings(self._settings_path)
        self.hours = tk.StringVar(value=saved.get("hours", "0"))
        self.minutes = tk.StringVar(value=saved.get("minutes", "20"))
        self.seconds = tk.StringVar(value=saved.get("seconds", "0"))
        self.sound = tk.StringVar(value=saved.get("sound", ""))
        self.notification_title = tk.StringVar(value=saved.get("notification_title", DEFAULT_TITLE))
        self.notification_body = tk.StringVar(value=saved.get("notification_body", DEFAULT_BODY))
        self._save_job: str | None = None
        self._save_error_shown = False
        for variable in (self.notification_title, self.notification_body, self.sound):
            variable.trace_add("write", self._schedule_save)
        self.status = tk.StringVar(value="Ready")
        self.countdown = tk.StringVar(value=self._duration_text())
        for variable in (self.hours, self.minutes, self.seconds):
            variable.trace_add("write", self._duration_changed)
        self._playing = False
        self._exiting = False
        self.popup: tk.Toplevel | None = None
        self._popup_timeout: str | None = None
        self._popup_animation: str | None = None

        self._build_ui()
        self.root.update_idletasks()
        self._install_open_handler()
        self.root.after(1000, self._tick)

    def _build_ui(self) -> None:
        ink, muted, blue = "#172b49", "#67788e", "#2868d6"
        header = tk.Frame(self.root, bg="#142b4a", padx=24, pady=10)
        header.pack(fill="x")
        tk.Label(header, text="◷  INTERVAL REMINDER", bg="#142b4a",
                 fg="#9fc5ff", font=("Segoe UI Semibold", 10)).pack(anchor="w")
        tk.Label(header, text="Your time, on repeat.", bg="#142b4a",
                 fg="white", font=("Segoe UI Semibold", 19)).pack(anchor="w",
                                                                    pady=(4, 0))

        card = tk.Frame(self.root, bg="white", padx=22, pady=12,
                        highlightbackground="#dfe6ef", highlightthickness=1)
        card.pack(fill="both", expand=True, padx=19, pady=(10, 5))

        hero = tk.Frame(card, bg="white")
        hero.pack(fill="x")
        self.clock = tk.Canvas(hero, width=78, height=78, bg="white",
                               highlightthickness=0)
        self.clock.pack(side="left", padx=(0, 17))
        self.clock.create_oval(5, 5, 73, 73, outline="#e2eaf5", width=7)
        self.clock_arc = self.clock.create_arc(5, 5, 73, 73, start=90,
                                               extent=0, style="arc",
                                               outline=blue, width=7)
        self.clock.create_oval(17, 17, 61, 61, outline="#d6e2f2", width=1)
        self.clock.create_line(39, 39, 39, 25, fill=ink, width=3,
                               capstyle="round")
        self.clock.create_line(39, 39, 51, 44, fill=ink, width=3,
                               capstyle="round")
        self.clock.create_oval(36, 36, 42, 42, fill=blue, outline=blue)
        readout = tk.Frame(hero, bg="white")
        readout.pack(side="left", fill="x")
        tk.Label(readout, textvariable=self.status, bg="white", fg=muted,
                 font=("Segoe UI Semibold", 10)).pack(anchor="w")
        tk.Label(readout, textvariable=self.countdown, bg="white", fg=ink,
                 font=("Segoe UI Semibold", 27)).pack(anchor="w")
        tk.Label(readout, text="until the next reminder", bg="white", fg=muted,
                 font=("Segoe UI", 9)).pack(anchor="w")

        tk.Frame(card, bg="#e8edf4", height=1).pack(fill="x", pady=(10, 10))
        tk.Label(card, text="◷  REPEAT EVERY", bg="white", fg=ink,
                 font=("Segoe UI Semibold", 10)).pack(anchor="w")
        duration = tk.Frame(card, bg="white")
        duration.pack(anchor="w", pady=(8, 10))
        for variable, label in ((self.hours, "Hours"),
                                (self.minutes, "Minutes"),
                                (self.seconds, "Seconds")):
            group = tk.Frame(duration, bg="white")
            group.pack(side="left", padx=(0, 17))
            tk.Entry(group, width=5, textvariable=variable, justify="center",
                     font=("Segoe UI Semibold", 13), fg=ink, bg="#f7f9fc",
                     relief="solid", bd=1).pack()
            tk.Label(group, text=label, bg="white", fg=muted,
                     font=("Segoe UI", 9)).pack(pady=(4, 0))

        tk.Label(card, text="✎  NOTIFICATION TEXT", bg="white", fg=ink,
                 font=("Segoe UI Semibold", 10)).pack(anchor="w")
        tk.Label(card, text="Title", bg="white", fg=muted,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(7, 3))
        tk.Entry(card, textvariable=self.notification_title,
                 font=("Segoe UI", 10), fg=ink, bg="#f7f9fc",
                 relief="solid", bd=1).pack(fill="x", ipady=5)
        tk.Label(card, text="Message", bg="white", fg=muted,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(9, 3))
        tk.Entry(card, textvariable=self.notification_body,
                 font=("Segoe UI", 10), fg=ink, bg="#f7f9fc",
                 relief="solid", bd=1).pack(fill="x", ipady=5)

        tk.Label(card, text="♫  SOUND  ·  OPTIONAL", bg="white", fg=ink,
                 font=("Segoe UI Semibold", 10)).pack(anchor="w", pady=(12, 6))
        audio = tk.Frame(card, bg="white")
        audio.pack(fill="x")
        tk.Entry(audio, textvariable=self.sound, state="readonly",
                 readonlybackground="#f7f9fc", fg=muted,
                 relief="solid", bd=1).pack(side="left", fill="x", expand=True,
                                             ipady=6)
        tk.Button(audio, text="Browse", command=self._browse, bg="#eef3fa",
                  fg=ink, relief="flat", cursor="hand2", padx=9).pack(
                      side="left", padx=(7, 0), ipady=3)
        tk.Button(audio, text="Clear", command=lambda: self.sound.set(""),
                  bg="#eef3fa", fg=ink, relief="flat", cursor="hand2",
                  padx=7).pack(side="left", padx=(5, 0), ipady=3)

        actions = tk.Frame(card, bg="white")
        actions.pack(fill="x", pady=(13, 0))
        self.start_button = tk.Button(actions, text="Start reminder",
                                      command=self.start, bg=blue, fg="white",
                                      activebackground="#1f56b7",
                                      activeforeground="white", relief="flat",
                                      cursor="hand2", font=("Segoe UI Semibold", 10))
        self.start_button.pack(side="left", fill="x", expand=True, ipady=7)
        self.stop_button = tk.Button(actions, text="Stop", command=self.stop,
                                     bg="#edf1f7", fg=ink, relief="flat",
                                     cursor="hand2", state="disabled",
                                     font=("Segoe UI Semibold", 10))
        self.stop_button.pack(side="left", padx=(8, 0), ipady=7, ipadx=16)
        tk.Button(actions, text="Test push", command=self._notify,
                  bg="#edf1f7", fg=ink, relief="flat", cursor="hand2",
                  font=("Segoe UI", 10)).pack(side="left", padx=(8, 0),
                                               ipady=7, ipadx=7)

        footer = tk.Frame(self.root, bg="#f3f6fa", padx=21)
        footer.pack(fill="x", pady=(0, 8))
        tk.Label(footer, text="Close to hide. Click a push or reopen the app to return.",
                 bg="#f3f6fa", fg=muted, font=("Segoe UI", 9)).pack(side="left")
        tk.Button(footer, text="Exit app", command=self.exit,
                  bg="#f3f6fa", fg=muted, relief="flat", cursor="hand2",
                  font=("Segoe UI", 9)).pack(side="right")

    def _install_open_handler(self) -> None:
        self.hwnd = user32.GetParent(self.root.winfo_id())
        if not self.hwnd:
            self.hwnd = self.root.winfo_id()
        self._wndproc_ref = WNDPROC(self._wndproc)
        ctypes.set_last_error(0)
        self._old_wndproc = user32.SetWindowLongPtrW(
            self.hwnd, GWL_WNDPROC,
            ctypes.cast(self._wndproc_ref, ctypes.c_void_p))
        if not self._old_wndproc and ctypes.get_last_error():
            raise OSError("Could not create the app message handler.")

    def _wndproc(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if msg == OPEN_MESSAGE:
            self.show()
            return 0
        return user32.CallWindowProcW(self._old_wndproc, hwnd, msg,
                                       wparam, lparam)

    def _browse(self) -> None:
        selected = filedialog.askopenfilename(
            title="Choose reminder sound",
            filetypes=[("Audio files", "*.wav *.mp3 *.wma"),
                       ("All files", "*.*")])
        if selected:
            self.sound.set(selected)

    def _schedule_save(self, *_args: object) -> None:
        if self._save_job is not None:
            self.root.after_cancel(self._save_job)
        self._save_job = self.root.after(400, self._save_settings)

    def _duration_text(self) -> str:
        try:
            return format_remaining(parse_duration(self.hours.get(), self.minutes.get(),
                                                   self.seconds.get()))
        except ValueError:
            return "--:--:--"

    def _duration_changed(self, *_args: object) -> None:
        self._schedule_save()
        if self.timer.deadline is None:
            self.countdown.set(self._duration_text())

    def _save_settings(self) -> None:
        self._save_job = None
        try:
            save_settings(self._settings_path, {
                "hours": self.hours.get(),
                "minutes": self.minutes.get(),
                "seconds": self.seconds.get(),
                "notification_title": self.notification_title.get(),
                "notification_body": self.notification_body.get(),
                "sound": self.sound.get(),
            })
            self._save_error_shown = False
        except OSError as exc:
            if not self._save_error_shown:
                self._save_error_shown = True
                messagebox.showwarning(APP_NAME, f"Could not save settings:\n{exc}")

    def start(self) -> None:
        try:
            seconds = parse_duration(self.hours.get(), self.minutes.get(),
                                     self.seconds.get())
        except ValueError:
            self.show()
            messagebox.showerror(APP_NAME,
                                 "Enter a duration from 1 second to 30 days, using whole numbers.")
            return
        self.timer.start(seconds, time.time())
        self.status.set("Running · repeats automatically")
        self.countdown.set(format_remaining(seconds))
        self.start_button.configure(text="Restart reminder")
        self.stop_button.configure(state="normal")
        self._update_clock(seconds)

    def stop(self) -> None:
        self.timer.stop()
        self._stop_sound()
        self._close_popup()
        self.status.set("Stopped")
        self.countdown.set("--:--:--")
        self.start_button.configure(text="Start reminder")
        self.stop_button.configure(state="disabled")
        self._update_clock(0)

    def _tick(self) -> None:
        if self._exiting:
            return
        now = time.time()
        if self.timer.tick(now):
            self._notify()
        if self.timer.deadline is not None:
            remaining = max(0, int(self.timer.deadline - now + 0.999))
            self.countdown.set(format_remaining(remaining))
            self._update_clock(remaining)
        self.root.after(1000, self._tick)

    def _update_clock(self, remaining: int) -> None:
        fraction = remaining / self.timer.period if self.timer.deadline else 0
        self.clock.itemconfigure(self.clock_arc,
                                 extent=-min(359, max(0, int(fraction * 359))))

    def _notify(self) -> None:
        self._show_popup()
        if not self.sound.get() or not self._play_sound(self.sound.get()):
            user32.MessageBeep(0x40)

    def _show_popup(self) -> None:
        width, height = 400, 190
        work = wintypes.RECT()
        if user32.SystemParametersInfoW(SPI_GETWORKAREA, 0,
                                         ctypes.byref(work), 0):
            right, bottom = work.right, work.bottom
        else:
            right, bottom = (self.root.winfo_screenwidth(),
                             self.root.winfo_screenheight())
        x, y = right - width - 18, bottom - height - 110

        if self.popup is None:
            self.popup = tk.Toplevel(self.root)
            self.popup.withdraw()
            self.popup.overrideredirect(True)
            self.popup.attributes("-topmost", True)
            self.popup.configure(bg="#162b49")
            self.popup_canvas = tk.Canvas(self.popup, width=width, height=height,
                                          bg="#162b49", highlightthickness=0)
            self.popup_canvas.pack()
            self.popup_canvas.bind("<Button-1>", self._handle_popup_click)
            self.popup.update_idletasks()
            popup_hwnd = user32.GetParent(self.popup.winfo_id())
            corner_preference = ctypes.c_int(2)
            dwmapi.DwmSetWindowAttribute(popup_hwnd, 33,
                                          ctypes.byref(corner_preference),
                                          ctypes.sizeof(corner_preference))
        else:
            if self._popup_timeout:
                self.root.after_cancel(self._popup_timeout)
            if self._popup_animation:
                self.root.after_cancel(self._popup_animation)

        canvas = self.popup_canvas
        canvas.delete("all")
        canvas.create_rectangle(1, 1, width - 1, height - 1,
                                fill="#162b49", outline="#3f5d84", width=1)
        canvas.create_rectangle(1, 1, 5, height - 1, fill="#69a2ff",
                                outline="#69a2ff")
        canvas.create_oval(21, 23, 57, 59, outline="#85b4ff", width=2)
        canvas.create_line(39, 41, 39, 30, fill="#e8f1ff", width=2)
        canvas.create_line(39, 41, 48, 45, fill="#e8f1ff", width=2)
        canvas.create_oval(36, 38, 42, 44, fill="#85b4ff", outline="")
        canvas.create_text(72, 25, text="INTERVAL REMINDER", anchor="nw",
                           fill="#89b7ff", font=("Segoe UI Semibold", 8))
        title = self.notification_title.get().strip() or APP_NAME
        if len(title) > 42:
            title = title[:41] + "…"
        canvas.create_text(72, 43, text=title, anchor="nw", fill="white",
                           width=275, font=("Segoe UI Semibold", 12))
        body = self.notification_body.get().strip() or "Your interval is up."
        if len(body) > 110:
            body = body[:109] + "…"
        canvas.create_text(24, 81, text=body, anchor="nw", width=352,
                           fill="#d2dfef", font=("Segoe UI", 10))
        canvas.create_line(24, 145, 376, 145, fill="#3f5879", width=1)
        canvas.create_text(24, 165, text="↻  Repeats automatically",
                           anchor="w", fill="#a7bbd5",
                           font=("Segoe UI", 9))
        canvas.create_text(370, 165, text="OPEN  →", anchor="e",
                           fill="#a8caff", font=("Segoe UI Semibold", 9))
        canvas.create_text(369, 28, text="×", anchor="center",
                           fill="#b7c9df", font=("Segoe UI", 17))

        self.popup.geometry(f"{width}x{height}+{x}+{y + 24}")
        self.popup.deiconify()
        self.popup.lift()
        self._animate_popup(0, x, y, width, height)
        self._popup_timeout = self.root.after(15000, self._close_popup)

    def _animate_popup(self, step: int, x: int, y: int,
                       width: int, height: int) -> None:
        if self.popup is None:
            return
        progress = min(1.0, step / 8)
        offset = int(24 * (1 - progress) ** 2)
        self.popup.geometry(f"{width}x{height}+{x}+{y + offset}")
        if step < 8:
            self._popup_animation = self.root.after(
                18, self._animate_popup, step + 1, x, y, width, height)
        else:
            self._popup_animation = None

    def _handle_popup_click(self, event: tk.Event) -> None:
        if event.x > 344 and event.y < 56:
            self._close_popup()
        else:
            self._close_popup()
            self.show()

    def _close_popup(self) -> None:
        if self._popup_timeout:
            self.root.after_cancel(self._popup_timeout)
            self._popup_timeout = None
        if self._popup_animation:
            self.root.after_cancel(self._popup_animation)
            self._popup_animation = None
        if self.popup is not None:
            self.popup.destroy()
            self.popup = None

    def _stop_sound(self) -> None:
        if self._playing:
            winmm.mciSendStringW("close IntervalReminderAudio", None, 0, None)
            self._playing = False

    def _play_sound(self, path: str) -> bool:
        self._stop_sound()
        if not Path(path).is_file():
            return False
        if winmm.mciSendStringW(
                f'open "{path}" alias IntervalReminderAudio', None, 0, None):
            return False
        self._playing = True
        if winmm.mciSendStringW("play IntervalReminderAudio", None, 0, None):
            self._stop_sound()
            return False
        return True

    def hide(self) -> None:
        self.root.withdraw()

    def show(self) -> None:
        self.root.deiconify()
        self.root.lift()
        user32.SetForegroundWindow(self.hwnd)
        self.root.focus_force()

    def exit(self) -> None:
        if self._save_job is not None:
            self.root.after_cancel(self._save_job)
            self._save_settings()
        self._exiting = True
        self._stop_sound()
        self._close_popup()
        user32.SetWindowLongPtrW(self.hwnd, GWL_WNDPROC, self._old_wndproc)
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    mutex = kernel32.CreateMutexW(None, False,
                                   "Local\\IntervalReminderDesktopApp")
    if not mutex:
        raise OSError("Could not create the app mutex.")
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        existing = user32.FindWindowW(None, APP_NAME)
        if existing:
            user32.PostMessageW(existing, OPEN_MESSAGE, 0, 0)
        else:
            user32.MessageBoxW(None, "Interval Reminder is already running. "
                               "Click its popup to show the window.",
                               APP_NAME, 0x40)
        kernel32.CloseHandle(mutex)
        return
    try:
        ReminderApp().run()
    finally:
        kernel32.CloseHandle(mutex)


if __name__ == "__main__":
    if sys.platform != "win32":
        raise SystemExit("This app requires Windows.")
    main()
