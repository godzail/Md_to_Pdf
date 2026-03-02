# Python script to build the SchedaIso application using PyInstaller

# bash options that make scripts fail-fast and safer
# -e: exit on any command failure
# -u: treat unset variables as an error
# -o pipefail: pipeline fails if any command fails
set -euo pipefail

echo "Building md2pdf App..."

# activate virtual environment if available
if [ -f ".venv/scripts/activate" ]; then
    # shellcheck disable=SC1091
    # source the venv activation script so subsequent commands use the venv python
    source .venv/scripts/activate
else
    # if no venv, continue but warn the user
    echo ".venv/scripts/activate not found — continuing without activating virtualenv"
fi

# name used for the pyinstaller output directory
name="md2pdf"

# Build executable with pyinstaller for CLI usage. Options:
# --name: sets output folder/executable name
# --onedir: create a directory instead of onefile (keeps supporting files)
# --clean/--noconfirm: remove temporary files and avoid prompts
# --optimize: bytecode optimization level
# --add-data: include additional data files (format: src:dest for POSIX)
# --hidden-import: force inclusion of imports not detected by analysis
pyinstaller --name="$name" \
            --onedir \
            --clean \
            --noconfirm \
            --noupx \
            --optimize=2 \
            --icon="md2pdf.ico" \
            --hidden-import loguru \
            --additional-hooks-dir=. \
            --add-data "src/styles;src/styles" \
            _main.py

# ensure the dist output directory exists before copying files
mkdir -p "dist/$name"
mkdir -p "dist/$name"/docs

# copy configuration files if present; warn otherwise
cp -f "config.toml" "dist/$name/config.toml"

# copy if exist documentation files into the distribution
if [ -d "docs" ]; then
    cp -r "docs/"* "dist/$name/docs/"
else
    echo "Warning: docs directory not found, skipping documentation copy"
fi

echo "Build complete. Check dist folder for executable."
# pause to let user see the final message (similar to Windows 'pause')
read -n1 -r -p "Press any key to continue..." _
echo
exit 0