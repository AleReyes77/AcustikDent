from django.urls import path

from apps.clinica import views

app_name = "clinica"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("tratamientos/<slug:slug>/", views.tratamiento, name="tratamiento"),
    path("privacidad/", views.privacidad, name="privacidad"),
    path("creditos/", views.creditos, name="creditos"),
    path("salud/", views.salud, name="salud"),
    path("robots.txt", views.robots, name="robots"),
]
