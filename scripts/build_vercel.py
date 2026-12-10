# Publish the existing Flask static assets at the same URLs through Vercel's CDN.
from pathlib import Path
from shutil import copytree


# Copy the full asset tree, including vendor fonts and relative module imports.
def build():
    root = Path(__file__).resolve().parents[1]
    copytree(root / "app" / "static", root / "public" / "static", dirs_exist_ok=True)
    print("Prepared public/static for Vercel.")


if __name__ == "__main__":
    build()
