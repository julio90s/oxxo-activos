from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase

from .admin import LogAuditoriaAdmin
from .models import Activo, LogAuditoria, PerfilUsuario, Tienda
from .services import (
    detectar_cambios,
    determinar_accion_principal,
    obtener_referencia_objeto,
    obtener_rol_usuario,
    registrar_evento_objeto,
    registrar_log_auditoria,
)

User = get_user_model()


class DummyAdminSite(AdminSite):
    pass


class BaseAuditoriaTestCase(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.site = DummyAdminSite()

        self.superuser = User.objects.create_superuser(
            username="root",
            email="root@test.com",
            password="12345678",
        )

        self.admin_user = User.objects.create_user(
            username="oscar1",
            email="oscar1@test.com",
            password="12345678",
            is_staff=True,
        )
        PerfilUsuario.objects.update_or_create(
            usuario=self.admin_user,
            defaults={"rol": PerfilUsuario.ROL_ADMINISTRADOR},
        )
        self.admin_user.refresh_from_db()

        self.instalador = User.objects.create_user(
            username="juan",
            email="juan@test.com",
            password="12345678",
            is_staff=True,
        )
        PerfilUsuario.objects.update_or_create(
            usuario=self.instalador,
            defaults={"rol": PerfilUsuario.ROL_INSTALADOR},
        )
        self.instalador.refresh_from_db()

        self.tienda_central = Tienda.objects.create(
            codigo_cr="CENTRAL-001",
            nombre="Oficina Central",
            plaza="Mexicali",
            direccion="Dirección Central",
            ciudad="Mexicali",
            estado="BC",
        )

        self.tienda_destino = Tienda.objects.create(
            codigo_cr="50UF6",
            nombre="OXXO Vistas del Roble",
            plaza="Mexicali Oriente",
            direccion="Dirección Tienda",
            ciudad="Mexicali",
            estado="BC",
        )

        self.activo = Activo.objects.create(
            placa="PLACA-001",
            numero_serie="SERIE-001",
            tipo="CPU",
            marca="Dell",
            modelo="Optiplex",
            estatus=Activo.ESTATUS_DISPONIBLE,
            ubicacion=self.tienda_central,
        )


class LogAuditoriaModelTests(BaseAuditoriaTestCase):
    def test_log_auditoria_guarda_username_y_rol_desde_usuario(self):
        log = LogAuditoria.objects.create(
            usuario=self.admin_user,
            accion=LogAuditoria.ACCION_CREACION,
            entidad="Activo",
            entidad_id=self.activo.pk,
            referencia=self.activo.placa,
            detalle="Prueba de creación",
        )

        self.assertEqual(log.username, "oscar1")
        self.assertEqual(log.rol, PerfilUsuario.ROL_ADMINISTRADOR)
        self.assertEqual(log.entidad, "Activo")
        self.assertEqual(log.referencia, "PLACA-001")

    def test_log_auditoria_con_superusuario_guarda_rol_superusuario(self):
        log = LogAuditoria.objects.create(
            usuario=self.superuser,
            accion=LogAuditoria.ACCION_EDICION,
            entidad="Activo",
            entidad_id=self.activo.pk,
            referencia=self.activo.placa,
            detalle="Prueba superusuario",
        )

        self.assertEqual(log.username, "root")
        self.assertEqual(log.rol, "SUPERUSUARIO")


class AuditoriaServicesTests(BaseAuditoriaTestCase):
    def test_obtener_rol_usuario_admin(self):
        self.assertEqual(
            obtener_rol_usuario(self.admin_user),
            PerfilUsuario.ROL_ADMINISTRADOR,
        )

    def test_obtener_rol_usuario_instalador(self):
        self.assertEqual(
            obtener_rol_usuario(self.instalador),
            PerfilUsuario.ROL_INSTALADOR,
        )

    def test_obtener_rol_usuario_superusuario(self):
        self.assertEqual(
            obtener_rol_usuario(self.superuser),
            "SUPERUSUARIO",
        )

    def test_obtener_referencia_objeto_devuelve_placa_para_activo(self):
        referencia = obtener_referencia_objeto(self.activo)
        self.assertEqual(referencia, "PLACA-001")

    def test_detectar_cambios_de_estatus_y_ubicacion(self):
        activo_anterior = Activo.objects.get(pk=self.activo.pk)

        self.activo.estatus = Activo.ESTATUS_ASIGNADO
        self.activo.ubicacion = self.tienda_destino

        valor_anterior, valor_nuevo = detectar_cambios(
            activo_anterior,
            self.activo,
            campos=["estatus", "ubicacion"],
        )

        self.assertEqual(valor_anterior["estatus"], Activo.ESTATUS_DISPONIBLE)
        self.assertEqual(valor_nuevo["estatus"], Activo.ESTATUS_ASIGNADO)
        self.assertIn("ubicacion", valor_anterior)
        self.assertIn("ubicacion", valor_nuevo)

    def test_determinar_accion_principal_detecta_cambio_estatus(self):
        activo_anterior = Activo.objects.get(pk=self.activo.pk)

        self.activo.estatus = Activo.ESTATUS_ASIGNADO

        accion = determinar_accion_principal(activo_anterior, self.activo)
        self.assertEqual(accion, LogAuditoria.ACCION_CAMBIO_ESTATUS)

    def test_determinar_accion_principal_detecta_cambio_ubicacion(self):
        activo_anterior = Activo.objects.get(pk=self.activo.pk)

        self.activo.ubicacion = self.tienda_destino

        accion = determinar_accion_principal(activo_anterior, self.activo)
        self.assertEqual(accion, LogAuditoria.ACCION_CAMBIO_UBICACION)

    def test_registrar_log_auditoria_crea_registro(self):
        request = self.factory.get("/admin/")
        request.user = self.admin_user
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        log = registrar_log_auditoria(
            usuario=self.admin_user,
            accion=LogAuditoria.ACCION_CREACION,
            entidad="Activo",
            entidad_id=self.activo.pk,
            referencia=self.activo.placa,
            detalle="Se creó el activo.",
            request=request,
        )

        self.assertIsNotNone(log)
        self.assertEqual(LogAuditoria.objects.count(), 1)

        log_db = LogAuditoria.objects.first()
        self.assertEqual(log_db.ip_origen, "127.0.0.1")
        self.assertEqual(log_db.username, "oscar1")
        self.assertEqual(log_db.rol, PerfilUsuario.ROL_ADMINISTRADOR)

    def test_registrar_evento_objeto_crea_log_con_cambio_estatus(self):
        request = self.factory.get("/admin/")
        request.user = self.instalador
        request.META["REMOTE_ADDR"] = "10.10.10.10"

        activo_anterior = Activo.objects.get(pk=self.activo.pk)
        self.activo.estatus = Activo.ESTATUS_ASIGNADO
        self.activo.save()

        log = registrar_evento_objeto(
            usuario=self.instalador,
            accion=LogAuditoria.ACCION_CAMBIO_ESTATUS,
            obj=self.activo,
            obj_anterior=activo_anterior,
            request=request,
            campos_auditar=["estatus", "ubicacion"],
        )

        self.assertIsNotNone(log)

        log_db = LogAuditoria.objects.order_by("-id").first()
        self.assertEqual(log_db.usuario, self.instalador)
        self.assertEqual(log_db.username, "juan")
        self.assertEqual(log_db.rol, PerfilUsuario.ROL_INSTALADOR)
        self.assertEqual(log_db.accion, LogAuditoria.ACCION_CAMBIO_ESTATUS)
        self.assertEqual(log_db.entidad, "Activo")
        self.assertEqual(log_db.referencia, "PLACA-001")
        self.assertEqual(log_db.valor_anterior["estatus"], Activo.ESTATUS_DISPONIBLE)
        self.assertEqual(log_db.valor_nuevo["estatus"], Activo.ESTATUS_ASIGNADO)

    def test_registrar_log_auditoria_regresa_none_si_entidad_es_invalida(self):
        log = registrar_log_auditoria(
            usuario=self.admin_user,
            accion=LogAuditoria.ACCION_CREACION,
            entidad=None,
            detalle="Esto debe fallar de forma segura",
        )

        self.assertIsNone(log)


class LogAuditoriaAdminTests(BaseAuditoriaTestCase):
    def setUp(self):
        super().setUp()
        self.model_admin = LogAuditoriaAdmin(LogAuditoria, self.site)

    def test_superusuario_puede_ver_modulo_auditoria(self):
        request = self.factory.get("/admin/")
        request.user = self.superuser

        self.assertTrue(self.model_admin.has_module_permission(request))
        self.assertTrue(self.model_admin.has_view_permission(request))

    def test_administrador_puede_ver_modulo_auditoria(self):
        request = self.factory.get("/admin/")
        request.user = self.admin_user

        self.assertTrue(self.model_admin.has_module_permission(request))
        self.assertTrue(self.model_admin.has_view_permission(request))

    def test_instalador_no_puede_ver_modulo_auditoria(self):
        request = self.factory.get("/admin/")
        request.user = self.instalador

        self.assertFalse(self.model_admin.has_module_permission(request))
        self.assertFalse(self.model_admin.has_view_permission(request))

    def test_log_auditoria_admin_es_solo_lectura(self):
        request = self.factory.get("/admin/")
        request.user = self.superuser

        self.assertFalse(self.model_admin.has_add_permission(request))
        self.assertFalse(self.model_admin.has_change_permission(request))
        self.assertFalse(self.model_admin.has_delete_permission(request))