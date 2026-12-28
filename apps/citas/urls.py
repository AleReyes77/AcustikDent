from django.urls import path

from apps.citas import views

app_name = "citas"
urlpatterns = [
    path("reservar/", views.reservar_vista, name="reservar"),
    path("mi-cita/", views.buscar, name="buscar"),
    path("cita/<uuid:clave>/", views.detalle, name="detalle"),
    path("cita/<uuid:clave>/cambiar/", views.cambiar, name="cambiar"),
    path("cita/<uuid:clave>/cancelar/", views.cancelar_vista, name="cancelar"),
    path("cita/<uuid:clave>/pagar/", views.pagar, name="pagar"),
    path("cita/<uuid:clave>/calendario.ics", views.calendario_ics, name="ics"),
    path("api/calendario/", views.api_calendario, name="api_calendario"),
    path("api/horas/", views.api_horas, name="api_horas"),
    path("api/cotizar/", views.api_cotizar, name="api_cotizar"),
    path("api/proximas/", views.api_proximas, name="api_proximas"),
    path("pagos/aviso/", views.aviso_de_pago, name="aviso_de_pago"),
]
