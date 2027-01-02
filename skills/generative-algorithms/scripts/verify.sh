#!/usr/bin/env bash
# Re-render every example into <outdir>, time each, fail on error or blank image (grayscale stddev < 3),
# then run the JavaScript snippet tests if node is available.
# Usage: scripts/verify.sh [outdir]      (default: ../../gallery/generative-algorithms)
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$HERE/../../gallery/generative-algorithms}"
mkdir -p "$OUT"
PY="${PYTHON:-python3}"
SEED="${SEED:-}"   # optional: override every example's seed

# name | script | extra args (default seeds are baked into each script)
JOBS=(
  "noise_domain_warp|noise_domain_warp.py|"
  "flow_field|flow_field.py|"
  "reaction_diffusion|reaction_diffusion.py|--preset coral"
  "reaction_diffusion_mitosis|reaction_diffusion.py|--preset mitosis --steps 9000"
  "lsystem_plants|lsystem_plants.py|"
  "dla|dla.py|"
  "voronoi_lloyd|voronoi_lloyd.py|"
  "poisson_halftone|poisson_halftone.py|"
  "circle_packing|circle_packing.py|"
  "truchet|truchet.py|"
  "concrete_patterns|concrete_patterns.py|--sheet --randomize --width 360 --height 240 --seed 3"
  "wfc|wfc.py|"
  "cellular_automata_cyclic|cellular_automata.py|--mode cyclic"
  "cellular_automata_life|cellular_automata.py|--mode life"
  "cellular_automata_elementary|cellular_automata.py|--mode elementary --rule 30"
  "differential_growth|differential_growth.py|"
  "space_colonization|space_colonization.py|"
  "strange_attractor|strange_attractor.py|--kind clifford"
  "strange_attractor_dejong|strange_attractor.py|--kind dejong --seed 3"
  "boids|boids.py|"
  "physarum|physarum.py|"
  "lenia|lenia.py|"
  "hydraulic_erosion|hydraulic_erosion.py|"
  "particle_life|particle_life.py|"
  "chladni|chladni.py|"
  "hyperbolic_tiling|hyperbolic_tiling.py|"
  "photomosaic|photomosaic.py|"
  "fourier_epicycles|fourier_epicycles.py|"
  "superformula|superformula.py|"
  "harmonograph|harmonograph.py|"
  "string_art|string_art.py|"
  "islamic_star|islamic_star.py|"
  "sandpile|sandpile.py|"
  "penrose_pentagrid|penrose_pentagrid.py|"
  "dragon_curve|dragon_curve.py|"
  "space_filling_curves|space_filling_curves.py|"
  "marching_squares|marching_squares.py|"
  "isosurface_mesh|isosurface_mesh.py|"
  "dual_contouring|dual_contouring.py|"
  "marbling|marbling.py|"
  "image_quilting|image_quilting.py|"
  "buddhabrot|buddhabrot.py|"
  "lyapunov_fractal|lyapunov_fractal.py|"
  "multiscale_turing|multiscale_turing.py|"
  "gierer_meinhardt|gierer_meinhardt.py|"
  "seashell_patterns|seashell_patterns.py|"
  "catmull_clark|catmull_clark.py|"
  "diamond_square|diamond_square.py|"
  "falling_sand|falling_sand.py|"
  "loop_subdivision|loop_subdivision.py|"
  "doo_sabin|doo_sabin.py|"
  "kuramoto|kuramoto.py|"
  "pulse_coupled|pulse_coupled.py|"
  "eden_growth|eden_growth.py|"
  "chimera|chimera.py|"
  "sqrt3_subdivision|sqrt3_subdivision.py|"
  "shape_grammar|shape_grammar.py|"
  "butterfly_subdivision|butterfly_subdivision.py|"
  "straight_skeleton_roofs|straight_skeleton_roofs.py|"
  "watercolor|watercolor.py|"
  "hex_grid|hex_grid.py|"
  "pigment_mixing|pigment_mixing.py|"
  "dungeon_generation|dungeon_generation.py|"
  "origami_flat_fold|origami_flat_fold.py|"
  "low_poly|low_poly.py|"
  "island_map|island_map.py|"
  "street_tensor|street_tensor.py|"
  "galaxy_density_wave|galaxy_density_wave.py|"
  "painterly|painterly.py|"
  "ant_foraging|ant_foraging.py|"
  "cross_stitch|cross_stitch.py|"
  "stained_glass|stained_glass.py|"
  "dungeon_graph|dungeon_graph.py|"
  "tangram|tangram.py|"
  "nonogram|nonogram.py|"
  "tectonic_plates|tectonic_plates.py|"
  "noisy_edges|noisy_edges.py|"
  "rain_shadow|rain_shadow.py|"
  "lichtenberg|lichtenberg.py|"
  "fair_isle|fair_isle.py|"
  "shibori|shibori.py|"
  "divisionism|divisionism.py|"
  "sudoku|sudoku.py|"
  "batik|batik.py|"
  "kintsugi|kintsugi.py|"
  "tartan|tartan.py|"
  "kumiko|kumiko.py|"
  "quilling|quilling.py|"
  "decorative_mosaic|decorative_mosaic.py|"
  "papercut|papercut.py|"
  "mola|mola.py|"
  "kente|kente.py|"
  "ikat|ikat.py|"
  "boro|boro.py|"
  "shadow_art|shadow_art.py|"
  "phenakistiscope|phenakistiscope.py|"
  "lenticular|lenticular.py|"
  "pinhole_camera|pinhole_camera.py|"
  "peppers_ghost|peppers_ghost.py|"
  "light_painting|light_painting.py|"
  "pinscreen|pinscreen.py|"
  "mirror_anamorphosis|mirror_anamorphosis.py|"
  "penrose_triangle|penrose_triangle.py|"
  "cyanotype|cyanotype.py|"
  "linocut|linocut.py|"
  "spirolateral|spirolateral.py|"
  "magic_square|magic_square.py|"
  "knight_tour|knight_tour.py|"
  "graeco_latin|graeco_latin.py|"
  "costas_array|costas_array.py|"
  "golomb_ruler|golomb_ruler.py|"
  "hadamard_matrix|hadamard_matrix.py|"
  "barker_code|barker_code.py|"
  "quipu|quipu.py|"
  "calligram|calligram.py|"
  "zoetrope|zoetrope.py|"
  "screen_print|screen_print.py|"
  "letterpress|letterpress.py|"
  "thaumatrope|thaumatrope.py|"
  "tablet_weaving|tablet_weaving.py|"
  "hyperbolic_crochet|hyperbolic_crochet.py|"
  "kilim_slit_weave|kilim_slit_weave.py|"
  "bobbin_lace|bobbin_lace.py|"
  "ambigram|ambigram.py|"
  "popup_card|popup_card.py|"
  "popup_vfold|popup_vfold.py|"
  "barrier_grid|barrier_grid.py|"
  "sundial|sundial.py|"
  "analemma|analemma.py|"
  "stencil_bridges|stencil_bridges.py|"
  "tensegrity|tensegrity.py|"
  "ferrofluid_spikes|ferrofluid_spikes.py|"
  "wireworld|wireworld.py|"
  "brians_brain|brians_brain.py|"
  "pythagoras_tree|pythagoras_tree.py|"
  "faraday_waves|faraday_waves.py|"
  "mezzotint|mezzotint.py|"
  "aquatint|aquatint.py|"
  "friendship_bracelet|friendship_bracelet.py|"
  "chainmail|chainmail.py|"
  "tatting|tatting.py|"
  "lithography|lithography.py|"
  "gyotaku|gyotaku.py|"
  "monotype|monotype.py|"
  "drypoint|drypoint.py|"
  "mokuhanga|mokuhanga.py|"
  "anthotype|anthotype.py|"
  "pyrography|pyrography.py|"
  "sgraffito|sgraffito.py|"
  "broad_nib|broad_nib.py|"
  "copperplate|copperplate.py|"
  "ink_wash|ink_wash.py|"
  "seal_carving|seal_carving.py|"
  "marquetry|marquetry.py|"
  "cloisonne|cloisonne.py|"
  "gold_leaf|gold_leaf.py|"
  "repousse|repousse.py|"
  "zentangle|zentangle.py|"
  "terrazzo|terrazzo.py|"
  "intarsia|intarsia.py|"
  "smocking|smocking.py|"
  "macrame|macrame.py|"
  "needlepoint|needlepoint.py|"
  "pietra_dura|pietra_dura.py|"
  "shadow_play|shadow_play.py|"
  "magic_lantern|magic_lantern.py|"
  "hexaflexagon|hexaflexagon.py|"
  "peyote_stitch|peyote_stitch.py|"
  "pentomino_tiling|pentomino_tiling.py|"
  "hinged_dissection|hinged_dissection.py|"
  "ames_room|ames_room.py|"
  "soma_cube|soma_cube.py|"
  "polyiamonds|polyiamonds.py|"
  "spherical_harmonics|spherical_harmonics.py|"
  "buffon_needle|buffon_needle.py|"
  "bertrand_paradox|bertrand_paradox.py|"
  "ford_circles|ford_circles.py|"
  "fibonacci_word_fractal|fibonacci_word_fractal.py|"
  "calkin_wilf_tree|calkin_wilf_tree.py|"
  "kolakoski_sequence|kolakoski_sequence.py|"
  "zeckendorf|zeckendorf.py|"
  "rauzy_fractal|rauzy_fractal.py|"
  "pinwheel_tiling|pinwheel_tiling.py|"
  "sierpinski_curves|sierpinski_curves.py|"
  "rep_tiles|rep_tiles.py|"
  "ammann_beenker|ammann_beenker.py|"
  "polyhexes|polyhexes.py|"
  "spidron|spidron.py|"
  "euler_spiral|euler_spiral.py|"
  "catenary|catenary.py|"
  "brachistochrone|brachistochrone.py|"
  "involute_gears|involute_gears.py|"
  "conchoid_cissoid|conchoid_cissoid.py|"
  "lemniscate|lemniscate.py|"
  "reuleaux|reuleaux.py|"
  "deltoid|deltoid.py|"
  "witch_of_agnesi|witch_of_agnesi.py|"
  "folium|folium.py|"
  "nephroid_caustic|nephroid_caustic.py|"
  "strophoid|strophoid.py|"
  "kaleidocycle|kaleidocycle.py|"
  "limacon|limacon.py|"
  "cartesian_oval|cartesian_oval.py|"
  "watt_curve|watt_curve.py|"
  "hyperbolic_spiral|hyperbolic_spiral.py|"
  "fermat_spiral|fermat_spiral.py|"
  "hippopede|hippopede.py|"
  "semicubical_parabola|semicubical_parabola.py|"
  "kampyle|kampyle.py|"
  "quadratrix|quadratrix.py|"
  "tschirnhausen_cubic|tschirnhausen_cubic.py|"
  "trifolium|trifolium.py|"
  "piriform|piriform.py|"
  "kappa_curve|kappa_curve.py|"
  "quartic_zoo|quartic_zoo.py|"
  "bullet_nose|bullet_nose.py|"
  "quadrifolium|quadrifolium.py|"
  "bifolium|bifolium.py|"
  "devils_curve|devils_curve.py|"
  "bicorn|bicorn.py|"
  "serpentine|serpentine.py|"
  "trident|trident.py|"
  "durer_conchoid|durer_conchoid.py|"
  "scarabaeus|scarabaeus.py|"
  "cayley_sextic|cayley_sextic.py|"
  "talbot_curve|talbot_curve.py|"
  "besace|besace.py|"
  "ophiuride|ophiuride.py|"
  "beloch_fold|beloch_fold.py|"
  "lill_method|lill_method.py|"
  "origami_axioms|origami_axioms.py|"
  "atriphtaloid|atriphtaloid.py|"
  "cornoid|cornoid.py|"
  "langtons_ant|langtons_ant.py|"
  "maurer_rose|maurer_rose.py|"
  "mirror_curves|mirror_curves.py|"
  "ifs_flames|ifs_flames.py|"
  "escape_time|escape_time.py|"
  "apollonian|apollonian.py|"
  "guilloche|guilloche.py|"
  "phyllotaxis|phyllotaxis.py|"
  "wang_tiles|wang_tiles.py|"
  "op_art|op_art.py|"
  "random_walks|random_walks.py|"
  "wallpaper|wallpaper.py|"
  "domain_coloring|domain_coloring.py|"
  "torus_knots|torus_knots.py|"
  "evolution|evolution.py|"
  "frieze|frieze.py|"
  "self_avoiding|self_avoiding.py|"
  "lissajous_knots|lissajous_knots.py|"
  "prime_spirals|prime_spirals.py|"
  "weaving|weaving.py|"
  "isometric|isometric.py|"
  "rosettes|rosettes.py|"
  "fractal_dimension|fractal_dimension.py|"
  "percolation|percolation.py|"
  "hitomezashi|hitomezashi.py|"
  "lorenz|lorenz.py|"
  "circle_inversion|circle_inversion.py|"
  "integer_sequences|integer_sequences.py|"
  "droste|droste.py|"
  "schottky|schottky.py|"
  "chaotic_flows|chaotic_flows.py|"
  "chaotic_maps|chaotic_maps.py|"
  "ikeda|ikeda.py|"
  "aizawa_halvorsen|aizawa_halvorsen.py|"
  "eisenscript_tree|eisenscript.py|--script $HERE/examples/eisenscript/branching_tree.es"
  "eisenscript_colour_cube|eisenscript.py|--script $HERE/examples/eisenscript/cube_grid.es"
  "eisenscript_sphere_ring|eisenscript.py|--script $HERE/examples/eisenscript/sphere_ring.es"
)

fail=0
printf "%-32s %-6s %8s  %s\n" "example" "status" "seconds" "check"
for job in "${JOBS[@]}"; do
  IFS="|" read -r name script extra <<<"$job"
  png="$OUT/$name.png"
  rm -f "$png"
  seedarg=""
  [ -n "$SEED" ] && seedarg="--seed $SEED"
  start=$(date +%s.%N)
  # shellcheck disable=SC2086
  if log=$("$PY" "$HERE/examples/$script" --out "$png" $extra $seedarg 2>&1); then status=ok; else status=ERROR; fi
  secs=$(awk -v s="$start" -v e="$(date +%s.%N)" 'BEGIN{printf "%.1f", e-s}')
  if [ "$status" = ok ]; then
    chk=$("$PY" - "$png" <<'EOF'
import sys
from PIL import Image, ImageStat
im = Image.open(sys.argv[1]); im.load()
sd = ImageStat.Stat(im.convert("L")).stddev[0]
print(f"{'OK' if sd >= 3 else 'BLANK'} {im.size[0]}x{im.size[1]} stddev={sd:.1f}")
EOF
) || chk="FAIL unreadable"
    case "$chk" in OK*) ;; *) status=BLANK ;; esac
  else
    chk="$(echo "$log" | tail -n 3 | tr '\n' ' ')"
  fi
  [ "$status" = ok ] || fail=1
  printf "%-32s %-6s %8s  %s\n" "$name" "$status" "$secs" "$chk"
done

echo "--- concrete pattern self-test: seams, seeds, flags (examples/concrete_patterns.py --selftest) ---"
"$PY" "$HERE/examples/concrete_patterns.py" --selftest || fail=1

echo "--- EisenScript interpreter self-test (examples/eisenscript.py --selftest) ---"
"$PY" "$HERE/examples/eisenscript.py" --selftest || fail=1

echo "--- Physarum model self-test: sensing rule, trail bookkeeping, network vs blind control, RA/SA, food (examples/physarum.py --selftest) ---"
"$PY" "$HERE/examples/physarum.py" --selftest || fail=1

echo "--- Lenia self-test: kernel, growth map, FFT, Life as Lenia, symmetry, glider, niche, scale, time step (examples/lenia.py --selftest) ---"
"$PY" "$HERE/examples/lenia.py" --selftest || fail=1

echo "--- hydraulic erosion self-test: gradient, brush, flat map, mass ledger, downhill, channels vs blur, pits, parameters, batching (examples/hydraulic_erosion.py --selftest) ---"
"$PY" "$HERE/examples/hydraulic_erosion.py" --selftest || fail=1

echo "--- particle life self-test: kernel, forces vs double loop, momentum, chaser pair, half-life, clumping, species sorting, torus, time step (examples/particle_life.py --selftest) ---"
"$PY" "$HERE/examples/particle_life.py" --selftest || fail=1

echo "--- Chladni self-test: symmetry, diagonals, membrane eigenvalues, free edges, nodal domains, Bessel zeros, disc mode, sand on nodes (examples/chladni.py --selftest) ---"
"$PY" "$HERE/examples/chladni.py" --selftest || fail=1

echo "--- hyperbolic tiling self-test: {p,q} condition, mirror circle, vertex angle and distance, inversion isometry, fold, Gauss-Bonnet area, symmetry, layer growth (examples/hyperbolic_tiling.py --selftest) ---"
"$PY" "$HERE/examples/hyperbolic_tiling.py" --selftest || fail=1

echo "--- photomosaic self-test: cost, signatures, optimal assignment vs brute force, no-repeat matching, swap stability, shape signature, shift-and-scale colour, correction, likeness, render (examples/photomosaic.py --selftest) ---"
"$PY" "$HERE/examples/photomosaic.py" --selftest || fail=1

echo "--- Fourier epicycles self-test: DFT vs FFT, redraw, signed frequency, Parseval, moves, x/y DFTs, arc-length resampling, Gibbs, spirographs (examples/fourier_epicycles.py --selftest) ---"
"$PY" "$HERE/examples/fourier_epicycles.py" --selftest || fail=1

echo "--- superformula self-test: circles, superellipse identity, gamma area, symmetry and closing, abs, log space, starfish, sphere, cube, 3D mesh (examples/superformula.py --selftest) ---"
"$PY" "$HERE/examples/superformula.py" --selftest || fail=1

echo "--- harmonograph self-test: ellipse area, closing, damping, detuning, wasted points, rotary vs lateral, pendulum periods, envelope (examples/harmonograph.py --selftest) ---"
"$PY" "$HERE/examples/harmonograph.py" --selftest || fail=1

echo "--- string art self-test: chords, rasterising, clamped overlap, least squares, super-sampling, greedy stop, opacity, darkest-line, importance map, one thread (examples/string_art.py --selftest) ---"
"$PY" "$HERE/examples/string_art.py" --selftest || fail=1

echo "--- Islamic star pattern self-test: tilings, star tips, contact angle, Kaplan angles, strands, nodes, symmetry, interlacing, parquet deformation (examples/islamic_star.py --selftest) ---"
"$PY" "$HERE/examples/islamic_star.py" --selftest || fail=1

echo "--- Abelian sandpile self-test: abelian property, odometer, recurrent count = det, burning test, identity, inverses, symmetry, density, driven pile, burning vector (examples/sandpile.py --selftest) ---"
"$PY" "$HERE/examples/sandpile.py" --selftest || fail=1

echo "--- Penrose pentagrid self-test: rhomb shapes, phi ratio, edge-to-edge, coverage, vertex index, seven vertex kinds, fivefold symmetry, aperiodicity, cut and project, quasicrystal waves (examples/penrose_pentagrid.py --selftest) ---"
"$PY" "$HERE/examples/penrose_pentagrid.py" --selftest || fail=1

echo "--- dragon curve self-test: three turn rules agree, runs, no repeated edge, no crossing, end point, area, boundary growth, four dragons, twindragon, terdragon (examples/dragon_curve.py --selftest) ---"
"$PY" "$HERE/examples/dragon_curve.py" --selftest || fail=1
echo "--- space-filling curve self-test: Hilbert, Peano and Moore cover the grid, Z-order jumps, locality, block runs, curve-order dithering, Gosper steps, scale and turn (examples/space_filling_curves.py --selftest) ---"
"$PY" "$HERE/examples/space_filling_curves.py" --selftest || fail=1
echo "--- marching squares self-test: case table, interpolated circle, closed loops, fill vs threshold, nested levels, metaball merge, saddle rule, edge joining, speed (examples/marching_squares.py --selftest) ---"
"$PY" "$HERE/examples/marching_squares.py" --selftest || fail=1
echo "--- isosurface mesh self-test: plane exact, closed and oriented spheres, area/volume convergence, surface nets, counts, genus, metaballs, noise manifold, OBJ, speed (examples/isosurface_mesh.py --selftest) ---"
"$PY" "$HERE/examples/isosurface_mesh.py" --selftest || fail=1
echo "--- dual contouring self-test: box corners axis-aligned and rotated, CSG crease, smooth sphere, faces = surface nets, truncation, speed (examples/dual_contouring.py --selftest) ---"
"$PY" "$HERE/examples/dual_contouring.py" --selftest || fail=1
echo "--- multi-scale Turing self-test: FFT disc, wavelength vs radius, range, onset, scale competition, 4- and 5-fold symmetry, tiling (examples/multiscale_turing.py --selftest) ---"
"$PY" "$HERE/examples/multiscale_turing.py" --selftest || fail=1
echo "--- Lyapunov fractal self-test: ln 2 at r = 4, fixed-point branch, logistic signs, superstable floor, letter swap mirror, convergence, rotation (examples/lyapunov_fractal.py --selftest) ---"
"$PY" "$HERE/examples/lyapunov_fractal.py" --selftest || fail=1
echo "--- Buddhabrot self-test: bulb rejection, bookkeeping, nested Nebulabrot channels, limit sensitivity, symmetry convergence, grid vs random, escape (examples/buddhabrot.py --selftest) ---"
"$PY" "$HERE/examples/buddhabrot.py" --selftest || fail=1
echo "--- image quilting self-test: DP cut vs brute force, FFT errors, tolerance, seams vs random blocks, colour, distinct blocks, stripes, texture transfer (examples/image_quilting.py --selftest) ---"
"$PY" "$HERE/examples/image_quilting.py" --selftest || fail=1
echo "--- marbling self-test: inverses, area-preserving Jacobians, concentric drops, paint area, vector vs raster, tines, subdivision, speed (examples/marbling.py --selftest) ---"
"$PY" "$HERE/examples/marbling.py" --selftest || fail=1
echo "--- Langton's ant self-test: first steps, highway onset and period, reversibility, random starts, symmetry, LRRRRRLLR square, visits mod k, turmite isotropy, speed (examples/langtons_ant.py --selftest) ---"
"$PY" "$HERE/examples/langtons_ant.py" --selftest || fail=1
echo "--- Maurer rose self-test: rose petals, closing ranges and area, Maurer walk, vertex count, mirror, times-table envelope and cusps, SVG (examples/maurer_rose.py --selftest) ---"
"$PY" "$HERE/examples/maurer_rose.py" --selftest || fail=1
echo "--- Mirror curves self-test: gcd rule, steps used once, mirror join/split, joining to one line, weave, rounded kolam, 4-fold kolam, SVG (examples/mirror_curves.py --selftest) ---"
"$PY" "$HERE/examples/mirror_curves.py" --selftest || fail=1
echo "--- IFS and fractal flame self-test: fern maps, Sierpinski, chaos vs deterministic, probabilities, restricted square, variations, colour index, log display, flame search (examples/ifs_flames.py --selftest) ---"
"$PY" "$HERE/examples/ifs_flames.py" --selftest || fail=1
echo "--- Escape-time fractal self-test: known points, smooth count, distance estimate, interior tests, Julia connectedness, IIM, Burning Ship, Newton basins and cycle, histogram colouring (examples/escape_time.py --selftest) ---"
"$PY" "$HERE/examples/escape_time.py" --selftest || fail=1
echo "--- Apollonian gasket self-test: Descartes real and complex, tangency, integral circles, mod 24, D2, growth exponent, area, general triple, D3, inversions, render and SVG (examples/apollonian.py --selftest) ---"
"$PY" "$HERE/examples/apollonian.py" --selftest || fail=1
echo "--- Guilloche self-test: band containment, mean radius, 2m crossings, rosette and lathe symmetry, rational closure, rose-engine and line-engine spacing, moire beat, SVG (examples/guilloche.py --selftest) ---"
"$PY" "$HERE/examples/guilloche.py" --selftest || fail=1
echo "--- Phyllotaxis self-test: golden angle and even spacing, Fibonacci parastichies, angle sensitivity, rational spokes, minimum spacing, encyclic numbers, pineapple and cone hexagons, Fibonacci sphere bands and cap areas (examples/phyllotaxis.py --selftest) ---"
"$PY" "$HERE/examples/phyllotaxis.py" --selftest || fail=1
echo "--- Wang tiles self-test: tile sets, valid scanline tilings, even use, no period, seamless edges and diagonal seams, corner tiles, blob 47 set and autotiling (examples/wang_tiles.py --selftest) ---"
"$PY" "$HERE/examples/wang_tiles.py" --selftest || fail=1
echo "--- Op art and moire self-test: pitch beat, rotation beat and direction, product vs average, fringe speed, ring hyperbolas, compressed checker, radial lens, wavy-line spacing, balance, SVG (examples/op_art.py --selftest) ---"
"$PY" "$HERE/examples/op_art.py" --selftest || fail=1
echo "--- Random walks self-test: mean square distance, growth exponents, Pareto tail, accept-reject, loop erasure, Wilson spanning tree and uniformity, LERW dimension, dead ends, coverage (examples/random_walks.py --selftest) ---"
"$PY" "$HERE/examples/random_walks.py" --selftest || fail=1
echo "--- Wallpaper groups self-test: closure and sizes, crystallographic restriction, invariance, no extra symmetry, 17 distinct, mirrors and glides, p3m1 vs p31m, rotation orders, orbifold cost, seamless tiles (examples/wallpaper.py --selftest) ---"
"$PY" "$HERE/examples/wallpaper.py" --selftest || fail=1
echo "--- Domain colouring self-test: lightness rule, root-of-unity hues, argument principle, hue cycles from pixels, modulus bands, Cauchy-Riemann, HSL vs OKLab, 1/f, essential singularity, zeros (examples/domain_coloring.py --selftest) ---"
"$PY" "$HERE/examples/domain_coloring.py" --selftest || fail=1
echo "--- Torus knots self-test: on the torus, gcd loops, diagram crossings, (q, p) drawing, alternation, symmetry, double reflection order, twist vs Frenet, closed frame, OBJ (examples/torus_knots.py --selftest) ---"
"$PY" "$HERE/examples/torus_knots.py" --selftest || fail=1
echo "--- Evolutionary art self-test: string GA, mutation rates, exponential fitness, roulette selection, expressions and Lisp text, six mutations, rate per size, simplification bias, crossover, selection progress (examples/evolution.py --selftest) ---"
"$PY" "$HERE/examples/evolution.py" --selftest || fail=1
echo "--- Frieze groups self-test: operations per period, Wikipedia symmetry table, invariance, no extra symmetry, distinct sets, subgroups, pixel-exact footprints, footprint count (examples/frieze.py --selftest) ---"
"$PY" "$HERE/examples/frieze.py" --selftest || fail=1
echo "--- Self-avoiding walks self-test: SAW counts, symmetry shortcut, growth ratio, shortest trap, growing walks, straight-walk odds, pivot validity and uniformity, 3/4 law, gyration, render (examples/self_avoiding.py --selftest) ---"
"$PY" "$HERE/examples/self_avoiding.py" --selftest || fail=1
echo "--- Lissajous knots self-test: Alexander polynomial on known knots, coprime embedding, symmetries, crossing count, squares, mod-2 squares, Arf, billiard knots, render (examples/lissajous_knots.py --selftest) ---"
"$PY" "$HERE/examples/lissajous_knots.py" --selftest || fail=1
echo "--- Prime spirals self-test: spiral layout, Euler diagonal from 41, ray quadratics, checkerboard, prime richness, diagonal excess, Sacks, Klauber, render (examples/prime_spirals.py --selftest) ---"
"$PY" "$HERE/examples/prime_spirals.py" --selftest || fail=1
echo "--- Weaving drafts self-test: drawdown rule, plain weave, twill shafts, faces, S/Z and back, satins, satin moves, houndstooth, fabric analysis, diamond twill, render (examples/weaving.py --selftest) ---"
"$PY" "$HERE/examples/weaving.py" --selftest || fail=1
echo "--- Isometric self-test: true iso axes, tilt angle, 2:1 angles, pixel line steps, screen-to-tile, tile cover, depth kernel, painter vs ray cast, face culling, occlusion order, render (examples/isometric.py --selftest) ---"
"$PY" "$HERE/examples/isometric.py" --selftest || fail=1
echo "--- Rosettes and kaleidoscopes self-test: group orders, mirror angles, invariance, no extra symmetry, D1 vs C2, fold, Brewster angles, 50 degrees, three-mirror triangles, crystallographic n, render (examples/rosettes.py --selftest) ---"
"$PY" "$HERE/examples/rosettes.py" --selftest || fail=1
echo "--- Fractal dimension self-test: page values, exact box counts, Menger 3D, curve and disc, drawn Koch, pixel-scale pitfall, misaligned grid, Pascal mod 2, Koch length and area, Minkowski sausage, render (examples/fractal_dimension.py --selftest) ---"
"$PY" "$HERE/examples/fractal_dimension.py" --selftest || fail=1
echo "--- Percolation self-test: labelling vs flood fill, square/triangular/honeycomb thresholds, bond crossing, sharpening, order parameter, mass exponent, cluster sizes, sharp thresholds, label sums, render (examples/percolation.py --selftest) ---"
"$PY" "$HERE/examples/percolation.py" --selftest || fail=1
echo "--- Hitomezashi self-test: degree 2, loops and paths, odd width and height, length 4 mod 8, area 1 mod 4, unit squares, two-colouring, region density, bit flips, loop sizes, render (examples/hitomezashi.py --selftest) ---"
"$PY" "$HERE/examples/hitomezashi.py" --selftest || fail=1
echo "--- Lorenz self-test: equilibria, Hopf at 470/19, volume contraction, symmetry, RK4 order, Lyapunov spectrum, Kaplan-Yorke 2.06, twin separation, Lorenz map, lobe switching, low-rho limits, render (examples/lorenz.py --selftest) ---"
"$PY" "$HERE/examples/lorenz.py" --selftest || fail=1
echo "--- Circle inversion self-test: involution, circle images, lines, orthogonal circles, angles and cross ratio, dilation, ring closure, Steiner porism, ellipse of centres, circle of touching points, Pappus tangency and heights, render (examples/circle_inversion.py --selftest) ---"
"$PY" "$HERE/examples/circle_inversion.py" --selftest || fail=1
echo "--- Integer sequences self-test: Recaman terms and first repeat, missing numbers, Thue-Morse definitions, overlap-free, square at bit 16, Prouhet-Tarry-Escott, Koch growth, Collatz 27, stopping-time records, render (examples/integer_sequences.py --selftest) ---"
"$PY" "$HERE/examples/integer_sequences.py" --selftest || fail=1
echo "--- Droste self-test: self-containing picture, double period over exp, twisted self-similarity, Escher 256 and cruise-ship numbers, no seam, conformal, spiral pitch, identity, rendered self-match, render (examples/droste.py --selftest) ---"
"$PY" "$HERE/examples/droste.py" --selftest || fail=1
echo "--- Schottky self-test: pairing map, circles to circles, loxodromic generators, word counts, free group, nesting, area to zero, invariant limit set, dimension, kissing commutator trace -2, necklace on the unit circle, render (examples/schottky.py --selftest) ---"
"$PY" "$HERE/examples/schottky.py" --selftest || fail=1
echo "--- Chaotic flows self-test: Roessler equilibria, Poincare periods at c = 4 and 12.8, unimodal maxima map, Lyapunov spectrum, Thomas equilibria, pitchfork at b = 1, Hopf at 0.329 and 0.1198, cyclic symmetry, exponents sum to -3b, rms speed sqrt(3/2) at b = 0, boundedness, render (examples/chaotic_flows.py --selftest) ---"
"$PY" "$HERE/examples/chaotic_flows.py" --selftest || fail=1
echo "--- Chaotic maps self-test: Henon det -0.3, fixed points, inverse, box and correlation dimension, exponents sum ln 0.3, small-a fixed point, standard map area and reversibility, golden-curve fence, diffusion K^2/2, entropy ln(K/2), render (examples/chaotic_maps.py --selftest) ---"
"$PY" "$HERE/examples/chaotic_maps.py" --selftest || fail=1
echo "--- Ikeda map self-test: complex = real form, det J = u_x u_y, u = 0.9 exponents, period doubling, phi = 0.6 vs 6, flip points vs the paper's table, the missing 4 -> 8 doubling, Feigenbaum ratios, Lyapunov plane, bounded disc, render (examples/ikeda.py --selftest) ---"
"$PY" "$HERE/examples/ikeda.py" --selftest || fail=1
echo "--- Halvorsen and Aizawa self-test: cyclic symmetry, invariant line, exponents sum -3a, a = 1.3 start, Aizawa polar form, invariant z axis, f breaks rotation, chaos vs torus, mean divergence, circulant flow equilibria, render (examples/aizawa_halvorsen.py --selftest) ---"
"$PY" "$HERE/examples/aizawa_halvorsen.py" --selftest || fail=1

if command -v node >/dev/null 2>&1; then
  echo "--- JavaScript snippets (references/js-snippets.md) ---"
  node "$HERE/scripts/test_js_snippets.mjs" || fail=1
else
  echo "--- node not found: JavaScript snippet tests skipped ---"
fi

[ $fail -eq 0 ] && echo "verify: ALL PASSED -> $OUT" || echo "verify: FAILURES (see above)"
exit $fail
