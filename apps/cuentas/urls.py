from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy

from apps.citas.limites import limitar
from apps.cuentas import views
from apps.cuentas.formularios import EntrarForm

app_name = "cuentas"
entrar = auth.LoginView.as_view(
    template_name="cuentas/entrar.html",
    authentication_form=EntrarForm,
    redirect_authenticated_user=True,
)
recuperar = auth.PasswordResetView.as_view(
    template_name="cuentas/recuperar.html",
    email_template_name="correos/recuperar.txt",
    subject_template_name="correos/recuperar_asunto.txt",
    success_url=reverse_lazy("cuentas:recuperar_enviado"),
)
nueva_clave = auth.PasswordResetConfirmView.as_view(
    template_name="cuentas/nueva_clave.html",
    success_url=reverse_lazy("cuentas:entrar"),
)
enviado = auth.PasswordResetDoneView.as_view(template_name="cuentas/recuperar_enviado.html")

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("registro/", views.registro, name="registro"),
    path("entrar/", limitar("entrar", limit=10, seconds=300)(entrar), name="entrar"),
    path("salir/", auth.LogoutView.as_view(), name="salir"),
    path("borrar/", views.borrar, name="borrar"),
    path("recuperar/", limitar("recuperar", limit=5, seconds=600)(recuperar), name="recuperar"),
    path("recuperar/enviado/", enviado, name="recuperar_enviado"),
    path("clave/<uidb64>/<token>/", nueva_clave, name="nueva_clave"),
]
