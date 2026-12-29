#!/usr/bin/env bash
# ЖДАТЬ ОБЛАЧНЫЙ ПРОГОН — БЛОКИРУЮЩЕЕ ОЖИДАНИЕ (его слово 29.12.2026: «сделай на всех» — общий
# блокирующий скрипт ожидания для всех фильмов и сборщиков этого репозитория, вместо самодельных
# циклов «готово?», фоновых ожиданий и повторных gh run view — они запрещены).
# По образцу ~/.claude/skills/konveyer/zhdat_run.sh (там — через «трубы» news-video/va.sh); здесь один
# репозиторий (vanga-transcribe), поэтому gh — обычным образом, без va.sh.
#
# Использование:
#   tools/zhdat_run.sh <run_id> [-R владелец/репо] [-m макс_мин=180] [-r релиз]
#   tools/zhdat_run.sh -w <имя_workflow.yml> [-b ветка=master] [-R владелец/репо] [-m макс_мин=180] [-r релиз]
#       (без run_id — берёт последний прогон этого workflow на этой ветке)
#
# Ждёт сам (цикл, sleep 60), ничего не печатает по ходу. В конце — ОДНА СТРОКА-ВЕРДИКТ:
# имя workflow, run_id, итог (success/failure/cancelled/timed_out/ТАЙМАУТ), длительность,
# и (если дан -r <релиз>) список ассетов релиза с размерами. При неуспехе — ПЕРЕД вердиктом:
# имя упавшего шага и последние 30 строк его лога (gh run view --log-failed).
# Код выхода: 0 — ТОЛЬКО success; 1 — всё остальное (failure/cancelled/timed_out/таймаут/ошибка вызова).
set -uo pipefail

REPO="andrey6908-lgtm/vanga-transcribe"
WORKFLOW=""; BRANCH="master"; MAXMIN=180; RELEASE=""; RUN=""

while [ $# -gt 0 ]; do
  case "$1" in
    -R) REPO="${2:?}"; shift 2 ;;
    -w) WORKFLOW="${2:?}"; shift 2 ;;
    -b) BRANCH="${2:?}"; shift 2 ;;
    -m) MAXMIN="${2:?}"; shift 2 ;;
    -r) RELEASE="${2:?}"; shift 2 ;;
    -h|--help)
      sed -n '2,16p' "$0"; exit 0 ;;
    -*) echo "zhdat_run.sh: неизвестный флаг $1" >&2; exit 2 ;;
    *) RUN="$1"; shift ;;
  esac
done

if [ -z "$RUN" ]; then
  if [ -z "$WORKFLOW" ]; then
    echo "usage: zhdat_run.sh <run_id> [-R репо] [-m макс_мин] [-r релиз] | -w <workflow.yml> [-b ветка] ..." >&2
    exit 2
  fi
  RUN="$(gh run list -R "$REPO" --workflow "$WORKFLOW" --branch "$BRANCH" -L 1 --json databaseId -q '.[0].databaseId' 2>/dev/null)"
  if [ -z "$RUN" ]; then
    echo "zhdat_run.sh: не нашёл прогонов workflow=$WORKFLOW branch=$BRANCH в $REPO" >&2
    exit 2
  fi
fi
case "$RUN" in *[!0-9]*|"") echo "zhdat_run.sh: run_id «$RUN» не похож на число" >&2; exit 2 ;; esac

deadline=$(( $(date +%s) + MAXMIN * 60 ))
st=""; row=""
while :; do
  row="$(gh run view "$RUN" -R "$REPO" --json status,conclusion,createdAt,updatedAt,workflowName 2>/dev/null)"
  if [ -n "$row" ]; then
    st="$(printf '%s' "$row" | python3 -c 'import json,sys
print(json.load(sys.stdin).get("status") or "")' 2>/dev/null)"
    [ "$st" = "completed" ] && break
  fi
  if [ "$(date +%s)" -ge "$deadline" ]; then
    echo "ВЕРДИКТ: run $RUN (репо $REPO) — ТАЙМАУТ, не завершился за ${MAXMIN} мин (последний статус: ${st:-?})"
    exit 1
  fi
  sleep 60
done

co="$(printf '%s' "$row" | python3 -c 'import json,sys
print(json.load(sys.stdin).get("conclusion") or "")' 2>/dev/null)"
wn="$(printf '%s' "$row" | python3 -c 'import json,sys
print(json.load(sys.stdin).get("workflowName") or "")' 2>/dev/null)"
dur="$(printf '%s' "$row" | python3 -c '
import json, sys, datetime as d
r = json.load(sys.stdin)
try:
    a = d.datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00"))
    b = d.datetime.fromisoformat(r["updatedAt"].replace("Z", "+00:00"))
    s = int((b - a).total_seconds())
    print("%dм%02dс" % (s // 60, s % 60))
except Exception:
    print("?")
' 2>/dev/null)"

assets=""
if [ -n "$RELEASE" ]; then
  assets="$(gh release view "$RELEASE" -R "$REPO" --json assets -q '.assets[] | "\(.name)=\(.size)б"' 2>/dev/null | tr '\n' ' ')"
fi

if [ "$co" = "success" ]; then
  echo "ВЕРДИКТ: $wn run $RUN — success, $dur${assets:+ · ассеты: $assets}"
  exit 0
fi

step="$(gh run view "$RUN" -R "$REPO" --json jobs -q '[.jobs[].steps[] | select(.conclusion=="failure")][0].name' 2>/dev/null)"
echo "=== упавший шаг: ${step:-неизвестен} (прогон $RUN, $wn) ==="
gh run view "$RUN" -R "$REPO" --log-failed 2>/dev/null | tail -30
echo "ВЕРДИКТ: $wn run $RUN — ${co:-неизвестно}, $dur${assets:+ · ассеты: $assets}"
exit 1
