// Twelve towers in a ring: wireframe grids, spheres that shrink as they stack,
// colours drawn at random from a fixed list (set colorpool + color random).
set colorpool list:#e07a5f,#3d405b,#81b29a,#f2cc8f,#81b29a
set background #f4f1ea
set seed 5
12 * { ry 30 } { x 5 } tower
rule tower {
  { s 1.6 1 1.6 y -0.5 color #3d405b } grid
  6 * { y 1.1 s 0.85 } { color random } sphere
}
