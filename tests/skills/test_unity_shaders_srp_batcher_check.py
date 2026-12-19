import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "unity-shaders" / "scripts"
          / "srp_batcher_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "ToonLit.shader"

BAD = """Shader "Lantern Keeper/Bad"
{
    Properties
    {
        _BaseMap("Base", 2D) = "white" {}
        _BaseColor("Color", Color) = (1,1,1,1)
        _Glow("Glow", Range(0, 1)) = 0.5
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            HLSLPROGRAM
            float4 _BaseMap_ST;
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
            CBUFFER_END
            half4 frag() : SV_Target { return _BaseColor * _Glow; }
            ENDHLSL
        }
        Pass
        {
            HLSLPROGRAM
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float _Glow;
                float4 _BaseMap_ST;
            CBUFFER_END
            // _Unused("x", Float) in a comment must not count
            ENDHLSL
        }
    }
}
"""


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_sample_shader_is_compatible():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["files"][str(SAMPLE)]["problems"] == []


def test_properties_outside_buffer_and_mismatched_passes(tmp_path):
    shader = tmp_path / "Bad.shader"
    shader.write_text(BAD, encoding="utf-8")
    code, report = run(tmp_path)
    problems = report["data"]["files"][str(shader)]["problems"]
    assert code == 1
    assert any("_Glow is not in UnityPerMaterial" in p for p in problems)
    assert any("_BaseMap_ST is declared outside" in p for p in problems)
    assert any("differs between passes" in p for p in problems)
    assert not any("_BaseMap is not" in p for p in problems)   # textures stay outside


def test_cg_program_warns(tmp_path):
    shader = tmp_path / "Old.shader"
    shader.write_text('Shader "Old" { Properties { } SubShader { Pass { CGPROGRAM\n'
                      'ENDCG } } }', encoding="utf-8")
    code, report = run(shader)
    warnings = report["data"]["files"][str(shader)]["warnings"]
    assert code == 0
    assert any("CGPROGRAM" in w for w in warnings)
    assert any("UniversalPipeline" in w for w in warnings)


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.shader")[0] == 2
    assert run(tmp_path)[0] == 2   # folder with no shaders
