# ==============================
# OXXO Activos - Estructura frontend
# Ejecutar desde:
# C:\Users\jcsan\OneDrive\Desktop\oxxoActivos\core
# ==============================

Write-Host "Creando estructura frontend para OXXO Activos..." -ForegroundColor Cyan

# ------------------------------
# 1. Carpetas de templates
# ------------------------------
$templates = @(
    ".\templates",
    ".\templates\core",
    ".\templates\core\includes",

    ".\templates\core\activos",
    ".\templates\core\tiendas",
    ".\templates\core\auditoria",

    ".\templates\core\ordenes_instalacion",
    ".\templates\core\ordenes_mantenimiento",
    ".\templates\core\ordenes_baja",
    ".\templates\core\ordenes_traspaso"
)

foreach ($folder in $templates) {
    if (!(Test-Path $folder)) {
        New-Item -ItemType Directory -Path $folder | Out-Null
        Write-Host "Carpeta creada: $folder" -ForegroundColor Green
    } else {
        Write-Host "Ya existe: $folder" -ForegroundColor Yellow
    }
}

# ------------------------------
# 2. Carpetas de archivos estáticos
# ------------------------------
$staticFolders = @(
    ".\static",
    ".\static\core",
    ".\static\core\css",
    ".\static\core\js",
    ".\static\core\img"
)

foreach ($folder in $staticFolders) {
    if (!(Test-Path $folder)) {
        New-Item -ItemType Directory -Path $folder | Out-Null
        Write-Host "Carpeta creada: $folder" -ForegroundColor Green
    } else {
        Write-Host "Ya existe: $folder" -ForegroundColor Yellow
    }
}

# ------------------------------
# 3. Archivos base de templates
# ------------------------------
$templateFiles = @(
    ".\templates\core\base.html",
    ".\templates\core\dashboard.html",

    ".\templates\core\includes\sidebar.html",
    ".\templates\core\includes\topbar.html",
    ".\templates\core\includes\header_modulo.html",
    ".\templates\core\includes\table_actions.html",
    ".\templates\core\includes\cards_resumen.html",
    ".\templates\core\includes\breadcrumbs.html",
    ".\templates\core\includes\messages.html",
    ".\templates\core\includes\modal_confirmacion.html",

    ".\templates\core\activos\lista.html",
    ".\templates\core\activos\detalle.html",
    ".\templates\core\activos\form.html",
    ".\templates\core\activos\historial.html",

    ".\templates\core\tiendas\lista.html",
    ".\templates\core\tiendas\detalle.html",
    ".\templates\core\tiendas\form.html",

    ".\templates\core\auditoria\lista.html",
    ".\templates\core\auditoria\detalle.html",

    ".\templates\core\ordenes_instalacion\lista.html",
    ".\templates\core\ordenes_instalacion\detalle.html",
    ".\templates\core\ordenes_instalacion\form.html",
    ".\templates\core\ordenes_instalacion\seguimiento.html",

    ".\templates\core\ordenes_mantenimiento\lista.html",
    ".\templates\core\ordenes_mantenimiento\detalle.html",
    ".\templates\core\ordenes_mantenimiento\form.html",
    ".\templates\core\ordenes_mantenimiento\seguimiento.html",

    ".\templates\core\ordenes_baja\lista.html",
    ".\templates\core\ordenes_baja\detalle.html",
    ".\templates\core\ordenes_baja\form.html",
    ".\templates\core\ordenes_baja\seguimiento.html",

    ".\templates\core\ordenes_traspaso\lista.html",
    ".\templates\core\ordenes_traspaso\detalle.html",
    ".\templates\core\ordenes_traspaso\form.html",
    ".\templates\core\ordenes_traspaso\seguimiento.html"
)

foreach ($file in $templateFiles) {
    if (!(Test-Path $file)) {
        New-Item -ItemType File -Path $file | Out-Null
        Write-Host "Archivo creado: $file" -ForegroundColor Green
    } else {
        Write-Host "Ya existe: $file" -ForegroundColor Yellow
    }
}

# ------------------------------
# 4. Archivos CSS
# ------------------------------
$cssFiles = @(
    ".\static\core\css\base.css",
    ".\static\core\css\layout.css",
    ".\static\core\css\components.css",
    ".\static\core\css\dashboard.css",
    ".\static\core\css\tables.css",
    ".\static\core\css\forms.css",
    ".\static\core\css\badges.css",
    ".\static\core\css\sidebar.css",
    ".\static\core\css\topbar.css",
    ".\static\core\css\responsive.css"
)

foreach ($file in $cssFiles) {
    if (!(Test-Path $file)) {
        New-Item -ItemType File -Path $file | Out-Null
        Write-Host "Archivo creado: $file" -ForegroundColor Green
    } else {
        Write-Host "Ya existe: $file" -ForegroundColor Yellow
    }
}

# ------------------------------
# 5. Archivos JS
# ------------------------------
$jsFiles = @(
    ".\static\core\js\app.js",
    ".\static\core\js\sidebar.js",
    ".\static\core\js\modals.js",
    ".\static\core\js\filters.js",
    ".\static\core\js\tabs.js",
    ".\static\core\js\preview.js"
)

foreach ($file in $jsFiles) {
    if (!(Test-Path $file)) {
        New-Item -ItemType File -Path $file | Out-Null
        Write-Host "Archivo creado: $file" -ForegroundColor Green
    } else {
        Write-Host "Ya existe: $file" -ForegroundColor Yellow
    }
}

# ------------------------------
# 6. Archivos con contenido mínimo
# ------------------------------

# base.html
$baseHtml = @'
{% load static %}
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}OXXO Activos{% endblock %}</title>

    <link rel="stylesheet" href="{% static 'core/css/base.css' %}">
    <link rel="stylesheet" href="{% static 'core/css/layout.css' %}">
    <link rel="stylesheet" href="{% static 'core/css/components.css' %}">
    <link rel="stylesheet" href="{% static 'core/css/dashboard.css' %}">
    <link rel="stylesheet" href="{% static 'core/css/tables.css' %}">
    <link rel="stylesheet" href="{% static 'core/css/forms.css' %}">
    <link rel="stylesheet" href="{% static 'core/css/badges.css' %}">
    <link rel="stylesheet" href="{% static 'core/css/sidebar.css' %}">
    <link rel="stylesheet" href="{% static 'core/css/topbar.css' %}">
    <link rel="stylesheet" href="{% static 'core/css/responsive.css' %}">
</head>
<body>
    <div class="app-layout">
        {% include "core/includes/sidebar.html" %}

        <div class="app-main">
            {% include "core/includes/topbar.html" %}

            <main class="app-content">
                {% include "core/includes/messages.html" %}
                {% block content %}{% endblock %}
            </main>
        </div>
    </div>

    <script src="{% static 'core/js/app.js' %}"></script>
    <script src="{% static 'core/js/sidebar.js' %}"></script>
    <script src="{% static 'core/js/modals.js' %}"></script>
    <script src="{% static 'core/js/filters.js' %}"></script>
    <script src="{% static 'core/js/tabs.js' %}"></script>
    <script src="{% static 'core/js/preview.js' %}"></script>
</body>
</html>
'@

Set-Content -Path ".\templates\core\base.html" -Value $baseHtml -Encoding UTF8

# dashboard.html
$dashboardHtml = @'
{% extends "core/base.html" %}

{% block title %}Dashboard | OXXO Activos{% endblock %}

{% block content %}
<div class="page-header">
    <h1>{{ titulo_dashboard|default:"Dashboard" }}</h1>
    <p>Panel principal del sistema.</p>
</div>

<div class="cards-grid">
    {% if es_admin %}
        <div class="card-kpi">
            <span class="card-kpi__label">Total activos</span>
            <strong class="card-kpi__value">{{ total_activos }}</strong>
        </div>
        <div class="card-kpi">
            <span class="card-kpi__label">Disponibles</span>
            <strong class="card-kpi__value">{{ activos_disponibles }}</strong>
        </div>
        <div class="card-kpi">
            <span class="card-kpi__label">Asignados</span>
            <strong class="card-kpi__value">{{ activos_asignados }}</strong>
        </div>
        <div class="card-kpi">
            <span class="card-kpi__label">Baja</span>
            <strong class="card-kpi__value">{{ activos_baja }}</strong>
        </div>
    {% endif %}

    {% if es_instalador %}
        <div class="card-kpi">
            <span class="card-kpi__label">Órdenes asignadas</span>
            <strong class="card-kpi__value">{{ total_ordenes_asignadas }}</strong>
        </div>
        <div class="card-kpi">
            <span class="card-kpi__label">Órdenes pendientes</span>
            <strong class="card-kpi__value">{{ total_ordenes_pendientes }}</strong>
        </div>
    {% endif %}
</div>

<div class="panel">
    <div class="panel__header">
        <h2>Movimientos recientes</h2>
    </div>

    <div class="table-wrapper">
        <table class="table">
            <thead>
                <tr>
                    <th>Fecha</th>
                    <th>Usuario</th>
                    <th>Acción</th>
                    <th>Entidad</th>
                    <th>Referencia</th>
                </tr>
            </thead>
            <tbody>
                {% for log in movimientos_recientes %}
                <tr>
                    <td>{{ log.fecha_evento }}</td>
                    <td>{{ log.username }}</td>
                    <td>{{ log.accion }}</td>
                    <td>{{ log.entidad }}</td>
                    <td>{{ log.referencia }}</td>
                </tr>
                {% empty %}
                <tr>
                    <td colspan="5">No hay movimientos recientes.</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
{% endblock %}
'@

Set-Content -Path ".\templates\core\dashboard.html" -Value $dashboardHtml -Encoding UTF8

# sidebar.html
$sidebarHtml = @'
<aside class="sidebar">
    <div class="sidebar__brand">
        <h2>OXXO Activos</h2>
        <span>Sistema interno</span>
    </div>

    <nav class="sidebar__nav">
        <a href="{% url 'dashboard' %}" class="sidebar__link">Dashboard</a>

        {% if es_admin %}
            <a href="#" class="sidebar__link">Activos</a>
            <a href="#" class="sidebar__link">Tiendas</a>
            <a href="#" class="sidebar__link">Órdenes instalación</a>
            <a href="#" class="sidebar__link">Órdenes mantenimiento</a>
            <a href="#" class="sidebar__link">Órdenes baja</a>
            <a href="#" class="sidebar__link">Órdenes traspaso</a>
            <a href="#" class="sidebar__link">Auditoría</a>
        {% endif %}

        {% if es_instalador %}
            <a href="#" class="sidebar__link">Mis órdenes instalación</a>
            <a href="#" class="sidebar__link">Mis órdenes mantenimiento</a>
            <a href="#" class="sidebar__link">Mis órdenes baja</a>
            <a href="#" class="sidebar__link">Mis órdenes traspaso</a>
            <a href="#" class="sidebar__link">Mi actividad</a>
        {% endif %}
    </nav>
</aside>
'@

Set-Content -Path ".\templates\core\includes\sidebar.html" -Value $sidebarHtml -Encoding UTF8

# topbar.html
$topbarHtml = @'
<header class="topbar">
    <div class="topbar__left">
        <button type="button" class="topbar__menu-btn" id="sidebarToggle">☰</button>
        <div>
            <h1 class="topbar__title">{{ titulo_dashboard|default:"OXXO Activos" }}</h1>
            <p class="topbar__subtitle">Bienvenido, {{ request.user.username }}</p>
        </div>
    </div>

    <div class="topbar__right">
        <a href="/admin/" class="btn btn--ghost">Admin</a>
    </div>
</header>
'@

Set-Content -Path ".\templates\core\includes\topbar.html" -Value $topbarHtml -Encoding UTF8

# messages.html
$messagesHtml = @'
{% if messages %}
    <div class="messages">
        {% for message in messages %}
            <div class="alert alert--{{ message.tags|default:"info" }}">
                {{ message }}
            </div>
        {% endfor %}
    </div>
{% endif %}
'@

Set-Content -Path ".\templates\core\includes\messages.html" -Value $messagesHtml -Encoding UTF8

# header_modulo.html
Set-Content -Path ".\templates\core\includes\header_modulo.html" -Value "<div class='module-header'></div>" -Encoding UTF8

# table_actions.html
Set-Content -Path ".\templates\core\includes\table_actions.html" -Value "<div class='table-actions'></div>" -Encoding UTF8

# cards_resumen.html
Set-Content -Path ".\templates\core\includes\cards_resumen.html" -Value "<div class='cards-resumen'></div>" -Encoding UTF8

# breadcrumbs.html
Set-Content -Path ".\templates\core\includes\breadcrumbs.html" -Value "<nav class='breadcrumbs'></nav>" -Encoding UTF8

# modal_confirmacion.html
Set-Content -Path ".\templates\core\includes\modal_confirmacion.html" -Value "<div class='modal-confirmacion'></div>" -Encoding UTF8

# base.css
$baseCss = @'
:root{
    --oxxo-red:#d71920;
    --oxxo-yellow:#ffd100;
    --bg:#0f1115;
    --bg-soft:#151822;
    --panel:#1a1f2b;
    --panel-2:#202635;
    --text:#e9edf5;
    --muted:#9aa4b2;
    --border:#2b3244;
    --success:#22c55e;
    --warning:#f59e0b;
    --danger:#ef4444;
    --info:#3b82f6;
    --radius:16px;
    --shadow:0 18px 50px rgba(0,0,0,.35);
}

*{
    box-sizing:border-box;
}

html,body{
    margin:0;
    padding:0;
    min-height:100%;
    background:var(--bg);
    color:var(--text);
    font-family:Segoe UI, Arial, sans-serif;
}

a{
    color:inherit;
    text-decoration:none;
}

button, input, select, textarea{
    font:inherit;
}
'@

Set-Content -Path ".\static\core\css\base.css" -Value $baseCss -Encoding UTF8

# layout.css
$layoutCss = @'
.app-layout{
    display:flex;
    min-height:100vh;
}

.app-main{
    flex:1;
    display:flex;
    flex-direction:column;
}

.app-content{
    padding:24px;
}
'@

Set-Content -Path ".\static\core\css\layout.css" -Value $layoutCss -Encoding UTF8

# components.css
$componentsCss = @'
.panel,
.card-kpi{
    background:var(--panel);
    border:1px solid var(--border);
    border-radius:var(--radius);
    box-shadow:var(--shadow);
}

.cards-grid{
    display:grid;
    grid-template-columns:repeat(auto-fit, minmax(220px, 1fr));
    gap:16px;
    margin-bottom:24px;
}

.card-kpi{
    padding:20px;
}

.card-kpi__label{
    display:block;
    color:var(--muted);
    margin-bottom:10px;
}

.card-kpi__value{
    font-size:28px;
    font-weight:700;
}

.panel{
    padding:20px;
}

.btn{
    display:inline-flex;
    align-items:center;
    justify-content:center;
    padding:10px 14px;
    border-radius:10px;
    border:1px solid var(--border);
}

.btn--ghost{
    background:transparent;
}
'@

Set-Content -Path ".\static\core\css\components.css" -Value $componentsCss -Encoding UTF8

# dashboard.css
Set-Content -Path ".\static\core\css\dashboard.css" -Value ".page-header{margin-bottom:24px;}" -Encoding UTF8

# tables.css
$tableCss = @'
.table-wrapper{
    overflow:auto;
}

.table{
    width:100%;
    border-collapse:collapse;
}

.table th,
.table td{
    padding:12px;
    border-bottom:1px solid var(--border);
    text-align:left;
}

.table th{
    color:var(--muted);
    font-size:14px;
}
'@

Set-Content -Path ".\static\core\css\tables.css" -Value $tableCss -Encoding UTF8

# forms.css
Set-Content -Path ".\static\core\css\forms.css" -Value ".form-control{width:100%;}" -Encoding UTF8

# badges.css
$badgesCss = @'
.badge{
    display:inline-flex;
    align-items:center;
    padding:6px 10px;
    border-radius:999px;
    font-size:12px;
    font-weight:600;
}

.badge-disponible{background:rgba(34,197,94,.15); color:#86efac;}
.badge-asignado{background:rgba(245,158,11,.15); color:#fcd34d;}
.badge-inactivo{background:rgba(100,116,139,.20); color:#cbd5e1;}
.badge-baja{background:rgba(239,68,68,.15); color:#fca5a5;}
.badge-en_proceso{background:rgba(59,130,246,.15); color:#93c5fd;}
.badge-completada{background:rgba(16,185,129,.15); color:#6ee7b7;}
.badge-cancelada{background:rgba(239,68,68,.15); color:#fca5a5;}
.badge-en_revision{background:rgba(234,179,8,.15); color:#fde68a;}
.badge-en_mantenimiento{background:rgba(168,85,247,.15); color:#d8b4fe;}
.badge-creada{background:rgba(148,163,184,.15); color:#cbd5e1;}
.badge-recogida{background:rgba(249,115,22,.15); color:#fdba74;}
.badge-recibida_en_central{background:rgba(6,182,212,.15); color:#67e8f9;}
.badge-en_transito{background:rgba(139,92,246,.15); color:#c4b5fd;}
'@

Set-Content -Path ".\static\core\css\badges.css" -Value $badgesCss -Encoding UTF8

# sidebar.css
$sidebarCss = @'
.sidebar{
    width:270px;
    background:var(--bg-soft);
    border-right:1px solid var(--border);
    padding:24px 18px;
}

.sidebar__brand{
    margin-bottom:24px;
}

.sidebar__brand h2{
    margin:0 0 6px 0;
}

.sidebar__brand span{
    color:var(--muted);
    font-size:13px;
}

.sidebar__nav{
    display:flex;
    flex-direction:column;
    gap:10px;
}

.sidebar__link{
    padding:12px 14px;
    border-radius:12px;
    color:var(--text);
}

.sidebar__link:hover{
    background:var(--panel-2);
}
'@

Set-Content -Path ".\static\core\css\sidebar.css" -Value $sidebarCss -Encoding UTF8

# topbar.css
$topbarCss = @'
.topbar{
    display:flex;
    justify-content:space-between;
    align-items:center;
    padding:18px 24px;
    border-bottom:1px solid var(--border);
    background:var(--bg-soft);
}

.topbar__left{
    display:flex;
    align-items:center;
    gap:14px;
}

.topbar__title{
    margin:0;
    font-size:22px;
}

.topbar__subtitle{
    margin:4px 0 0 0;
    color:var(--muted);
    font-size:13px;
}

.topbar__menu-btn{
    display:none;
    background:transparent;
    color:var(--text);
    border:1px solid var(--border);
    border-radius:10px;
    padding:8px 12px;
    cursor:pointer;
}
'@

Set-Content -Path ".\static\core\css\topbar.css" -Value $topbarCss -Encoding UTF8

# responsive.css
$responsiveCss = @'
@media (max-width: 960px){
    .sidebar{
        display:none;
    }

    .topbar__menu-btn{
        display:inline-flex;
    }

    .app-content{
        padding:16px;
    }
}
'@

Set-Content -Path ".\static\core\css\responsive.css" -Value $responsiveCss -Encoding UTF8

# JS básicos
Set-Content -Path ".\static\core\js\app.js" -Value "console.log('OXXO Activos frontend listo');" -Encoding UTF8
Set-Content -Path ".\static\core\js\sidebar.js" -Value "console.log('sidebar.js cargado');" -Encoding UTF8
Set-Content -Path ".\static\core\js\modals.js" -Value "console.log('modals.js cargado');" -Encoding UTF8
Set-Content -Path ".\static\core\js\filters.js" -Value "console.log('filters.js cargado');" -Encoding UTF8
Set-Content -Path ".\static\core\js\tabs.js" -Value "console.log('tabs.js cargado');" -Encoding UTF8
Set-Content -Path ".\static\core\js\preview.js" -Value "console.log('preview.js cargado');" -Encoding UTF8

Write-Host ""
Write-Host "Estructura frontend creada correctamente." -ForegroundColor Cyan
Write-Host "Siguiente paso: mover tu login.html y login.css a templates/core y static/core/css si aún no están ahí." -ForegroundColor White