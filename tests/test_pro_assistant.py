from pathlib import Path

from app.pro_assistant import (
    AssistantBrain,
    FolderChangeWatcher,
    MacAppPackager,
    MacSpeechService,
    ProAssistantEngine,
    ProCommandRouter,
    SafetyConfirmation,
    phase_21_30_completion_summary,
)


def test_router_parses_core_commands():
    router = ProCommandRouter()

    assert router.parse("diagnostics").name == "diagnostics"
    assert router.parse("search docs for robotics").name == "document_search"
    assert router.parse("find files *.pdf").name == "file_search"
    assert router.parse("create folder Reports").name == "create_folder"
    assert router.parse("package app").name == "package_app"
    assert router.parse("remember favorite folder as ~/Documents").details["key"] == "favorite folder"


def test_safety_confirmation_plan_and_validation(tmp_path: Path):
    safety = SafetyConfirmation()
    plan = safety.plan("delete_file", tmp_path / "danger.txt")

    assert plan.risk_level == "HIGH"
    assert plan.required_phrase == "CONFIRM DELETE"
    assert safety.validate(plan, "CONFIRM DELETE") is True
    assert safety.validate(plan, "delete") is False


def test_assistant_brain_memory_and_history(tmp_path: Path):
    brain = AssistantBrain(tmp_path / "brain.json")

    brain.remember("project", "Inside Buddy")
    brain.add_command("diagnostics", "diagnostics", True)

    recalled = brain.recall("project")
    history = brain.history()

    assert recalled[0]["value"] == "Inside Buddy"
    assert history[-1]["intent"] == "diagnostics"


def test_folder_change_watcher_detects_added_and_removed_files(tmp_path: Path):
    watcher = FolderChangeWatcher()

    first = tmp_path / "first.txt"
    first.write_text("one", encoding="utf-8")

    before = watcher.snapshot(tmp_path)

    first.unlink()
    second = tmp_path / "second.txt"
    second.write_text("two", encoding="utf-8")

    after = watcher.snapshot(tmp_path)
    diff = watcher.diff(before, after)

    assert diff["added"] == ["second.txt"]
    assert diff["removed"] == ["first.txt"]


def test_mac_speech_service_dry_run():
    speech = MacSpeechService()

    assert speech.speak("hello", dry_run=True) is True
    assert speech.speak("", dry_run=True) is False
    assert "Voice input boundary" in speech.voice_input_status()


def test_mac_app_packager_creates_bundle(tmp_path: Path):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "inside_buddy_final_desktop.py").write_text("print('ok')\n", encoding="utf-8")

    packager = MacAppPackager(tmp_path)
    result = packager.create_bundle()

    app_bundle = Path(result["app_bundle"])
    executable = Path(result["executable"])
    plist = Path(result["info_plist"])

    assert app_bundle.exists()
    assert executable.exists()
    assert plist.exists()
    assert "inside_buddy_final_desktop.py" in executable.read_text(encoding="utf-8")


def test_engine_remember_and_recall(tmp_path: Path):
    brain = AssistantBrain(tmp_path / "brain.json")
    engine = ProAssistantEngine(brain=brain, project_root=tmp_path)

    remember = engine.handle("remember test key as test value")
    recall = engine.handle("recall test key")

    assert remember.ok is True
    assert recall.ok is True
    assert "test value" in recall.message


def test_engine_document_search_with_working_folder(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "robotics.md").write_text(
        "ROS 2 topics carry messages between robot nodes.",
        encoding="utf-8",
    )

    brain = AssistantBrain(tmp_path / "brain.json")
    engine = ProAssistantEngine(brain=brain, project_root=tmp_path)

    response = engine.handle("search docs for ROS topics", working_folder=docs)

    assert response.ok is True
    assert "robotics.md" in response.message


def test_engine_file_search_with_working_folder(tmp_path: Path):
    (tmp_path / "report.pdf").write_text("fake pdf", encoding="utf-8")

    brain = AssistantBrain(tmp_path / "brain.json")
    engine = ProAssistantEngine(brain=brain, project_root=tmp_path)

    response = engine.handle("find files report", working_folder=tmp_path)

    assert response.ok is True
    assert "report.pdf" in response.message


def test_engine_package_app(tmp_path: Path):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "inside_buddy_final_desktop.py").write_text("print('ok')\n", encoding="utf-8")

    brain = AssistantBrain(tmp_path / "brain.json")
    engine = ProAssistantEngine(brain=brain, project_root=tmp_path)

    response = engine.handle("package app")

    assert response.ok is True
    assert Path(response.data["app_bundle"]).exists()


def test_phase_21_30_completion_summary_mentions_all_phases():
    summary = "\n".join(phase_21_30_completion_summary())

    for phase in range(21, 31):
        assert f"Phase {phase}" in summary
