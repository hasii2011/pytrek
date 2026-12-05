# macOS Startup Notices (`ApplePersistenceIgnoreState` & FFmpeg)

## Symptoms

When launching `PyTrek.app` or `python -m pytrek.PyTrek`, two startup notices appeared:

```text
pyglet/media/codecs/__init__.pyc:113: UserWarning: FFmpeg release version not found. This may be a new or untested release.
PyTrek[50256:3497581] ApplePersistenceIgnoreState: Existing state will not be touched. New state will be written to /var/folders/.../T/pytrek.savedState
```

## Root Causes

1. **`ApplePersistenceIgnoreState` (`pyglet/app/cocoa.py`):**
   `pyglet` includes an old macOS 10.8 (Mountain Lion) workaround that checks `NSUserDefaults.standardUserDefaults().objectForKey_("ApplePersistenceIgnoreState")` on startup and sets it to `True` when missing. Having `ApplePersistenceIgnoreState = True` in `NSUserDefaults` is what causes macOS AppKit to log the `"Existing state will not be touched..."` notice.
2. **FFmpeg `UserWarning` (`pyglet/media/codecs/__init__.py`):**
   `pyglet 2.1.14`'s `release_versions` lookup table only lists FFmpeg 4.x–8.x (`avcodec` 58–62), so systems with FFmpeg 9.x (`avcodec: 63`) emitted a `UserWarning` when `arcade` imported `pyglet`.

## Permanent Fixes Implemented

1. **`requirements.txt`:**
   * Pins `pyglet==2.1.19` (compatible with `arcade==3.3.3`, which requires `pyglet~=2.1.5`), which officially adds FFmpeg 9.x (`avcodec: 63, avformat: 63, avutil: 61, swresample: 7, swscale: 10`) to `pyglet/media/codecs/ffmpeg_lib/compat.py`.
2. **`src/pytrek/PyTrek.py`:**
   * Calls `_disableMacOSPersistenceIgnoreState()` at the start of `main()` on macOS to set `ApplePersistenceIgnoreState = False` in `NSUserDefaults` before `pyglet/app/cocoa.py` initializes, preventing `pyglet` from writing `True`.
3. **`setup.py`:**
   * Sets `'CFBundleIdentifier': 'pytrek'` (instead of `'game'`) and `'NSQuitAlwaysKeepsWindows': False` in `PY2APP_OPTIONS['plist']` (without `'ApplePersistenceIgnoreState': True`).

## Manual CLI Reset (If Needed)

```zsh
defaults write pytrek ApplePersistenceIgnoreState -bool NO
defaults write org.python.python ApplePersistenceIgnoreState -bool NO
```
