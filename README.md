NOMINA ELECTRONICA AIRDAV PARA ODOO 18 (COMMUNITY)

Este modulo permite la emision, firma y validacion de la Nomina Electronica ante la DIAN (Colombia) directamente desde Odoo Community Edition, sin depender de servicios de terceros ni modulos Enterprise.

DESARROLLADO POR: Aldair Florez Acuña

CARACTERISTICAS PRINCIPALES

Generacion Local de XML: Construccion completa del XML de Nomina Individual y Notas de Ajuste segun el anexo tecnico de la DIAN.
Firma Digital XAdES-BES: Firma electronica integrada utilizando certificados digitales .p12 (sin depender de APIs externas).
Codigo CUNE y QR: Generacion automatica del Codigo Unico de Nomina Electronica (CUNE) y el codigo QR oficial.

COMPATIBILIDAD

Diseñado para Odoo 18 Community.
Funciona sobre el modulo base de nomina om_hr_payroll (o equivalente).

CONFIGURACION

Carga tu Certificado Digital y SoftwareID directamente en la configuracion de la Compañia.
Gestion de ambientes de Pruebas (Habilitacion) y Produccion.

REQUISITOS TECNICOS

Odoo 18.0
Librerias Python: cryptography, pyOpenSSL
Modulos Odoo: hr, hr_payroll

INSTALACION

Clona este repositorio en tu carpeta de addons.
Instala las dependencias de Python.
Actualiza la lista de aplicaciones en Odoo e instala Nomina Electronica AIRDAV.

CONFIGURACION PASO A PASO

1. Ve a Ajustes > Compañia > Nomina Electronica DIAN.
2. Sube tu Certificado Digital (.p12) y establece la contraseña.
3. Ingresa el SoftwareID, PIN y TestSetID proporcionados por la DIAN.
4. Define el ambiente (Pruebas/Produccion).

CONTRIBUCION

Se agradece cualquier feedback de la comunidad para mejorar la validacion de reglas salariales y compatibilidad con casos de uso especificos.
