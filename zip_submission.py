import zipfile
import os
from pathlib import Path

# Paths
ROOT = Path(__file__).resolve().parent
src_dir = ROOT / "starter_v0"
zip_path = ROOT / "Day04_G11_E403.zip"

# Exclude list
exclude_dirs = {".venv", "__pycache__", ".git", ".pytest_cache", ".streamlit", ".venv-msys-broken"}
exclude_files = {".env", ".env.local"}

print("Starting compression...")
file_count = 0

with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(src_dir):
        # Filter directories in-place to prevent os.walk from entering them
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        
        for file in files:
            if file in exclude_files or file.endswith(".pyc") or file.endswith(".pyo"):
                continue
            file_path = Path(root) / file
            # Save it inside the zip under starter_v0/ path
            archive_name = file_path.relative_to(ROOT)
            zipf.write(file_path, archive_name)
            file_count += 1

print(f"Compressed successfully! Total {file_count} files zipped.")
print(f"Saved submission archive to: {zip_path}")
