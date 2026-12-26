import pytest

from app.cli.seed_demo import main
from app.core.config import Settings


@pytest.mark.parametrize(
    "environment",
    ["production", "testing"],
)
def test_cli_rejects_non_development(
    monkeypatch,
    environment,
):
    monkeypatch.setattr(
        "app.cli.seed_demo.get_settings",
        lambda: Settings(environment=environment),
    )

    assert main([]) == 1


def test_cli_rejects_real_provider(monkeypatch):
    monkeypatch.setattr(
        "app.cli.seed_demo.get_settings",
        lambda: Settings(
            environment="development",
            ml_provider="real",
        ),
    )

    assert main([]) == 1


def test_cli_help(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])

    assert exc.value.code == 0

    output = capsys.readouterr().out

    assert "--count" in output
    assert "--seed" in output
    assert "--semesters" in output


def test_cli_rejects_invalid_argument():
    with pytest.raises(SystemExit) as exc:
        main(["--count", "invalid"])

    assert exc.value.code == 2
