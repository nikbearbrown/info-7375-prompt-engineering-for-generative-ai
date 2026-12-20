using UnityEngine;

public class SwordGlow : MonoBehaviour
{
    void Start()
    {
        var mat = GetComponent<Renderer>().material;
        GetComponent<Renderer>().material.SetFloat("_GlowActive", 1f);  // Shader Graph override name: correct
        GetComponent<Renderer>().material.SetColor("_GlowColour", Color.red); // planted: should be _Glow_Color
        mat.SetFloat("_GlowActive", 0f);  // type of `mat` comes from `var`: not worked out, listed as not checked
    }
}
