#!/bin/bash
# commit + push v15 (explicit file list; out_v15/asm, _*.txt and *.step stay out)
set -e
cd "$(dirname "$0")/../.."
git pull --rebase --autostash
git add cad/pinrose_v15.py cad/checks_v15.py cad/render_v15.py cad/step_v15.py cad/README.md cad/.gitignore \
  cad/scripts/run_all_v15.sh cad/scripts/report_v15.py cad/scripts/closure_v15.py cad/scripts/show_checks_v15.py \
  cad/scripts/probe_v15.py cad/scripts/probe_v15b.py cad/scripts/commit_v15.sh \
  cad/out_v15/build_log.json cad/out_v15/chans.json cad/out_v15/checks.json cad/out_v15/CLOSURE.md \
  cad/out_v15/*.stl cad/out_v15/*.png cad/out_v15/pinrose_v15_step.zip \
  print/1_unit_v15 print/README.md
git status --short | grep -v '^??' || true
git commit -q -F cad/out_v15/_commit_msg.txt
git push origin HEAD:main
git log --oneline -1
