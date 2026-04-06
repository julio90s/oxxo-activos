from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.apps import apps
from .middleware import get_current_request


class Tienda(models.Model):
    codigo_cr = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=150)
    plaza = models.CharField(max_length=100)
    direccion = models.CharField(max_length=255)
    ciudad = models.CharField(max_length=100)
    estado = models.CharField(max_length=100)
    observaciones = models.TextField(blank=True, null=True)

    ESTATUS_ACTIVA = "ACTIVA"
    ESTATUS_INACTIVA = "INACTIVA"

    ESTATUS_CHOICES = [
        (ESTATUS_ACTIVA, "Activa"),
        (ESTATUS_INACTIVA, "Inactiva"),
    ]

    estatus = models.CharField(
        max_length=10,
        choices=ESTATUS_CHOICES,
        default=ESTATUS_ACTIVA
    )

    class Meta:
        verbose_name = "Tienda"
        verbose_name_plural = "Tiendas"
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.codigo_cr})"


class Activo(models.Model):
    ESTATUS_DISPONIBLE = "DISPONIBLE"
    ESTATUS_ASIGNADO = "ASIGNADO"
    ESTATUS_INACTIVO = "INACTIVO"
    ESTATUS_BAJA = "BAJA"

    ESTATUS_CHOICES = [
        (ESTATUS_DISPONIBLE, "Disponible"),
        (ESTATUS_ASIGNADO, "Asignado"),
        (ESTATUS_INACTIVO, "Inactivo"),
        (ESTATUS_BAJA, "Baja"),
    ]

    requisicion = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text="Campo informativo"
    )
    placa = models.CharField(max_length=50, unique=True)
    numero_serie = models.CharField(max_length=100, unique=True)
    tipo = models.CharField(max_length=100)
    marca = models.CharField(max_length=100)
    modelo = models.CharField(max_length=100)
    estatus = models.CharField(
        max_length=20,
        choices=ESTATUS_CHOICES,
        default=ESTATUS_DISPONIBLE
    )
    ubicacion = models.ForeignKey(
        Tienda,
        on_delete=models.PROTECT,
        related_name="activos"
    )
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Activo"
        verbose_name_plural = "Activos"
        ordering = ["placa"]

    def __str__(self):
        return f"{self.placa} - {self.tipo} {self.marca} {self.modelo}"


class PerfilUsuario(models.Model):
    ROL_ADMINISTRADOR = "ADMINISTRADOR"
    ROL_INSTALADOR = "INSTALADOR"

    ROL_CHOICES = [
        (ROL_ADMINISTRADOR, "Administrador"),
        (ROL_INSTALADOR, "Instalador"),
    ]

    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="perfil"
    )
    rol = models.CharField(
        max_length=20,
        choices=ROL_CHOICES,
        default=ROL_INSTALADOR
    )

    class Meta:
        verbose_name = "Perfil de usuario"
        verbose_name_plural = "Perfiles de usuario"

    def __str__(self):
        return f"{self.usuario.username} - {self.rol}"


class OrdenTrabajoInstalacion(models.Model):
    ESTATUS_ASIGNADA = "ASIGNADA"
    ESTATUS_EN_PROCESO = "EN_PROCESO"
    ESTATUS_COMPLETADA = "COMPLETADA"
    ESTATUS_CANCELADA = "CANCELADA"

    ESTATUS_CHOICES = [
        (ESTATUS_ASIGNADA, "Asignada"),
        (ESTATUS_EN_PROCESO, "En proceso"),
        (ESTATUS_COMPLETADA, "Completada"),
        (ESTATUS_CANCELADA, "Cancelada"),
    ]

    PRIORIDAD_ALTA = "ALTA"
    PRIORIDAD_MEDIA = "MEDIA"
    PRIORIDAD_BAJA = "BAJA"

    PRIORIDAD_CHOICES = [
        (PRIORIDAD_ALTA, "Alta"),
        (PRIORIDAD_MEDIA, "Media"),
        (PRIORIDAD_BAJA, "Baja"),
    ]

    folio = models.CharField(max_length=30, unique=True, blank=True)
    estatus = models.CharField(
        max_length=20,
        choices=ESTATUS_CHOICES,
        default=ESTATUS_ASIGNADA
    )
    prioridad = models.CharField(
        max_length=10,
        choices=PRIORIDAD_CHOICES,
        default=PRIORIDAD_MEDIA
    )
    descripcion = models.TextField(blank=True, null=True)
    usuario_creador = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="ordenes_creadas"
    )
    usuario_instalador = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="ordenes_asignadas"
    )
    tienda_origen = models.ForeignKey(
        Tienda,
        on_delete=models.PROTECT,
        related_name="ordenes_como_origen"
    )
    tienda_destino = models.ForeignKey(
        Tienda,
        on_delete=models.PROTECT,
        related_name="ordenes_como_destino"
    )
    fecha_programada_instalacion = models.DateField()
    comentarios = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Orden de trabajo de instalación"
        verbose_name_plural = "Órdenes de trabajo de instalación"
        ordering = ["-fecha_creacion"]

    def __str__(self):
        return f"{self.folio} - {self.tienda_destino.nombre}"

    def clean(self):
        if self.tienda_origen and self.tienda_destino:
            if self.tienda_origen == self.tienda_destino:
                raise ValidationError({
                    "tienda_destino": "La tienda destino no puede ser la misma que la tienda de origen."
                })

        if self.pk:
            orden_anterior = OrdenTrabajoInstalacion.objects.get(pk=self.pk)
            estatus_anterior = orden_anterior.estatus
            estatus_nuevo = self.estatus

            transiciones_validas = {
                self.ESTATUS_ASIGNADA: [self.ESTATUS_EN_PROCESO, self.ESTATUS_CANCELADA],
                self.ESTATUS_EN_PROCESO: [self.ESTATUS_COMPLETADA, self.ESTATUS_CANCELADA],
                self.ESTATUS_COMPLETADA: [],
                self.ESTATUS_CANCELADA: [],
            }

            if estatus_anterior != estatus_nuevo:
                if estatus_nuevo not in transiciones_validas.get(estatus_anterior, []):
                    raise ValidationError({
                        "estatus": f"No se permite cambiar una orden de '{estatus_anterior}' a '{estatus_nuevo}'."
                    })

    def _aplicar_logica_estatus_activos(self, estatus_anterior):
        detalles = self.detalles.select_related("activo").all()

        if self.estatus == self.ESTATUS_COMPLETADA:
            for detalle in detalles:
                activo = detalle.activo
                activo.ubicacion = self.tienda_destino
                activo.estatus = Activo.ESTATUS_DISPONIBLE
                activo.save(update_fields=["ubicacion", "estatus"])

        elif self.estatus == self.ESTATUS_CANCELADA:
            for detalle in detalles:
                activo = detalle.activo
                activo.estatus = Activo.ESTATUS_DISPONIBLE
                activo.save(update_fields=["estatus"])

        elif self.estatus in [self.ESTATUS_ASIGNADA, self.ESTATUS_EN_PROCESO]:
            for detalle in detalles:
                activo = detalle.activo
                if activo.estatus != Activo.ESTATUS_ASIGNADO:
                    activo.estatus = Activo.ESTATUS_ASIGNADO
                    activo.save(update_fields=["estatus"])

    def save(self, *args, **kwargs):
        if not self.folio:
            ultimo_id = OrdenTrabajoInstalacion.objects.count() + 1
            self.folio = f"OTI-{ultimo_id:05d}"

        self.full_clean()

        estatus_anterior = None
        if self.pk:
            estatus_anterior = OrdenTrabajoInstalacion.objects.get(pk=self.pk).estatus

        super().save(*args, **kwargs)

        if estatus_anterior != self.estatus:
            self._aplicar_logica_estatus_activos(estatus_anterior)


class DetalleOrdenInstalacion(models.Model):
    orden_instalacion = models.ForeignKey(
        OrdenTrabajoInstalacion,
        on_delete=models.CASCADE,
        related_name="detalles"
    )
    activo = models.ForeignKey(
        Activo,
        on_delete=models.PROTECT,
        related_name="detalles_orden"
    )

    class Meta:
        verbose_name = "Detalle de orden de instalación"
        verbose_name_plural = "Detalles de orden de instalación"
        constraints = [
            models.UniqueConstraint(
                fields=["orden_instalacion", "activo"],
                name="unique_activo_por_orden"
            )
        ]

    def __str__(self):
        return f"{self.orden_instalacion.folio} - {self.activo.placa}"

    def clean(self):
        super().clean()

        if not self.activo_id:
            return

        orden = getattr(self, "orden_instalacion", None)

        if orden and orden.tienda_origen_id and self.activo.ubicacion_id != orden.tienda_origen_id:
            raise ValidationError({
                "activo": (
                    f"El activo {self.activo.placa} está en "
                    f"'{self.activo.ubicacion}', no en la tienda de origen seleccionada."
                )
            })

        if not self.orden_instalacion_id:
            if self.activo.estatus != Activo.ESTATUS_DISPONIBLE:
                raise ValidationError({
                    "activo": f"El activo {self.activo} no está disponible."
                })
            return

        existe = DetalleOrdenInstalacion.objects.filter(
            orden_instalacion_id=self.orden_instalacion_id,
            activo_id=self.activo_id
        ).exclude(pk=self.pk).exists()

        if existe:
            raise ValidationError({
                "activo": "Este activo ya fue agregado a esta orden."
            })

        if self.activo.estatus != Activo.ESTATUS_DISPONIBLE:
            detalle_actual = DetalleOrdenInstalacion.objects.filter(
                pk=self.pk,
                activo_id=self.activo_id
            ).exists() if self.pk else False

            if not detalle_actual:
                raise ValidationError({
                    "activo": f"El activo {self.activo} no está disponible."
                })

    def save(self, *args, **kwargs):
        es_nuevo = self.pk is None

        self.full_clean()
        super().save(*args, **kwargs)

        if es_nuevo and self.activo.estatus != Activo.ESTATUS_ASIGNADO:
            self.activo.estatus = Activo.ESTATUS_ASIGNADO
            self.activo.save(update_fields=["estatus"])

    def delete(self, *args, **kwargs):
        activo = self.activo
        super().delete(*args, **kwargs)

        activo.estatus = Activo.ESTATUS_DISPONIBLE
        activo.save(update_fields=["estatus"])


class OrdenTrabajoMantenimiento(models.Model):
    ESTATUS_ASIGNADA = "ASIGNADA"
    ESTATUS_EN_REVISION = "EN_REVISION"
    ESTATUS_EN_MANTENIMIENTO = "EN_MANTENIMIENTO"
    ESTATUS_COMPLETADA = "COMPLETADA"
    ESTATUS_CANCELADA = "CANCELADA"

    ESTATUS_CHOICES = [
        (ESTATUS_ASIGNADA, "Asignada"),
        (ESTATUS_EN_REVISION, "En revisión"),
        (ESTATUS_EN_MANTENIMIENTO, "En mantenimiento"),
        (ESTATUS_COMPLETADA, "Completada"),
        (ESTATUS_CANCELADA, "Cancelada"),
    ]

    TIPO_PREVENTIVO = "PREVENTIVO"
    TIPO_CORRECTIVO = "CORRECTIVO"

    TIPO_CHOICES = [
        (TIPO_PREVENTIVO, "Preventivo"),
        (TIPO_CORRECTIVO, "Correctivo"),
    ]

    RESULTADO_REPARADO = "REPARADO"
    RESULTADO_NO_REPARABLE = "NO_REPARABLE"
    RESULTADO_PENDIENTE = "PENDIENTE"

    RESULTADO_CHOICES = [
        (RESULTADO_REPARADO, "Reparado"),
        (RESULTADO_NO_REPARABLE, "No reparable"),
        (RESULTADO_PENDIENTE, "Pendiente"),
    ]

    folio = models.CharField(max_length=30, unique=True, blank=True)
    estatus = models.CharField(
        max_length=25,
        choices=ESTATUS_CHOICES,
        default=ESTATUS_ASIGNADA
    )
    tipo_mantenimiento = models.CharField(
        max_length=20,
        choices=TIPO_CHOICES
    )
    activo = models.ForeignKey(
        Activo,
        on_delete=models.PROTECT,
        related_name="ordenes_mantenimiento"
    )
    usuario_creador = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="mantenimientos_creados"
    )
    tecnico_asignado = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="mantenimientos_asignados"
    )
    motivo_falla = models.TextField(blank=True, null=True)
    diagnostico = models.TextField(blank=True, null=True)
    trabajo_realizado = models.TextField(blank=True, null=True)
    resultado = models.CharField(
        max_length=20,
        choices=RESULTADO_CHOICES,
        blank=True,
        null=True
    )
    fecha_programada = models.DateField(blank=True, null=True)
    fecha_inicio = models.DateTimeField(blank=True, null=True)
    fecha_fin = models.DateTimeField(blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Orden de mantenimiento"
        verbose_name_plural = "Órdenes de mantenimiento"
        ordering = ["-fecha_creacion"]

    def __str__(self):
        return f"{self.folio or 'SIN-FOLIO'} - {self.activo.placa}"

    def clean(self):
        super().clean()

        if not self.activo_id:
            return

        if not self.pk and self.activo.estatus in [Activo.ESTATUS_INACTIVO, Activo.ESTATUS_BAJA]:
            raise ValidationError({
                "activo": "No se puede mandar a mantenimiento un activo inactivo o dado de baja."
            })

        qs_activas = OrdenTrabajoMantenimiento.objects.filter(
            activo=self.activo,
            estatus__in=[
                self.ESTATUS_ASIGNADA,
                self.ESTATUS_EN_REVISION,
                self.ESTATUS_EN_MANTENIMIENTO,
            ]
        )

        if self.pk:
            qs_activas = qs_activas.exclude(pk=self.pk)

        if qs_activas.exists():
            raise ValidationError({
                "activo": "Este activo ya tiene una orden de mantenimiento activa."
            })

        if self.pk:
            anterior = OrdenTrabajoMantenimiento.objects.get(pk=self.pk)

            transiciones_validas = {
                self.ESTATUS_ASIGNADA: [self.ESTATUS_EN_REVISION, self.ESTATUS_CANCELADA],
                self.ESTATUS_EN_REVISION: [self.ESTATUS_EN_MANTENIMIENTO, self.ESTATUS_CANCELADA],
                self.ESTATUS_EN_MANTENIMIENTO: [self.ESTATUS_COMPLETADA, self.ESTATUS_CANCELADA],
                self.ESTATUS_COMPLETADA: [],
                self.ESTATUS_CANCELADA: [],
            }

            if anterior.estatus != self.estatus:
                if self.estatus not in transiciones_validas.get(anterior.estatus, []):
                    raise ValidationError({
                        "estatus": f"No se permite cambiar una orden de '{anterior.estatus}' a '{self.estatus}'."
                    })

        if self.estatus == self.ESTATUS_COMPLETADA and not self.resultado:
            raise ValidationError({
                "resultado": "Debes indicar el resultado del mantenimiento al completar la orden."
            })

    def _aplicar_logica_activo(self):
        activo = self.activo

        if self.estatus in [self.ESTATUS_EN_REVISION, self.ESTATUS_EN_MANTENIMIENTO]:
            if activo.estatus != Activo.ESTATUS_INACTIVO:
                activo.estatus = Activo.ESTATUS_INACTIVO
                activo.save(update_fields=["estatus"])

        elif self.estatus == self.ESTATUS_COMPLETADA:
            if self.resultado == self.RESULTADO_REPARADO:
                activo.estatus = Activo.ESTATUS_DISPONIBLE
            elif self.resultado in [self.RESULTADO_NO_REPARABLE, self.RESULTADO_PENDIENTE]:
                activo.estatus = Activo.ESTATUS_INACTIVO

            activo.save(update_fields=["estatus"])

        elif self.estatus in [self.ESTATUS_ASIGNADA, self.ESTATUS_CANCELADA]:
            if activo.estatus == Activo.ESTATUS_INACTIVO:
                activo.estatus = Activo.ESTATUS_DISPONIBLE
                activo.save(update_fields=["estatus"])

    def save(self, *args, **kwargs):
        self.full_clean()

        super().save(*args, **kwargs)

        if not self.folio:
            self.folio = f"OTM-{self.pk:05d}"
            type(self).objects.filter(pk=self.pk).update(folio=self.folio)

        self._aplicar_logica_activo()


class OrdenTrabajoBaja(models.Model):
    ESTATUS_CREADA = "CREADA"
    ESTATUS_ASIGNADA = "ASIGNADA"
    ESTATUS_RECOGIDA = "RECOGIDA"
    ESTATUS_RECIBIDA_EN_CENTRAL = "RECIBIDA_EN_CENTRAL"
    ESTATUS_COMPLETADA = "COMPLETADA"
    ESTATUS_CANCELADA = "CANCELADA"

    ESTATUS_CHOICES = [
        (ESTATUS_CREADA, "Creada"),
        (ESTATUS_ASIGNADA, "Asignada"),
        (ESTATUS_RECOGIDA, "Recogida"),
        (ESTATUS_RECIBIDA_EN_CENTRAL, "Recibida en central"),
        (ESTATUS_COMPLETADA, "Completada"),
        (ESTATUS_CANCELADA, "Cancelada"),
    ]

    MOTIVO_DANIO_IRREPARABLE = "DANIO_IRREPARABLE"
    MOTIVO_OBSOLESCENCIA = "OBSOLESCENCIA"
    MOTIVO_ROBO_EXTRAVIO = "ROBO_EXTRAVIO"
    MOTIVO_FIN_DE_VIDA_UTIL = "FIN_DE_VIDA_UTIL"
    MOTIVO_NO_FUNCIONAL = "NO_FUNCIONAL"
    MOTIVO_OTRO = "OTRO"

    MOTIVO_CHOICES = [
        (MOTIVO_DANIO_IRREPARABLE, "Daño irreparable"),
        (MOTIVO_OBSOLESCENCIA, "Obsolescencia"),
        (MOTIVO_ROBO_EXTRAVIO, "Robo o extravío"),
        (MOTIVO_FIN_DE_VIDA_UTIL, "Fin de vida útil"),
        (MOTIVO_NO_FUNCIONAL, "No funcional"),
        (MOTIVO_OTRO, "Otro"),
    ]

    folio = models.CharField(max_length=30, unique=True, blank=True)
    estatus = models.CharField(
        max_length=30,
        choices=ESTATUS_CHOICES,
        default=ESTATUS_CREADA
    )
    motivo_baja = models.CharField(
        max_length=30,
        choices=MOTIVO_CHOICES
    )
    motivo_detalle = models.TextField(blank=True, null=True)

    usuario_creador = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="ordenes_baja_creadas"
    )
    tecnico_asignado = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="ordenes_baja_asignadas",
        blank=True,
        null=True
    )

    tienda_central = models.ForeignKey(
        Tienda,
        on_delete=models.PROTECT,
        related_name="ordenes_baja_central"
    )

    fecha_programada_recoleccion = models.DateField(blank=True, null=True)
    fecha_recogida = models.DateTimeField(blank=True, null=True)
    fecha_recibida_central = models.DateTimeField(blank=True, null=True)
    fecha_completada = models.DateTimeField(blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Orden de baja"
        verbose_name_plural = "Órdenes de baja"
        ordering = ["-fecha_creacion"]

    def __str__(self):
        return f"{self.folio or 'SIN-FOLIO'} - {self.get_estatus_display()}"

    def clean(self):
        super().clean()

        if self.estatus == self.ESTATUS_ASIGNADA and not self.tecnico_asignado:
            raise ValidationError({
                "tecnico_asignado": "Debes asignar un técnico antes de pasar la orden a ASIGNADA."
            })

        if self.pk:
            anterior = OrdenTrabajoBaja.objects.get(pk=self.pk)

            transiciones_validas = {
                self.ESTATUS_CREADA: [self.ESTATUS_ASIGNADA, self.ESTATUS_CANCELADA],
                self.ESTATUS_ASIGNADA: [self.ESTATUS_RECOGIDA, self.ESTATUS_CANCELADA],
                self.ESTATUS_RECOGIDA: [self.ESTATUS_RECIBIDA_EN_CENTRAL, self.ESTATUS_CANCELADA],
                self.ESTATUS_RECIBIDA_EN_CENTRAL: [self.ESTATUS_COMPLETADA],
                self.ESTATUS_COMPLETADA: [],
                self.ESTATUS_CANCELADA: [],
            }

            if anterior.estatus != self.estatus:
                if self.estatus not in transiciones_validas.get(anterior.estatus, []):
                    raise ValidationError({
                        "estatus": (
                            f"No se permite cambiar una orden de "
                            f"'{anterior.estatus}' a '{self.estatus}'."
                        )
                    })

    def _registrar_log_auditoria(self, accion):
        """
        Hook defensivo: si existe un modelo LogAuditoria con campos compatibles,
        intenta registrar el evento. Si no existe, no rompe el sistema.
        """
        try:
            LogAuditoria = apps.get_model("core", "LogAuditoria")
        except LookupError:
            return

        payload = {}

        campos = {f.name for f in LogAuditoria._meta.fields}

        if "usuario" in campos:
            payload["usuario"] = self.usuario_creador
        if "accion" in campos:
            payload["accion"] = accion
        if "entidad" in campos:
            payload["entidad"] = "OrdenTrabajoBaja"
        if "detalle" in campos:
            payload["detalle"] = f"{self.folio} - {self.estatus}"
        if "fecha_evento" in campos:
            payload["fecha_evento"] = timezone.now()

        try:
            if payload:
                LogAuditoria.objects.create(**payload)
        except Exception:
            pass

    def _aplicar_logica_activos(self):
        detalles = self.detalles_baja.select_related("activo").all()

        for detalle in detalles:
            activo = detalle.activo
            campos_a_guardar = []

            if self.estatus == self.ESTATUS_RECOGIDA:
                if activo.estatus != Activo.ESTATUS_ASIGNADO:
                    activo.estatus = Activo.ESTATUS_ASIGNADO
                    campos_a_guardar.append("estatus")

            elif self.estatus == self.ESTATUS_RECIBIDA_EN_CENTRAL:
                if activo.ubicacion_id != self.tienda_central_id:
                    activo.ubicacion = self.tienda_central
                    campos_a_guardar.append("ubicacion")

            elif self.estatus == self.ESTATUS_COMPLETADA:
                if activo.ubicacion_id != self.tienda_central_id:
                    activo.ubicacion = self.tienda_central
                    campos_a_guardar.append("ubicacion")

                if activo.estatus != Activo.ESTATUS_BAJA:
                    activo.estatus = Activo.ESTATUS_BAJA
                    campos_a_guardar.append("estatus")

            elif self.estatus == self.ESTATUS_CANCELADA:
                if activo.estatus != Activo.ESTATUS_DISPONIBLE:
                    activo.estatus = Activo.ESTATUS_DISPONIBLE
                    campos_a_guardar.append("estatus")

            if campos_a_guardar:
                activo.save(update_fields=campos_a_guardar)

    def save(self, *args, **kwargs):
        es_nueva = self.pk is None
        estatus_anterior = None

        if self.pk:
            estatus_anterior = OrdenTrabajoBaja.objects.get(pk=self.pk).estatus

        if not self.folio:
            super().save(*args, **kwargs)
            self.folio = f"OTB-{self.pk:05d}"
            self.full_clean()
            type(self).objects.filter(pk=self.pk).update(folio=self.folio)
        else:
            self.full_clean()
            super().save(*args, **kwargs)
########
        if estatus_anterior != self.estatus:
            if self.estatus == self.ESTATUS_RECOGIDA and not self.fecha_recogida:
                self.fecha_recogida = timezone.now()
                type(self).objects.filter(pk=self.pk).update(fecha_recogida=self.fecha_recogida)

            if self.estatus == self.ESTATUS_RECIBIDA_EN_CENTRAL and not self.fecha_recibida_central:
                self.fecha_recibida_central = timezone.now()
                type(self).objects.filter(
                    pk=self.pk
                ).update(fecha_recibida_central=self.fecha_recibida_central)

            if self.estatus == self.ESTATUS_COMPLETADA and not self.fecha_completada:
                self.fecha_completada = timezone.now()
                type(self).objects.filter(pk=self.pk).update(fecha_completada=self.fecha_completada)

            self._aplicar_logica_activos()


class DetalleOrdenTrabajoBaja(models.Model):
    orden_baja = models.ForeignKey(
        OrdenTrabajoBaja,
        on_delete=models.CASCADE,
        related_name="detalles_baja"
    )
    activo = models.ForeignKey(
        Activo,
        on_delete=models.PROTECT,
        related_name="detalles_orden_baja"
    )
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Detalle de orden de baja"
        verbose_name_plural = "Detalles de orden de baja"
        constraints = [
            models.UniqueConstraint(
                fields=["orden_baja", "activo"],
                name="unique_activo_por_orden_baja"
            )
        ]

    def __str__(self):
        return f"{self.orden_baja.folio} - {self.activo.placa}"

    def clean(self):
        super().clean()

        if not self.activo_id:
            return

        if self.activo.estatus == Activo.ESTATUS_BAJA:
            raise ValidationError({
                "activo": "Este activo ya está dado de baja."
            })

        existe_misma_orden = DetalleOrdenTrabajoBaja.objects.filter(
            orden_baja_id=self.orden_baja_id,
            activo_id=self.activo_id
        ).exclude(pk=self.pk).exists()

        if existe_misma_orden:
            raise ValidationError({
                "activo": "Este activo ya fue agregado a esta orden de baja."
            })

        ordenes_baja_activas = DetalleOrdenTrabajoBaja.objects.filter(
            activo_id=self.activo_id,
            orden_baja__estatus__in=[
                OrdenTrabajoBaja.ESTATUS_CREADA,
                OrdenTrabajoBaja.ESTATUS_ASIGNADA,
                OrdenTrabajoBaja.ESTATUS_RECOGIDA,
                OrdenTrabajoBaja.ESTATUS_RECIBIDA_EN_CENTRAL,
            ]
        ).exclude(pk=self.pk)

        if self.pk:
            ordenes_baja_activas = ordenes_baja_activas.exclude(orden_baja_id=self.orden_baja_id)

        if ordenes_baja_activas.exists():
            raise ValidationError({
                "activo": "Este activo ya tiene una orden de baja activa."
            })

        orden_mantenimiento_activa = OrdenTrabajoMantenimiento.objects.filter(
            activo_id=self.activo_id,
            estatus__in=[
                OrdenTrabajoMantenimiento.ESTATUS_ASIGNADA,
                OrdenTrabajoMantenimiento.ESTATUS_EN_REVISION,
                OrdenTrabajoMantenimiento.ESTATUS_EN_MANTENIMIENTO,
            ]
        ).exists()

        if orden_mantenimiento_activa:
            raise ValidationError({
                "activo": "Este activo tiene una orden de mantenimiento activa."
            })

        orden_instalacion_activa = DetalleOrdenInstalacion.objects.filter(
            activo_id=self.activo_id,
            orden_instalacion__estatus__in=[
                OrdenTrabajoInstalacion.ESTATUS_ASIGNADA,
                OrdenTrabajoInstalacion.ESTATUS_EN_PROCESO,
            ]
        )

        if self.pk:
            orden_instalacion_activa = orden_instalacion_activa.exclude(pk=self.pk)

        if orden_instalacion_activa.exists():
            raise ValidationError({
                "activo": "Este activo tiene una orden de instalación activa."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

class OrdenTrabajoTraspaso(models.Model):
    ESTATUS_CREADA = "CREADA"
    ESTATUS_ASIGNADA = "ASIGNADA"
    ESTATUS_EN_TRANSITO = "EN_TRANSITO"
    ESTATUS_COMPLETADA = "COMPLETADA"
    ESTATUS_CANCELADA = "CANCELADA"

    ESTATUS_CHOICES = [
        (ESTATUS_CREADA, "Creada"),
        (ESTATUS_ASIGNADA, "Asignada"),
        (ESTATUS_EN_TRANSITO, "En tránsito"),
        (ESTATUS_COMPLETADA, "Completada"),
        (ESTATUS_CANCELADA, "Cancelada"),
    ]

    folio = models.CharField(max_length=30, unique=True, blank=True)
    estatus = models.CharField(
        max_length=20,
        choices=ESTATUS_CHOICES,
        default=ESTATUS_CREADA
    )

    usuario_creador = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="ordenes_traspaso_creadas"
    )
    tecnico_asignado = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="ordenes_traspaso_asignadas",
        blank=True,
        null=True
    )

    tienda_origen = models.ForeignKey(
        Tienda,
        on_delete=models.PROTECT,
        related_name="traspasos_como_origen"
    )
    tienda_destino = models.ForeignKey(
        Tienda,
        on_delete=models.PROTECT,
        related_name="traspasos_como_destino"
    )

    fecha_programada_traspaso = models.DateField(blank=True, null=True)
    fecha_salida = models.DateTimeField(blank=True, null=True)
    fecha_recepcion = models.DateTimeField(blank=True, null=True)
    fecha_completada = models.DateTimeField(blank=True, null=True)

    observaciones = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Orden de traspaso"
        verbose_name_plural = "Órdenes de traspaso"
        ordering = ["-fecha_creacion"]

    def __str__(self):
        return f"{self.folio or 'SIN-FOLIO'} - {self.tienda_origen} -> {self.tienda_destino}"

    def clean(self):
        super().clean()

        if self.tienda_origen_id and self.tienda_destino_id:
            if self.tienda_origen_id == self.tienda_destino_id:
                raise ValidationError({
                    "tienda_destino": "La tienda destino no puede ser la misma que la tienda origen."
                })

        if self.estatus in [self.ESTATUS_ASIGNADA, self.ESTATUS_EN_TRANSITO] and not self.tecnico_asignado:
            raise ValidationError({
                "tecnico_asignado": "Debes asignar un técnico antes de avanzar la orden."
            })

        if self.pk:
            anterior = OrdenTrabajoTraspaso.objects.get(pk=self.pk)

            transiciones_validas = {
                self.ESTATUS_CREADA: [self.ESTATUS_ASIGNADA, self.ESTATUS_CANCELADA],
                self.ESTATUS_ASIGNADA: [self.ESTATUS_EN_TRANSITO, self.ESTATUS_CANCELADA],
                self.ESTATUS_EN_TRANSITO: [self.ESTATUS_COMPLETADA, self.ESTATUS_CANCELADA],
                self.ESTATUS_COMPLETADA: [],
                self.ESTATUS_CANCELADA: [],
            }

            if anterior.estatus != self.estatus:
                if self.estatus not in transiciones_validas.get(anterior.estatus, []):
                    raise ValidationError({
                        "estatus": (
                            f"No se permite cambiar una orden de "
                            f"'{anterior.estatus}' a '{self.estatus}'."
                        )
                    })

        if self.estatus == self.ESTATUS_COMPLETADA and self.pk and not self.detalles_traspaso.exists():
            raise ValidationError({
                "estatus": "No puedes completar una orden de traspaso sin activos en el detalle."
            })

    def _registrar_log_auditoria(self, accion):
        try:
            LogAuditoria = apps.get_model("core", "LogAuditoria")
        except LookupError:
            return

        payload = {}
        campos = {f.name for f in LogAuditoria._meta.fields}

        if "usuario" in campos:
            payload["usuario"] = self.usuario_creador
        if "accion" in campos:
            payload["accion"] = accion
        if "entidad" in campos:
            payload["entidad"] = "OrdenTrabajoTraspaso"
        if "detalle" in campos:
            payload["detalle"] = (
                f"{self.folio} - {self.estatus} - "
                f"{self.tienda_origen} -> {self.tienda_destino}"
            )
        if "fecha_evento" in campos:
            payload["fecha_evento"] = timezone.now()

        try:
            if payload:
                LogAuditoria.objects.create(**payload)
        except Exception:
            pass

    def _aplicar_logica_activos(self):
        detalles = self.detalles_traspaso.select_related("activo").all()

        for detalle in detalles:
            activo = detalle.activo
            campos_a_guardar = []

            if self.estatus in [self.ESTATUS_ASIGNADA, self.ESTATUS_EN_TRANSITO]:
                if activo.estatus != Activo.ESTATUS_ASIGNADO:
                    activo.estatus = Activo.ESTATUS_ASIGNADO
                    campos_a_guardar.append("estatus")

            elif self.estatus == self.ESTATUS_COMPLETADA:
                if activo.ubicacion_id != self.tienda_destino_id:
                    activo.ubicacion = self.tienda_destino
                    campos_a_guardar.append("ubicacion")

                if activo.estatus != Activo.ESTATUS_DISPONIBLE:
                    activo.estatus = Activo.ESTATUS_DISPONIBLE
                    campos_a_guardar.append("estatus")

            elif self.estatus == self.ESTATUS_CANCELADA:
                if activo.ubicacion_id != self.tienda_origen_id:
                    activo.ubicacion = self.tienda_origen
                    campos_a_guardar.append("ubicacion")

                if activo.estatus != Activo.ESTATUS_DISPONIBLE:
                    activo.estatus = Activo.ESTATUS_DISPONIBLE
                    campos_a_guardar.append("estatus")

            if campos_a_guardar:
                activo.save(update_fields=campos_a_guardar)

    def save(self, *args, **kwargs):
        es_nueva = self.pk is None
        estatus_anterior = None

        if self.pk:
            estatus_anterior = OrdenTrabajoTraspaso.objects.get(pk=self.pk).estatus

        if not self.folio:
            super().save(*args, **kwargs)
            self.folio = f"OTT-{self.pk:05d}"
            self.full_clean()
            type(self).objects.filter(pk=self.pk).update(folio=self.folio)
        else:
            self.full_clean()
            super().save(*args, **kwargs)
########
        if estatus_anterior != self.estatus:
            if self.estatus == self.ESTATUS_EN_TRANSITO and not self.fecha_salida:
                self.fecha_salida = timezone.now()
                type(self).objects.filter(pk=self.pk).update(fecha_salida=self.fecha_salida)

            if self.estatus == self.ESTATUS_COMPLETADA:
                ahora = timezone.now()

                if not self.fecha_recepcion:
                    self.fecha_recepcion = ahora

                if not self.fecha_completada:
                    self.fecha_completada = ahora

                type(self).objects.filter(pk=self.pk).update(
                    fecha_recepcion=self.fecha_recepcion,
                    fecha_completada=self.fecha_completada
                )

            self._aplicar_logica_activos()


class DetalleOrdenTrabajoTraspaso(models.Model):
    orden_traspaso = models.ForeignKey(
        OrdenTrabajoTraspaso,
        on_delete=models.CASCADE,
        related_name="detalles_traspaso"
    )
    activo = models.ForeignKey(
        Activo,
        on_delete=models.PROTECT,
        related_name="detalles_orden_traspaso"
    )
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Detalle de orden de traspaso"
        verbose_name_plural = "Detalles de orden de traspaso"
        constraints = [
            models.UniqueConstraint(
                fields=["orden_traspaso", "activo"],
                name="unique_activo_por_orden_traspaso"
            )
        ]

    def __str__(self):
        return f"{self.orden_traspaso.folio} - {self.activo.placa}"

    def clean(self):
        super().clean()

        if not self.activo_id:
            return

        orden = getattr(self, "orden_traspaso", None)

        if not orden:
            return

        if self.activo.estatus == Activo.ESTATUS_BAJA:
            raise ValidationError({
                "activo": "No se puede traspasar un activo dado de baja."
            })

        if self.activo.estatus == Activo.ESTATUS_INACTIVO:
            raise ValidationError({
                "activo": "No se puede traspasar un activo inactivo o en mantenimiento."
            })

        if orden.tienda_origen_id and self.activo.ubicacion_id != orden.tienda_origen_id:
            raise ValidationError({
                "activo": (
                    f"El activo {self.activo.placa} pertenece a "
                    f"'{self.activo.ubicacion}' y no a la tienda origen seleccionada."
                )
            })

        existe_misma_orden = DetalleOrdenTrabajoTraspaso.objects.filter(
            orden_traspaso_id=self.orden_traspaso_id,
            activo_id=self.activo_id
        ).exclude(pk=self.pk).exists()

        if existe_misma_orden:
            raise ValidationError({
                "activo": "Este activo ya fue agregado a esta orden de traspaso."
            })

        traspaso_activo = DetalleOrdenTrabajoTraspaso.objects.filter(
            activo_id=self.activo_id,
            orden_traspaso__estatus__in=[
                OrdenTrabajoTraspaso.ESTATUS_CREADA,
                OrdenTrabajoTraspaso.ESTATUS_ASIGNADA,
                OrdenTrabajoTraspaso.ESTATUS_EN_TRANSITO,
            ]
        ).exclude(pk=self.pk)

        if self.pk:
            traspaso_activo = traspaso_activo.exclude(orden_traspaso_id=self.orden_traspaso_id)

        if traspaso_activo.exists():
            raise ValidationError({
                "activo": "Este activo ya tiene una orden de traspaso activa."
            })

        mantenimiento_activo = OrdenTrabajoMantenimiento.objects.filter(
            activo_id=self.activo_id,
            estatus__in=[
                OrdenTrabajoMantenimiento.ESTATUS_ASIGNADA,
                OrdenTrabajoMantenimiento.ESTATUS_EN_REVISION,
                OrdenTrabajoMantenimiento.ESTATUS_EN_MANTENIMIENTO,
            ]
        ).exists()

        if mantenimiento_activo:
            raise ValidationError({
                "activo": "Este activo tiene una orden de mantenimiento activa."
            })

        baja_activa = DetalleOrdenTrabajoBaja.objects.filter(
            activo_id=self.activo_id,
            orden_baja__estatus__in=[
                OrdenTrabajoBaja.ESTATUS_CREADA,
                OrdenTrabajoBaja.ESTATUS_ASIGNADA,
                OrdenTrabajoBaja.ESTATUS_RECOGIDA,
                OrdenTrabajoBaja.ESTATUS_RECIBIDA_EN_CENTRAL,
            ]
        ).exclude(pk=self.pk)

        if baja_activa.exists():
            raise ValidationError({
                "activo": "Este activo tiene una orden de baja activa."
            })

        instalacion_activa = DetalleOrdenInstalacion.objects.filter(
            activo_id=self.activo_id,
            orden_instalacion__estatus__in=[
                OrdenTrabajoInstalacion.ESTATUS_ASIGNADA,
                OrdenTrabajoInstalacion.ESTATUS_EN_PROCESO,
            ]
        ).exclude(pk=self.pk)

        if instalacion_activa.exists():
            raise ValidationError({
                "activo": "Este activo tiene una orden de instalación activa."
            })

        if self.activo.estatus == Activo.ESTATUS_ASIGNADO:
            detalle_actual = DetalleOrdenTrabajoTraspaso.objects.filter(
                pk=self.pk,
                activo_id=self.activo_id
            ).exists() if self.pk else False

            if not detalle_actual:
                raise ValidationError({
                    "activo": "Este activo ya está asignado a otro proceso activo."
                })

    def save(self, *args, **kwargs):
        es_nuevo = self.pk is None

        self.full_clean()
        super().save(*args, **kwargs)

        if es_nuevo and self.activo.estatus != Activo.ESTATUS_ASIGNADO:
            self.activo.estatus = Activo.ESTATUS_ASIGNADO
            self.activo.save(update_fields=["estatus"])

    def delete(self, *args, **kwargs):
        activo = self.activo
        orden = self.orden_traspaso

        super().delete(*args, **kwargs)

        if orden.estatus in [
            OrdenTrabajoTraspaso.ESTATUS_CREADA,
            OrdenTrabajoTraspaso.ESTATUS_ASIGNADA,
            OrdenTrabajoTraspaso.ESTATUS_EN_TRANSITO,
        ]:
            activo.estatus = Activo.ESTATUS_DISPONIBLE

            if orden.tienda_origen_id and activo.ubicacion_id != orden.tienda_origen_id:
                activo.ubicacion = orden.tienda_origen
                activo.save(update_fields=["estatus", "ubicacion"])
            else:
                activo.save(update_fields=["estatus"])

# auditorias-----------------------------------------------------------------
class LogAuditoria(models.Model):
    ACCION_CREACION = "CREACION"
    ACCION_EDICION = "EDICION"
    ACCION_ELIMINACION = "ELIMINACION"
    ACCION_CAMBIO_ESTATUS = "CAMBIO_ESTATUS"
    ACCION_CAMBIO_UBICACION = "CAMBIO_UBICACION"
    ACCION_ASIGNACION_TECNICO = "ASIGNACION_TECNICO"
    ACCION_AGREGAR_DETALLE = "AGREGAR_DETALLE"
    ACCION_ELIMINAR_DETALLE = "ELIMINAR_DETALLE"
    ACCION_CANCELACION = "CANCELACION"
    ACCION_FINALIZACION = "FINALIZACION"

    # Compatibilidad con hooks ya existentes
    ACCION_CREACION_ORDEN_BAJA = "CREACION_ORDEN_BAJA"
    ACCION_CAMBIO_ESTATUS_ORDEN_BAJA = "CAMBIO_ESTATUS_ORDEN_BAJA"
    ACCION_CREACION_ORDEN_TRASPASO = "CREACION_ORDEN_TRASPASO"
    ACCION_CAMBIO_ESTATUS_ORDEN_TRASPASO = "CAMBIO_ESTATUS_ORDEN_TRASPASO"

    ACCION_CHOICES = [
        (ACCION_CREACION, "Creación"),
        (ACCION_EDICION, "Edición"),
        (ACCION_ELIMINACION, "Eliminación"),
        (ACCION_CAMBIO_ESTATUS, "Cambio de estatus"),
        (ACCION_CAMBIO_UBICACION, "Cambio de ubicación"),
        (ACCION_ASIGNACION_TECNICO, "Asignación de técnico"),
        (ACCION_AGREGAR_DETALLE, "Agregar detalle"),
        (ACCION_ELIMINAR_DETALLE, "Eliminar detalle"),
        (ACCION_CANCELACION, "Cancelación"),
        (ACCION_FINALIZACION, "Finalización"),
        (ACCION_CREACION_ORDEN_BAJA, "Creación de orden de baja"),
        (ACCION_CAMBIO_ESTATUS_ORDEN_BAJA, "Cambio de estatus de orden de baja"),
        (ACCION_CREACION_ORDEN_TRASPASO, "Creación de orden de traspaso"),
        (ACCION_CAMBIO_ESTATUS_ORDEN_TRASPASO, "Cambio de estatus de orden de traspaso"),
    ]

    usuario = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="logs_auditoria"
    )
    username = models.CharField(max_length=150, blank=True)
    rol = models.CharField(max_length=30, blank=True)

    accion = models.CharField(
        max_length=50,
        choices=ACCION_CHOICES,
        db_index=True
    )

    entidad = models.CharField(max_length=100, db_index=True)
    entidad_id = models.PositiveIntegerField(null=True, blank=True, db_index=True)
    referencia = models.CharField(max_length=150, blank=True, db_index=True)

    detalle = models.TextField()
    valor_anterior = models.JSONField(null=True, blank=True)
    valor_nuevo = models.JSONField(null=True, blank=True)

    ip_origen = models.GenericIPAddressField(null=True, blank=True)
    observaciones = models.TextField(blank=True, null=True)

    fecha_evento = models.DateTimeField(
        default=timezone.now,
        db_index=True
    )

    class Meta:
        verbose_name = "Log de auditoría"
        verbose_name_plural = "Logs de auditoría"
        ordering = ["-fecha_evento"]
        indexes = [
            models.Index(fields=["fecha_evento"]),
            models.Index(fields=["accion"]),
            models.Index(fields=["entidad"]),
            models.Index(fields=["referencia"]),
        ]

    def __str__(self):
        return f"{self.fecha_evento:%Y-%m-%d %H:%M:%S} - {self.accion} - {self.entidad} - {self.referencia or self.entidad_id or 'SIN-REF'}"
####
    def _obtener_ip_desde_request(self):
        request = get_current_request()
        if not request:
            return None

        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()

        return request.META.get("REMOTE_ADDR")

####
    def save(self, *args, **kwargs):
        if self.usuario:
            if not self.username:
                self.username = self.usuario.username

            if not self.rol:
                if self.usuario.is_superuser:
                    self.rol = "SUPERUSUARIO"
                else:
                    perfil = getattr(self.usuario, "perfil", None)
                    if perfil and getattr(perfil, "rol", None):
                        self.rol = perfil.rol

        if not self.ip_origen:
            self.ip_origen = self._obtener_ip_desde_request()

        super().save(*args, **kwargs)