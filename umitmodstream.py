import concurrent.futures
import os
import re
import warnings
import requests
import urllib3

warnings.filterwarnings("ignore")
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

M3U8_HEADER = """#EXTM3U
#EXT-X-VERSION:3
#EXT-X-STREAM-INF:BANDWIDTH=5500000,AVERAGE-BANDWIDTH=8976000,RESOLUTION=1920x1080,CODECS="avc1.640028,mp4a.40.2",FRAME-RATE=25"""

OUTPUT_FOLDER = "androstream"
BASE_PATTERN = "https://mahsunsports{}.xyz"
TEST_CHANNEL = "androstreamlivebs1"

CHANNELS = [
    "androstreamlivebiraz1", "androstreamlivebs1", "androstreamlivebs2", "androstreamlivebs3",
    "androstreamlivebs4", "androstreamlivebs5", "androstreamlivebsm1", "androstreamlivebsm2",
    "androstreamlivess1", "androstreamlivess2", "androstreamlivessplus1", "androstreamliveidm",
    "androstreamlivecbcs", "androstreamlivessplus2", "androstreamlivets", "androstreamlivets1",
    "androstreamlivets2", "androstreamlivets3", "androstreamlivets4", "androstreamlivesm1",
    "androstreamlivesm2", "androstreamlivees1", "androstreamlivees2", "androstreamlivetb",
    "androstreamlivetb1", "androstreamlivetb2", "androstreamlivetb3", "androstreamlivetb4",
    "androstreamlivetb5", "androstreamlivetb6", "androstreamlivetb7", "androstreamlivetb8",
    "androstreamliveexn", "androstreamliveexn1", "androstreamliveexn2", "androstreamliveexn3",
    "androstreamliveexn4", "androstreamliveexn5", "androstreamliveexn6", "androstreamliveexn7",
    "androstreamliveexn8", "androstreamlivetrt1", "androstreamlivetrts", "androstreamlivetrtsy", "androstreamliveatv", "androstreamliveas", "androstreamliveht", "androstreamlivenba", "androstreamlivetv85", "androstreamlivefb", "androstreamlivesptstv", "androstreamlivegs",
]

BASEURLS_RE = re.compile(r"baseurls\s*=\s*\[(.*?)\]", re.DOTALL | re.IGNORECASE)


def parse_baseurls(html_text: str) -> list[str]:
    match = BASEURLS_RE.search(html_text)
    if not match:
        return []
    cleaned = (
        match.group(1)
        .replace('"', "")
        .replace("'", "")
        .replace("\n", "")
        .replace("\r", "")
    )
    return list({
        u.strip().rstrip("/")
        for u in cleaned.split(",")
        if u.strip().startswith("http")
    })


def check_event_domain(index: int):
    base_url = BASE_PATTERN.format(index)
    event_url = f"{base_url}/event.html?id={TEST_CHANNEL}"
    try:
        resp = requests.get(event_url, headers=HEADERS, timeout=4, verify=False)
        if resp.status_code == 200:
            servers = parse_baseurls(resp.text)
            if servers:
                return base_url, servers
    except requests.RequestException:
        return None
    return None


def build_m3u8_url(server: str, channel_id: str) -> str:
    server = server.rstrip("/")
    if "checklist" in server:
        url = f"{server}/{channel_id}.m3u8"
    else:
        url = f"{server}/checklist/{channel_id}.m3u8"
    return url.replace("checklist//", "checklist/")


def test_server(server: str, referer: str) -> str | None:
    test_url = build_m3u8_url(server, TEST_CHANNEL)
    try:
        resp = requests.get(
            test_url,
            headers={**HEADERS, "Referer": referer},
            timeout=4,
            verify=False,
        )
        if resp.status_code == 200:
            return server.rstrip("/")
    except requests.RequestException:
        return None
    return None


def main():
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    print("🔍 Event URL üzerinden aktif domain ve baseurls aranıyor (12-99)...")

    active_site = None
    servers = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(check_event_domain, i) for i in range(12, 100)]
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            if result:
                active_site, servers = result
                for f in futures:
                    f.cancel()
                break

    if not active_site or not servers:
        print("❌ Aktif domain veya baseurls bulunamadı.")
        return

    print(f"✅ Aktif domain: {active_site} ({len(servers)} sunucu bulundu)")
    print("⚡ Sunucular paralel test ediliyor...")

    active_server = None
    referer = active_site + "/"
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(10, len(servers))) as executor:
        s_futures = [executor.submit(test_server, srv, referer) for srv in servers]
        for future in concurrent.futures.as_completed(s_futures):
            ok_server = future.result()
            if ok_server:
                active_server = ok_server
                for f in s_futures:
                    f.cancel()
                break

    if not active_server:
        print("❌ Çalışan yayın sunucusu bulunamadı.")
        return

    print(f"🎯 Aktif yayın sunucusu: {active_server}")
    for cid in CHANNELS:
        furl = build_m3u8_url(active_server, cid)
        file_content = f"{M3U8_HEADER}\n{furl}"
        file_path = os.path.join(OUTPUT_FOLDER, f"{cid}.m3u8")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(file_content)

    print(f"🏁 Tamamlandı! {len(CHANNELS)} dosya '{OUTPUT_FOLDER}' klasörüne yazıldı.")


if __name__ == "__main__":
    main()
