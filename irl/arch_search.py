#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР: кандидаты хроники на archive.org по темам → candidates.tsv (тема, id, год, длина, название, прямая ссылка mp4, размер). Только запросы к API, без скачивания."""
import json, sys, time, urllib.parse, urllib.request
Q = {
 "T1_germany_1945": ["Germany 1945 ruins newsreel", "Munich 1945", "Bavaria 1945 1946", "Welt im Film", "Deutsche Wochenschau 1945", "Berlin 1945 ruins", "Germany after war 1946 1947", "bombing Germany 1945 newsreel", "Nuremberg 1945"],
 "T2_markets_money": ["Germany 1948 currency reform", "black market Germany 1946", "food queue 1946 Germany", "Marshall plan Germany 1948", "Berlin airlift 1948 newsreel", "German inflation money 1923"],
 "T3_soviet_army": ["Red Army 1945 Berlin", "Soviet tanks 1945", "Soviet military parade 1950 Moscow", "May Day parade Moscow 1952", "Red Army Europe 1945 newsreel", "Soviet army 1955", "Prague 1945 liberation", "Prague 1948 communist", "Budapest 1956 Soviet tanks"],
 "T4_rome_pope": ["Pope Pius XII newsreel", "Vatican 1950 Holy Year", "Rome 1948 election", "Italy 1948 riots", "Italy 1947 strike riot newsreel", "Rome 1945 newsreel", "St Peter's Square crowd 1950"],
 "T5_paris": ["Paris 1945 liberation newsreel", "Paris 1950 Eiffel Tower", "Paris riots 2005", "France strikes 1947 newsreel", "Paris 1948", "Notre Dame fire 2019", "Paris night 1950s"],
 "T6_north_sea": ["North Sea flood 1953", "storm at sea newsreel", "Netherlands flood 1953", "London 1948 newsreel", "Thames London 1950", "ocean waves storm", "England coast storm 1953", "Dunkirk evacuation newsreel"],
 "T7_planes_drones": ["B-29 bomber flight", "aircraft 1948 newsreel", "MQ-9 Reaper", "drone flight", "dust storm 1935", "sandstorm desert", "Sahara sandstorm", "atomic test Bikini 1946", "Operation Crossroads"],
 "T8_darkness": ["solar eclipse 1954", "total solar eclipse", "thunderstorm lightning night", "blackout 1940s", "night sky time lapse", "candle dark room"],
 "T9_crowns": ["Coronation Elizabeth 1953 newsreel", "coronation 1953 Universal newsreel", "Cologne cathedral 1945", "Rhine river 1950", "Danube river", "Vienna 1955", "Ruhr industry 1950", "Aachen 1944"],
 "T10_alps_vineyards": ["Bavarian Alps 1950s", "Berchtesgaden 1945", "Königssee", "vineyards harvest 1950", "wine harvest newsreel", "Alps travelogue 1950", "Bavaria farmers 1950", "Salzburg 1950"],
 "T11_gandhi_bernadotte": ["Gandhi funeral 1948 newsreel", "Gandhi assassination 1948", "Bernadotte assassination 1948", "Bernadotte Jerusalem 1948", "Nuremberg trial 1946 courtroom", "courtroom 1940s newsreel", "newspaper printing press 1940s", "typewriter 1940s", "Universal Newsreel 1949", "Universal Newsreel 1950"],
}
def api(url):
    for a in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "irl-kino-dok/1.0"}), timeout=60) as r: return json.loads(r.read().decode("utf-8"))
        except Exception: time.sleep(3)
    return {}
seen = set(); out = open(sys.argv[1] if len(sys.argv) > 1 else "candidates.tsv", "w", encoding="utf-8")
out.write("tema\tid\tgod\tdlina_s\tnazvanie\turl_mp4\tsize_mb\topisanie\n")
for tema, qs in Q.items():
    for q in qs:
        p = urllib.parse.urlencode({"q": "(%s) AND mediatype:movies" % q, "fl[]": ["identifier", "title", "year", "description", "downloads"], "rows": 12, "output": "json", "sort[]": "downloads desc"}, doseq=True)
        docs = api("https://archive.org/advancedsearch.php?" + p).get("response", {}).get("docs", [])
        for d in docs:
            i = d["identifier"]
            if i in seen: continue
            seen.add(i)
            m = api("https://archive.org/metadata/%s" % i); fs = m.get("files", [])
            vids = [f for f in fs if f.get("name", "").lower().endswith((".mp4", ".m4v", ".mpeg", ".mpg", ".ogv", ".avi", ".mov", ".mkv"))]
            if not vids: continue
            v = max(vids, key=lambda f: int(f.get("size", 0) or 0)); ln = v.get("length") or m.get("metadata", {}).get("runtime", "")
            desc = (d.get("description") or ""); desc = (desc if isinstance(desc, str) else " ".join(desc))[:160].replace("\t", " ").replace("\n", " ")
            out.write("\t".join([tema, i, str(d.get("year", "")), str(ln), str(d.get("title", ""))[:90].replace("\t", " "), "https://archive.org/download/%s/%s" % (i, urllib.parse.quote(v["name"])), "%.0f" % (int(v.get("size", 0) or 0) / 1e6), desc]) + "\n"); out.flush()
        time.sleep(0.5)
    print(tema, "накоплено", len(seen), flush=True)
