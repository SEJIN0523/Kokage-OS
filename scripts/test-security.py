#!/usr/bin/env python3
import importlib.machinery
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1] / "config/includes.chroot"
LIB = ROOT / "usr/lib/kokage"
sys.path.insert(0, str(LIB))
from security_policy import source_override, unsafe_options  # noqa: E402


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


firewall = load("security_firewall", LIB / "security-firewall")
security = load("security", ROOT / "usr/bin/kokage-security")


class SecurityTests(unittest.TestCase):
    def test_rejects_unsafe_repository_options(self):
        self.assertTrue(source_override("deb [trusted=yes] https://example.invalid trixie main"))
        self.assertTrue(source_override("Types: deb\nAllow-Insecure: TRUE\nURIs: https://example.invalid"))
        self.assertTrue(source_override("deb [arch=amd64 allow-weak=on] https://example.invalid trixie main"))
        self.assertFalse(source_override("Enabled: no\nTrusted: yes\nTypes: deb\n"))
        self.assertFalse(source_override("deb [signed-by=/usr/share/keyrings/test.gpg] https://example.invalid trixie main"))
        self.assertTrue(unsafe_options('APT::Get::AllowUnauthenticated "true";\n'))
        self.assertFalse(unsafe_options('Acquire::AllowInsecureRepositories "false";\n'))

    def test_privileged_command_arity_and_port_range(self):
        for args in (["edit", "tcp", "0", "allow"], ["reset", "/etc"], ["boot", "x"],
                     ["edit", "udp", "22\nflush ruleset", "allow"], ["edit", "tcp", "65536", "allow"],
                     ["edit", "tcp", "443", "allow", "other"]):
            with self.subTest(args=args), self.assertRaises(ValueError):
                firewall.change(args)
        self.assertEqual(firewall.change(["edit", "udp", "2000", "block"]), ("edit", ("udp", 2000, "block")))

    def test_policy_owns_only_input_table(self):
        policy = firewall.render(firewall.validate([["udp", 33, "allow"], ["tcp", 22, "block"]]))
        self.assertIn("destroy table inet kokage_host", policy)
        self.assertNotIn("flush ruleset", policy)
        self.assertNotIn("hook forward", policy)
        self.assertIn("meta l4proto ipv6-icmp accept", policy)
        self.assertLess(policy.index("tcp dport 22 counter drop"), policy.index("established,related"))
        with self.assertRaises(ValueError):
            firewall.validate([["udp", 33, "allow"], ["udp", 33, "block"]])

    def test_no_apply_after_failed_validation(self):
        with patch.object(firewall.subprocess, 'run', return_value=Mock(returncode=1)) as nft:
            with self.assertRaises(ValueError):
                firewall.nft_rules([])
            self.assertEqual(nft.call_count, 1)
            self.assertIn('-c', nft.call_args.args[0])

    def test_no_root_scans_and_missing_definitions(self):
        with patch.object(security.os, 'geteuid', return_value=0, create=True), self.assertRaisesRegex(ValueError, '일반 사용자'):
            security.scan(['full'])
        with patch.object(security.os, 'geteuid', return_value=1000, create=True), patch.object(security, 'scan_paths', return_value=['/home/test']), \
                patch.object(security, 'signatures', return_value={'database': 'missing'}), self.assertRaisesRegex(ValueError, '정의'):
            security.scan(['full'])


if __name__ == "__main__":
    unittest.main(verbosity=2)
