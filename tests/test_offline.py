"""Everything runs on this computer: a full run with the network switched off must still work."""
import socket
from pathlib import Path

from mena_verify import claims_cli

ROOT = Path(__file__).resolve().parents[1]


def test_full_run_with_network_blocked(tmp_path, monkeypatch):
    def no_network(*a, **k):
        raise AssertionError("tried to use the network")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)
    reports = tmp_path / "r.csv"
    reports.write_text("source,date,text\nA,2026-08-01,At least 12 people were killed in Aleppo on Monday.\n"
                       "B,2026-08-01,\"أسفر القصف عن مقتل ١٢ شخصاً في حلب.\"\n", encoding="utf-8")
    claims_cli.main([str(reports), "--page", "--out", str(tmp_path / "o")])
    assert (tmp_path / "o" / "cards.json").exists() and (tmp_path / "o" / "cards.html").exists()
