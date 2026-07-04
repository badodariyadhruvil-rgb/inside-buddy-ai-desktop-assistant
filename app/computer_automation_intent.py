from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from app.automation_history import AutomationHistory
from app.computer_automation import AutomationResult, ComputerAutomation


@dataclass(frozen=True)
class AutomationCommand:
    action: str
    args: dict[str, object] = field(default_factory=dict)
    requires_confirmation: bool = False
    confirmation_phrase: str | None = None
    description: str = ""


def parse_automation_command(command_text: str) -> AutomationCommand | None:
    original = command_text.strip()
    command = original.lower().strip()

    if not command:
        return None

    if command.startswith("open app "):
        app_name = original[len("open app ") :].strip()
        return AutomationCommand("open_application", {"app_name": app_name}, description=f"Open app {app_name}")

    if command.startswith("open application "):
        app_name = original[len("open application ") :].strip()
        return AutomationCommand("open_application", {"app_name": app_name}, description=f"Open app {app_name}")

    if command.startswith("open folder "):
        folder_path = original[len("open folder ") :].strip()
        return AutomationCommand("open_folder", {"folder_path": folder_path}, description=f"Open folder {folder_path}")

    if command.startswith("open ") and not command.startswith("open website "):
        value = original[len("open ") :].strip()

        if value.startswith("http://") or value.startswith("https://"):
            return AutomationCommand("launch_website", {"url": value}, description=f"Launch website {value}")

        return AutomationCommand("open_application", {"app_name": value}, description=f"Open app {value}")

    if command.startswith("close app "):
        app_name = original[len("close app ") :].strip()
        return AutomationCommand(
            "close_application",
            {"app_name": app_name},
            requires_confirmation=True,
            confirmation_phrase=f"CLOSE {app_name}",
            description=f"Close app {app_name}",
        )

    if command.startswith("close application "):
        app_name = original[len("close application ") :].strip()
        return AutomationCommand(
            "close_application",
            {"app_name": app_name},
            requires_confirmation=True,
            confirmation_phrase=f"CLOSE {app_name}",
            description=f"Close app {app_name}",
        )

    if command.startswith("close "):
        app_name = original[len("close ") :].strip()
        return AutomationCommand(
            "close_application",
            {"app_name": app_name},
            requires_confirmation=True,
            confirmation_phrase=f"CLOSE {app_name}",
            description=f"Close app {app_name}",
        )

    if command.startswith("launch "):
        url = original[len("launch ") :].strip()
        return AutomationCommand("launch_website", {"url": url}, description=f"Launch website {url}")

    if command.startswith("open website "):
        url = original[len("open website ") :].strip()
        return AutomationCommand("launch_website", {"url": url}, description=f"Launch website {url}")

    if command.startswith("create folder "):
        folder_path = original[len("create folder ") :].strip()
        return AutomationCommand("create_folder", {"folder_path": folder_path}, description=f"Create folder {folder_path}")

    desktop_folder_match = re.match(
        r"create (?:a )?folder on desktop called (.+)",
        original,
        re.IGNORECASE,
    )
    if desktop_folder_match:
        folder_name = desktop_folder_match.group(1).strip()
        folder_path = str(Path.home() / "Desktop" / folder_name)
        return AutomationCommand("create_folder", {"folder_path": folder_path}, description=f"Create desktop folder {folder_name}")

    if command.startswith("reveal "):
        target_path = original[len("reveal ") :].strip()
        return AutomationCommand("reveal_in_finder", {"target_path": target_path}, description=f"Reveal {target_path}")

    if command.startswith("show in finder "):
        target_path = original[len("show in finder ") :].strip()
        return AutomationCommand("reveal_in_finder", {"target_path": target_path}, description=f"Reveal {target_path}")

    volume_match = re.search(r"(?:set )?volume (?:to )?(\d{1,3})", command)
    if volume_match:
        volume = int(volume_match.group(1))
        return AutomationCommand("set_system_volume", {"percent": volume}, description=f"Set volume to {volume}%")

    if command in {"get volume", "current volume", "show volume", "volume status"}:
        return AutomationCommand("get_system_volume", description="Get current system volume")

    if command in {"mute", "mute volume", "mute system volume"}:
        return AutomationCommand("mute_system_volume", description="Mute system volume")

    if command in {"unmute", "unmute volume", "unmute system volume"}:
        return AutomationCommand("unmute_system_volume", description="Unmute system volume")

    if command.startswith("change wallpaper "):
        image_path = original[len("change wallpaper ") :].strip()
        return AutomationCommand("change_wallpaper", {"image_path": image_path}, description=f"Change wallpaper to {image_path}")

    if command.startswith("set wallpaper "):
        image_path = original[len("set wallpaper ") :].strip()
        return AutomationCommand("change_wallpaper", {"image_path": image_path}, description=f"Change wallpaper to {image_path}")

    if command.startswith("organize downloads"):
        real_move = "move" in command or "actual" in command or "really" in command

        if real_move:
            return AutomationCommand(
                "organize_downloads_by_type",
                {"dry_run": False},
                requires_confirmation=True,
                confirmation_phrase="ORGANIZE",
                description="Organize Downloads folder",
            )

        return AutomationCommand(
            "organize_downloads_by_type",
            {"dry_run": True},
            description="Preview Downloads organization",
        )

    if command.startswith("organize "):
        folder_path = original[len("organize ") :].strip()
        dry_run = "dry run" in command or "preview" in command

        folder_path = (
            folder_path.replace("dry run", "")
            .replace("Dry Run", "")
            .replace("preview", "")
            .replace("Preview", "")
            .strip()
        )

        if dry_run:
            return AutomationCommand(
                "organize_folder_by_type",
                {"folder_path": folder_path, "dry_run": True},
                description=f"Preview folder organization for {folder_path}",
            )

        return AutomationCommand(
            "organize_folder_by_type",
            {"folder_path": folder_path, "dry_run": False},
            requires_confirmation=True,
            confirmation_phrase="ORGANIZE",
            description=f"Organize folder {folder_path}",
        )

    if command == "empty trash":
        return AutomationCommand(
            "empty_trash",
            {"confirm_phrase": "EMPTY TRASH"},
            requires_confirmation=True,
            confirmation_phrase="EMPTY TRASH",
            description="Empty Trash",
        )

    if command.startswith("run approved script "):
        script_path = original[len("run approved script ") :].strip()
        return AutomationCommand(
            "execute_approved_script",
            {"script_path": script_path},
            requires_confirmation=True,
            confirmation_phrase="RUN SCRIPT",
            description=f"Run approved script {script_path}",
        )

    if command in {"battery", "battery status", "show battery"}:
        return AutomationCommand("get_battery_status", description="Get battery status")

    if command in {"sleep display", "turn off display"}:
        return AutomationCommand(
            "sleep_display",
            requires_confirmation=True,
            confirmation_phrase="SLEEP DISPLAY",
            description="Sleep display",
        )

    return None


def execute_automation_command(
    automation: ComputerAutomation,
    command: AutomationCommand,
    history: AutomationHistory | None = None,
    user_command: str | None = None,
    confirmation: str | None = None,
) -> AutomationResult:
    if command.requires_confirmation and confirmation != command.confirmation_phrase:
        result = AutomationResult(
            success=False,
            action=command.action,
            message=f'Safety check failed. Type exactly "{command.confirmation_phrase}" to confirm.',
            details={"required_confirmation": command.confirmation_phrase},
        )

        if history is not None:
            history.record(result, user_command=user_command)

        return result

    action_method = getattr(automation, command.action, None)

    if action_method is None:
        result = AutomationResult(
            success=False,
            action=command.action,
            message=f"Unknown automation action: {command.action}",
        )
    else:
        result = action_method(**command.args)

    if history is not None:
        history.record(result, user_command=user_command)

    return result
