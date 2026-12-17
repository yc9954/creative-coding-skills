# Node-based, VJ and live-coding tools: what each is for

One-line descriptions and platforms follow awesome-creative-coding's lists (local clone of
github.com/terkelg/awesome-creative-coding). "How to drive it from code" is the practical bridge.

## Visual programming
| Tool | Platform | What it is | How to drive it from code |
|---|---|---|---|
| TouchDesigner | Mac, Win | realtime visual development platform | see the touchdesigner skill |
| Max (MSP/Jitter) | Mac, Win | visual programming for media | OSC (`udpreceive`), MIDI; `.maxpat` files are JSON |
| Pure Data | cross-platform | open-source visual programming for multimedia | OSC (`netreceive -u -b` + `oscparse`); `.pd` is plain text, generate it with `scripts/pdpatch.py` |
| vvvv | Win | hybrid visual/textual live programming | OSC, Spout |
| cables | Web | browser node editor for interactive content | exported patches run in a web page |
| Notch Builder | Win | node-based realtime graphics | used inside media servers as Notch Blocks (RFX export + Playback licence); exposed parameters by Unique ID, DMX 8/16-bit; JS node with Init/Update; show logic modelled in `examples/notch_style/notchscript.py` |
| TiXL | Win | open-source interactive 3D/animation tool | OSC, MIDI |
| ossia score | cross-platform | intermedia sequencer | OSC, MIDI, DMX timelines |
| Isadora | cross-platform | scene-based media control with projection mapper | OSC, MIDI |
| Vuo | Mac | live interactive-media environment | OSC, Syphon |
| NodeBox | Mac, Win | node GUI for data visualisation and generative design | file export |
| eternal | Web | art project: audio/visual processes as node graphs (synths, arps, scales, MIDI, GLSL, three.js, a 1D CA, an RNN) | runs in the browser from its repo (`yarn start`); the same model in Python is `examples/dataflow/` |
| XOD | cross-platform | visual programming for microcontrollers | see physical-computing |
| Quartz Composer | Mac | Apple's older graphics composer (archived docs) | legacy |

## VJ and projection-mapping apps
| Tool | Platform | Notes |
|---|---|---|
| Resolume | Mac, Win | clip mixing and effects; takes ISF/FFGL effects, Spout/Syphon/NDI inputs, OSC/MIDI/DMX control |
| VDMX | Mac | modular realtime performance app; ISF effects are native |
| MadMapper | Mac | video and light mapping (see projection-mapping skill for the maths) |
| Millumin | Mac | interactive audiovisual shows, timeline + mapping |
| Modul8 | Mac | realtime video mixing and compositing |
| Smode | Win | realtime 2D/3D compositing and mapping engine |
| Veejay | Linux | live performance mixing of files, devices, streams |
| VirtualMapper | web/desktop | realtime preview for projection mapping |

Feature lists of commercial apps change between versions; check the vendor's current docs before
promising a format (ISF, FFGL, NDI version) to a client.

## Live-coding sound languages
SuperCollider, Strudel, Hydra and Tone.js are in the sound-and-livecoding skill. Others, with a short
example each in `examples/livecoding/` (untested here except Csound and ChucK, written from each project's docs or README):
| Language | Shape of the code |
|---|---|
| TidalCycles | Haskell patterns: `d1 $ s "bd(3,8) [~ sn]" # gain 1.1`; mini-notation `~ [] * / <> ! ? (k,n)` |
| Sonic Pi | Ruby-like: `live_loop :beat do sample :bd_haus; sleep 0.5 end` |
| ChucK | strongly timed: `SinOsc s => dac; 100::ms => now;` advances time; `spork ~` runs shreds side by side; `--silent` + `WvOut` renders to WAV, checked here (`chuck/check_chuck.py`) |
| Csound | orchestra (instruments) + score in one `.csd` file; renders offline to WAV, checked here (`csound/check_csound.py`) |
| Glicol | graph chains: `o: sin 440 >> mul ~amp` with `~` reference chains |
| Orca | grid sequencer that sends MIDI/OSC/UDP to other apps |
| Overtone | Clojure front end for the SuperCollider server |
| handel, Melrōse | small languages for songs in the browser / MIDI generation |

## eternal: programs as graphs
eternal (Rob Cheung, MIT) describes audio-visual processes as programs drawn as graphs, after Sol
LeWitt's process art and Eno's "music as gardening"; it is deliberately not strongly typed. Its core is
`NodeBase` (schema with input / output / state ports, a `process` hook, `onInputChange` returning which
outputs to notify, propagation of only changed outputs along edges, a new edge pulling the source's
current value), `Graph` (nodes with positions, edges between named ports, saved as JSON with name,
description, nodes, edges and an optional zoom) and `AttributeType`. Example graphs ship in the app
(`cmd/ctrl + e`). It does not stop cycles. `examples/dataflow/` is our own small engine on the same
ideas (and refuses cycles) so a patch can be built, saved, loaded and run offline here.
