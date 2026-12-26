from app.cli.initialize_models import main
from app.core.config import Settings


def test_cli_rejects_production(monkeypatch):
    monkeypatch.setattr(
        "app.cli.initialize_models.get_settings",
        lambda: Settings(environment="production"),
    )

    assert main() == 1


def test_cli_rejects_testing(monkeypatch):
    monkeypatch.setattr(
        "app.cli.initialize_models.get_settings",
        lambda: Settings(environment="testing"),
    )

    assert main() == 1


def test_cli_rejects_unavailable_real_provider(monkeypatch):
    monkeypatch.setattr(
        "app.cli.initialize_models.get_settings",
        lambda: Settings(
            environment="development",
            ml_provider="real",
        ),
    )

    assert main() == 1
