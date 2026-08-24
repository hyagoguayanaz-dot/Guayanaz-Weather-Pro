#!/usr/bin/env python3
"""
Guayanaz Weather PRO - Build Script
Automates the compilation process for Windows .exe generation
"""

import subprocess
import os
import shutil
import sys

def build_executable():
    """Build the standalone executable using PyInstaller"""
    project_dir = os.path.dirname(os.path.abspath(__file__))
    dist_dir = os.path.join(project_dir, "dist")
    build_dir = os.path.join(project_dir, "build")
    
    # Clean previous builds
    if os.path.exists(dist_dir):
        shutil.rmtree(dist_dir)
    if os.path.exists(build_dir):
        shutil.rmtree(build_dir)
    
    # PyInstaller command
    cmd = [
        "pyinstaller",
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--name", "Guayanaz Weather PRO",
        "--add-data", "search_history.json;.",
        "--add-data", "assets;assets",
        "--optimize", "2",
        "app.py"
    ]
    
    print("Construindo executável...")
    print("Comando:", " ".join(cmd))
    
    try:
        result = subprocess.run(cmd, cwd=project_dir, check=True)
        print("\n✅ Build concluído com sucesso!")
        print(f"Executável localizado em: {dist_dir}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Erro durante o build: {e}")
        return False
    except FileNotFoundError:
        print("\n❌ PyInstaller não encontrado. Instale com: pip install pyinstaller")
        return False

if __name__ == "__main__":
    success = build_executable()
    sys.exit(0 if success else 1)