"""Sincroniza los proyectos publicados en Kova (la app de freelance) con este portafolio.

Kova no envía nada: este backend pide `GET {KOVA_API_URL}/portfolio/projects` con la API key de
solo lectura que generaste en Kova (Ajustes → API) y deja la base igual a esa lista:
- crea o actualiza cada proyecto por su `external_id` («kova-12»),
- borra los proyectos de Kova que ya no aparecen (los retiraste en Kova).
Los proyectos del seed (`external_id` vacío) no se tocan.

Variables de entorno:
- KOVA_API_URL: la API de Kova terminada en /api, p. ej. https://tu-kova.com/api
- KOVA_API_KEY: la key «kova_…» (solo lectura)
- KOVA_COMPANY: la compañía del portafolio a la que se asignan (por defecto «Freelance»)

Corre cada 15 minutos (evento de Zappa) y a mano con `python manage.py sync_kova`.
"""

import hashlib
import json
import logging
import os
import urllib.request
from urllib.parse import urlparse

from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.db import transaction

from apps.categories.models import Category
from apps.companies.models import Company
from apps.images_projects.models import ImageProject
from apps.languages.models import Language
from apps.projects.models import Project, ProjectDescription

logger = logging.getLogger(__name__)

EXTERNAL_PREFIX = 'kova-'
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_IMAGES = 8
# Tipos de Kova → tipos del portafolio (web_app | landing | game | interactive)
PROJECT_TYPES = {'landing': 'landing', 'interactive': 'interactive', 'game': 'game'}


def _config() -> tuple[str, str, str]:
    url = os.getenv('KOVA_API_URL', '').rstrip('/')
    key = os.getenv('KOVA_API_KEY', '')
    if not url or not key:
        raise ImproperlyConfigured('Faltan KOVA_API_URL y KOVA_API_KEY.')
    return url, key, os.getenv('KOVA_COMPANY', 'Freelance')


def fetch_projects() -> list[dict]:
    """Los proyectos publicados en Kova. Si Kova falla, lanza error (nunca devuelve una lista vacía por error)."""
    url, key, _ = _config()
    request = urllib.request.Request(
        f'{url}/portfolio/projects',
        headers={'Authorization': f'Bearer {key}', 'Accept': 'application/json', 'User-Agent': 'portfolio-sync'},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read())
    if not isinstance(data, list):
        raise ValueError('Kova respondió algo que no es una lista de proyectos.')
    return data


def _checksum(item: dict) -> str:
    """Huella de lo que se muestra: si no cambió, el proyecto no se vuelve a escribir (ni sus imágenes)."""
    return hashlib.sha256(json.dumps(item, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _download_image(url: str) -> tuple[bytes, str]:
    if urlparse(url).scheme != 'https':
        raise ValueError(f'La imagen debe ser https: {url}')
    request = urllib.request.Request(url, headers={'User-Agent': 'portfolio-sync'})
    with urllib.request.urlopen(request, timeout=15) as response:
        content_type = response.headers.get('Content-Type', '')
        if not content_type.startswith('image/'):
            raise ValueError(f'No es una imagen: {url}')
        data = response.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError(f'La imagen pesa más de 8 MB: {url}')
    extension = content_type.split('/')[1].split(';')[0].replace('jpeg', 'jpg') or 'jpg'
    return data, extension


def _delete_images(project: Project, external_id: str) -> None:
    for image in project.images.filter(name__startswith=f'{external_id}-'):
        image.image.delete(save=False)
        image.delete()
    project.images.clear()


def _upsert(item: dict, company: Company, categories: list[Category], languages: dict[str, Language]) -> str:
    external_id = str(item['external_id'])
    checksum = _checksum(item)
    project = Project.objects.filter(external_id=external_id).first()
    if project is not None and project.external_checksum == checksum:
        return 'unchanged'

    descriptions = {k: (v or '').strip() for k, v in (item.get('descriptions') or {}).items()}
    used_languages = [languages[k] for k, v in descriptions.items() if v and k in languages]
    wanted = {str(s).lower() for s in item.get('stack') or []}
    project_categories = [c for c in categories if c.name.lower() in wanted]
    # Las imágenes se descargan antes de abrir la transacción (es lo lento)
    downloads = [_download_image(u) for u in (item.get('images') or [])[:MAX_IMAGES] if isinstance(u, str)]

    with transaction.atomic():
        created = project is None
        if created:
            project = Project(external_id=external_id)
        project.title = str(item.get('title', ''))[:100]
        project.url = item.get('url') or ''
        project.project_type = PROJECT_TYPES.get(item.get('project_type'), Project.ProjectType.WEB_APP)
        project.description = descriptions.get('es') or descriptions.get('en') or ''
        project.company = company
        project.external_checksum = checksum
        project.save()
        project.categories.set(project_categories)
        project.language.set(used_languages)

        ProjectDescription.objects.filter(project=project).delete()
        for language in used_languages:
            ProjectDescription.objects.create(
                project=project, language=language, description=descriptions[language.abbreviation]
            )

        _delete_images(project, external_id)
        for index, (content, extension) in enumerate(downloads, start=1):
            image = ImageProject(name=f'{external_id}-{index}')
            image.image.save(f'{external_id}-{index}.{extension}', ContentFile(content), save=True)
            project.images.add(image)
    return 'created' if created else 'updated'


def sync() -> dict:
    """Deja los proyectos de Kova igual a lo publicado. Devuelve un resumen de lo que hizo."""
    _, _, company_name = _config()
    company = Company.objects.filter(name__iexact=company_name).first()
    if company is None:
        raise ImproperlyConfigured(f'La compañía «{company_name}» no existe en el portafolio (KOVA_COMPANY).')

    items = fetch_projects()
    categories = list(Category.objects.all())
    languages = {lang.abbreviation: lang for lang in Language.objects.all()}
    summary = {'created': 0, 'updated': 0, 'unchanged': 0, 'deleted': 0, 'errors': []}

    for item in items:
        if not str(item.get('external_id', '')).startswith(EXTERNAL_PREFIX):
            continue
        try:
            summary[_upsert(item, company, categories, languages)] += 1
        except Exception as error:  # noqa: BLE001 - un proyecto con una imagen rota no frena a los demás
            logger.exception('No se pudo sincronizar %s', item.get('external_id'))
            summary['errors'].append(f"{item.get('external_id')}: {error}")

    # Lo que ya no está publicado en Kova se retira
    published = {str(item.get('external_id')) for item in items}
    for project in Project.objects.filter(external_id__startswith=EXTERNAL_PREFIX).exclude(external_id__in=published):
        with transaction.atomic():
            _delete_images(project, project.external_id)
            project.delete()
        summary['deleted'] += 1

    logger.info('Sincronización con Kova: %s', summary)
    return summary


def scheduled_sync(event=None, context=None) -> dict:
    """Entrada del evento programado de Zappa."""
    import django

    django.setup()
    try:
        return sync()
    except Exception:  # noqa: BLE001 - el evento no debe reintentar en bucle; queda en el log
        logger.exception('Falló la sincronización con Kova')
        return {'error': True}
