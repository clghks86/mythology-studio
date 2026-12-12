#!/usr/bin/env python3
"""Verify Commons metadata for the ep02 artwork slate and emit sources.json."""
from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = {"User-Agent": "MythologyStudioSelect/2.0 (personal research; clghks86@gmail.com)"}
SPEC = Path("/workspace/myth-v2/episodes/prometheus-002")
OUT = SPEC / "sources.json"

SLATE = [
    ("renan-charybdis", "File:Renan, Ary Ernest - Charybde et Scylla - CSR P 17 - Musée de la Vie romantique.jpg", "center", 0.0, "태초의 혼돈 · 바다와 폭풍"),
    ("bocklin-prometheuslandschaft", "File:Arnold Böcklin - Prometheuslandschaft (1885).jpg", "center", 0.0, "티탄의 시대 · 원시의 산맥"),
    ("prometheus-rahl", "File:Carl Rahl Prometheus.jpg", "center", 0.0, "프로메테우스 · 횃불을 든 티탄"),
    ("titans-jordaens", "File:Jacob Jordaens - The Fall of the Giants.jpg", "center", 0.0, "티탄과 신들의 전쟁 · 거인의 추락"),
    ("titans-rubens", "File:Peter Paul Rubens 108.jpg", "center", 0.0, "티탄의 몰락 · 루벤스 〈티탄의 추락〉"),
    ("aivazovsky-caucasus", "File:Aivazovsky Ivan Konstantinovich - Caucasus mountains from the sea (1899).jpg", "center", 0.0, "텅 빈 세상 · 아이바조프스키 〈바다에서 본 코카서스〉"),
    ("prometheus-silvestre", "File:PeinturesMuséeFabre135 Silvestre Prométhée1702.jpg", "center", 0.025, "흙으로 빚은 사람 · 실베스트르 〈프로메테우스의 인간 창조〉"),
    ("athena-conca", "File:Pallas Athena (Tommaso Conca) - Nationalmuseum - 157920.tif", "center", 0.0, "아테나의 숨결 · 토마소 콘카 〈팔라스 아테나〉"),
    ("prometheus-adam", "File:Prometheus Adam Louvre MR1745 edit.jpg", "center", 0.0, "처음 눈을 뜬 사람 · 니콜라 세바스티안 아당 〈프로메테우스〉(루브르)"),
    ("caucasus-roubaud", "File:Franz Roubaud. Count Argutinsky crossing the Caucasian range. 1892.jpg", "center", 0.0, "어둡고 추운 밤 · 루바우드 〈코카서스 산맥을 넘는 아르구틴스키〉"),
    ("eagle-wright", "File:Ferdinand von Wright - Golden Eagle by a Lake - A-2002-614 - Finnish National Gallery.jpg", "center", 0.0, "사람과 짐승 사이 · 페르디난트 폰 라이트 〈호숫가의 검독수리〉"),
    ("prometheus-piero", "File:Piero di Cosimo - The Myth of Prometheus - WGA17652.jpg", "center", 0.0, "신들의 몫, 사람의 몫 · 피에로 디 코시모 〈프로메테우스 신화〉"),
    ("zeus-ingres", "File:Jupiter and Thetis (Ingres).jpg", "top", 0.0, "불을 감춘 제우스 · 앵그르 〈주피터와 테티스〉"),
    ("prometheus-moreau", "File:Prometheus by Gustave Moreau.jpg", "center", 0.0, "프로메테우스의 결심 · 귀스타브 모로 〈프로메테우스〉"),
    ("phaeton-rubens", "File:Peter Paul Rubens - The Fall of Phaeton (National Gallery of Art)FXD.jpg", "center", 0.0, "태양의 수레 · 루벤스 〈파에톤의 추락〉"),
    ("prometheus-cossiers", "File:Jan Cossiers - Prometeo trayendo el fuego, 1637.jpg", "center", 0.0, "회향 줄기 속 불씨 · 코시에르 〈불을 옮기는 프로메테우스〉"),
    ("prometheus-vogel", "File:Hugo Vogel - Prometheus bringt den Menschen das Feuer, 1910.jpg", "center", 0.0, "땅으로 내려온 불 · 후고 포겔 〈인간에게 불을 가져다준 프로메테우스〉"),
    ("prometheus-fuger", "File:Heinrich fueger 1817 prometheus brings fire to mankind.jpg", "center", 0.0, "사람들의 불 · 퓌거 〈인간에게 불을 가져다준 프로메테우스〉"),
    ("alma-reading", "File:Sir Lawrence Alma-Tadema, English (born Netherlands) - A Reading from Homer - Google Art Project.jpg", "center", 0.0, "이야기가 시작되다 · 알마 타데마 〈호메로스를 읽다〉"),
    ("bruegel-crane", "File:Tretkran (Bruegel).jpg", "center", 0.0, "손이 만든 것 · 브뤼헐 〈바벨탑〉의 두레바퀴 기중기"),
    ("bruegel-babel", "File:Pieter Bruegel the Elder - The Tower of Babel (Vienna) - Google Art Project - edited.jpg", "center", 0.0, "문명의 첫걸음 · 브뤼헐 〈바벨탑〉"),
    ("olympus-gods", "File:GER — Niedersachsen — Braunschweig — Museumstraße 1 (Christoph Gertner zugeschrieben · Venus bittet Zeus um die Aufnahme des Aeneas in den Olymp · um 1605 · Herzog Anton Ulrich-Museum · GG 874) 2026-10-29 Mattes.jpg", "center", 0.0, "신들의 두려움 · 게르트너(추정) 〈올림포스의 신들〉"),
    ("pandora-rezzonico", "File:Ca' Rezzonico - Il vaso di Pandora (Inv.70) - Pietro della Vecchia.jpg", "center", 0.0, "판도라 · 피에트로 델라 베키아 〈판도라의 항아리〉"),
    ("pandora-graat", "File:Barend Graat - Pandora SK-A-5027.jpg", "center", 0.0, "항아리 속의 것들 · 바런트 흐라트 〈판도라〉"),
    ("prometheus-baburen", "File:Dirck van Baburen - Prometheus Being Chained by Vulcan Rijksmuseum SK-A-1606.jpg", "center", 0.0, "카우카소스의 사슬 · 반 바뷰런 〈불칸에게 결박당한 프로메테우스〉"),
    ("prometheus-palma", "File:Palma il Giovane - Prometheus Chained to the Caucasus.jpg", "center", 0.0, "끝나지 않는 벌 · 팔마 일 조바네 〈카우카소스에 묶인 프로메테우스〉"),
    ("robert-fete", "File:Fête de nuit donnée par la Reine au Comte du Nord à Trianon - Hubert Robert - 1782-1783.jpg", "center", 0.0, "산 아래의 불빛 · 위베르 로베르 〈트리아농의 야간 축연〉"),
    ("prometheus-sargent", "File:John Singer Sargent - Study for \"Prometheus,\" Museum of Fine Arts, Boston - 1994.169 - Fogg Museum.jpg", "center", 0.0, "후회하지 않는다 · 존 싱어 사전트 〈프로메테우스〉 습작"),
    ("robert-nimes", "File:Hubert Robert (22.5.1733 - 15.4.1808) - Die Ruinen von Nîmes, Orange und Saint-Rémy-de-Provence - B.131 - Gemäldegalerie.jpg", "center", 0.0, "오랜 세월 · 위베르 로베르 〈니姆과 오랑주의 폐허〉"),
    ("prometheus-heracles", "File:Prometheus and Heracles.jpg", "center", 0.0, "헤라클레스 · 그리펜케를 〈프로메테우스와 헤라클레스〉"),
    ("prometheus-unbound", "File:Prometheus Unbound.jpg", "center", 0.04, "자유 · 콘스탄틴 한센 〈해방된 프로메테우스〉"),
    ("alma-sappho", "File:Sir Lawrence Alma-Tadema, R.A., O.M. - Sappho and Alcaeus - Google Art Project.jpg", "center", 0.0, "지혜의 값 · 알마 타데마 〈사포와 알카이오스〉"),
    ("robert-pantheon", "File:Hubert Robert - Capriccio mit dem Pantheon vor dem Hafen der Ripetta, 1761, GE00511.jpg", "center", 0.0, "책임 · 위베르 로베르 〈판테온과 리펫타 항구〉"),
    ("claude-coast", "File:Claude Lorrain - Côte vue avec Apollon et la Sibylle de Cumes.jpg", "center", 0.0, "닫는 장면 · 클로드 로랭 〈쿠마이의 아폴론과 시빌라가 보이는 해안〉"),
]


def fetch(title: str) -> dict:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "titles": title,
        "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 2600,
    })
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
        data = json.load(r)
    page = list(data["query"]["pages"].values())[0]
    if "imageinfo" not in page:
        return {}
    info = page["imageinfo"][0]
    md = info.get("extmetadata", {})
    return {
        "w": info.get("width"), "h": info.get("height"),
        "license": (md.get("LicenseShortName") or {}).get("value", ""),
        "artist": re.sub("<[^>]+>", "", (md.get("Artist") or {}).get("value", "")).strip(),
        "url": info.get("url"),
        "thumb": info.get("thumburl"),
    }


def main() -> None:
    out = {}
    problems = []
    for slug, title, anchor, inset, note in SLATE:
        for attempt in range(3):
            try:
                meta = fetch(title)
                break
            except Exception as exc:  # noqa: BLE001
                print("retry", slug, exc)
                time.sleep(2)
                meta = {}
        if not meta:
            problems.append((slug, "MISSING"))
            print("MISSING", slug, title)
            continue
        if not re.search(r"Public domain|CC0|PD", meta["license"], re.I):
            problems.append((slug, meta["license"]))
        out[slug] = {"title": title, "note": note, "anchor": anchor, "inset": inset,
                     "width": meta["w"], "height": meta["h"], "license": meta["license"],
                     "artist": meta["artist"],
                     "page": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))}
        print(("OK " if re.search(r"Public domain|CC0|PD", meta["license"], re.I) else "LIC "),
              f"{slug:32s} {meta['w']}x{meta['h']} {meta['license']}")
        time.sleep(0.4)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("problems:", problems)


if __name__ == "__main__":
    main()
