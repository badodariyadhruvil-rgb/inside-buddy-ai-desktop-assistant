from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
import json
import re
from typing import Dict, Iterable, List, Sequence, Tuple


class IntentName(str, Enum):
    """All high-level jobs the Inside Buddy brain can recognize."""

    ASK_DOCUMENTS = "ask_documents"
    SUMMARIZE_DOCUMENTS = "summarize_documents"
    SEARCH_FILES = "search_files"
    ORGANIZE_FILES = "organize_files"
    CREATE_DOCUMENT = "create_document"
    EDIT_DOCUMENT = "edit_document"
    MANAGE_IMAGES = "manage_images"
    AUTOMATE_COMPUTER = "automate_computer"
    VOICE_COMMAND = "voice_command"
    MEMORY_ADD = "memory_add"
    MEMORY_SEARCH = "memory_search"
    SYSTEM_HEALTH = "system_health"
    HELP = "help"
    UNKNOWN = "unknown"


class SafetyLevel(str, Enum):
    """Safety category for a decision before any action is executed."""

    READ_ONLY = "read_only"
    SAFE = "safe"
    NEEDS_CONFIRMATION = "needs_confirmation"
    HIGH_RISK = "high_risk"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class BrainDecision:
    """
    Final output of the brain router.

    The brain does not execute risky work. It only decides what the user likely wants
    and tells the next layer how safely it should be handled.
    """

    original_text: str
    normalized_text: str
    intent: IntentName
    confidence: float
    safety_level: SafetyLevel
    needs_confirmation: bool
    action: str
    reason: str
    extracted_paths: Tuple[str, ...] = field(default_factory=tuple)
    extracted_keywords: Tuple[str, ...] = field(default_factory=tuple)
    warnings: Tuple[str, ...] = field(default_factory=tuple)
    suggested_next_step: str = ""

    def to_dict(self) -> Dict[str, object]:
        data = asdict(self)
        data["intent"] = self.intent.value
        data["safety_level"] = self.safety_level.value
        return data

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)

    def pretty(self) -> str:
        paths = ", ".join(self.extracted_paths) if self.extracted_paths else "None"
        keywords = ", ".join(self.extracted_keywords) if self.extracted_keywords else "None"
        warnings = "\n".join(f"- {warning}" for warning in self.warnings) if self.warnings else "None"

        return (
            "# Inside Buddy Brain Decision\n\n"
            f"Intent: `{self.intent.value}`\n"
            f"Confidence: `{self.confidence:.2f}`\n"
            f"Safety: `{self.safety_level.value}`\n"
            f"Needs confirmation: `{self.needs_confirmation}`\n\n"
            f"Action: {self.action}\n\n"
            f"Reason: {self.reason}\n\n"
            f"Extracted paths: {paths}\n"
            f"Extracted keywords: {keywords}\n\n"
            f"Warnings:\n{warnings}\n\n"
            f"Suggested next step: {self.suggested_next_step}"
        )


@dataclass(frozen=True)
class IntentRule:
    intent: IntentName
    keywords: Tuple[str, ...]
    action: str
    reason: str
    safety_level: SafetyLevel


STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "can",
    "could",
    "do",
    "for",
    "from",
    "give",
    "help",
    "how",
    "i",
    "in",
    "inside",
    "is",
    "it",
    "me",
    "my",
    "of",
    "on",
    "or",
    "please",
    "show",
    "the",
    "this",
    "to",
    "using",
    "want",
    "what",
    "where",
    "with",
    "you",
}

DESTRUCTIVE_WORDS = {
    "delete",
    "remove",
    "erase",
    "trash",
    "empty trash",
    "wipe",
    "reset",
    "overwrite",
    "replace all",
    "permanently",
    "destroy",
    "discard",
}

READ_ONLY_WORDS = {
    "search",
    "find",
    "locate",
    "read",
    "summarize",
    "explain",
    "answer",
    "compare",
    "preview",
    "list",
}

PATH_PATTERN = re.compile(
    r"""
    (?:
        ["'](?P<quoted>[^"']+)["']
        |
        (?P<path>
            (?:~|/|\./|\.\./)[^\s]+
            |
            [\w .\-]+?\.(?:pdf|docx|xlsx|pptx|txt|md|csv|json|py|jpg|jpeg|png|webp)
        )
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


class AssistantBrain:
    """
    Deterministic first brain layer for Inside Buddy.

    This is intentionally rule-based for Super Phase 1:
    - It works offline.
    - It is easy to test.
    - It is safe because it only routes requests.
    - Later super phases can add an LLM router on top of this.
    """

    def __init__(self) -> None:
        self.rules: Tuple[IntentRule, ...] = (
            IntentRule(
                intent=IntentName.ASK_DOCUMENTS,
                keywords=(
                    "ask",
                    "document",
                    "pdf",
                    "ask document",
                    "answer from document",
                    "question from document",
                    "knowledge base",
                    "rag",
                    "pdf question",
                    "what does",
                    "according to",
                    "from my notes",
                    "from my pdf",
                ),
                action="Route to local document question-answering / RAG engine.",
                reason="The command asks for an answer based on local documents or knowledge base content.",
                safety_level=SafetyLevel.READ_ONLY,
            ),
            IntentRule(
                intent=IntentName.SUMMARIZE_DOCUMENTS,
                keywords=(
                    "summarize this file",
                    "summarize file",
                    "summarize",
                    "summary",
                    "make notes",
                    "short notes",
                    "explain document",
                    "explain pdf",
                    "compare documents",
                    "compare pdf",
                ),
                action="Route to document summarization or comparison engine.",
                reason="The command asks to condense, explain, or compare document content.",
                safety_level=SafetyLevel.READ_ONLY,
            ),
            IntentRule(
                intent=IntentName.SEARCH_FILES,
                keywords=(
                    "find file",
                    "search file",
                    "locate file",
                    "where is",
                    "show files",
                    "list files",
                    "file named",
                    "folder contains",
                ),
                action="Route to safe file search.",
                reason="The command is about finding or listing files/folders.",
                safety_level=SafetyLevel.READ_ONLY,
            ),
            IntentRule(
                intent=IntentName.ORGANIZE_FILES,
                keywords=(
                    "organize folder",
                    "sort folder",
                    "clean folder",
                    "arrange files",
                    "move files by type",
                    "copy files",
                    "rename file",
                    "move file",
                    "create folder",
                ),
                action="Route to file management engine with preview/confirmation when needed.",
                reason="The command wants file organization or file movement.",
                safety_level=SafetyLevel.NEEDS_CONFIRMATION,
            ),
            IntentRule(
                intent=IntentName.CREATE_DOCUMENT,
                keywords=(
                    "create",
                    "report",
                    "word report",
                    "create pdf",
                    "create word",
                    "create docx",
                    "create excel",
                    "create xlsx",
                    "create powerpoint",
                    "create ppt",
                    "create pptx",
                    "make report",
                    "generate report",
                    "write document",
                    "make csv",
                    "make markdown",
                ),
                action="Route to document creation engine.",
                reason="The command asks Inside Buddy to create a new document.",
                safety_level=SafetyLevel.SAFE,
            ),
            IntentRule(
                intent=IntentName.EDIT_DOCUMENT,
                keywords=(
                    "edit document",
                    "modify document",
                    "update document",
                    "replace text",
                    "append text",
                    "merge pdf",
                    "split pdf",
                    "edit excel",
                    "update cell",
                    "add slide",
                ),
                action="Route to document editing engine with backup first.",
                reason="The command asks to change an existing document.",
                safety_level=SafetyLevel.NEEDS_CONFIRMATION,
            ),
            IntentRule(
                intent=IntentName.MANAGE_IMAGES,
                keywords=(
                    "duplicate image",
                    "duplicate photo",
                    "near duplicate",
                    "image cleanup",
                    "photo cleanup",
                    "best image",
                    "compare image",
                    "organize photos",
                    "ocr image",
                    "read text from image",
                ),
                action="Route to image management engine.",
                reason="The command is about images, photos, duplicates, quality comparison, or OCR.",
                safety_level=SafetyLevel.NEEDS_CONFIRMATION,
            ),
            IntentRule(
                intent=IntentName.AUTOMATE_COMPUTER,
                keywords=(
                    "open app",
                    "close app",
                    "launch website",
                    "open website",
                    "set volume",
                    "change wallpaper",
                    "brightness",
                    "desktop",
                    "finder",
                    "run script",
                    "empty trash",
                ),
                action="Route to computer automation engine with safety checks.",
                reason="The command wants Inside Buddy to control the computer or run an automation.",
                safety_level=SafetyLevel.NEEDS_CONFIRMATION,
            ),
            IntentRule(
                intent=IntentName.VOICE_COMMAND,
                keywords=(
                    "voice",
                    "speak",
                    "listen",
                    "microphone",
                    "speech to text",
                    "text to speech",
                    "talk to inside buddy",
                ),
                action="Route to voice assistant layer.",
                reason="The command mentions voice input or voice output.",
                safety_level=SafetyLevel.SAFE,
            ),
            IntentRule(
                intent=IntentName.MEMORY_ADD,
                keywords=(
                    "remember that",
                    "save this",
                    "note that",
                    "store this",
                    "my preference",
                    "favorite folder",
                    "frequent command",
                    "ongoing task",
                ),
                action="Route to memory save engine.",
                reason="The command asks Inside Buddy to remember something for future use.",
                safety_level=SafetyLevel.SAFE,
            ),
            IntentRule(
                intent=IntentName.MEMORY_SEARCH,
                keywords=(
                    "what do you remember",
                    "search memory",
                    "show memory",
                    "my recent files",
                    "my favorite projects",
                    "my preferences",
                    "ongoing tasks",
                ),
                action="Route to memory search engine.",
                reason="The command asks to retrieve stored memory.",
                safety_level=SafetyLevel.READ_ONLY,
            ),
            IntentRule(
                intent=IntentName.SYSTEM_HEALTH,
                keywords=(
                    "health check",
                    "system status",
                    "diagnostic",
                    "diagnostics",
                    "backup",
                    "restore",
                    "pytest",
                    "run tests",
                    "check project",
                ),
                action="Route to system health, backup, restore, or testing tools.",
                reason="The command is about project status, safety, tests, backup, or restore.",
                safety_level=SafetyLevel.READ_ONLY,
            ),
            IntentRule(
                intent=IntentName.HELP,
                keywords=(
                    "help",
                    "what can you do",
                    "menu",
                    "commands",
                    "inside buddy features",
                    "how to use",
                ),
                action="Show Inside Buddy help and available command examples.",
                reason="The command asks for help or available features.",
                safety_level=SafetyLevel.READ_ONLY,
            ),
        )

    def decide(self, text: str) -> BrainDecision:
        original_text = text or ""
        normalized_text = self._normalize(original_text)

        if not normalized_text:
            return self._unknown_decision(
                original_text=original_text,
                normalized_text=normalized_text,
                reason="The command is empty.",
                warning="Please type a command like: ask my PDFs about robotics, find files, or run health check.",
            )

        paths = self._extract_paths(original_text)
        keywords = self._extract_keywords(normalized_text, paths)
        destructive = self._contains_any(normalized_text, DESTRUCTIVE_WORDS)

        best_rule, score = self._best_rule(normalized_text)

        if best_rule is None or score <= 0:
            return self._unknown_decision(
                original_text=original_text,
                normalized_text=normalized_text,
                reason="No known Inside Buddy capability clearly matched this command.",
                extracted_paths=paths,
                extracted_keywords=keywords,
            )

        confidence = self._score_to_confidence(score=score, keyword_count=len(best_rule.keywords))
        safety_level = best_rule.safety_level
        warnings: List[str] = []

        if destructive:
            safety_level = SafetyLevel.HIGH_RISK
            warnings.append(
                "This command contains destructive words. Inside Buddy must ask for exact confirmation before executing it."
            )

        if "run script" in normalized_text or "execute script" in normalized_text:
            safety_level = SafetyLevel.HIGH_RISK
            warnings.append(
                "Running scripts can be risky. Only approved scripts should be executed."
            )

        needs_confirmation = safety_level in {
            SafetyLevel.NEEDS_CONFIRMATION,
            SafetyLevel.HIGH_RISK,
        }

        suggested_next_step = self._suggest_next_step(
            intent=best_rule.intent,
            safety_level=safety_level,
            paths=paths,
        )

        return BrainDecision(
            original_text=original_text,
            normalized_text=normalized_text,
            intent=best_rule.intent,
            confidence=confidence,
            safety_level=safety_level,
            needs_confirmation=needs_confirmation,
            action=best_rule.action,
            reason=best_rule.reason,
            extracted_paths=paths,
            extracted_keywords=keywords,
            warnings=tuple(warnings),
            suggested_next_step=suggested_next_step,
        )

    def available_intents(self) -> Tuple[str, ...]:
        return tuple(rule.intent.value for rule in self.rules)

    def examples(self) -> Tuple[str, ...]:
        return (
            "Ask my robotics PDFs what DH parameters mean.",
            "Summarize this file: ~/Documents/lecture.pdf",
            "Find files named internship CV in Downloads.",
            "Organize my Downloads folder by file type.",
            "Create a Word report about my project progress.",
            "Replace text in this DOCX file after creating a backup.",
            "Find duplicate images in my Pictures folder.",
            "Open Safari and launch google.com.",
            "Remember that my project folder is ~/inside-buddy.",
            "Run system health check.",
        )

    def _best_rule(self, normalized_text: str) -> Tuple[IntentRule | None, int]:
        best_rule: IntentRule | None = None
        best_score = 0

        for rule in self.rules:
            score = self._rule_score(normalized_text, rule.keywords)
            if score > best_score:
                best_rule = rule
                best_score = score

        return best_rule, best_score

    def _rule_score(self, normalized_text: str, rule_keywords: Sequence[str]) -> int:
        score = 0

        for keyword in rule_keywords:
            normalized_keyword = self._normalize(keyword)
            if normalized_keyword in normalized_text:
                # Multi-word phrases are stronger than single words.
                score += 3 if " " in normalized_keyword else 1

        # Small bonus for useful action verbs.
        if self._contains_any(normalized_text, READ_ONLY_WORDS):
            score += 1

        return score

    def _score_to_confidence(self, score: int, keyword_count: int) -> float:
        # A practical deterministic confidence, not a machine-learning probability.
        denominator = max(6, min(12, keyword_count * 2))
        confidence = min(0.98, score / denominator)
        return round(max(0.15, confidence), 2)

    def _normalize(self, text: str) -> str:
        text = text.lower().strip()
        text = re.sub(r"\s+", " ", text)
        return text

    def _extract_paths(self, text: str) -> Tuple[str, ...]:
        results: List[str] = []

        for match in PATH_PATTERN.finditer(text):
            value = match.group("quoted") or match.group("path")
            if value:
                cleaned = value.strip().rstrip(".,;:")
                if cleaned and cleaned not in results:
                    results.append(cleaned)

        return tuple(results)

    def _extract_keywords(self, normalized_text: str, paths: Iterable[str]) -> Tuple[str, ...]:
        text_without_paths = normalized_text

        for path in paths:
            text_without_paths = text_without_paths.replace(path.lower(), " ")

        words = re.findall(r"[a-zA-Z0-9_+-]+", text_without_paths)
        keywords: List[str] = []

        for word in words:
            if len(word) <= 2:
                continue
            if word in STOPWORDS:
                continue
            if word not in keywords:
                keywords.append(word)

        return tuple(keywords[:10])

    def _contains_any(self, normalized_text: str, words: Iterable[str]) -> bool:
        return any(word in normalized_text for word in words)

    def _unknown_decision(
        self,
        original_text: str,
        normalized_text: str,
        reason: str,
        warning: str | None = None,
        extracted_paths: Tuple[str, ...] = (),
        extracted_keywords: Tuple[str, ...] = (),
    ) -> BrainDecision:
        warnings = (warning,) if warning else ()
        return BrainDecision(
            original_text=original_text,
            normalized_text=normalized_text,
            intent=IntentName.UNKNOWN,
            confidence=0.0,
            safety_level=SafetyLevel.UNSUPPORTED,
            needs_confirmation=False,
            action="Ask the user to rephrase or choose a supported Inside Buddy capability.",
            reason=reason,
            extracted_paths=extracted_paths,
            extracted_keywords=extracted_keywords,
            warnings=warnings,
            suggested_next_step=(
                "Try: ask documents, summarize PDF, find files, create document, edit document, "
                "manage images, automate computer, use memory, or run health check."
            ),
        )

    def _suggest_next_step(
        self,
        intent: IntentName,
        safety_level: SafetyLevel,
        paths: Tuple[str, ...],
    ) -> str:
        if safety_level == SafetyLevel.HIGH_RISK:
            return "Show a dry-run preview first, then require exact user confirmation before execution."

        if safety_level == SafetyLevel.NEEDS_CONFIRMATION:
            return "Prepare a safe preview or backup plan before changing anything."

        if intent in {IntentName.ASK_DOCUMENTS, IntentName.SUMMARIZE_DOCUMENTS} and not paths:
            return "Ask which folder or document should be used, unless the knowledge base is already selected."

        if intent == IntentName.CREATE_DOCUMENT:
            return "Ask for output format and save location if they are missing."

        if intent == IntentName.SYSTEM_HEALTH:
            return "Run the existing health check or pytest command and report PASS/WARN/FAIL."

        return "Route to the matching Inside Buddy module."


def decide_command(text: str) -> BrainDecision:
    """Convenience function for scripts and future UI integration."""

    return AssistantBrain().decide(text)


def main() -> None:
    brain = AssistantBrain()
    print("Inside Buddy Super Phase 1 Brain")
    print("Type a command. Type 'exit' to stop.\n")

    while True:
        command = input("inside-buddy> ").strip()
        if command.lower() in {"exit", "quit", "q"}:
            print("Goodbye.")
            break

        decision = brain.decide(command)
        print()
        print(decision.pretty())
        print()


if __name__ == "__main__":
    main()
