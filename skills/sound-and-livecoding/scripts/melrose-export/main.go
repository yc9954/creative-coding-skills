// melrose-export: evaluate a Melrose (.mel) program without any MIDI device
// and write one of its variables to a Standard MIDI File.
//
//	go run . -var song -o out.mid ../../examples/melrose/progression.mel
//
// Uses github.com/emicklei/melrose (MIT) as a library. The no-op audio device
// below only advances the playback clock, so nothing is sent to a port.
package main

import (
	"flag"
	"fmt"
	"os"
	"sync"
	"time"

	"github.com/emicklei/melrose/core"
	"github.com/emicklei/melrose/dsl"
	"github.com/emicklei/melrose/midi/file"
	"github.com/emicklei/melrose/notify"
)

type silentDevice struct{}

func (silentDevice) Command(args []string) notify.Message { return nil }
func (silentDevice) DefaultDeviceIDs() (int, int)         { return 0, 0 }
func (silentDevice) PlayWithClock(c core.Condition, s core.Sequenceable, clock *core.PlaybackClock) time.Time {
	*clock = clock.AfterSequence(s.S())
	return clock.Time()
}
func (silentDevice) HandleSetting(string, []any) error                            { return nil }
func (silentDevice) HasInputCapability() bool                                     { return false }
func (silentDevice) Listen(int, core.NoteListener, bool)                          {}
func (silentDevice) OnKey(core.Context, int, int, core.Note, core.HasValue) error { return nil }
func (silentDevice) Schedule(core.TimelineEvent, time.Time)                       {}
func (silentDevice) Reset()                                                       {}
func (silentDevice) Report()                                                      {}
func (silentDevice) Close() error                                                 { return nil }
func (silentDevice) ListDevices() []core.DeviceDescriptor                         { return nil }

func main() {
	varName := flag.String("var", "song", "variable to export")
	out := flag.String("o", "out.mid", "output .mid path")
	flag.Parse()
	if flag.NArg() != 1 {
		fmt.Fprintln(os.Stderr, "usage: melrose-export [-var song] [-o out.mid] program.mel")
		os.Exit(2)
	}
	src, err := os.ReadFile(flag.Arg(0))
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	ctx := new(core.PlayContext)
	ctx.EnvironmentVars = new(sync.Map)
	ctx.VariableStorage = dsl.NewVariableStore()
	ctx.LoopControl = core.NewBeatmaster(ctx, 120)
	ctx.CapabilityFlags = core.NewCapabilities()
	ctx.CapabilityFlags.ExportMIDI = true
	ctx.AudioDevice = silentDevice{}

	if _, err := dsl.NewEvaluator(ctx).EvaluateProgram(string(src)); err != nil {
		fmt.Fprintln(os.Stderr, "melrose:", err)
		os.Exit(1)
	}
	v, ok := ctx.VariableStorage.Get(*varName)
	if !ok {
		fmt.Fprintf(os.Stderr, "no variable %q in program\n", *varName)
		os.Exit(1)
	}
	if hv, ok := v.(core.HasValue); ok {
		v = hv.Value()
	}
	if err := file.Export(*out, v, ctx.Control().BPM(), ctx.Control().BIAB()); err != nil {
		fmt.Fprintln(os.Stderr, "export:", err)
		os.Exit(1)
	}
	fmt.Printf("wrote %s (bpm %.0f, %d beats per bar)\n", *out, ctx.Control().BPM(), ctx.Control().BIAB())
}
