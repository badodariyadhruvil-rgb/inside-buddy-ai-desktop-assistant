from scripts.memory_cli import main


def test_memory_cli_set_pref_and_search(tmp_path, capsys):
    memory_dir = tmp_path / "memory"

    exit_code = main(
        [
            "--memory-dir",
            str(memory_dir),
            "set-pref",
            "tone",
            "beginner-friendly",
        ]
    )

    assert exit_code == 0

    exit_code = main(
        [
            "--memory-dir",
            str(memory_dir),
            "search",
            "beginner",
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "beginner-friendly" in captured.out
