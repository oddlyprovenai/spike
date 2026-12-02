#!/bin/bash
# Marketing (M4) on the Mac with mlx, medicine's accepted recipe: self-generated replay -> prepare --self-replay
# --fit-domain (distilled.jsonl = the Mac's finished 6000-task distillation, 2929 rows) -> train (RAM guard) ->
# pairwise sweep (phase 1 without the judge exits 3; then the teacher serves as judge and the same command finishes).
# One heavy job at a time; run again to continue (each step is skipped once its output exists).
set -euo pipefail
cd /Users/spike/Downloads/Spike-m3
export PATH=/Users/spike/Downloads/Spike/.venv-train/bin:$PATH HF_HUB_DISABLE_XET=1
MODEL=$HOME/.spike/models/Qwen3.5-4B-Q4_K_M.gguf; CFG=training/configs/marketing.yaml
JUDGE=mlx-community/Qwen3.6-35B-A3B-4bit; JUDGE_REV=38740b847e4cb78f352aba30aa41c76e08e6eb46
D=training/data/marketing; R=training/runs/marketing; mkdir -p $D $R
log() { echo "$(date -u +%FT%TZ) $*" | tee -a $R/pipeline.log; }
[ -s $D/distilled.jsonl ] || { log "distilled.jsonl missing; stopping"; exit 1; }
if [ ! -s $D/self_replay.summary.json ]; then
  log "self_replay: start llama-server on the base model alone (commit $(git rev-parse --short HEAD))"
  llama-server -m $MODEL --host 127.0.0.1 --port 18094 -c 16384 --parallel 4 --jinja -ngl 99 --flash-attn auto \
    --metrics --no-webui --cache-type-k q8_0 --cache-type-v q8_0 > $R/self_replay_server.log 2>&1 &
  SRV=$!; trap 'kill $SRV 2>/dev/null || true' EXIT
  until curl -sf http://127.0.0.1:18094/health >/dev/null; do sleep 5; kill -0 $SRV; done
  RES=(); [ -f $D/self_replay.jsonl.partial ] && RES=(--resume)
  python training/self_replay.py $CFG --base-url http://127.0.0.1:18094/v1 --base-repo Qwen/Qwen3.5-4B \
    --out $D/self_replay.jsonl --concurrency 4 ${RES[@]+"${RES[@]}"}
  kill $SRV; wait $SRV 2>/dev/null || true; trap - EXIT
  log "self_replay: done $(python -c "import json;s=json.load(open('$D/self_replay.summary.json'));print(s['prompts'],'prompts',s['kept'],'kept')")"
fi
if [ ! -f $R/prepare.ok ]; then
  log "prepare: --self-replay --fit-domain"
  python training/prepare.py $CFG --distilled $D/distilled.jsonl --self-replay $D/self_replay.jsonl --fit-domain
  python - <<PY
import json, sys
c = json.load(open("$D/manifest.json"))["counts"]
print(c)
if c["replay_ratio_target"] - c["replay_ratio_actual"] > 0.02 or c["domain"] < 0.3 * c.get("domain_before_fit", c["domain"]):
    sys.exit("prepare: replay ratio or domain floor not met; stopping before training")
PY
  touch $R/prepare.ok; log "prepare: done $(python -c "import json;print(json.load(open('$D/manifest.json'))['counts'])")"
fi
if ! python -c "import json,sys;sys.exit(0 if json.load(open('$R/run.json')).get('exit_code')==0 else 1)" 2>/dev/null; then
  log "train: RAM guard"
  RESUME_FREE_GB=15 RESUME_STABLE_MIN=2 SPIKE_MLX_MEMORY_GB=16 SPIKE_MLX_CACHE_GB=2 bash training/scripts/train_supervised.sh marketing
  log "train: done"
fi
set +e
log "sweep phase 1: exports, general-select and the selection answers (no judge)"
python training/sweep_checkpoints.py marketing --llama-cpp $HOME/src/llama.cpp --model $MODEL
code=$?
if [ $code -eq 3 ]; then
  log "sweep phase 2: judge $JUDGE@${JUDGE_REV:0:7} on :8090"
  python -m mlx_lm server --model $JUDGE --port 8090 --prompt-cache-size 2 > $R/judge_server.log 2>&1 &
  J=$!; trap 'kill $J 2>/dev/null || true' EXIT
  until curl -sf http://127.0.0.1:8090/v1/models >/dev/null; do sleep 10; kill -0 $J || { log "judge died"; exit 1; }; done
  python training/sweep_checkpoints.py marketing --llama-cpp $HOME/src/llama.cpp --model $MODEL
  code=$?
  kill $J; wait $J 2>/dev/null; trap - EXIT
fi
log "sweep: exit $code (0 accepted, 2 rejected, 3 waiting for the judge); evidence $R/sweep/summary.md"
exit $code
