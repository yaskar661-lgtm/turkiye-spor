from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import threading
import requests

START_NUM = 100
END_NUM = 200
PROBE_SLUG = "androstreamlivebiraz1"
OUTPUT_DIR = Path("androstream")

CHANNELS = {
    "androstreamlivebiraz1": "TR:beIN Sport 1 HD",
    "androstreamlivebs1": "TR:beIN Sport 1 HD",
    "androstreamlivebs2": "TR:beIN Sport 2 HD",
    "androstreamlivebs3": "TR:beIN Sport 3 HD",
    "androstreamlivebs4": "TR:beIN Sport 4 HD",
    "androstreamlivebs5": "TR:beIN Sport 5 HD",
    "androstreamlivebsm1": "TR:beIN Sport Max 1 HD",
    "androstreamlivebsm2": "TR:beIN Sport Max 2 HD",
    "androstreamlivess1": "TR:S Sport 1 HD",
    "androstreamlivess2": "TR:S Sport 2 HD",
    "androstreamlivessplus1": "TR:S Sport+ 1 HD",
    "androstreamlivessplus2": "TR:S Sport+ 2 HD",
    "androstreamlivets": "TR:Tivibu Sport HD",
    "androstreamlivets1": "TR:Tivibu Sport 1 HD",
    "androstreamlivets2": "TR:Tivibu Sport 2 HD",
    "androstreamlivets3": "TR:Tivibu Sport 3 HD",
    "androstreamlivets4": "TR:Tivibu Sport 4 HD",
    "androstreamlivesm1": "TR:Smart Sport 1 HD",
    "androstreamlivesm2": "TR:Smart Sport 2 HD",
    "androstreamlivees1": "TR:Euro Sport 1 HD",
    "androstreamlivees2": "TR:Euro Sport 2 HD",
    "androstreamliveexn": "TR:Exxen HD",
    "androstreamliveexn1": "TR:Exxen 1 HD",
    "androstreamliveexn2": "TR:Exxen 2 HD",
    "androstreamliveexn3": "TR:Exxen 3 HD",
    "androstreamliveexn4": "TR:Exxen 4 HD",
    "androstreamliveexn5": "TR:Exxen 5 HD",
    "androstreamliveexn6": "TR:Exxen 6 HD",
    "androstreamliveexn7": "TR:Exxen 7 HD",
    "androstreamliveexn8": "TR:Exxen 8 HD",
}

MASTER_TEMPLATE = """#EXTM3U
#EXT-X-VERSION:3
#EXT-X-STREAM-INF:BANDWIDTH=5500000,AVERAGE-BANDWIDTH=8976000,RESOLUTION=1920x1080,CODECS="avc1.640028,mp4a.40.2",FRAME-RATE=25
{m3u8_url}
"""


def check_url(number: int, stop_event: threading.Event, timeout: float = 6.0) -> str | None:
    if stop_event.is_set():
        return None

    domain = f"https://andro.evrenesoglu{number}.click"
    url = f"{domain}/checklist/{PROBE_SLUG}.m3u8"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Referer": f"{domain}/",
        "Origin": domain,
        "Accept": "*/*",
    }

    try:
        resp = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        if resp.status_code == 200 and "#EXTM3U" in resp.text and not stop_event.is_set():
            stop_event.set()
            return domain
    except requests.RequestException as e:
        print(f"[{number}] Hata: {e}")
        return None

    return None


def find_active_domain(start: int = START_NUM, end: int = END_NUM, max_workers: int = 25) -> str | None:
    stop_event = threading.Event()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(check_url, num, stop_event): num
            for num in range(start, end + 1)
        }

        for future in as_completed(futures):
            domain = future.result()
            if domain:
                for f in futures:
                    if not f.done():
                        f.cancel()
                return domain

    return None


def generate_playlists(base_domain: str, channels: dict[str, str], output_dir: Path = OUTPUT_DIR) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    for slug, channel_name in channels.items():
        m3u8_url = f"{base_domain}/checklist/{slug}.m3u8"
        content = MASTER_TEMPLATE.format(m3u8_url=m3u8_url).strip() + "\n"

        out_file = output_dir / f"{slug}.m3u8"
        out_file.write_text(content, encoding="utf-8")
        print(f"[{channel_name}] -> {out_file} ({m3u8_url})")


if __name__ == "__main__":
    active_domain = find_active_domain()
    if active_domain:
        print(f"Aktif domain bulundu: {active_domain}\n")
        generate_playlists(active_domain, CHANNELS)
    else:
        print("100-200 aralığında aktif domain bulunamadı.")
