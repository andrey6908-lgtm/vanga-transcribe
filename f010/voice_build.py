# F010: сборка голосовой дорожки из planeta.mp3 по f010_segments.json (перенос из F005): реплики ПЛАНЕТЫ режутся по словам/паузам,
# между ними [ПАУЗА], слоты под подлинные записи (Сталин 1941/1952, Путин ×2, Ольга) — тишина; громкость врезок выравнивается с диктором (gain_db).
import json, re, subprocess, sys, os, difflib
import numpy as np
V = sys.argv[1]; SRC = V + "/src"
SR = 48000; GAP = 0.45; SEARCH = 0.7; HOP = 0.01; LEAD = 0.30
def load(path):
    raw = subprocess.run(["ffmpeg","-v","error","-i",path,"-f","f32le","-ac","1","-ar",str(SR),"-"],capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
def save_mp3(a, path):
    subprocess.run(["ffmpeg","-y","-v","error","-f","f32le","-ac","1","-ar",str(SR),"-i","-","-c:a","libmp3lame","-b:a","192k",path],input=a.astype(np.float32).tobytes(),check=True)
def parse_srt(path):
    t = open(path, encoding="utf-8-sig").read()
    cues = []
    for blk in re.split(r"\n\s*\n", t.strip()):
        ls = blk.strip().split("\n")
        if len(ls) < 2: continue
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", ls[1] if "-->" in ls[1] else ls[0])
        if not m: continue
        g = [int(x) for x in m.groups()]
        s = g[0]*3600+g[1]*60+g[2]+g[3]/1000; e = g[4]*3600+g[5]*60+g[6]+g[7]/1000
        cues.append([s, e, " ".join(ls[2:] if "-->" in ls[1] else ls[1:]).strip()])
    return cues
def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower())
def envelope(a):
    hop = int(SR*HOP); n = len(a)//hop
    return np.sqrt((a[:n*hop].reshape(n,hop)**2).mean(1))
def quiet_runs(env, thr, min_len):
    runs=[]; i=0; n=len(env)
    while i<n:
        if env[i]<thr:
            j=i
            while j<n and env[j]<thr: j+=1
            if (j-i)*HOP>=min_len: runs.append((i*HOP, j*HOP))
            i=j
        else: i+=1
    return runs
def align_words(segs, words, tag, fallback=None):
    """границы реплик по пословной разметке Whisper. Начало реплики k+1 — её первые 5 слов, нечётко (SequenceMatcher),
    в окне ±80 слов от ожидаемого места (доля текста). Конец реплики k — слово перед найденным началом.
    Нет уверенного совпадения (<0.6) — берём fallback (разрез по паузе из srt)."""
    reps = [s for s in segs if s["type"]=="planeta"]
    wn = [norm(w["word"]) for w in words]; N=len(words)
    tot = sum(len(norm(r["text"])) for r in reps); totw = sum(len(x) for x in wn)
    cum=0; exp_idx=[]
    for r in reps:
        # ожидаемый индекс слова по доле символов
        target = cum/ max(1,tot) * totw; acc=0; idx=0
        for i,x in enumerate(wn):
            if acc>=target: idx=i; break
            acc+=len(x); idx=i
        exp_idx.append(idx); cum += len(norm(r["text"]))
    starts=[0]; rep=[]
    last_idx=0
    for k in range(1,len(reps)):
        head = reps[k]["text"].split()[:5]; hn="".join(norm(x) for x in head); nw=len(head)
        lo=max(last_idx+1, exp_idx[k]-80); hi=min(N-nw, exp_idx[k]+80); best=(0,None)
        for i in range(lo, hi+1):
            cand="".join(wn[i:i+nw])
            if not cand: continue
            r=difflib.SequenceMatcher(None, cand, hn).ratio()
            if r>best[0]: best=(r,i)
        rep.append(dict(k=k-1, ratio=round(best[0],2), idx=best[1], exp=exp_idx[k], text="…"+reps[k-1]["text"][-20:]+" | "+reps[k]["text"][:24]+"…"))
        if best[0]>=0.6 and best[1] is not None:
            starts.append(best[1]); last_idx=best[1]
        else:
            starts.append(None)
    bounds=[[None,None] for _ in reps]
    bounds[0][0]=max(0.0, words[0]["start"]-0.15)
    bad=0
    for k in range(1,len(reps)):
        i=starts[k]
        if i is None:
            cut = fallback[k-1][1] if fallback else None; bad+=1; rep[k-1]["cut"]="fallback %.2f"%cut
        else:
            prev_end=words[i-1]["end"]; this_start=words[i]["start"]; gap=this_start-prev_end
            # запас перед первым словом 0,30 с (его слово 23.12: «Семнадцатое» срезано) — Whisper занижает атаку согласной
            cut = this_start-LEAD if gap>=LEAD+0.05 else (prev_end+min(0.05, gap*0.3) if gap>0.04 else this_start-0.02)
            how="words"
            # по словам — только при реальной паузе между словами и согласии с разрезом по паузе (<1 с); иначе разрез по паузе
            if fallback and (gap<0.08 or abs(cut-fallback[k-1][1])>1.0):
                cut=fallback[k-1][1]; how="pause"; bad+=1
            rep[k-1].update(cut=round(cut,2), gap=round(gap,2), last=words[i-1]["word"], first=words[i]["word"], how=how)
        bounds[k-1][1]=cut; bounds[k][0]=cut
    bounds[-1][1]=min(words[-1]["end"]+0.4, words[-1]["end"]+0.4)
    json.dump(rep, open(f"{SRC}/{tag}_align_words_report.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{tag}: реплик {len(reps)}, границ по паузе (нет уверенного совпадения или пауз между словами): {bad}, остальные по словам")
    pass
    return bounds
def align(segs, cues, audio, tag):
    """границы реплик внутри дорожки сервиса: по доле текста в srt, затем к ближайшей паузе"""
    reps = [s for s in segs if s["type"]=="planeta"]
    full = "".join(norm(c[2]) for c in cues); total = len(full)
    cum = 0; est = []
    for r in reps:
        n = len(norm(r["text"])); est.append((cum, cum+n)); cum += n
    scale = total / max(1, cum)
    # позиция символа → время: по cue
    pos = []; p = 0
    for s,e,txt in cues:
        L = len(norm(txt)); pos.append((p, p+L, s, e)); p += L
    def t_of(ch, which):
        ch = ch*scale
        for a,b,s,e in pos:
            if a <= ch <= b:
                f = (ch-a)/max(1,(b-a)); return s + (e-s)*f
        return cues[-1][1] if which=="end" else cues[0][0]
    env = envelope(audio); thr = max(0.0015, np.percentile(env[env>0.01],50)*0.02 if (env>0.01).any() else 0.003)
    runs = quiet_runs(env, thr, 0.12); runs_fb = quiet_runs(env, thr, 0.05)
    bounds = []; rep = []
    starts = [t_of(a,"start") for a,b in est]; ends = [t_of(b,"end") for a,b in est]
    cuts = [max(0.0, starts[0]-0.15)]
    for k in range(len(reps)-1):
        c = (ends[k] + starts[k+1]) / 2
        cands = [r for r in runs if r[1] >= c-SEARCH and r[0] <= c+SEARCH]
        how = "pause"
        if not cands:
            cands = [r for r in runs_fb if r[1] >= c-SEARCH and r[0] <= c+SEARCH]; how = "short-pause"
        if cands:
            # ближайшая к оценке пауза (длина — лишь небольшой бонус): граница по смыслу, не по самой длинной тишине
            run = min(cands, key=lambda r: (abs((r[0]+r[1])/2 - c) - 0.15*min(0.6, r[1]-r[0]))); cut = min((run[0]+run[1])/2, max(run[0]+0.03, run[1]-LEAD))
        else:
            i0,i1 = int(max(0,(c-0.4)/HOP)), int(min(len(env)-1,(c+0.4)/HOP)); cut = (i0+int(np.argmin(env[i0:i1+1])))*HOP; how="dip"
        cuts.append(cut); rep.append(dict(k=k, est=round(c,2), cut=round(cut,2), how=how, text="…"+reps[k]["text"][-25:]+" | "+reps[k+1]["text"][:25]+"…"))
    cuts.append(min(len(audio)/SR, ends[-1]+0.5))
    for k in range(len(reps)):
        bounds.append([cuts[k], cuts[k+1]])
    json.dump(rep, open(f"{SRC}/{tag}_align_report.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
    bad = [r for r in rep if r["how"]!="pause"]
    print(f"{tag}: реплик {len(reps)}, границ {len(rep)}, без паузы: {len(bad)}")
    for r in bad[:10]: print("   ", r)
    return bounds
GAIN = {}
def mean_db(path, ss=0.0, t=None):
    cmd = ["ffmpeg","-v","info"] + (["-ss",str(ss)] if ss else []) + (["-t",str(t)] if t else []) + ["-i",path,"-af","volumedetect","-f","null","-"]
    err = subprocess.run(cmd, capture_output=True).stderr.decode("utf-8", "replace"); m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", err)
    return float(m.group(1)) if m else -99.0
def assemble(segs, audio, cues, bounds, tag, lead=0.0):
    out = []; timing = []; t = lead
    if lead>0: out.append(np.zeros(int(lead*SR),np.float32))
    ri = 0; prev_planeta = False
    for s in segs:
        if s["type"]=="pause":
            n=s["seconds"]; out.append(np.zeros(int(n*SR),np.float32)); timing.append(dict(kind="pause",label=f"[pause {n}s]",start=round(t,3),end=round(t+n,3))); t+=n; prev_planeta=False
        elif s["type"] in ("visual","original_onscreen"):
            timing.append(dict(kind=s["type"],label=s["note"][:200],start=round(t,3),end=round(t,3)))
        elif s["type"]=="original":
            n=s["seconds"]; out.append(np.zeros(int(n*SR),np.float32))
            timing.append(dict(kind="original",clip=s["clip"],file=s["file"],src_start=s.get("src_start",0.0),who=s["who"],label=f"{s['who']}: {s['quote']}"[:200],quote=s["quote"],clip_dur=s["clip_dur"],start=round(t,3),end=round(t+n,3),clip_start=round(t+0.25,3),gain_db=GAIN.get(s["clip"],0.0))); t+=n; prev_planeta=False
        elif s["type"]=="planeta":
            if prev_planeta:
                out.append(np.zeros(int(GAP*SR),np.float32)); t+=GAP
            a,b = bounds[ri]; piece = audio[int(a*SR):int(b*SR)]
            # мягкие края 10 мс
            f = int(0.01*SR); piece = piece.copy()
            if len(piece)>2*f: piece[:f]*=np.linspace(0,1,f,dtype=np.float32); piece[-f:]*=np.linspace(1,0,f,dtype=np.float32)
            out.append(piece); d=len(piece)/SR
            timing.append(dict(kind="planeta",label=s["text"][:60],text=s["text"],start=round(t,3),end=round(t+d,3),src=[round(a,3),round(b,3)])); t+=d; ri+=1; prev_planeta=True
    track = np.concatenate(out)
    # srt: cue сервиса → смещение по реплике, в которую попадает его середина
    srt=[]; n=1
    pl = [e for e in timing if e["kind"]=="planeta"]
    for cs,ce,txt in cues:
        mid=(cs+ce)/2
        for e in pl:
            a,b=e["src"]
            if a<=mid<=b:
                sh=e["start"]-a; s_=max(e["start"],cs+sh); e_=min(e["end"],ce+sh)
                def f(x): h=int(x//3600); m_=int(x%3600//60); sec=x-h*3600-m_*60; return "%02d:%02d:%06.3f"%(h,m_,sec)
                srt.append(f"{n}\n{f(s_).replace('.',',')} --> {f(e_).replace('.',',')}\n{txt}\n"); n+=1; break
    return track, timing, srt
def write_piece(track, timing, srt, a, b, name, V):
    save_mp3(track[int(a*SR):int(b*SR)], f"{V}/voice_{name}.mp3")
    tim=[e for e in timing if a-0.01<=e["start"]<=b+0.01 and e["end"]<=b+0.01]
    json.dump(tim, open(f"{V}/timing_{name}.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
    out=[]; n=1
    for blk in srt:
        ls=blk.split("\n"); m=re.match(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)",ls[1]); g=[int(x) for x in m.groups()]
        s=g[0]*3600+g[1]*60+g[2]+g[3]/1000; e=g[4]*3600+g[5]*60+g[6]+g[7]/1000
        if s>=a-0.01 and e<=b+0.01:
            def f(x): x=max(0,x-a); h=int(x//3600); m_=int(x%3600//60); sec=x-h*3600-m_*60; return "%02d:%02d:%06.3f"%(h,m_,sec)
            out.append(f"{n}\n{f(s).replace('.',',')} --> {f(e).replace('.',',')}\n{ls[2]}\n"); n+=1
    open(f"{V}/voice_{name}.srt","w",encoding="utf-8").write("\n".join(out))
    return b-a
if __name__=="__main__":
    segs=json.load(open(f"{V}/f010_segments.json",encoding="utf-8"))
    audio=load(f"{SRC}/planeta.mp3"); cues=parse_srt(f"{SRC}/planeta.srt")
    wp=f"{SRC}/planeta_words.json"
    bounds=align(segs,cues,audio,"planeta")
    if os.path.exists(wp): bounds=align_words(segs,json.load(open(wp,encoding="utf-8")),"planeta",fallback=bounds)
    json.dump({str(i):b for i,b in enumerate(bounds)}, open(f"{SRC}/seg_times_snapped.json","w"), indent=0)
    # усиление врезок: средняя громкость диктора минус средняя громкость записи (±12 дБ), шум не трогаем
    ref = mean_db(f"{SRC}/planeta.mp3")
    for sg in segs:
        if sg["type"]=="original":
            p = "archiv/"+sg["file"] if os.path.exists("archiv/"+sg["file"]) else next((os.path.join(r,sg["file"]) for r,_,fs in os.walk("archiv") if sg["file"] in fs), sg["file"])
            m = mean_db(p, sg.get("src_start",0.0), sg["clip_dur"]); GAIN[sg["clip"]] = round(max(-12.0, min(12.0, ref - m)), 1); print("врезка", sg["clip"], sg["who"], "средняя", m, "диктор", ref, "усиление", GAIN[sg["clip"]])
    track,timing,srt=assemble(segs,audio,cues,bounds,"main")
    save_mp3(track, f"{V}/voice.mp3"); json.dump(timing, open(f"{V}/timing.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
    open(f"{V}/voice.srt","w",encoding="utf-8").write("\n".join(srt))
    total=len(track)/SR; print("voice.mp3: %.1f с = %d:%04.1f"%(total,total//60,total%60))
    # куски К1..К9: начало = пауза перед титром блока
    STARTS=["Семнадцатое июня","Двадцать второе сентября","Одиннадцатое августа","Ноябрь тридцать девятого","Шестое ноября","Пятое октября"]
    cut_times=[0.0]
    for st in STARTS:
        idx=next(i for i,e in enumerate(timing) if e["kind"]=="planeta" and e["text"].startswith(st))
        j=idx-1
        while j>0 and timing[j]["kind"] in ("visual","original_onscreen"): j-=1
        assert timing[j]["kind"]=="pause", (st, timing[j])
        cut_times.append(timing[j]["start"])
    cut_times.append(total)
    bounds_out=[]
    for k in range(len(STARTS)+1):
        d=write_piece(track,timing,srt,cut_times[k],cut_times[k+1],f"K{k+1}",V); bounds_out.append(round(cut_times[k+1],3))
        print("К%d: %.2f–%.2f (%d:%04.1f)"%(k+1,cut_times[k],cut_times[k+1],d//60,d%60))
    json.dump(bounds_out, open(f"{SRC}/bounds.json","w"))
    def hms(x): return "%d:%05.2f"%(int(x//60), x%60)
    rows=["№\tкусок\tот, с\tдо, с\tот\tдо\tкто\tтекст"]; n=0
    for e in timing:
        if e["kind"] in ("planeta","original"):
            n+=1; k=sum(1 for c in cut_times[1:-1] if c<=e["start"])+1
            rows.append("%d\tK%d\t%.2f\t%.2f\t%s\t%s\t%s\t%s"%(n,k,e["start"],e["end"],hms(e["start"]),hms(e["end"]),"Планета" if e["kind"]=="planeta" else e["who"],e.get("text") or e["label"]))
    open(f"{V}/tekst_s_sekundami.tsv","w",encoding="utf-8").write("\n".join(rows))
    # запасное начало (если есть все исходники)
    if False:
        zs=json.load(open(f"{V}/f005_zapas_segments.json",encoding="utf-8"))
        za=load(f"{SRC}/zapas.mp3"); zc=parse_srt(f"{SRC}/zapas.srt")
        wz=f"{SRC}/zapas_words.json"
        zb=align(zs,zc,za,"zapas")
        if os.path.exists(wz): zb=align_words(zs,json.load(open(wz,encoding="utf-8")),"zapas",fallback=zb)
        zt,ztim,zsrt=assemble([{"type":"pause","seconds":1.0}]+zs,za,zc,zb,"zapas")
        save_mp3(zt,f"{V}/voice_K1_ЗАПАС.mp3"); json.dump(ztim,open(f"{V}/timing_K1_ЗАПАС.json","w",encoding="utf-8"),ensure_ascii=False,indent=1); open(f"{V}/voice_K1_ЗАПАС.srt","w",encoding="utf-8").write("\n".join(zsrt))
        print("К1_ЗАПАС: %.1f с"%(len(zt)/SR))
