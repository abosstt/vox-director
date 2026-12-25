"""Automated metadata, hygiene, and end-to-end FFmpeg tests for vox-director."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import wave

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "vox-director"
SCRIPTS_DIR = SKILL_DIR / "scripts"
REVIEW_SCRIPT = SCRIPTS_DIR / "review_frames.py"
VERIFY_SCRIPT = SCRIPTS_DIR / "verify_insert.py"

sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS_DIR))
from review_frames import executable as resolve_media_bin  # noqa: E402

FFMPEG_BIN = resolve_media_bin("ffmpeg")

ALLOWED_PLUGIN_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "logo",
    "suggestedPrompts",
    "disabled",
}


def run_cmd(args, input_bytes=None):
    if input_bytes is not None:
        return subprocess.run(
            args,
            input=input_bytes,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
        )
    return subprocess.run(
        args,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )


def write_test_mp4(path: Path, frame_colors, width: int = 320, height: int = 180, fps: int = 30):
    """Synthesize a CFR MP4 with silent audio using rawvideo + WAV (no lavfi/libx264 needed)."""
    wav_path = path.with_suffix(".wav")
    sample_rate = 16000
    num_samples = int(len(frame_colors) / fps * sample_rate)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * num_samples)

    frame_size = width * height
    raw_video = b"".join(bytes(rgb) * frame_size for rgb in frame_colors)
    cmd = [
        FFMPEG_BIN,
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-i",
        str(wav_path),
        "-c:v",
        "mpeg4",
        "-pix_fmt",
        "yuv420p",
        "-q:v",
        "2",
        "-r",
        str(fps),
        "-fps_mode",
        "cfr",
        "-c:a",
        "aac",
        "-b:a",
        "96k",
        "-shortest",
        str(path),
    ]
    res = run_cmd(cmd, input_bytes=raw_video)
    wav_path.unlink(missing_ok=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {res.stderr.decode('utf-8', errors='replace')}")


def has_exif_app1_segment(jpeg_path: Path) -> bool:
    data = jpeg_path.read_bytes()
    if data[:2] != b"\xff\xd8":
        raise AssertionError("Not a valid JPEG (missing SOI marker)")
    i = 2
    while i < len(data) - 1:
        if data[i] != 0xFF:
            break
        marker = data[i + 1]
        if marker in (0xDA, 0xD9):  # SOS or EOI
            break
        if marker == 0x00 or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if i + 4 > len(data):
            break
        seg_len = int.from_bytes(data[i + 2 : i + 4], "big")
        if marker == 0xE1:  # APP1 (EXIF / XMP)
            return True
        i += 2 + seg_len
    return False


class MetadataAndHygieneTests(unittest.TestCase):
    def test_plugin_json_schema(self):
        plugin_path = REPO_ROOT / "plugin.json"
        meta = json.loads(plugin_path.read_text(encoding="utf-8"))
        self.assertEqual(meta["name"], "vox-director")
        extra_keys = set(meta.keys()) - ALLOWED_PLUGIN_KEYS
        self.assertEqual(extra_keys, set(), f"Unsupported plugin.json keys: {extra_keys}")
        self.assertTrue((REPO_ROOT / meta["logo"]).is_file())
        prompts = meta.get("suggestedPrompts", [])
        self.assertEqual(len(prompts), 3)
        self.assertTrue(all(isinstance(p, str) and p.strip() for p in prompts))

    def test_skill_frontmatter_and_relative_links(self):
        skill_md = SKILL_DIR / "SKILL.md"
        text = skill_md.read_text(encoding="utf-8")
        match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", text, flags=re.DOTALL)
        self.assertIsNotNone(match, "Missing YAML frontmatter in SKILL.md")
        fm = match.group(1)
        self.assertRegex(fm, r"(?m)^name:\s*vox-director\s*$")
        self.assertRegex(fm, r"(?m)^description:\s*.+$")

        for rel in ("scripts/review_frames.py", "scripts/verify_insert.py", "references/moon-board.jpg"):
            self.assertIn(rel, text)
            self.assertTrue((SKILL_DIR / rel).is_file(), f"Missing referenced file: {rel}")

    def test_openai_yaml_exists(self):
        yaml_path = SKILL_DIR / "agents" / "openai.yaml"
        self.assertTrue(yaml_path.is_file())
        self.assertIn("vox-director", yaml_path.read_text(encoding="utf-8"))

    def test_install_sh_is_strict_lf(self):
        raw = (REPO_ROOT / "install.sh").read_bytes()
        self.assertNotIn(b"\r", raw, "install.sh must use LF line endings only")

    def test_moon_board_valid_jpeg_without_exif(self):
        img_path = SKILL_DIR / "references" / "moon-board.jpg"
        with Image.open(img_path) as im:
            self.assertEqual(im.format, "JPEG")
            self.assertGreater(im.width, 0)
            self.assertGreater(im.height, 0)
        self.assertFalse(has_exif_app1_segment(img_path), "moon-board.jpg should not carry APP1/EXIF metadata")

    def test_no_private_paths_or_tokens(self):
        # Construct needles dynamically so this test file never matches itself if scanned.
        forbidden = [
            "C:\\" + "Users\\",
            "D:\\" + "workspace",
            "474" + "92",
            "abosstt/" + "skills",
            "gh" + "o_",
            "sk" + "-proj-",
            "sk" + "-ant-",
        ]
        text_exts = {".md", ".py", ".ps1", ".sh", ".json", ".yaml", ".yml", ".svg", ".txt"}
        self_path = Path(__file__).resolve()
        for path in REPO_ROOT.rglob("*"):
            if not path.is_file() or path.resolve() == self_path:
                continue
            rel_parts = set(path.relative_to(REPO_ROOT).parts)
            if rel_parts & {".git", "dist", "__pycache__"}:
                continue
            if path.suffix.lower() not in text_exts and path.name not in {".gitignore", ".gitattributes", "LICENSE"}:
                continue
            content = path.read_text(encoding="utf-8", errors="ignore")
            for needle in forbidden:
                self.assertNotIn(
                    needle,
                    content,
                    f"Sensitive/private pattern found in {path.relative_to(REPO_ROOT)}",
                )


class VerificationScriptTests(unittest.TestCase):
    def test_review_frames_default_and_explicit_at(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "sample.mp4"
            write_test_mp4(video, [(i * 4 % 256, 80, 180) for i in range(60)])

            default_sheet = root / "default.png"
            r1 = run_cmd([sys.executable, str(REVIEW_SCRIPT), str(video), str(default_sheet)])
            self.assertEqual(r1.returncode, 0, r1.stderr)
            payload1 = json.loads(r1.stdout)
            self.assertEqual(payload1["frames"], 60)
            self.assertEqual(len(payload1["sampled_frames"]), 12)
            with Image.open(default_sheet) as im:
                self.assertEqual(im.format, "PNG")

            explicit_sheet = root / "explicit.png"
            r2 = run_cmd([
                sys.executable, str(REVIEW_SCRIPT), str(video), str(explicit_sheet),
                "--at", "0.2", "1.0", "1.8",
            ])
            self.assertEqual(r2.returncode, 0, r2.stderr)
            payload2 = json.loads(r2.stdout)
            self.assertEqual(len(payload2["sampled_frames"]), 3)

            # Overwrite protection
            r_dup = run_cmd([sys.executable, str(REVIEW_SCRIPT), str(video), str(explicit_sheet)])
            self.assertNotEqual(r_dup.returncode, 0)

            # Out-of-range timestamp rejection
            r_oob = run_cmd([
                sys.executable, str(REVIEW_SCRIPT), str(video), str(root / "oob.png"),
                "--at", "9.9",
            ])
            self.assertNotEqual(r_oob.returncode, 0)

    def test_verify_insert_positive_and_negative_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orig = root / "orig.mp4"
            edited = root / "edited.mp4"
            tampered = root / "tampered.mp4"
            write_test_mp4(orig, [(16, 32, 48)] * 30 + [(32, 96, 160)] * 30)
            write_test_mp4(
                edited,
                [(16, 32, 48)] * 30 + [(246, 211, 45)] * 30 + [(32, 96, 160)] * 30,
            )
            write_test_mp4(
                tampered,
                [(16, 32, 48)] * 30 + [(246, 211, 45)] * 30 + [(229, 57, 53)] * 30,
            )

            orig_srt = root / "orig.srt"
            orig_srt.write_text(
                "1\n00:00:00,100 --> 00:00:00,900\nFirst cue\n\n"
                "2\n00:00:01,100 --> 00:00:01,900\nSecond cue\n",
                encoding="utf-8",
            )
            edited_srt = root / "edited.srt"
            edited_srt.write_text(
                "1\n00:00:00,100 --> 00:00:00,900\nFirst cue\n\n"
                "2\n00:00:01,100 --> 00:00:01,900\nInserted cue\n\n"
                "3\n00:00:02,100 --> 00:00:02,900\nSecond cue\n",
                encoding="utf-8",
            )
            bad_srt = root / "bad.srt"
            bad_srt.write_text(
                "1\n00:00:00,100 --> 00:00:00,900\nFirst cue\n\n"
                "2\n00:00:01,100 --> 00:00:01,900\nInserted cue\n\n"
                "3\n00:00:02,150 --> 00:00:02,950\nSecond cue\n",
                encoding="utf-8",
            )

            # Valid pure insert
            ok = run_cmd([
                sys.executable, str(VERIFY_SCRIPT), str(orig), str(edited),
                "--at-frame", "30", "--added-frames", "30",
                "--srt", str(orig_srt), str(edited_srt),
            ])
            self.assertEqual(ok.returncode, 0, ok.stderr)
            report = json.loads(ok.stdout)
            self.assertEqual(report["original_frames"], 60)
            self.assertEqual(report["inserted_frames"], 30)
            self.assertEqual(report["total_frames"], 90)
            self.assertEqual(report["srt"], {"retained": 2, "inserted": 1})
            self.assertLessEqual(report["max_frame_mean_rgb_diff"], 3.0)

            # Wrong added-frames count
            bad_count = run_cmd([
                sys.executable, str(VERIFY_SCRIPT), str(orig), str(edited),
                "--at-frame", "30", "--added-frames", "29",
            ])
            self.assertNotEqual(bad_count.returncode, 0)

            # Wrong shifted SRT timestamp
            bad_cue = run_cmd([
                sys.executable, str(VERIFY_SCRIPT), str(orig), str(edited),
                "--at-frame", "30", "--added-frames", "30",
                "--srt", str(orig_srt), str(bad_srt),
            ])
            self.assertNotEqual(bad_cue.returncode, 0)

            # Tampered retained frame
            bad_frame = run_cmd([
                sys.executable, str(VERIFY_SCRIPT), str(orig), str(tampered),
                "--at-frame", "30", "--added-frames", "30",
            ])
            self.assertNotEqual(bad_frame.returncode, 0)


if __name__ == "__main__":
    unittest.main()
