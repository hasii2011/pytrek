# macOS `ApplePersistenceIgnoreState` Notice

## Symptom

When launching `PyTrek.app`, macOS logs a message similar to:

```text
PyTrek[21189:2854956] ApplePersistenceIgnoreState: Existing state will not be touched. New state will be written to /var/folders/.../T/game.savedState
```

## Cause

macOS AppKit's window-state restoration system tracks saved state under `~/Library/Saved Application State/<CFBundleIdentifier>.savedState`. Because `setup.py` sets `'CFBundleIdentifier': 'game'` in `PY2APP_OPTIONS['plist']`, macOS uses `game.savedState`. When it detects stale or ignored state (for example after a crash/force-quit or when state restoration is disabled), it logs this notice and writes temporary state to `/var/folders/.../T/game.savedState`.

## How to Fix / Silence It

### 1. Quick Local Fix (via `defaults`)

Tell macOS to ignore saved state for the bundle identifier:

```zsh
defaults write game ApplePersistenceIgnoreState YES
```

Optionally, remove any stale saved state directory:

```zsh
rm -rf ~/Library/Saved\ Application\ State/game.savedState
```

*(If `CFBundleIdentifier` is later changed from `'game'` to another value, use that bundle identifier in the commands above.)*

### 2. Permanent Fix in `setup.py`

In `PY2APP_OPTIONS['plist']` inside `setup.py`:

* Add `'NSQuitAlwaysKeepsWindows': False` (and/or `'ApplePersistenceIgnoreState': True`) so macOS does not attempt to persist or restore window state for `PyTrek.app`.
* Consider updating `'CFBundleIdentifier': 'game'` to a unique identifier (such as `'com.hasii2011.pytrek'` or `'pytrek'`) to avoid colliding with other apps using `'game'`.
