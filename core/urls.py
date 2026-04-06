from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views

urlpatterns = [
    path("", views.login_view, name="login"),
    path("inicio/", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),

    # Activos
    path("activos/", views.activos_lista, name="activos_lista"),
    path("activos/nuevo/", views.activo_crear, name="activo_crear"),
    path("activos/<int:activo_id>/", views.activo_detalle, name="activo_detalle"),
    path("activos/<int:activo_id>/editar/", views.activo_editar, name="activo_editar"),
    path("activos/<int:activo_id>/dar-baja/", views.activo_dar_baja, name="activo_dar_baja"),

    # Tiendas
    path("tiendas/", views.tiendas_lista, name="tiendas_lista"),
    path("tiendas/nueva/", views.tienda_crear, name="tienda_crear"),
    path("tiendas/<int:tienda_id>/", views.tienda_detalle, name="tienda_detalle"),
    path("tiendas/<int:tienda_id>/editar/", views.tienda_editar, name="tienda_editar"),
    path("tiendas/<int:tienda_id>/cambiar-estatus/", views.tienda_cambiar_estatus, name="tienda_cambiar_estatus"),

    # Auditoría
    path("auditoria/", views.auditoria_lista, name="auditoria_lista"),
    path("auditoria/exportar/excel/", views.auditoria_exportar_excel, name="auditoria_exportar_excel"),
    path("auditoria/<int:log_id>/", views.auditoria_detalle, name="auditoria_detalle"),

    # Órdenes de instalación
    path("ordenes-instalacion/", views.ordenes_instalacion_lista, name="ordenes_instalacion_lista"),
    path("ordenes-instalacion/nueva/", views.orden_instalacion_crear, name="orden_instalacion_crear"),
    path("ordenes-instalacion/<int:orden_id>/", views.orden_instalacion_detalle, name="orden_instalacion_detalle"),
    path("ordenes-instalacion/<int:orden_id>/editar/", views.orden_instalacion_editar, name="orden_instalacion_editar"),

    # Órdenes de mantenimiento
    path("ordenes-mantenimiento/", views.ordenes_mantenimiento_lista, name="ordenes_mantenimiento_lista"),
    path("ordenes-mantenimiento/nueva/", views.orden_mantenimiento_crear, name="orden_mantenimiento_crear"),
    path("ordenes-mantenimiento/<int:orden_id>/", views.orden_mantenimiento_detalle, name="orden_mantenimiento_detalle"),
    path("ordenes-mantenimiento/<int:orden_id>/editar/", views.orden_mantenimiento_editar, name="orden_mantenimiento_editar"),

    # Órdenes de baja
    path("ordenes-baja/", views.ordenes_baja_lista, name="ordenes_baja_lista"),
    path("ordenes-baja/nueva/", views.orden_baja_crear, name="orden_baja_crear"),
    path("ordenes-baja/<int:orden_id>/", views.orden_baja_detalle, name="orden_baja_detalle"),
    path("ordenes-baja/<int:orden_id>/editar/", views.orden_baja_editar, name="orden_baja_editar"),

        # Órdenes de traspaso
    path("ordenes-traspaso/", views.ordenes_traspaso_lista, name="ordenes_traspaso_lista"),
    path("ordenes-traspaso/nueva/", views.orden_traspaso_crear, name="orden_traspaso_crear"),
    path("ordenes-traspaso/<int:orden_id>/", views.orden_traspaso_detalle, name="orden_traspaso_detalle"),
    path("ordenes-traspaso/<int:orden_id>/editar/", views.orden_traspaso_editar, name="orden_traspaso_editar"),


    # Sesión
    path("logout/", LogoutView.as_view(next_page="/"), name="logout"),
]