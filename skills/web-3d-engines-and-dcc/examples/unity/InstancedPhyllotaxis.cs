// UNTESTED here (no Unity editor in this environment). Unity 6 / 2022.3+, any render pipeline.
// GPU-instanced phyllotaxis: N copies of one mesh drawn with Graphics.RenderMeshInstanced every frame.
// Setup: put on an empty GameObject, assign a Mesh (e.g. Sphere) and a Material with
// "Enable GPU Instancing" ticked (otherwise Unity throws InvalidOperationException).
// Limit: at most 1023 instances per call (511 unless the shader uses
// `#pragma instancing_options assumeuniformscaling`), so we draw in batches.
// Deterministic: animation is driven by Time.frameCount, not wall-clock time.
using UnityEngine;

public class InstancedPhyllotaxis : MonoBehaviour
{
    public Mesh mesh;
    public Material material;            // must have enableInstancing = true
    [Range(1, 20000)] public int count = 4000;
    public float spacing = 0.12f;
    public float baseScale = 0.08f;
    const int Batch = 511;               // safe without assumeuniformscaling

    Matrix4x4[] matrices;
    RenderParams rp;
    static readonly float Golden = Mathf.PI * (3f - Mathf.Sqrt(5f));   // golden angle, radians

    void OnEnable()
    {
        if (!SystemInfo.supportsInstancing) { Debug.LogWarning("GPU instancing unsupported"); enabled = false; return; }
        material.enableInstancing = true;
        rp = new RenderParams(material) { worldBounds = new Bounds(Vector3.zero, Vector3.one * 100f) };
        matrices = new Matrix4x4[count];
    }

    void Update()
    {
        float t = Time.frameCount / 60f;                       // fixed 60 steps per "second"
        for (int i = 0; i < count; i++)
        {
            float r = spacing * Mathf.Sqrt(i);
            float a = i * Golden;
            float wave = Mathf.Sin(r * 1.5f - t * 2f);          // ripple outward from the centre
            var pos = new Vector3(r * Mathf.Cos(a), 0.6f * wave, r * Mathf.Sin(a));
            float s = baseScale * (0.6f + 0.4f * (wave * 0.5f + 0.5f));
            matrices[i] = transform.localToWorldMatrix * Matrix4x4.TRS(pos, Quaternion.identity, Vector3.one * s);
        }
        for (int start = 0; start < count; start += Batch)
            Graphics.RenderMeshInstanced(rp, mesh, 0, matrices, Mathf.Min(Batch, count - start), start);
    }
}
