"""Validate the single-file prune-agent-context package against agentskills.io."""

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO_ROOT / "skills" / "prune-agent-context"
SKILL_MD = SKILL_DIR / "SKILL.md"


def parse_frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise AssertionError("SKILL.md must start with '---'")
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise AssertionError("SKILL.md frontmatter is missing closing '---'")

    fm = {}
    current_map = None
    for raw in lines[1:end_idx]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith("  ") and current_map is not None:
            k, sep, v = raw.strip().partition(":")
            if not sep:
                raise AssertionError(f"Invalid nested frontmatter line: {raw!r}")
            val = v.strip()
            if (val.startswith('"') and val.endswith('"')) or (
                val.startswith("'") and val.endswith("'")
            ):
                val = val[1:-1]
            fm[current_map][k.strip()] = val
            continue
        current_map = None
        k, sep, v = raw.partition(":")
        if not sep:
            raise AssertionError(f"Invalid frontmatter line: {raw!r}")
        key = k.strip()
        val = v.strip()
        if not val:
            fm[key] = {}
            current_map = key
        else:
            if (val.startswith('"') and val.endswith('"')) or (
                val.startswith("'") and val.endswith("'")
            ):
                val = val[1:-1]
            fm[key] = val

    body = "\n".join(lines[end_idx + 1 :])
    return fm, body


class SkillSpecTests(unittest.TestCase):
    def test_single_file_skill_bundle_only(self):
        files = sorted(
            p.relative_to(SKILL_DIR).as_posix()
            for p in SKILL_DIR.rglob("*")
            if p.is_file()
        )
        self.assertEqual(files, ["SKILL.md"])

    def test_frontmatter_conforms_to_agentskills_spec(self):
        self.assertTrue(SKILL_MD.is_file(), f"Missing {SKILL_MD}")
        fm, body = parse_frontmatter(SKILL_MD.read_text(encoding="utf-8"))

        name = fm.get("name")
        self.assertIsInstance(name, str)
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(name), 64)
        self.assertEqual(name, SKILL_DIR.name)
        self.assertNotIn("anthropic", name)
        self.assertNotIn("claude", name)

        desc = fm.get("description")
        self.assertIsInstance(desc, str)
        self.assertTrue(desc.strip())
        self.assertLessEqual(len(desc), 1024)
        self.assertNotRegex(desc, r"[<>]")

        self.assertEqual(fm.get("license"), "MIT")

        if "compatibility" in fm:
            self.assertIsInstance(fm["compatibility"], str)
            self.assertLessEqual(len(fm["compatibility"]), 500)

        if "metadata" in fm:
            self.assertIsInstance(fm["metadata"], dict)
            for k, v in fm["metadata"].items():
                self.assertIsInstance(k, str)
                self.assertIsInstance(v, str)

        self.assertLess(len(body.splitlines()), 500)

    def test_relative_markdown_links_resolve(self):
        md_files = [REPO_ROOT / "README.md", SKILL_MD]
        link_re = re.compile(r"\]\(([^)#\s]+)\)")
        for md in md_files:
            text = md.read_text(encoding="utf-8")
            in_fence = False
            for line in text.splitlines():
                if line.lstrip().startswith("```"):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                for target in link_re.findall(line):
                    if target.startswith(("http://", "https://", "mailto:")):
                        continue
                    resolved = (md.parent / target).resolve()
                    self.assertTrue(
                        resolved.exists(),
                        f"Broken relative link in {md}: {target} -> {resolved}",
                    )

    def test_no_private_leaks(self):
        leak_re = re.compile(
            r"\b(?:gon|killua|2v4gb|retailcrm|relos|cleo|ajax|ajaneesh|"
            r"minimax|opus|sonnet|haiku|qwen|ergo)\b|t3-",
            re.IGNORECASE,
        )
        self_path = Path(__file__).resolve()
        for path in REPO_ROOT.rglob("*"):
            if not path.is_file() or path.resolve() == self_path:
                continue
            if "__pycache__" in path.parts or ".git" in path.parts:
                continue
            content = path.read_text(encoding="utf-8", errors="replace")
            m = leak_re.search(content)
            if m is not None:
                self.fail(
                    f"Private/internal term {m.group(0)!r} found in {path.relative_to(REPO_ROOT)}"
                )


if __name__ == "__main__":
    unittest.main()
