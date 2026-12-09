# Interval Reminder

[English](README.md) | 中文

<p>
  <a href="https://github.com/fannshinnmiinndexi-hub/interval-reminder/releases/latest"><img alt="版本 1.0.0" src="https://img.shields.io/badge/version-1.0.0-d97757?style=flat-square"></a>
  <img alt="Windows 10 和 11，免安装" src="https://img.shields.io/badge/Windows-10%20%7C%2011%2C%20portable-3b82c4?style=flat-square">
  <img alt="只用 Python 标准库" src="https://img.shields.io/badge/Python-standard%20library%20only-3a9f6b?style=flat-square">
  <a href="LICENSE"><img alt="MIT 许可" src="https://img.shields.io/badge/license-MIT-7a7870?style=flat-square"></a>
</p>

一个轻量、免安装的 Windows 间隔提醒工具。设好时长，按 **Start**，它就每隔这段时间在桌面弹出一次自定义提醒，直到你按 **Stop** 或 **Exit**。

<p>
  <img alt="Interval Reminder 的窗口：间隔 30 分钟，标题是 Time for a break，提醒内容是看看远处、站起来走走、喝点水" src="docs/images/window.png" width="390">
  <img alt="屏幕右下角的弹窗：Time for a break 和提醒内容，会自动重复" src="docs/images/popup.png" width="400">
</p>

## 为什么：久坐办公伤身体

整天对着电脑，意味着长时间坐着、长时间盯着同一距离的屏幕。世界卫生组织建议[所有年龄段都应减少久坐时间](https://www.who.int/news-room/fact-sheets/detail/physical-activity)，并指出成年人久坐越多，心血管疾病、癌症和 2 型糖尿病的发生率越高。眼睛方面，美国眼科学会、美国验光协会等护眼机构推荐 [20-20-20 法则](https://www.healthline.com/health/eye-health/20-20-20-rule)：每 20 分钟，看约 20 英尺（6 米）外的东西 20 秒。这条法则的证据并不充分，但定时休息一下几乎没有成本。

难的是工作时想得起来。Interval Reminder 替你记着节奏：选一个间隔，写下这次休息要做什么，弹窗就会自己一次次回来，直到你停下它。几种用法：

- **每 20 分钟：**「看窗外 20 秒。」
- **每 30 到 60 分钟：**「站起来，伸展一下，走一走。」
- **每小时：**「喝点水。」

它只是提醒，不是医疗建议。

## 使用

1. 从[最新版本](https://github.com/fannshinnmiinndexi-hub/interval-reminder/releases/latest)下载 `IntervalReminder-v1.0.0-win64-portable.zip`，解压后打开 `IntervalReminder-Portable.exe`。
2. 输入小时、分钟和秒，编辑提醒标题和内容。可以选一个 WAV、MP3 或 WMA 提示音。
3. 按 **Start reminder**。关掉窗口后计时器仍在后台运行，托盘里不显示图标。
4. 点击弹窗可以重新打开控制窗口，也可以再次打开 `IntervalReminder-Portable.exe`。按 **Stop** 暂停提醒，按 **Exit app** 退出。弹窗 15 秒后自动关闭；关掉弹窗不会停止计时。

用 **Test push** 可以在不启动计时的情况下试一下弹窗和声音。

时长、提醒标题和内容每次修改都会自动保存，选择或清除音频文件也会保存。设置存放在程序旁边的 `IntervalReminder.settings.json`（从源码运行时在 `reminder.py` 旁边），重新打开时自动载入。请把程序放在可写入的文件夹里，设置才能保存。如果移动或删除了选中的音频文件，需要重新选择；文件无法播放时，程序改用 Windows 的信息提示音。

弹窗由程序自己绘制，不会出现在 Windows 通知中心。自定义声音由程序播放，否则使用 Windows 的信息提示音。电脑需要保持运行；从睡眠中唤醒后，程序会补发一次提醒，然后按原节奏继续。

免安装版面向 64 位 Windows 10 和 11，不需要安装，不需要 Python，也不需要联网。它不会随 Windows 自动启动。

## 从源码运行

在装有 Python 3.12 或更新版本的 Windows 上：

```powershell
pythonw reminder.py
```

源码只用到 Python 标准库。
