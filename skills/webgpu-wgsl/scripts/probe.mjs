#!/usr/bin/env node
// Print which WebGPU adapter scripts/gpu.mjs finds ("ADAPTER <label>") or "NONE".
import { ensureEnv, getDevice } from './gpu.mjs';
ensureEnv();
const g = await getDevice();
console.log(g ? `ADAPTER ${g.label}` : 'NONE');
g?.device.destroy();
