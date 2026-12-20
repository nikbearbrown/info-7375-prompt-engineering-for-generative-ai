Shader "Custom/Toon"
{
    Properties
    {
        _BaseColor ("Base Color", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        _OutlineWidth ("Outline Width", Range(0, 0.1)) = 0.02
        _RimPower ("Rim Power", Float) = 3.0
    }
    SubShader { Pass { } }
}
