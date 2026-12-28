from django.apps import AppConfig


class ClinicaConfig(AppConfig):
    name = "apps.clinica"
    verbose_name = "Clínica"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        from apps.clinica import senales  # noqa: F401, PLC0415
