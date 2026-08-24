# Guayanaz Weather PRO - Build Instructions

## Prerequisites
- Python 3.11+
- Windows OS (for .exe generation)
- pip package manager

## Installation Steps

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Build executable (.exe) using PyInstaller:**
   ```bash
   # Navigate to the project directory
   cd "C:\Users\hyago\Guayana Weather Pro"
   
   # Build the executable (one-file mode)
   pyinstaller --onefile --windowed --name "Guayanaz Weather PRO" app.py
   
   # Or build with additional options for better compatibility
   pyinstaller --onefile --windowed --name "Guayanaz Weather PRO" --add-data "search_history.json;." app.py
   ```

3. **The executable will be created in:**
   - `dist/Guayanaz Weather PRO.exe`

## Alternative Build Commands

### With custom icon:
```bash
pyinstaller --onefile --windowed --icon=icon.ico --name "Guayanaz Weather PRO" app.py
```

### With optimization:
```bash
pyinstaller --onefile --windowed --optimize=2 --name "Guayanaz Weather PRO" app.py
```

## Running the Application

Before building, you can test the application directly:
```bash
python app.py
```

## Distribution

The `dist/` folder contains the standalone executable that can be run on any Windows machine without requiring Python installation.

## Notes

- The first launch may take slightly longer as it extracts bundled files
- Antivirus software may flag PyInstaller executables - this is a known false positive
- Network access is required at runtime to fetch METAR data from CheckWX API