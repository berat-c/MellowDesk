# MellowDesk

MellowDesk is a Windows desktop-personalization workspace for setting accent and system
colors, managing wallpapers, and saving reusable visual presets.

## Build

Regenerate the MellowDesk icon with:

```powershell
python build_icon.py
```

Build the MellowDesk GUI executable with:

```powershell
pyinstaller --noconfirm MellowDesk.spec
```
