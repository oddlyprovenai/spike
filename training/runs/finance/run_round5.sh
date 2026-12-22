#!/bin/bash
# Finance round 5 (M3): round 4 (replay 0.30, window 1536, the round-2 self-replay file, --fit-domain, the round-4
# self-distilled answers) with one change, error-driven targets: where the base model answered a question correctly its
# own answer stays the target (round 4: little forgetting, -0.50), and where it never did the dataset's gold target is
# added (round 2: +7.00 finance), via prepare.py --gold-where-not-kept. The sweep adds final@0.75 to the defaults.
# Archives round 4 into training/runs/finance/round4/ first. One heavy job: run only when nothing else trains on the
# Mac; run again to continue (each step is skipped once its output exists; the RAM guard resumes from a checkpoint).
set -euo pipefail
cd ~/Downloads/Spike-m3
export PATH=~/Downloads/Spike/.venv-train/bin:$PATH
MODEL=$HOME/.spike/models/Qwen3.5-4B-Q4_K_M.gguf; CFG=training/configs/finance.yaml
D=training/data/finance; R=training/runs/finance; A=$R/round4; mkdir -p $D $R
log() { echo "$(date -u +%FT%TZ) $*" | tee -a $R/pipeline.log; }
for f in self_replay self_distilled self_distilled-sujet; do
  [ -s $D/$f.summary.json ] || { echo "$D/$f.jsonl of round 4 missing; stopping"; exit 1; }
done
if [ -f $R/prepare.ok ] && [ ! -f $A/archived.ok ]; then  # round 4's working files; its receipt is already in $A
  mkdir -p $A
  for f in adapter sweep run.json run.out train.log ramguard.log pipeline.log prepare.ok round4.out llama-server.log; do
    [ -e $R/$f ] && mv $R/$f $A/$( [ -e $A/$f ] && echo "$f.mac" || echo "$f" )
  done
  touch $A/archived.ok
  log "round 4 archived in $A"
fi
if [ ! -f $R/prepare.ok ]; then
  DIST=(); for f in $D/self_distilled*.jsonl; do DIST+=(--distilled "$f"); done
  log "round 5 (commit $(git rev-parse --short HEAD)): prepare ${DIST[*]} --gold-where-not-kept --self-replay --fit-domain"
  python training/prepare.py $CFG "${DIST[@]}" --gold-where-not-kept --self-replay $D/self_replay.jsonl --fit-domain
  python - <<PY
import json, sys
m = json.load(open("$D/manifest.json")); c = m["counts"]
print(c, {k: v.get("gold_where_not_kept") for k, v in m["sources"].items() if v.get("gold_where_not_kept")})
if c["replay_ratio_target"] - c["replay_ratio_actual"] > 0.02 or c["domain"] < 0.3 * c.get("domain_before_fit", c["domain"]):
    sys.exit("prepare: replay ratio or domain floor not met; stopping before training")
if not any(v.get("gold_where_not_kept", {}).get("kept") for v in m["sources"].values()):
    sys.exit("prepare: no gold target was added; stopping before training")
PY
  touch $R/prepare.ok; log "prepare: done $(python -c "import json;print(json.load(open('$D/manifest.json'))['counts'])")"
fi
if ! python -c "import json,sys;sys.exit(0 if json.load(open('$R/run.json')).get('exit_code')==0 else 1)" 2>/dev/null; then
  log "train: RAM guard"
  RESUME_FREE_GB=15 RESUME_STABLE_MIN=2 SPIKE_MLX_MEMORY_GB=16 SPIKE_MLX_CACHE_GB=2 bash training/scripts/train_supervised.sh finance
  log "train: done"
fi
log "sweep: default candidates plus final@0.75 on the selection suites, then the acceptance suites once"
set +e
python training/sweep_checkpoints.py finance --llama-cpp $HOME/src/llama.cpp --model $MODEL \
  --candidate 0.125 --candidate 0.25 --candidate 0.5 --candidate 1@0.5 --candidate 1@0.75
code=$?
log "sweep: exit $code (0 accepted, 2 rejected); evidence $R/sweep/summary.md"
exit $code
