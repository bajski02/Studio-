"""Rehydrate selected Unsplash photos from sources.txt for repeat rendering."""

from concurrent.futures import ThreadPoolExecutor
import sys
from pathlib import Path
from urllib.request import urlopen
from PIL import Image
from io import BytesIO

ROOT = Path(__file__).resolve().parent
catalog = {
    line.split()[0]: line.split()[2]
    for line in (ROOT / "sources.txt").read_text().splitlines()
    if line.strip()
}


def fetch(name):
    url = catalog[name]
    if (
        not url.startswith("https://images.unsplash.com/photo-")
        or Path(name).name != name
    ):
        raise ValueError(name)
    target = ROOT / (name + ".jpg")
    if target.exists():
        with Image.open(target) as image:
            image.verify()
        return target
    with urlopen(url + "?w=1500&q=85", timeout=25) as response:
        data = response.read()
    with Image.open(BytesIO(data)) as image:
        image.verify()
    target.write_bytes(data)
    return target


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        for file in pool.map(fetch, sys.argv[1:] or catalog):
            print(file.name)
