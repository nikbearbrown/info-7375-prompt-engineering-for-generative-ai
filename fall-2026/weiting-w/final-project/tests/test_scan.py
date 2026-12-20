"""CONTRACT.md section 3: what counts as a reference."""
from stringwatch.scan import scan

HEAD = "Animator animator; Material mat;\n"


def names(body):
    return [(r.kind, r.name, r.literal) for r in scan(HEAD + body)]


def test_comment_is_not_a_reference():
    assert names('// animator.SetTrigger("Jmup");\n/* mat.SetFloat("_X", 1); */') == []


def test_debug_log_is_not_a_reference():
    assert names('Debug.Log("Enemey spotted");') == []


def test_kind_comes_from_the_call():
    assert names('animator.SetTrigger("Jump"); var a = input.actions["Jump"];') == [
        ("animator_param", "Jump", True), ("input_action", "Jump", True)]


def test_concatenation_is_unverifiable_not_an_error():
    assert names('animator.SetTrigger("Attack" + n);') == [
        ("animator_param", '"Attack" + n', False)]


def test_interpolation_is_unverifiable():
    assert names('animator.SetTrigger($"Attack{n}");')[0][2] is False


def test_a_hash_variable_is_not_read():
    assert names("animator.SetTrigger(h);") == []


def test_every_get_mask_argument_is_checked():
    assert [n for _, n, _ in names('LayerMask.GetMask("Ground", "Watr");')] == ["Ground", "Watr"]


def test_tag_comparison_both_ways():
    found = names('if (o.tag == "A") {} if ("B" == o.gameObject.tag) {}')
    assert [n for _, n, _ in found] == ["A", "B"]


def test_material_setfloat_is_a_shader_property_not_an_animator_parameter():
    assert names('mat.SetFloat("_RimPower", 1f);') == [("shader_prop", "_RimPower", True)]


def test_unknown_receiver_is_skipped_not_guessed():
    assert names('thing.SetFloat("Speed", 1f);') == [
        ("skipped_unknown_receiver", "Speed", True)]


def test_var_from_get_component_is_an_animator():
    assert names('var a = GetComponent<Animator>();\na.SetTrigger("Jmup");') == [
        ("animator_param", "Jmup", True)]


def test_comment_marker_inside_a_string_is_kept():
    assert names('Debug.Log("// x"); animator.SetTrigger("Jmup");') == [
        ("animator_param", "Jmup", True)]


def test_the_snippet_has_no_comments():
    # Found at gate G1 on 2026-12-19: the line sent to Claude carried a comment that
    # gave away the answer ("// planted: typo, should be Enemy").
    ref = scan(HEAD + 'if (o.CompareTag("Enemey")) // should be Enemy\n')[0]
    assert "should be" not in ref.snippet and "Enemey" in ref.snippet


def test_get_mask_with_an_inline_array():
    found = names('int m = LayerMask.GetMask(new[] { "NPCs", "Ground" });')
    assert [n for _, n, _ in found] == ["NPCs", "Ground"]
