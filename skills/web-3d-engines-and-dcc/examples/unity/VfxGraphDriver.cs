// UNTESTED here (no Unity editor in this environment). Requires the Visual Effect Graph package
// (com.unity.visualeffectgraph) on URP/HDRP. Drives a VFX Graph from C#:
// exposed properties via ExposedProperty (name -> cached int ID), a fixed seed, and an event burst.
// In the graph, expose: float "Intensity", Vector3 "Attractor", and add an event named "Burst".
using UnityEngine;
using UnityEngine.VFX;

[RequireComponent(typeof(VisualEffect))]
public class VfxGraphDriver : MonoBehaviour
{
    static readonly ExposedProperty Intensity = "Intensity";
    static readonly ExposedProperty Attractor = "Attractor";
    static readonly ExposedProperty Burst = "Burst";

    public float orbitRadius = 2f;
    public int burstEveryFrames = 120;
    VisualEffect vfx;

    void Start()
    {
        vfx = GetComponent<VisualEffect>();
        vfx.resetSeedOnPlay = false;      // same random stream on every play -> reproducible captures
        vfx.startSeed = 1234;
        vfx.Reinit();                     // TotalTime = 0 and re-send the default event
        if (!vfx.HasFloat(Intensity)) Debug.LogWarning("Graph has no exposed float 'Intensity'");
    }

    void Update()
    {
        float t = Time.frameCount / 60f;  // frame-driven, independent of wall-clock jitter
        vfx.SetVector3(Attractor, new Vector3(Mathf.Cos(t) * orbitRadius, Mathf.Sin(t * 0.5f), Mathf.Sin(t) * orbitRadius));
        vfx.SetFloat(Intensity, 0.5f + 0.5f * Mathf.Sin(t * 3f));
        if (Time.frameCount % burstEveryFrames == 0)
        {
            var attr = vfx.CreateVFXEventAttribute();
            attr.SetVector3("position", transform.position);
            vfx.SendEvent(Burst, attr);   // processed on the next VisualEffect update (after LateUpdate)
        }
    }
}
