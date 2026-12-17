# NAP Framework (brief)

Read 2026-12-17 from the GitHub readme and the manual at docs.nap-framework.tech (Resource
Management, Scene Management, FAQ, ResourceManager class). Nothing here was compiled.

## What it is
- C++ framework for real-time control and visualization apps: Vulkan renderer, audio,
  sequencer, web portal, MIDI, OSC, Art-Net. "Completely data driven", modelled on game engines.
- MPL-2.0: changes to NAP's own files stay MPL; your code can live in separate files.
- Platforms in the readme: Windows 10/11 (VS 2019), Ubuntu 20.04/22.04 x86-64, Raspberry Pi OS
  (Pi 4), Ubuntu 22.04 arm64 (experimental). Napkin (the editor) needs Qt 5.
- `create_app` / `create_module`; modules are listed under `RequiredModules` in `app.json` /
  `module.json`.

## Data file
- One JSON file in the app's data folder: `{"Objects": [ {"Type": ..., "mID": ..., props...} ]}`.
- Pointer = the target's `mID` string; pointer array = list of ids. Structs ("compounds") are
  nested objects. Embedded pointers are nested objects too; the id may be omitted and one is
  generated; they still live in the resource manager.
- Fails to load on a duplicate id, an unknown type, or a missing required property.
- `FileLink` properties (images, audio) are watched too, so editing the file hot-reloads.

## Init and reload
- Pointed-to objects init first ("the shader is initialized before the material"); cyclic
  dependencies are not supported.
- `init()` returns true/false with an ErrorState; no global side effects.
- On save the file is reloaded. Objects stay as they were until the new set initializes; if any
  `init()` fails the whole load is cancelled and the old state remains. A failed first load exits.
- `rtti::ObjectPtr` links get swapped to the updated instances; component instances use raw
  pointers because the instance is recreated.
- Devices: `start()` / `stop()` when created, changed or removed; stopped before destruction.

## Scene
- `nap::Entity`: `Components` and `Children`; child transforms are relative to the parent.
- Component resource + `ComponentInstance` (constructed with `EntityInstance&, Component&`, no
  properties, does the work in `init()`/`update()`); `DECLARE_COMPONENT(Res, Instance)`.
- `getDependentComponents()` makes dependencies init first; a missing one fails init.
- `ComponentPtr<T>` with paths like `"./LineSelectorOne"` (sibling on the same entity);
  `ComponentInstancePtr<T>` resolves per spawned instance before `init()`. `EntityPtr` /
  `EntityInstancePtr` for entities; vector forms via `initComponentInstancePtr` /
  `initEntityInstancePtr`.
- A scene lists entities; the same entity may be listed twice with instance properties that
  override the shared defaults.
- Update order (FAQ): parents before children, components in declaration order, children in
  declaration order, root entities in no particular order, global transforms in `postUpdate()`.

Runnable model of these rules: `examples/nap_style/napdata.py`.
