from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views

urlpatterns = [
    path("", views.login_view, name="login"),
    path("inicio/", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),

    path("activos/", views.activos_lista, name="activos_lista"),
    path("activos/<int:activo_id>/", views.activo_detalle, name="activo_detalle"),
    path("activos/<int:activo_id>/editar/", views.activo_editar, name="activo_editar"),
    path("activos/nuevo/", views.activo_crear, name="activo_crear"),
    path("activos/<int:activo_id>/editar/", views.activo_editar, name="activo_editar"),

    path("logout/", LogoutView.as_view(next_page="/"), name="logout"),
]