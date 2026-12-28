from pathlib import Path

from mena_verify.brief import brief, numbers, read_folder, stance

EX = Path(__file__).resolve().parents[1] / "examples" / "reports"


def test_numbers_in_both_scripts():
    assert numbers("قتل ١٢ شخصا") == {"12"} and numbers("1,200 people") == {"1200"}


def test_stance_rules():
    assert stance("12 people were killed", "12 people were killed, officials said")
    assert not stance("12 people were killed", "30 people were killed")
    assert not stance("operations resumed", "operations did not resume")
    assert stance("rescue continues", "rescue continues in the city")


def test_brief_on_example_reports():
    md = brief(EX)
    assert "4 sources" in md
    rescue = next(line for line in md.splitlines() if "searching the rubble" in line)
    assert rescue.startswith("| corroborated")
    killed = [line for line in md.splitlines() if "killed" in line]
    assert any("Channel_C" in line and "disputed" in line for line in killed)
    a_b = next(line for line in killed if "Agency_A" in line)
    assert "| 1 |" in a_b  # A and B are one wire origin, not two
    assert "does not decide which is true" in md


def test_short_fragments_are_not_claims(tmp_path):
    (tmp_path / "x.txt").write_text("Breaking. Twelve people were killed in the collapse.")
    assert [c["claim"] for c in read_folder(tmp_path)] == ["Twelve people were killed in the collapse."]
