"""Consistency of ansible/group_vars/all.yml: a retired stack must be gone from every list."""

import unittest
from pathlib import Path

import yaml

VARS_DIR = Path(__file__).resolve().parent.parent / "ansible/group_vars"
VARS = yaml.safe_load((VARS_DIR / "all.yml").read_text())


class GroupVarsTest(unittest.TestCase):
    def test_retired_stacks_are_not_enabled_deployed_or_watched(self) -> None:
        retired = set(VARS.get("retired_stacks", []))
        self.assertIn("flamengo-news", retired)
        self.assertFalse(retired & set(VARS["stacks_enabled"]), "retired stack still in stacks_enabled")
        self.assertFalse(retired & set(VARS["auto_update_stacks"]), "retired stack still auto-deployed")
        watched = {name.rsplit("-", 1)[0] for name in VARS["watched_containers"]}
        self.assertFalse({f"{s}-{s}" for s in retired} & watched, "retired stack still watched")

    def test_auto_updated_stacks_are_enabled(self) -> None:
        self.assertLessEqual(set(VARS["auto_update_stacks"]), set(VARS["stacks_enabled"]))

    def test_geral_env_keeps_the_game_flags(self) -> None:
        # Hand-added lines in the server's .env are wiped by every playbook run (2026-12-08).
        import jinja2

        template = (VARS_DIR.parent / "roles/stacks/templates/geral.env.j2").read_text()
        env = jinja2.Environment(trim_blocks=True)
        env.globals["lookup"] = lambda *_: ""
        rendered = env.from_string(template).render(VARS, ansible_managed="", domain="example.org")
        for flag in ("FIGURINHA", "LEILAO", "MANO_TORNEIO", "GARRINCHA_TORNEIO", "CORPO_NOVO", "CONTAS"):
            self.assertIn(f"{flag}=true\n", rendered)


if __name__ == "__main__":
    unittest.main()
