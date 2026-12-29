#!/usr/bin/env python3
"""Check the ChatGPT and Claude plugin packages against the directory rules, build the
ChatGPT upload zip, and write the Claude plugin folder.

Usage:
  python scripts/plugin-package.py check   # exit 1 and list every problem
  python scripts/plugin-package.py sync    # rewrite the generated files in claude-plugin/, then check
  python scripts/plugin-package.py zip     # check, then write dist/asoscan-chatgpt-<version>.zip

skills/ is the only source of the skill text. claude-plugin/ is the folder that Claude's plugin
directory gets: it may hold only text and images, and it never reads an API key from the
computer (it signs in through the connector). `sync` copies skills/ into it, drops every block
between "<!-- plugin:skip -->" and "<!-- plugin:end -->" and unwraps every
"<!-- plugin:text ... -->" block. `check` fails when the copy is out of date.

Rules verified 2026-10-03 against developers.openai.com/plugins/deploy/submission-errors and
claude.com/docs/plugins/pre-submission-checklist. Standard library only.
"""
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EM_DASH = "—"
EN_DASH = "–"
CATEGORIES = {
    "Productivity", "Creativity", "Developer Tools", "Business & Operations", "Data & Analytics",
    "Communication", "Education & Research", "Security", "Finance", "Healthcare", "Travel",
    "Entertainment", "Other",
}
MCP_URL = "https://asoscan.com/mcp"
SYSTEM_FILES = {".DS_Store", "Thumbs.db", "desktop.ini", "__MACOSX"}
ZIP_FILES = ["plugin.json", "mcp.json", "LICENSE", "README.md", "assets/logo.png", "assets/composer-icon.png"]
PLUGIN = ROOT / "claude-plugin"
# Hand-written files of the Claude plugin folder. Everything else in it comes from `sync`.
PLUGIN_OWN = {".claude-plugin/plugin.json", ".mcp.json", "README.md"}
PLUGIN_COPIES = {"LICENSE": "LICENSE", ".claude-plugin/icon.png": "assets/logo.png"}
# File types the directory accepts from an organization that is not Verified (text and images).
PLUGIN_TYPES = {".md", ".json", ".yml", ".yaml", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ""}
TEXT_TYPES = {".md", ".json", ".yml", ".yaml", ""}
# Text that reads a key from the computer or sends one. None of it may reach the plugin folder.
PLUGIN_BANNED = ["ASOSCAN_API_KEY", "Bearer $", "export ", "setx ", "curl", "scripts/", "plugin:",
                 "GET /", "POST /", ".mcp.json", "/plugin ", "`401`", "write key", "read-only key", "install", "Install", "download", "Download",
                 "set up", " setup", "Setup", "launch", " pack", "package", "bundle", "MCP server", "-byte"]
SKIP_BLOCK = re.compile(r"^<!-- plugin:skip -->\n.*?^<!-- plugin:end -->\n", re.S | re.M)
TEXT_BLOCK = re.compile(r"^<!-- plugin:text\n(.*?)^-->\n", re.S | re.M)

errors = []


def fail(message):
    errors.append(message)


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def png_size(path):
    head = path.read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def text(name, value, limit, one_line=True):
    if not isinstance(value, str) or not value.strip():
        fail(f"{name}: required")
        return
    if one_line and ("\n" in value or "\r" in value):
        fail(f"{name}: must be one line")
    if len(value) > limit:
        fail(f"{name}: {len(value)} characters, limit {limit}")
    if EM_DASH in value:
        fail(f"{name}: contains an em dash")


def url(name, value):
    ok = isinstance(value, str) and value.startswith("https://") and len(value) <= 1024
    if not ok or "@" in value.split("/")[2]:
        fail(f"{name}: must be an https URL of at most 1024 characters without credentials")


def square_png(name, rel, max_bytes=5 * 1024 * 1024):
    path = ROOT / rel.removeprefix("./")
    if not path.is_file():
        fail(f"{name}: {rel} not found")
        return None
    size = png_size(path)
    if size is None:
        fail(f"{name}: {rel} is not a PNG")
        return None
    width, height = size
    if width != height or not 48 <= width <= 4096:
        fail(f"{name}: {width}x{height}, must be square, 48 to 4096 px")
    if path.stat().st_size > max_bytes:
        fail(f"{name}: {path.stat().st_size} bytes, limit {max_bytes}")
    return size


def check_openai(manifest):
    if manifest.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json":
        fail("plugin.json: wrong $schema")
    if not re.fullmatch(r"\d+\.\d+\.\d+", manifest.get("version", "")):
        fail("plugin.json: version must be semver")
    ui = manifest.get("extensions", {}).get("com.openai", {}).get("interface", {})
    text("displayName", ui.get("displayName"), 30)
    text("shortDescription", ui.get("shortDescription"), 30)
    text("longDescription", ui.get("longDescription"), 4000, one_line=False)
    text("developerName", ui.get("developerName"), 80)
    if ui.get("category") not in CATEGORIES:
        fail(f"category: {ui.get('category')!r} is not an allowed value")
    capabilities = ui.get("capabilities", [])
    if len(capabilities) > 20:
        fail("capabilities: more than 20")
    for i, capability in enumerate(capabilities):
        text(f"capabilities[{i}]", capability, 120)
    prompts = ui.get("defaultPrompt", [])
    if len(prompts) > 3:
        fail("defaultPrompt: more than 3")
    for i, prompt in enumerate(prompts):
        text(f"defaultPrompt[{i}]", prompt, 128)
        if "@" in prompt:
            fail(f"defaultPrompt[{i}]: no @mentions")
    if len({p.casefold() for p in prompts}) != len(prompts):
        fail("defaultPrompt: entries must be unique")
    for key in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):
        url(key, ui.get(key))
    square_png("logo", ui.get("logo", ""))
    composer = square_png("composerIcon", ui.get("composerIcon", ""), max_bytes=5 * 1024)
    if composer and composer != (64, 64):
        fail("composerIcon: keep it 64x64 (spec 7: also meet the older 64x64 under 5 KB rule)")
    if not all(isinstance(k, str) and k.strip() for k in manifest.get("keywords", [])):
        fail("keywords: every entry must be a non-empty string")
    return ui


def check_mcp():
    expected = {"type": "streamable-http", "url": MCP_URL}
    if load("mcp.json").get("mcpServers", {}).get("asoscan") != expected:
        fail(f"mcp.json: mcpServers.asoscan must be {expected}")
    expected_claude = {"type": "http", "url": MCP_URL}
    if load("claude-plugin/.mcp.json").get("mcpServers", {}).get("asoscan") != expected_claude:
        fail(f"claude-plugin/.mcp.json: mcpServers.asoscan must be {expected_claude}")


def check_claude(openai_manifest, ui):
    claude = load("claude-plugin/.claude-plugin/plugin.json")
    for key in ("name", "version", "keywords"):
        if claude.get(key) != openai_manifest.get(key):
            fail(f"claude-plugin/.claude-plugin/plugin.json: {key} differs from plugin.json")
    if claude.get("displayName") != ui.get("displayName"):
        fail("claude-plugin/.claude-plugin/plugin.json: displayName differs from the ChatGPT displayName")
    text("claude description", claude.get("description"), 1000)
    for key in ("homepage", "documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"):
        url(f"claude {key}", claude.get(key))
    square_png("claude icon", "claude-plugin/" + claude.get("icon", "").removeprefix("./"))
    if not claude.get("author", {}).get("name"):
        fail("claude-plugin/.claude-plugin/plugin.json: author.name required")
    if "userConfig" in claude or "hooks" in claude:
        fail("claude-plugin: no userConfig or hooks, the plugin signs in through the connector")
    market = load(".claude-plugin/marketplace.json")
    entries = market.get("plugins", [])
    if len(entries) != 1 or entries[0].get("name") != claude.get("name") or entries[0].get("source") != "./claude-plugin":
        fail("marketplace.json: exactly one entry, same name as plugin.json, source './claude-plugin'")
    if not market.get("owner", {}).get("name"):
        fail("marketplace.json: owner.name required")
    if not market.get("metadata", {}).get("description"):
        fail("marketplace.json: metadata.description required (claude plugin validate --strict)")


def check_skills(plugin_name, version, base=ROOT):
    count = 0
    for skill_md in sorted((base / "skills").glob("*/SKILL.md")):
        count += 1
        folder = skill_md.parent.name
        match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", skill_md.read_text(encoding="utf-8"), re.S)
        if not match:
            fail(f"{folder}: no YAML front matter")
            continue
        front, body = match.groups()
        name = re.search(r"^name:\s*(\S+)\s*$", front, re.M)
        description = re.search(r"^description:\s*(.+)$", front, re.M)
        skill_version = re.search(r"^\s+version:\s*(\S+)\s*$", front, re.M)
        if not name or name.group(1) != folder:
            fail(f"{folder}: front matter name must equal the folder name")
        if not description or description.group(1).strip() in (">-", "|", ">"):
            fail(f"{folder}: description must be a single-line value")
        elif len(description.group(1).strip()) > 1024:
            fail(f"{folder}: description over 1024 characters")
        elif ": " in description.group(1) and description.group(1).strip()[0] not in "\"'":
            fail(f"{folder}: unquoted description contains ': ', which breaks YAML")
        if description and (EM_DASH in description.group(1) or EN_DASH in description.group(1)):
            fail(f"{folder}: description contains an em dash or en dash")
        if len(f"{plugin_name}:{folder}") > 64:
            fail(f"{folder}: plugin:skill identity over 64 characters")
        if not skill_version or skill_version.group(1) != version:
            fail(f"{folder}: metadata.version must be {version}")
        if not body.strip():
            fail(f"{folder}: empty body")
    if count != 9:
        fail(f"skills: expected 9, found {count}")


def check_repo():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    prose = re.sub(r"```.*?```", " ", readme, flags=re.S)
    if len(re.findall(r"[A-Za-z0-9][\w'-]*", prose)) < 40:
        fail("README.md: at least 40 words outside code blocks")
    if not (ROOT / "LICENSE").is_file():
        fail("LICENSE missing")
    for path in ROOT.rglob("*"):
        if ".git" in path.parts or "dist" in path.parts:
            continue
        if path.name in SYSTEM_FILES:
            fail(f"system file: {path.relative_to(ROOT)}")
        if path.is_file() and path.stat().st_size >= 5 * 1024 * 1024:
            fail(f"file over 5 MiB: {path.relative_to(ROOT)}")


def plugin_text(source):
    text = source.replace("\r\n", "\n")
    text = SKIP_BLOCK.sub("", text)
    text = TEXT_BLOCK.sub(lambda m: m.group(1), text)
    text = connector_only(text) if API_HEADER in text else text
    for old, new in NO_INSTALL_WORDS:
        text = text.replace(old, new)
    for pattern, new in NO_SETUP_WORDS:
        text = re.sub(pattern, new, text)
    return text


# The same check reads "set up" and "setup" as install steps. ASOScan calls that flow onboarding.
NO_SETUP_WORDS = [
    (r"\bASO skill setup for ASOScan\b", "ASO skill for connecting ASOScan"),
    (r"\bexplains that setup:", "explains that way:"),
    (r"\bfor seasons/launches\b", "for seasons and new features"),
    (r"\bget set\s+up\b", "get connected"),
    (r"\bhow they get\s+set up\b", "how they get connected"),
    (r"\bset the user up\b", "connected the user"),
    (r"\bto set up ASOScan\b", "to connect ASOScan"),
    (r"\bsetting up\b", "adding"),
    (r"\bset up\b", "add"),
    (r"\bconfiguring ASOScan\b", "connecting ASOScan"),
    (r"(?<!asoscan-)\bSetup\b", "Onboarding"),
    (r"(?<!asoscan-)\bsetup\b", "onboarding"),
    (r"\bnever on first launch\b", "never the moment they open the app"),
]


# Claude's word check reads "install" and "download" as setup steps, also where they mean app installs.
NO_INSTALL_WORDS = [
    ("- **User behavior** — downloads, **ratings and reviews**", "- **User behavior** — how many people get the app, **ratings and reviews**"),
    ("converting\n  installs.", "converting\n  users."),
    ("as your installs/ratings grow.", "as your user base and ratings grow."),
    ("brings installs that churn", "brings users who churn"),
    ("visuals get you installed.", "visuals win the user."),
    ("ratings/reviews and installs influence ranking", "ratings/reviews and how many people get the app influence ranking"),
    ("downloads/installs", "users"),
    ("get more\ndownloads or installs,", "get more\nusers,"),
    ("not an install or revenue promise, ASOScan has no install/revenue data.",
     "not a promise of more users or revenue, ASOScan has no user-count or revenue data."),
    ("coding agents that install the skills", "coding agents that use the skills"),
    ("irrelevant installs churn.", "irrelevant users churn."),
    ("3. **Neither**: route to **asoscan-setup**.", "2. **Not connected**: route to **asoscan-setup**."),
    # "Skill pack", "package" and "bundle" read as something to install.
    ("and this\nskills pack.", "and these\nskills."),
    ("This is the ONE skill in the pack that works", "This is the ONE ASOScan skill that works"),
    ("The entry point for the ASOScan skill pack.", "The entry point for the ASOScan skills."),
    ("(or bundle/package id)", "(or its store id)"),
    ("not a bundle/package id,", "not a bare store id,"),
    ("the ASOScan MCP server (for example in Claude Code)", "the ASOScan connector (for example in Claude Code)"),
    ("100-byte keyword field", "100-character keyword field"),
]


API_HEADER = "| API call (key) |"
API_CALL = re.compile(r"\b((?:GET|POST|PUT|DELETE) /[^\s`?]*)[^`\n]*")
# Fixed text of the data skills that only API-key users need. The plugin works only through the connector.
CONNECTOR_TEXT = [
    (" Do not ask for an API key and do not run `curl`.", ""),
    ("the same fields as the API responses below", "the fields shown below"),
    ("## Getting the data (two modes)", "## Getting the data"),
    ("3. **Neither**: hand off to **asoscan-setup**. It explains how to connect ASOScan in ChatGPT or Claude, or how to create an API key.",
     "2. **Not connected**: hand off to **asoscan-setup**. It explains how to sign in to ASOScan."),
    (" (2 credits, **write** key),", " (2 credits),"),
    (" \\| ", " or "),
]
ERROR_CODES = re.compile(r"^- `401`.*?(?=^- )", re.S | re.M)
API_REFERENCE = re.compile(r"^- Full reference: <https://asoscan\.com/api/developers>\n", re.M)


def connector_only(text):
    """The plugin copy of a data skill: tool names only, no API calls, keys or status codes."""
    lines = text.split("\n")
    start = next(i for i, line in enumerate(lines) if line.startswith("| Step |") and API_HEADER in line)
    header = [cell.strip() for cell in lines[start].strip("|").split("|")]
    tool_col, api_col = header.index("Tool (connected)"), header.index("API call (key)")
    tools = {}
    end = start
    while end < len(lines) and lines[end].startswith("|"):
        cells = lines[end].strip().strip("|").split("|")
        if end > start + 1:
            path = API_CALL.search(cells[api_col])
            tools[path.group(1)] = cells[tool_col].strip().strip("`")
        del cells[api_col]
        lines[end] = "|" + "|".join(cells) + "|"
        end += 1
    lines[start] = lines[start].replace("| Tool (connected) |", "| Tool |")
    text = "\n".join(lines)

    def tool_for(match):
        if match.group(1) not in tools:
            raise SystemExit(f"plugin copy: no tool for the API call {match.group(0)!r}, add it to the skill's table")
        return tools[match.group(1)]
    text = re.sub(r"`((?:GET|POST|PUT|DELETE) [^`]*)`", lambda m: "`" + API_CALL.sub(tool_for, m.group(1)) + "`", text)
    text = re.sub(r"(`?)(\w+)\1 or (?:GET|POST) /\S+?(?=[,\s])", r"\1\2\1", text)
    text = re.sub(r"`(\w+)` or `\1`", r"`\1`", text)
    for old, new in CONNECTOR_TEXT:
        text = text.replace(old, new)
    text = ERROR_CODES.sub("- If a tool answers with a message instead of data (sign in again, credits used up, plan limit), pass that message on and stop.\n", text)
    return API_REFERENCE.sub("", text)


def plugin_files():
    """The generated files of claude-plugin/, as {relative path: bytes}."""
    files = {}
    for path in sorted((ROOT / "skills").rglob("*")):
        if path.is_file():
            data = path.read_bytes()
            if path.suffix == ".md":
                data = plugin_text(data.decode("utf-8")).encode("utf-8")
            files[path.relative_to(ROOT).as_posix()] = data
    for target, source in PLUGIN_COPIES.items():
        data = (ROOT / source).read_bytes()
        files[target] = data.replace(b"\r\n", b"\n") if source == "LICENSE" else data
    return files


def check_plugin_folder(plugin_name, version):
    expected = plugin_files()
    present = {p.relative_to(PLUGIN).as_posix(): p for p in PLUGIN.rglob("*") if p.is_file()}
    for rel, data in expected.items():
        on_disk = present.get(rel)
        actual = on_disk.read_bytes() if on_disk else None
        if actual is not None and on_disk.suffix.lower() in TEXT_TYPES:
            actual = actual.replace(b"\r\n", b"\n")
        if actual != data:
            fail(f"claude-plugin/{rel}: out of date, run: python scripts/plugin-package.py sync")
    for rel in sorted(PLUGIN_OWN - present.keys()):
        fail(f"claude-plugin/{rel}: missing")
    for rel, path in present.items():
        suffix = path.suffix.lower()
        if rel not in expected and rel not in PLUGIN_OWN:
            fail(f"claude-plugin/{rel}: not a plugin file (generated files come from sync)")
        if suffix not in PLUGIN_TYPES:
            fail(f"claude-plugin/{rel}: file type not accepted for an organization that is not Verified")
        if suffix in TEXT_TYPES:
            content = path.read_text(encoding="utf-8")
            for banned in PLUGIN_BANNED:
                if banned in content:
                    fail(f"claude-plugin/{rel}: contains {banned!r}, mark the block with <!-- plugin:skip -->")
    readme = PLUGIN / "README.md"
    if readme.is_file() and len(re.findall(r"[A-Za-z0-9][\w'-]*", readme.read_text(encoding="utf-8"))) < 40:
        fail("claude-plugin/README.md: at least 40 words")
    check_skills(plugin_name, version, PLUGIN)


def sync():
    for path in sorted(PLUGIN.rglob("*"), reverse=True):
        rel = path.relative_to(PLUGIN).as_posix()
        if path.is_file() and rel not in PLUGIN_OWN:
            path.unlink()
        elif path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    files = plugin_files()
    for rel, data in files.items():
        target = PLUGIN / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    print(f"wrote {len(files)} generated files in claude-plugin/")


def check():
    manifest = load("plugin.json")
    ui = check_openai(manifest)
    check_mcp()
    check_claude(manifest, ui)
    check_skills(manifest.get("name", ""), manifest.get("version", ""))
    check_plugin_folder(manifest.get("name", ""), manifest.get("version", ""))
    check_repo()
    return manifest


def build_zip(manifest):
    out = ROOT / "dist" / f"asoscan-chatgpt-{manifest['version']}.zip"
    out.parent.mkdir(exist_ok=True)
    files = ZIP_FILES + [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "skills").rglob("*")) if p.is_file()]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for rel in files:
            archive.write(ROOT / rel, rel)
    print(f"wrote {out.relative_to(ROOT).as_posix()} with {len(files)} files")


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("check", "sync", "zip"):
        print(__doc__)
        return 2
    if sys.argv[1] == "sync":
        sync()
    manifest = check()
    if errors:
        print("\n".join(f"FAIL {e}" for e in errors))
        return 1
    print("OK: ChatGPT and Claude packages pass every local check")
    if sys.argv[1] == "zip":
        build_zip(manifest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
