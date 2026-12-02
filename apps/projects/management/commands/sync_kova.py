from django.core.management.base import BaseCommand, CommandError

from apps.projects.kova_sync import sync


class Command(BaseCommand):
    help = 'Trae los proyectos publicados en Kova (KOVA_API_URL + KOVA_API_KEY) y actualiza el portafolio.'

    def handle(self, *args, **options):
        try:
            summary = sync()
        except Exception as error:  # noqa: BLE001
            raise CommandError(f'No se pudo sincronizar con Kova: {error}') from error
        self.stdout.write(self.style.SUCCESS(
            f"Kova: {summary['created']} nuevos, {summary['updated']} actualizados, "
            f"{summary['unchanged']} sin cambios, {summary['deleted']} retirados."
        ))
        for error in summary['errors']:
            self.stdout.write(self.style.WARNING(error))
