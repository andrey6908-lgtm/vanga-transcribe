# F005: пословная сверка слов Дудаева (Whisper medium, word_timestamps) по кускам audio/f005_dudaev_cK.mp3
# Кусок K начинается на (K-1)*890 с полной записи 0ctFeA7U4dw (15 мин с нахлёстом 10 с).
import os, json, subprocess, re, difflib, whisper
CH = 890.0
WINDOWS = [  # id, кусок, начало(абс. с), конец(абс. с), что слушаем
 ("w_0208", 1, 118, 150, "дата записи: «скоро 9 мая» (00:02:08)"),
 ("w_0643", 1, 395, 432, "славянизация, украинцы не смирятся (00:06:43–00:07:00)"),
 ("w_4522", 4, 2710, 2740, "о Грачёве: жертва (00:45:22)"),
 ("w_5101", 4, 3050, 3080, "на стороне чеченцев — защищают себя (00:51:01)"),
 ("w_5618", 4, 3352, 3390, "«из первых источников» (00:56:18)"),
 ("w_0745", 5, 4040, 4112, "вопрос о прогнозах и ответ (01:07:20–01:08:32)"),
 ("w_1640", 6, 4595, 4800, "план Генштаба, карта, Крым, срок (01:16:35–01:20:00)"),
 ("w_2050", 6, 4850, 4905, "аппетиты, бойня (01:20:50–01:21:45)"),
]
CLIPS = [  # №, фраза из текста фильма, ориентир (абс. с)
 (1, "Я о своих прогнозах пока умолчу", 4073),
 (2, "все эти войска должны были перейти в Крым", 4719),
 (3, "Вот примерно планы до конца 1995 года", 4783),
 (4, "В Крыму ещё будет бойня", 4881),
 (5, "Ичкерия поубавила немножко аппетиты но не приостановила", 4863),
]
def hms(t):
    t=float(t); h=int(t//3600); m=int(t%3600//60); s=t-h*3600-m*60
    return "%02d:%02d:%05.2f"%(h,m,s)
def norm(w):
    w=w.lower().replace("ё","е")
    return re.sub(r"[^a-zа-я0-9]","",w)
os.makedirs("out", exist_ok=True)
model = whisper.load_model("medium", device="cpu")
allwords=[]; txt=[]
ONLY=os.environ.get("ONLY","").split(",") if os.environ.get("ONLY") else None
PROMPT=None if os.environ.get("NOPROMPT") else "Интервью Джохара Дудаева программе «Взгляд», май 1995 года. Чечня, Крым, Генеральный штаб, Ичкерия, Нарва, Аджария, Хунзах, Черкейская ГЭС."
for wid, k, a, b, what in WINDOWS:
    if ONLY and wid not in ONLY: continue
    la, lb = a-(k-1)*CH, b-(k-1)*CH
    wav="out/%s.wav"%wid
    subprocess.run(["ffmpeg","-y","-loglevel","error","-ss",str(la),"-to",str(lb),"-i","audio/f005_dudaev_c%d.mp3"%k,"-ac","1","-ar","16000",wav],check=True)
    r = whisper.transcribe(model, wav, language="ru", word_timestamps=True, initial_prompt=PROMPT, condition_on_previous_text=False)
    txt.append("### %s — %s  (окно %s–%s, кусок c%d)"%(wid, what, hms(a), hms(b), k))
    for s in r["segments"]:
        txt.append("[%s] %s"%(hms(a+s["start"]), s["text"].strip()))
        for w in s.get("words",[]):
            allwords.append({"win":wid,"start":round(a+w["start"],2),"end":round(a+w["end"],2),"word":w["word"].strip(),"p":round(w.get("probability",0),2)})
    txt.append("слова: "+" ".join("%s|%s"%(w["word"],hms(w["start"])) for w in allwords if w["win"]==wid))
    txt.append("")
bounds=[]
SUF=os.environ.get("SUF","")
for n, phrase, approx in CLIPS:
    if ONLY and not any(abs(approx-a)<300 for wid,k,a,b,_ in WINDOWS if wid in ONLY): continue
    cand=[w for w in allwords if abs(w["start"]-approx)<40]
    tt=[norm(x) for x in phrase.split()]; tj="".join(tt); best=(0,None,None)
    for i in range(len(cand)):
        for j in range(i, min(i+len(tt)+3, len(cand))):
            seq="".join(norm(w["word"]) for w in cand[i:j+1])
            r=difflib.SequenceMatcher(None, seq, tj).ratio()
            if r>best[0]: best=(r,i,j)
    if best[1] is None:
        bounds.append({"clip":n,"phrase":phrase,"found":False}); continue
    ws=cand[best[1]:best[2]+1]
    s=ws[0]["start"]-0.20; e=ws[-1]["end"]+0.30
    note=""
    if e-s>5.0: note="фраза длиннее 5 с: начало отрезано до %.2f"%(e-5.0); s=e-5.0
    bounds.append({"clip":n,"phrase":phrase,"heard":" ".join(w["word"] for w in ws),"ratio":round(best[0],2),
                   "start":round(s,2),"end":round(e,2),"dur":round(e-s,2),"start_hms":hms(s),"end_hms":hms(e),"note":note})
os.makedirs("results", exist_ok=True)
open("results/f005_words%s.txt"%SUF,"w",encoding="utf-8").write("\n".join(txt))
json.dump(allwords, open("results/f005_words%s.json"%SUF,"w",encoding="utf-8"), ensure_ascii=False, indent=0)
json.dump(bounds, open("results/f005_clips_bounds%s.json"%SUF,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n".join(txt)); print(json.dumps(bounds, ensure_ascii=False, indent=1))
