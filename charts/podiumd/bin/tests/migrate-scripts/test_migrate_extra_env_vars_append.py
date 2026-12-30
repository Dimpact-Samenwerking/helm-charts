"""charts/podiumd/scripts/migrate-extra-env-vars-append-4.11.0.py: own lists move, copies of podiumd's go."""

from collections.abc import Callable
from types import ModuleType

import pytest

UWSGI = '    - name: UWSGI_HOOK_MASTER_START\n      value: "unix_signal:15 gracefully_kill_them_all"\n'
OWN = "    # the estate's own\n    - name: ESTATE_ONLY\n      value: x\n"


@pytest.fixture(scope="module")
def env(script: Callable[[str], ModuleType]) -> ModuleType:
    return script("migrate-extra-env-vars-append-4.11.0.py")


def test_moves_the_list_and_drops_podiumds_copies(env: ModuleType):
    text = f"openklant:\n  # own env\n  extraEnvVars:\n{UWSGI}{OWN}  replicaCount: 2\n"

    new, notes = env.migrate_text(text)

    assert new == f"openklant:\n  # own env\n  extraEnvVarsAppend:\n{OWN}  replicaCount: 2\n"
    assert notes == [
        "openklant.extraEnvVars -> openklant.extraEnvVarsAppend: 1 copy(ies) of podiumd's entries dropped, 1 kept"
    ]
    assert env.migrate_text(new) == (new, [])


def test_removes_a_list_of_copies_only(env: ModuleType):
    text = f"openklant:\n  extraEnvVars:\n{UWSGI}  replicaCount: 2\n"

    new, notes = env.migrate_text(text)

    assert new == "openklant:\n  replicaCount: 2\n"
    assert notes == ["openklant.extraEnvVars: removed, every entry was a copy of podiumd's"]


def test_leaves_an_empty_app_block_not_null(env: ModuleType):
    text = f"openzaak:\n  extraEnvVars:\n{UWSGI}openklant:\n  replicaCount: 2\n"

    new, notes = env.migrate_text(text)

    assert new == "openzaak: {}\nopenklant:\n  replicaCount: 2\n"
    assert notes == ["openzaak.extraEnvVars: removed, every entry was a copy of podiumd's"]
    assert env.migrate_text(new) == (new, [])


def test_keeps_an_entry_that_replaces_podiumds(env: ModuleType):
    text = 'openklant:\n  extraEnvVars:\n    - name: UWSGI_HOOK_MASTER_START\n      value: "own"\n'

    new, notes = env.migrate_text(text)

    assert new == text.replace("extraEnvVars:", "extraEnvVarsAppend:")
    assert notes[0].startswith("CHECK openklant.extraEnvVarsAppend: UWSGI_HOOK_MASTER_START differs")


@pytest.mark.parametrize(
    ("text", "error"),
    [
        ("openklant:\n  extraEnvVars: [{name: A, value: b}]\n", "flow-style"),
        ("openklant:\n  extraEnvVars: {}\n", "not a list"),
        ("openklant:\n  extraEnvVars:\n    - name: A\n      value: b\n  extraEnvVarsAppend: []\n", "both"),
    ],
    ids=["flow", "mapping", "both-keys"],
)
def test_refuses_what_it_cannot_move(env: ModuleType, text: str, error: str):
    with pytest.raises(env.MigrationError, match=error):
        env.migrate_text(text)


def test_leaves_podiumds_template_and_other_keys_alone(env: ModuleType):
    text = (
        "openklant:\n  extraEnvVars: '{{ include \"podiumd.appExtraEnv\" . }}'\nkiss:\n  extraEnvVars:\n    - name: A\n"
    )

    assert env.migrate_text(text) == (text, [])
