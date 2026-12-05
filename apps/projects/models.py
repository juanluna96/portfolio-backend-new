from django.db import models
from apps.companies.models import Company
from apps.categories.models import Category
from apps.languages.models import Language
from apps.images_projects.models import ImageProject

class ProjectDescription(models.Model):
    project = models.ForeignKey('Project', on_delete=models.CASCADE, related_name='descriptions')
    language = models.ForeignKey(Language, on_delete=models.CASCADE)
    description = models.TextField()

    class Meta:
        unique_together = ('project', 'language')  # Evita descripciones duplicadas para un proyecto y lenguaje específicos

    def __str__(self):
        return f"{self.project.title} - {self.language.name}"
    
class Project(models.Model):
    class ProjectType(models.TextChoices):
        WEB_APP = 'web_app', 'Web app'
        LANDING = 'landing', 'Landing page'
        GAME = 'game', 'Game'
        INTERACTIVE = 'interactive', 'Interactive experience'

    # Sector del cliente o del producto, para que un visitante encuentre trabajos de su rubro
    class Niche(models.TextChoices):
        FOOD = 'food', 'Food & beverage'
        RETAIL = 'retail', 'Retail & fashion'
        HEALTH = 'health', 'Health'
        EDUCATION = 'education', 'Education'
        FINANCE = 'finance', 'Finance'
        LEGAL = 'legal', 'Legal'
        REAL_ESTATE = 'real_estate', 'Real estate'
        BUSINESS = 'business', 'Business services'
        MEDIA = 'media', 'Media & content'
        PRODUCTIVITY = 'productivity', 'Productivity & tools'
        ENTERTAINMENT = 'entertainment', 'Games & entertainment'

    title: str = models.CharField(max_length=100)
    project_type: str = models.CharField(max_length=20, choices=ProjectType.choices, default=ProjectType.WEB_APP)
    url:  str = models.URLField(blank=True)
    # Vacío = sin clasificar (p. ej. los que llegan de Kova)
    niche: str = models.CharField(max_length=20, choices=Niche.choices, blank=True, default='', db_index=True)
    description: str = models.TextField()
    # Company is a field that connects to company information
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    # Categories is a field that connects to category information
    categories = models.ManyToManyField(Category, related_name='projects')
    # Languages is a field that connects to language information
    language = models.ManyToManyField(Language,related_name='projects', blank=True)
    # Images
    images = models.ManyToManyField(ImageProject, related_name='projects', blank=True)
    # Id del proyecto en la app que lo publicó (p. ej. "kova-12"); vacío en los proyectos del seed
    external_id: str = models.CharField(max_length=64, blank=True, default='', db_index=True)
    # Huella de los datos que llegaron de Kova: si no cambia, la sincronización no lo reescribe
    external_checksum: str = models.CharField(max_length=64, blank=True, default='')
    # Dates from creation and modification
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title