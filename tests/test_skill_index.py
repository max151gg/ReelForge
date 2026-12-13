"""Validate the checked-in operator library without a Codex session or API keys."""
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "skills"
INDEX = ROOT / "SKILLS.md"
SKILLS = sorted(LIBRARY.glob("*/SKILL.md"))
RESOURCE = re.compile(
    r"(?<![\w/-])((?:skills|scripts|assets|references|engine|studio_director|tests)/"
    r"[\w./-]+\.(?:py|ps1|mjs|json|md|html|tsx))\b"
)


def test_operator_index_covers_all_skills_once():
    folders = {p.name for p in LIBRARY.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))}
    assert len(folders) >= 104
    assert {p.parent.name for p in SKILLS} == folders
    indexed = re.findall(r"\[([\w-]+)\]\(skills/([\w-]+)/SKILL.md\)", INDEX.read_text("utf8"))
    assert sorted(indexed) == [(name, name) for name in sorted(folders)]


def test_skill_contracts_and_support_files():
    for path in SKILLS:
        text = path.read_text("utf8")
        front, marker, body = text.partition("\n---\n")
        assert marker and front.startswith("---\n"), path
        fields = dict(line.split(": ", 1) for line in front.splitlines()[1:])
        assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", fields["name"]), path
        assert fields["name"] == path.parent.name, path
        description = fields["description"].strip('"').strip()
        assert 20 <= len(description) <= 1024, path
        assert all(f"\n{i}. " in body for i in range(1, 4)), path
        assert "**Example**" in body or "powershell" in body, path
        for ref in RESOURCE.findall(body):
            base = path.parent if ref.startswith(("assets/", "scripts/", "references/")) else ROOT
            resource = (base / ref).resolve()
            assert resource.is_relative_to(base) and resource.is_file(), (path, ref)
            if resource.suffix == ".json":
                assert json.loads(resource.read_text("utf8")), resource
