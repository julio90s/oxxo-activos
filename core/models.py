from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.contrib.auth.admin import UserAdmin


class Tienda(models.Model):
    codigo_cr = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=150)
    plaza = models.CharField(max_length=100)
    direccion = models.CharField(max_length=255)
    ciudad = models.CharField(max_length=100)
    estado = models.CharField(max_length=100)
    observaciones = models.TextField(blank=True, null=True)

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

    ESTATUS_CHOICES = [
        (ESTATUS_DISPONIBLE, "Disponible"),
        (ESTATUS_ASIGNADO, "Asignado"),
        (ESTATUS_INACTIVO, "Inactivo"),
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

#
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
####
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
###
    def _aplicar_logica_estatus_activos(self, estatus_anterior):
        detalles = self.detalles.select_related("activo").all()

        # Si la orden se completa:
        # - mover activos a tienda destino
        # - dejarlos disponibles
        if self.estatus == self.ESTATUS_COMPLETADA:
            for detalle in detalles:
                activo = detalle.activo
                activo.ubicacion = self.tienda_destino
                activo.estatus = Activo.ESTATUS_DISPONIBLE
                activo.save(update_fields=["ubicacion", "estatus"])

        # Si la orden se cancela:
        # - dejar activos disponibles
        # - conservar ubicación actual/original
        elif self.estatus == self.ESTATUS_CANCELADA:
            for detalle in detalles:
                activo = detalle.activo
                activo.estatus = Activo.ESTATUS_DISPONIBLE
                activo.save(update_fields=["estatus"])

        # Si la orden está asignada o en proceso:
        # - mantener activos como asignados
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

        # Solo aplicar lógica si:
        # - es una orden ya existente que cambió de estatus
        # - o por alguna razón quieres reforzar el estado actual
        if estatus_anterior != self.estatus:
            self._aplicar_logica_estatus_activos(estatus_anterior)
#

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
####
    def clean(self):
        super().clean()

        if not self.activo_id:
            return

        orden = getattr(self, "orden_instalacion", None)

    # Validar que el activo pertenezca a la tienda de origen seleccionada
        if orden and orden.tienda_origen_id and self.activo.ubicacion_id != orden.tienda_origen_id:
            raise ValidationError({
                "activo": (
                    f"El activo {self.activo.placa} está en "
                    f"'{self.activo.ubicacion}', no en la tienda de origen seleccionada."
                )
            })

    # Si la orden aún no está guardada, solo validar disponibilidad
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
###
    def save(self, *args, **kwargs):
        es_nuevo = self.pk is None

        self.full_clean()
        super().save(*args, **kwargs)

        # Solo cambiar a ASIGNADO cuando realmente se agrega por primera vez
        if es_nuevo and self.activo.estatus != Activo.ESTATUS_ASIGNADO:
            self.activo.estatus = Activo.ESTATUS_ASIGNADO
            self.activo.save(update_fields=["estatus"])

    def delete(self, *args, **kwargs):
        activo = self.activo
        super().delete(*args, **kwargs)

        activo.estatus = Activo.ESTATUS_DISPONIBLE
        activo.save(update_fields=["estatus"])
