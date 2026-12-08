#!/bin/bash
# export only (no gen/route): ERC, PDF, BOM, DRC, CPL, Gerbers, drill, PCB renders for already-routed boards
cd "$(dirname "$0")"
BOARDS="${*:-vehicle remote}"
for b in $BOARDS; do
  kicad-cli sch erc --severity-all -o $b/${b}_erc.rpt $b/$b.kicad_sch >/dev/null
  kicad-cli sch export pdf -o $b/${b}_schematic.pdf $b/$b.kicad_sch >/dev/null
  kicad-cli sch export bom --fields 'Reference,Value,Footprint,LCSC,MPN,${QUANTITY},${DNP}' --group-by 'Value,Footprint,LCSC' -o $b/${b}_BOM_kicad.csv $b/$b.kicad_sch >/dev/null
  kicad-cli pcb drc --schematic-parity --severity-all -o $b/${b}_drc.rpt $b/$b.kicad_pcb >/dev/null
  kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp -o $b/${b}_CPL.csv $b/$b.kicad_pcb >/dev/null
  rm -rf $b/gerbers-jlc; mkdir -p $b/gerbers-jlc
  kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask --no-protel-ext -o $b/gerbers-jlc/ $b/$b.kicad_pcb >/dev/null
  kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 -o $b/gerbers-jlc/ $b/$b.kicad_pcb >/dev/null
  (cd $b/gerbers-jlc && rm -f ../${b}_gerbers_jlc.zip && zip -q ../${b}_gerbers_jlc.zip *)
  echo "== $b: $(tail -n1 $b/${b}_erc.rpt) | DRC: $(grep -c '; error' $b/${b}_drc.rpt) errors, $(grep -c '; warning' $b/${b}_drc.rpt) warnings | $(grep 'unconnected pads' $b/${b}_drc.rpt)"
  grep -E "^\[" $b/${b}_drc.rpt | sed 's/:.*//' | sort | uniq -c
done

mkdir -p renders
for b in $BOARDS; do for side in top bottom; do xvfb-run -a kicad-cli pcb render --side $side --quality basic --width 1600 --height 1200 -o renders/${b}_pcb_${side}.png $b/$b.kicad_pcb >/dev/null 2>&1; done; done
