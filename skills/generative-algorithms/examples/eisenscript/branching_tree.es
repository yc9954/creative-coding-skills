// A curling stem of boxes that sometimes forks; each segment shrinks, warms and darkens a little.
// Three near-equal ways to grow, one rare way to fork: the weights set how bushy it gets.
set maxdepth 260
set maxobjects 9000
set minsize 0.08
set background #14161c
set seed 11
{ color #e9d8b4 } stem
rule stem w 30 { box { y 0.45 rx 2.5 s 0.993 h 0.8 } stem }
rule stem w 30 { box { y 0.45 rz 2.5 s 0.993 b 0.996 } stem }
rule stem w 30 { box { y 0.45 ry 6 rx -1.5 s 0.993 } stem }
rule stem w 2 {
  { rz 28 s 0.85 h 12 } stem
  { ry 180 rz 28 s 0.85 h -12 } stem
}
