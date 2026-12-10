from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser


class Command(BaseCommand):
    help = "Convertit le fichier BRFSS brut (.XPT) en Parquet réduit utilisé par l'application."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("source", type=Path, help="Fichier SAS XPORT (ex. data/LLCP2024.XPT)")
        parser.add_argument(
            "--output",
            type=Path,
            default=settings.BRFSS_PARQUET_PATH,
            help="Fichier Parquet produit (défaut : BRFSS_PARQUET_PATH)",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        source: Path = options["source"]
        output: Path = options["output"]
        if not source.is_file():
            raise CommandError(f"Fichier introuvable : {source}")
        try:
            from brfss.pipeline import build_parquet
        except ImportError as exc:  # pragma: no cover - dépend de l'environnement
            raise CommandError(
                "Dépendances de préparation absentes : lancez `uv sync` (groupe « data »)."
            ) from exc

        self.stdout.write(f"Lecture de {source}…")
        report = build_parquet(source, output)
        self.stdout.write(
            self.style.SUCCESS(
                f"{output} : {report.rows:,} lignes, {report.columns} colonnes, "
                f"{report.size_bytes / 1e6:.1f} Mo"
            )
        )
