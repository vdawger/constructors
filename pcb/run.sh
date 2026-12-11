#!/bin/bash
# regenerate both boards, route (Freerouting, time-boxed), fill zones, run ERC/DRC, export PDF/BOM/CPL/netlist/Gerbers/drill/renders
cd "$(dirname "$0")"
BOARDS="${*:-vehicle remote}"
python3 gen.py --pcb $BOARDS || exit 1
for b in $BOARDS; do kicad-cli sch export netlist -o $b/$b.net $b/$b.kicad_sch >/dev/null; done
for b in $BOARDS; do python3 fill_drc.py $b/$b.kicad_pcb 2>&1 | grep -v Debug; done
for b in $BOARDS; do timeout 900 python3 route.py $b/$b.kicad_pcb ${ROUTE_TIMEOUT:-600} ${ROUTE_PASSES:-40} > ../logs/route_$b.log 2>&1; echo "route $b exit $?: $(grep -E 'SES import|dangling|saved|TIMEOUT|NO SES' ../logs/route_$b.log | tr '\n' ' ')"; done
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
