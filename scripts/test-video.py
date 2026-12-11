#!/usr/bin/env python3
"""Fixture tests only: real GPU playback requires physical hardware."""
import importlib.machinery
import importlib.util
from pathlib import Path
import tempfile
import unittest

script = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/bin/kokage-video"
loader = importlib.machinery.SourceFileLoader("kokage_video", str(script))
spec = importlib.util.spec_from_loader(loader.name, loader)
video = importlib.util.module_from_spec(spec)
loader.exec_module(video)


class VideoTests(unittest.TestCase):
    def test_profiles_are_decode_only(self):
        output = """ VAProfileH264High : VAEntrypointVLD
 VAProfileVP8Version0_3 : VAEntrypointVLD
 VAProfileVP9Profile0 : VAEntrypointEncSlice
 VAProfileHEVCMain : VAEntrypointVideoProc
 AV1 unsupported"""
        self.assertEqual(video.decode_profiles(output), {"H264", "VP8"})
        prefs = video.preference_text(video.decode_profiles(output))
        self.assertIn('pref("media.av1.enabled", false);', prefs)
        self.assertIn('pref("media.mediasource.vp9.enabled", false);', prefs)
        self.assertNotIn("force-enabled", prefs)
        self.assertNotIn("vp8.enabled", prefs)

    def test_modern_gpu_keeps_supported_codecs(self):
        prefs = video.preference_text({"H264", "AV1", "VP9"})
        self.assertNotIn("media.av1.enabled", prefs)
        self.assertNotIn("media.mediasource.vp9.enabled", prefs)
        self.assertIn('pref("media.ffmpeg.vaapi.enabled", true);', prefs)

    def test_uncertain_no_write(self):
        for codecs in (None, set(), {"VP9"}):
            with self.assertRaises(ValueError):
                video.preference_text(codecs)

    def test_rollback_respects_unmanaged_files(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "zz-kokage-video.js"
            other = path.with_name("kokage.js")
            other.write_text("unrelated")
            prefs = video.preference_text({"H264"})
            video.set_defaults(path, prefs)
            self.assertEqual(path.read_text(), prefs)
            self.assertEqual(path.stat().st_mode & 0o777, 0o644)
            video.set_defaults(path, prefs)
            video.set_defaults(path, None)
            self.assertFalse(path.exists())
            path.write_text("unmanaged")
            for value in (None, prefs):
                with self.assertRaises(ValueError):
                    video.set_defaults(path, value)
            self.assertEqual(path.read_text(), "unmanaged")
            path.unlink()
            path.symlink_to(other)
            with self.assertRaises(ValueError):
                video.set_defaults(path, prefs)
            self.assertEqual(other.read_text(), "unrelated")

    def test_firefox_counter_attribution(self):
        with tempfile.TemporaryDirectory() as temp:
            proc = Path(temp)
            for pid, name, ppid, uid in [(100, "firefox-esr", 1, 1000),
                                         (101, "RDD Process", 100, 1000),
                                         (102, "mpv", 1, 1000),
                                         (103, "firefox-esr", 1, 1001)]:
                folder = proc / str(pid)
                (folder / "fdinfo").mkdir(parents=True)
                (folder / "status").write_text(f"Name:\t{name}\nPPid:\t{ppid}\nUid:\t{uid}\t{uid}\n")
                (folder / "fdinfo/1").write_text(
                    f"drm-driver: i915\ndrm-pdev: 0000:00:02.0\ndrm-client-id: 7\n"
                    f"drm-engine-video: {pid * 10} ns\ndrm-engine-render: 999999 ns\n")
            # Counter snapshots must not double-count a shared DRM file.
            pids, before = video.read_video_counters(proc, 1000)
            self.assertEqual(pids, {100, 101})
            self.assertEqual(before, {("0000:00:02.0", "7"): 1010})
            (proc / "101/fdinfo/1").write_text(
                "drm-driver: i915\ndrm-pdev: 0000:00:02.0\ndrm-client-id: 7\n"
                "drm-engine-video: 2010 ns\n")
            _, after = video.read_video_counters(proc, 1000)
            self.assertEqual(video.counter_delta(before, after), 1000)
            self.assertEqual(video.counter_delta(after, before), 0)
            self.assertEqual(video.counter_delta({}, after), 0)


if __name__ == "__main__":
    unittest.main()
