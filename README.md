# Interval Reminder

English | [中文](README.zh.md)

<p>
  <a href="https://github.com/fannshinnmiinndexi-hub/interval-reminder/releases/latest"><img alt="Version 1.0.0" src="https://img.shields.io/badge/version-1.0.0-d97757?style=flat-square"></a>
  <img alt="Windows 10 and 11, portable" src="https://img.shields.io/badge/Windows-10%20%7C%2011%2C%20portable-3b82c4?style=flat-square">
  <img alt="Python standard library only" src="https://img.shields.io/badge/Python-standard%20library%20only-3a9f6b?style=flat-square">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-7a7870?style=flat-square"></a>
</p>

A lightweight, portable Windows reminder. Set a duration and press **Start**. It shows a custom desktop popup at each interval until you press **Stop** or **Exit**.

<p>
  <img alt="The Interval Reminder window: a 30-minute interval, the title Time for a break, and a message to look away from the screen, stand up, walk around and drink some water" src="docs/images/window.png" width="390">
  <img alt="The popup at the bottom right of the screen: Time for a break, with the message, repeating automatically" src="docs/images/popup.png" width="400">
</p>

## Why: a desk job is hard on the body

Hours at a computer mean long stretches of sitting and staring at a screen at one distance. The World Health Organization advises that [all age groups should limit the time they spend sedentary](https://www.who.int/news-room/fact-sheets/detail/physical-activity), and links more sedentary time in adults to higher rates of cardiovascular disease, cancer and type 2 diabetes. For the eyes, eye-care groups such as the American Academy of Ophthalmology and the American Optometric Association recommend the [20-20-20 rule](https://www.healthline.com/health/eye-health/20-20-20-rule): every 20 minutes, look at something about 20 feet (6 m) away for 20 seconds. The evidence for that rule is thin, but a regular break costs little.

The hard part is remembering while you work. Interval Reminder keeps the rhythm for you: pick an interval, write what the break is for, and a popup comes back on its own until you stop it. Some ways to use it:

- **Every 20 minutes:** "Look out of the window for 20 seconds."
- **Every 30 to 60 minutes:** "Stand up, stretch and walk around."
- **Every hour:** "Drink some water."

It is a reminder, not medical advice.

## Use

1. Download `IntervalReminder-v1.0.0-win64-portable.zip` from [the latest release](https://github.com/fannshinnmiinndexi-hub/interval-reminder/releases/latest), unzip it, and open `IntervalReminder-Portable.exe`.
2. Enter hours, minutes, and seconds. Edit the notification title and message. Optionally choose a WAV, MP3, or WMA sound.
3. Press **Start reminder**. Closing the window keeps the timer running in the background, without a visible tray icon.
4. Click the popup to reopen the controls, or open `IntervalReminder-Portable.exe` again. Press **Stop** to pause reminders or **Exit app** to quit. The popup closes itself after 15 seconds; dismissing it does not stop the timer.

Use **Test push** to check the popup and sound without starting the timer.

Every edit to the duration, notification title, and message saves automatically. Selecting or clearing an audio file saves too. The settings are stored in `IntervalReminder.settings.json` beside the executable (or beside `reminder.py` when running from source) and reload when you reopen the app. Keep the app in a writable folder so these settings can be saved. If you move or delete the selected audio file, choose it again; the app uses the Windows information sound when the file cannot be played.

The popup is drawn by the app and does not appear in Windows Notification Center. A custom sound plays through the app; otherwise it uses the Windows information sound. The computer must be running; after sleep, the app sends one reminder when it wakes and continues the schedule.

The portable build is intended for 64-bit Windows 10 and 11. It needs no installation, Python, or internet connection. It does not start automatically with Windows.

## Run from source

On Windows with Python 3.12 or newer:

```powershell
pythonw reminder.py
```

The source uses only Python's standard library.
