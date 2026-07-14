import re

with open('sipp-flujo-interactivo.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Expand the SVG
content = re.sub(
    r'<svg id="diagram" width="\d+" height="\d+"',
    '<svg id="diagram" width="6600" height="1050"',
    content
)

# 2. Extract the prefix of NODES (everything before almacen:)
match = re.search(r'(\s+almacen: \{)', content)
if not match:
    print("Could not find 'almacen:' in NODES")
    exit(1)

prefix_end_idx = match.start(1)

# Find where STATE begins
state_match = re.search(r'// ─── STATE ───', content)
if not state_match:
    print("Could not find STATE")
    exit(1)

postfix_start_idx = state_match.start()

replacement = """  almacen: {
    id:'almacen', x:2318, y:470, w:175, h:64,
    label:'Almacén',
    sub:'Proceso Ext. 7 — Existencias',
    type:'external',
    badge:'Proceso Externo 7',
    title:'Módulo de Almacén — Consulta de Existencias',
    desc:`<strong>Proceso Externo 7: Módulo de Almacén (Inventarios)</strong><br><br>
    El almacenista abre la pantalla <em>DetalleRequisicionConsultaAlmacen.html</em>, la cual es una de las más complejas del ERP. El sistema cruza la requisición solicitada contra los kárdex de inventario en tiempo real.<br><br>
    <strong>Análisis del Sistema para cada partida:</strong><br>
    Por cada insumo solicitado, el sistema calcula: <code>Existencia Real = (Stock Físico) - (Cantidades Comprometidas en otras reqs)</code>.<br><br>
    <strong>Bifurcaciones automáticas:</strong><br>
    A. <strong>Stock completo:</strong> Hay suficiente existencia. El almacenista simplemente presiona "Surtir" (Camino Happy Path).<br>
    B. <strong>Sin stock total o parcial:</strong> Faltan piezas. El sistema habilita la casilla "Generar Solicitud de Compra" para las piezas faltantes y transfiere la responsabilidad al Módulo de Compras (Proceso Ext 8).<br>
    C. <strong>Devolver:</strong> El almacenista nota que se solicitó material que no se maneja, y la devuelve al jefe.`,
    next:[
      {label:'✓ Con stock → Surtir',to:'surtir',type:'happy'},
      {label:'✗ Sin stock → Comprar',to:'compras_sc',type:'external'},
      {label:'↩ Devolver al jefe',to:'autorizacion_jefe',type:'loop'},
    ],
  },
  surtir: {
    id:'surtir', x:2568, y:470, w:175, h:56,
    label:'Surtir Seleccionados',
    sub:'Salida por Consumo',
    type:'happy',
    badge:'Almacén — Surtido',
    title:'Surtido — Salida por Consumo',
    desc:`El almacenista tiene material en físico y hace clic en <strong>"Surtir Seleccionados"</strong>.<br><br>
    <strong>Sub-proceso Transaccional:</strong><br>
    1. <strong>Trazabilidad (Series/Lotes):</strong> Si el insumo está configurado como seriado (ej. Laptops, motores), el sistema levanta un modal bloqueante que exige escanear o seleccionar qué número de serie exacto y lote de caducidad está saliendo. Esto amarra el historial de esa pieza.<br>
    2. <strong>Generación de Póliza (sn_GeneracionPolizas):</strong> En background, el sistema construye la partida contable. Se genera un abono a la cuenta de inventario y un cargo a la cuenta de gasto del Centro de Costo del departamento solicitante.<br>
    3. <strong>Descuento Kárdex:</strong> Se resta el inventario, generando un movimiento de "Salida por Consumo Interno".<br>
    4. <strong>Impresión:</strong> Se emite el Vale de Salida para recabar la firma de quien recibe el material.`,
    next:[{label:'→ Surtido',to:'surtido_final',type:'happy'}],
  },
  compras_sc: {
    id:'compras_sc', x:2568, y:690, w:175, h:64,
    label:'Generar SC',
    sub:'Proceso Ext. 8 — Compras',
    type:'external',
    badge:'Proceso Externo 8',
    title:'Módulo de Compras — Solicitud de Compra',
    desc:`Cuando Almacén indica "Sin Stock" y levanta la compra, el ERP automatiza la transición:<br>
    El sistema genera una <strong>Solicitud de Compra (SC)</strong> hija de la Requisición madre. Mantiene el vínculo del presupuesto "Comprometido".<br><br>
    La SC llega a la bandeja de un Comprador según su especialidad.`,
    next:[{label:'→ Cotizar',to:'compras_cotizacion',type:'external'}],
  },
  compras_cotizacion: {
    id:'compras_cotizacion', x:2818, y:690, w:175, h:64,
    label:'Cotización',
    sub:'Solicitud a Proveedores',
    type:'external',
    badge:'Módulo de Compras',
    title:'Módulo de Compras — Cotización',
    desc:`El comprador envía correos desde el ERP a Proveedores para solicitar cotizaciones, precios y tiempos de entrega.`,
    next:[{label:'→ Comparar',to:'compras_comparativo',type:'external'}],
  },
  compras_comparativo: {
    id:'compras_comparativo', x:3068, y:690, w:175, h:64,
    label:'Cuadro Comparativo',
    sub:'Elección del Ganador',
    type:'external',
    badge:'Módulo de Compras',
    title:'Módulo de Compras — Cuadro Comparativo',
    desc:`El comprador captura los precios ofertados. El ERP resalta al ganador por precio, tiempo de entrega o calidad.<br><br>
    <span class="purple">Peculiaridad de Transporte: Si el check de sn_Transporte está activo, el comprador está bloqueado en el Cuadro Comparativo para seleccionar únicamente proveedores que tengan su registro vigente ante la CRE.</span>`,
    next:[
      {label:'→ Emite OC',to:'compras_oc',type:'external'},
      {label:'✗ Descartar',to:'finalizar_sin_surtir',type:'cancel'}
    ],
  },
  finalizar_sin_surtir: {
    id:'finalizar_sin_surtir', x:3068, y:910, w:175, h:56,
    label:'Finalizar sin Surtir',
    sub:'Libera presupuesto',
    type:'cancel',
    badge:'Cierre sin gasto',
    title:'Finalizar Requisición sin Surtir',
    desc:`<strong>Proceso Externo Auxiliar: Cierre sin Gasto Post-Autorización</strong><br><br>
    Este flujo excepcional se habilita mediante el botón "Finalizar Requisición" en Almacén o Compras.<br><br>
    <strong>Impacto Core:</strong><br>
    • El sistema cierra la requisición forzosamente a nivel de líneas.<br>
    • <span class="green">Motor Presupuestal: El presupuesto comprometido para estas líneas se <strong>LIBERA INMEDIATAMENTE</strong>.</span>`,
    next:[],
  },
  compras_oc: {
    id:'compras_oc', x:3318, y:690, w:175, h:64,
    label:'Orden de Compra',
    sub:'Emisión OC',
    type:'external',
    badge:'Módulo de Compras',
    title:'Módulo de Compras — Orden de Compra (OC)',
    desc:`Se emite el documento oficial (OC) que ampara legalmente el pedido ante el proveedor.`,
    next:[{label:'→ Autoriza',to:'compras_auth',type:'external'}],
  },
  compras_auth: {
    id:'compras_auth', x:3568, y:690, w:175, h:64,
    label:'Autorización OC',
    sub:'Firmas Directivas',
    type:'external',
    badge:'Módulo de Compras',
    title:'Módulo de Compras — Autorización OC',
    desc:`Si la OC excede ciertos montos tabulados, pasa por firmas de Directores (independiente a la firma inicial del jefe de requisición).`,
    next:[{label:'→ Recepción',to:'compras_recepcion',type:'external'}],
  },
  compras_recepcion: {
    id:'compras_recepcion', x:3818, y:690, w:175, h:64,
    label:'Recepción Física',
    sub:'Almacén Central',
    type:'external',
    badge:'Módulo de Compras',
    title:'Almacén — Recepción Física (Blind Reception)',
    desc:`El proveedor entrega el material. El almacenista lo recibe en el sistema validando físicamente contra la Orden de Compra (OC).<br><br>
    En este milisegundo, el material se "Surte" automáticamente a la Requisición.`,
    next:[{label:'→ Surtido Req',to:'surtido_final',type:'happy'}],
  },
  surtido_final: {
    id:'surtido_final', x:4068, y:470, w:175, h:56,
    label:'Surtido Final',
    sub:'Material entregado',
    type:'happy',
    badge:'Etapa 9',
    title:'Surtido Final — Material Entregado al Solicitante',
    desc:`<strong>Hito Transaccional: El Material llega al usuario final</strong><br><br>
    Ya sea que vino directo del inventario (Surtir) o vino de una recepción de proveedor (Módulo de Compras), el material es entregado físicamente al solicitante original.<br><br>
    La requisición principal cambia su estatus global a <strong>SURTIDA</strong>.`,
    next:[
      {label:'→ Activo Fijo',to:'activo_responsiva',type:'happy'},
    ],
  },
  activo_responsiva: {
    id:'activo_responsiva', x:4318, y:470, w:175, h:64,
    label:'Activo Fijo',
    sub:'Carta Responsiva',
    type:'happy',
    badge:'Proceso Externo 3',
    title:'Módulo Activos Fijos — Carta Responsiva',
    desc:`<strong>Activación de Activo Fijo (Si aplica):</strong> Si durante la captura original (Etapa 3) se definió que era un Activo Fijo, es en este momento, al confirmar el número de serie entregado, que el motor dispara la creación del registro oficial en el <em>Módulo de Activos Fijos</em>.<br><br>
    Comienza su ciclo de depreciación mensual y se imprime la <em>Carta Responsiva</em> para firma del empleado resguardante.`,
    next:[{label:'→ Factura',to:'cxp_recepcion_xml',type:'external'}],
  },
  cxp_recepcion_xml: {
    id:'cxp_recepcion_xml', x:4318, y:690, w:175, h:64,
    label:'Recepción CFDI',
    sub:'Proceso Ext. 9 — CxP',
    type:'external',
    badge:'Proceso Externo 9',
    title:'Módulo Fiscal — Recepción de Factura CFDI',
    desc:`El departamento de Cuentas por Pagar debe registrar la deuda que se tiene con el proveedor. Para ello, procesa el <strong>XML (CFDI) y PDF</strong> enviados por el proveedor.<br><br>
    Si la compra fue de servicios, requiere de una Pantalla especial (<em>recepcionFacturasServicios.html</em>) donde el jefe del departamento debe dar un Visto Bueno de "Servicio Recibido a Conformidad" antes de que CxP pueda subir el XML.`,
    next:[{label:'→ Validar SAT',to:'cxp_validacion_sat',type:'external'}],
  },
  cxp_validacion_sat: {
    id:'cxp_validacion_sat', x:4568, y:690, w:175, h:64,
    label:'Validación SAT',
    sub:'Three-Way Match',
    type:'external',
    badge:'Módulo Fiscal',
    title:'Módulo Fiscal — Validación Automática',
    desc:`<strong>Motor de Validación Automática Fiscal (El sistema actúa como auditor):</strong><br>
    El sistema sube el XML y ejecuta scripts de validación dura contra los nodos del CFDI:<br>
    1. <strong>UUID y Estatus SAT:</strong> Verifica vía WebService que el folio fiscal exista y no esté cancelado.<br>
    2. <strong>RFC Receptor y Emisor:</strong> Valida que esté facturado a la empresa correcta y que el RFC del proveedor sea exactamente el mismo de la OC.<br>
    3. <strong>Monto (Three-way match):</strong> Asegura que el Total coincida con la Recepción de Almacén y con la OC.<br>
    4. <strong>Fechas:</strong> Impide facturas con fecha anterior a la OC.`,
    next:[
      {label:'✓ Válido',to:'cxp_provision',type:'external'},
      {label:'✗ Inválido',to:'factura_invalida',type:'cancel'},
    ],
  },
  factura_invalida: {
    id:'factura_invalida', x:4568, y:910, w:175, h:56,
    label:'Factura Rechazada',
    sub:'UUID/RFC inválido',
    type:'cancel',
    badge:'Error — Factura inválida',
    title:'Factura Rechazada — CFDI Inválido',
    desc:`El motor de validación detectó una discrepancia grave. El sistema arroja un mensaje de error detallando la regla que falló.<br><br>
    El CFDI <strong>no puede ser registrado ni provisonado contablemente</strong>. No existe deuda legal en el sistema.<br><br>
    <strong>Acción correctiva:</strong> CxP solicita la cancelación y un nuevo CFDI que sustituya al anterior.`,
    next:[{label:'← Refactura',to:'cxp_recepcion_xml',type:'loop'}],
  },
  cxp_provision: {
    id:'cxp_provision', x:4818, y:690, w:175, h:64,
    label:'Provisión Pasivo',
    sub:'Contabilidad',
    type:'external',
    badge:'Módulo Fiscal',
    title:'Módulo Fiscal — Provisión de Deuda',
    desc:`El CFDI superó las validaciones del SAT y OC. El sistema genera automáticamente la póliza de provisión contable.<br><br>
    A partir de este momento, se reconoce un <strong>PASIVO</strong> (deuda formal) en la contabilidad general de la empresa.`,
    next:[{label:'→ Tesorería',to:'tesoreria_programacion',type:'external'}],
  },
  tesoreria_programacion: {
    id:'tesoreria_programacion', x:5068, y:690, w:175, h:64,
    label:'Programación Pago',
    sub:'Proceso Ext. 10 — Teso',
    type:'external',
    badge:'Proceso Externo 10',
    title:'Módulo Tesorería — Solicitud de Pago',
    desc:`La factura ya está validada fiscalmente y representa un "Pasivo" oficial. El flujo pasa a Tesorería.<br><br>
    CxP propone que esta factura se pague el "Viernes". El sistema valida que el proveedor tenga cuenta CLABE capturada.`,
    next:[{label:'→ VoBo',to:'tesoreria_vobo',type:'external'}],
  },
  tesoreria_vobo: {
    id:'tesoreria_vobo', x:5318, y:690, w:175, h:64,
    label:'VoBo Contraloría',
    sub:'Revisión Bancos',
    type:'external',
    badge:'Módulo Tesorería',
    title:'Módulo Tesorería — Visto Bueno Antifraude',
    desc:`Un contralor revisa que los datos bancarios del proveedor no hayan sido alterados recientemente (prevención de fraudes internos y externos).`,
    next:[{label:'→ Autoriza',to:'tesoreria_auth',type:'external'}],
  },
  tesoreria_auth: {
    id:'tesoreria_auth', x:5568, y:690, w:175, h:64,
    label:'Autorización Salida',
    sub:'Directores',
    type:'external',
    badge:'Módulo Tesorería',
    title:'Módulo Tesorería — Autorización Final de Pago',
    desc:`Un Gerente Financiero o Director usa su token para aprobar la salida masiva de dinero (Lote de Pagos) basándose en el flujo de caja diario (cashflow).`,
    next:[{label:'→ Emisión',to:'tesoreria_emision',type:'external'}],
  },
  tesoreria_emision: {
    id:'tesoreria_emision', x:5818, y:690, w:175, h:64,
    label:'Dispersión Bancaria',
    sub:'Layout TXT',
    type:'external',
    badge:'Módulo Tesorería',
    title:'Módulo Tesorería — Emisión del Pago',
    desc:`El sistema genera la layout de interfaz bancaria (TXT para portal del banco) o registra la impresión del cheque correspondiente al proveedor.`,
    next:[{label:'→ Conciliar',to:'tesoreria_conciliacion',type:'external'}],
  },
  tesoreria_conciliacion: {
    id:'tesoreria_conciliacion', x:6068, y:690, w:175, h:64,
    label:'Conciliación Banco',
    sub:'Edo. de Cuenta',
    type:'external',
    badge:'Módulo Tesorería',
    title:'Módulo Tesorería — Conciliación Bancaria',
    desc:`Días después del pago, Tesorería sube el Estado de Cuenta del Banco al ERP.<br><br>
    El sistema empareja el movimiento bancario real con el pago emitido. <span class="green">Solo hasta este momento, el dinero gastado se considera en firme.</span>`,
    next:[{label:'→ Fin',to:'fin',type:'happy'}],
  },
  fin: {
    id:'fin', x:6318, y:470, w:175, h:64,
    label:'✅ CONCLUIDA',
    sub:'Ciclo completado',
    type:'done',
    badge:'FIN — CONCLUIDA',
    title:'Requisición Concluida — Ciclo Cerrado',
    desc:`<strong>El Flujo Completo ha cerrado su ciclo de vida íntegramente.</strong><br><br>
    Este nodo representa la consumación absoluta de la requisición en todas las bases de datos y módulos del ERP.<br><br>
    <strong>Estatus global e Impactos Sistémicos:</strong><br>
    • <span class="green">Motor Presupuestal:</span> El monto que en la Etapa 5 era "Comprometido", ahora se transfiere permanentemente a la columna de <strong>GASTO EJERCIDO REAL</strong>. Contablemente, el dinero salió del banco y está amparado con factura.<br>
    • <span class="green">Inventario (Almacén):</span> Las existencias físicas cuadraron y la salida fue registrada a costo promedio del momento.<br>
    • <span class="green">Activos Fijos:</span> Si aplica, el bien ya forma parte de los libros depreciables de la compañía.<br>
    • <span class="green">Fiscal/Contabilidad:</span> La póliza de Diario (provisión) y la póliza de Egreso (pago) están cerradas y auditables en el mes correspondiente.<br><br>
    Ninguna modificación puede hacerse sobre esta requisición. Para la empresa, el trámite está ✅ <strong>CONCLUIDO</strong>.`,
    next:[],
  },
};

// EDGES (from, to, type, label, curve offset)
const EDGES = [
  {from:'login',to:'empresa',type:'happy',label:''},
  {from:'empresa',to:'modulo_req',type:'happy',label:''},
  {from:'modulo_req',to:'nueva_req',type:'happy',label:''},
  {from:'nueva_req',to:'config_campos',type:'happy',label:'Normal'},
  {from:'nueva_req',to:'obras',type:'external',label:'Instalación 🚩'},
  {from:'obras',to:'config_campos',type:'external',label:''},
  {from:'config_campos',to:'insertar_insumos',type:'happy',label:''},
  {from:'insertar_insumos',to:'activo_check',type:'happy',label:'Insumo existe'},
  {from:'insertar_insumos',to:'alta_insumo',type:'cancel',label:'Sin clave'},
  {from:'alta_insumo',to:'insertar_insumos',type:'loop',label:'Clave aprobada'},
  {from:'activo_check',to:'guardar_borrador',type:'happy',label:'No es AF'},
  {from:'activo_check',to:'activo_fijo_campos',type:'external',label:'Es Activo Fijo'},
  {from:'activo_fijo_campos',to:'guardar_borrador',type:'external',label:''},
  {from:'guardar_borrador',to:'enviar_req',type:'happy',label:''},
  {from:'enviar_req',to:'valida_presupuesto',type:'happy',label:''},
  {from:'valida_presupuesto',to:'pendiente',type:'happy',label:'Aprobado'},
  {from:'valida_presupuesto',to:'bloqueo_presupuesto',type:'cancel',label:'Sin saldo'},
  {from:'bloqueo_presupuesto',to:'guardar_borrador',type:'loop',label:'Modifica req.'},
  {from:'bloqueo_presupuesto',to:'ampliacion_presupuesto',type:'loop',label:'Ampliar'},
  {from:'ampliacion_presupuesto',to:'enviar_req',type:'loop',label:'Saldo disponible'},
  {from:'pendiente',to:'autorizacion_jefe',type:'happy',label:''},
  {from:'autorizacion_jefe',to:'decision_auth',type:'happy',label:'Autoriza Almacén'},
  {from:'autorizacion_jefe',to:'rechazada',type:'cancel',label:'Rechaza'},
  {from:'autorizacion_jefe',to:'devolucion_borrador',type:'loop',label:'Devuelve'},
  {from:'autorizacion_jefe',to:'compras_sc',type:'external',label:'Compra directa'},
  {from:'decision_auth',to:'almacen',type:'happy',label:''},
  {from:'devolucion_borrador',to:'enviar_req',type:'loop',label:'Corrige y reenvía'},
  {from:'almacen',to:'surtir',type:'happy',label:'Con stock'},
  {from:'almacen',to:'compras_sc',type:'external',label:'Sin stock'},
  {from:'almacen',to:'autorizacion_jefe',type:'loop',label:'Devolver'},
  {from:'surtir',to:'surtido_final',type:'happy',label:'Surtido'},
  {from:'compras_sc',to:'compras_cotizacion',type:'external',label:'Cotizar'},
  {from:'compras_cotizacion',to:'compras_comparativo',type:'external',label:'Comparar'},
  {from:'compras_comparativo',to:'compras_oc',type:'external',label:'Emite OC'},
  {from:'compras_comparativo',to:'finalizar_sin_surtir',type:'cancel',label:'Descartar'},
  {from:'compras_oc',to:'compras_auth',type:'external',label:'Autoriza'},
  {from:'compras_auth',to:'compras_recepcion',type:'external',label:'Recepción'},
  {from:'compras_recepcion',to:'surtido_final',type:'happy',label:'Surtir Req'},
  {from:'surtido_final',to:'activo_responsiva',type:'happy',label:'Activo Fijo'},
  {from:'activo_responsiva',to:'cxp_recepcion_xml',type:'external',label:'Factura'},
  {from:'cxp_recepcion_xml',to:'cxp_validacion_sat',type:'external',label:'Validar SAT'},
  {from:'cxp_validacion_sat',to:'cxp_provision',type:'external',label:'Válido'},
  {from:'cxp_validacion_sat',to:'factura_invalida',type:'cancel',label:'Inválido'},
  {from:'factura_invalida',to:'cxp_recepcion_xml',type:'loop',label:'Refactura'},
  {from:'cxp_provision',to:'tesoreria_programacion',type:'external',label:'Tesorería'},
  {from:'tesoreria_programacion',to:'tesoreria_vobo',type:'external',label:'VoBo'},
  {from:'tesoreria_vobo',to:'tesoreria_auth',type:'external',label:'Autoriza'},
  {from:'tesoreria_auth',to:'tesoreria_emision',type:'external',label:'Dispersión'},
  {from:'tesoreria_emision',to:'tesoreria_conciliacion',type:'external',label:'Conciliar'},
  {from:'tesoreria_conciliacion',to:'fin',type:'happy',label:'Fin'},
];

// ─── PATHS (SCENARIOS) ──────────────────────────────────────────────────────

const PATHS = {
  happy: {
    name:'Happy Path Completo',
    steps:[
      'login','empresa','modulo_req','nueva_req','config_campos',
      'insertar_insumos','activo_check','guardar_borrador',
      'enviar_req','valida_presupuesto','pendiente',
      'autorizacion_jefe','decision_auth','almacen',
      'surtir','surtido_final','activo_responsiva','cxp_recepcion_xml',
      'cxp_validacion_sat','cxp_provision','tesoreria_programacion',
      'tesoreria_vobo','tesoreria_auth','tesoreria_emision',
      'tesoreria_conciliacion','fin'
    ],
    edges:[
      ['login','empresa'],['empresa','modulo_req'],['modulo_req','nueva_req'],
      ['nueva_req','config_campos'],['config_campos','insertar_insumos'],
      ['insertar_insumos','activo_check'],['activo_check','guardar_borrador'],
      ['guardar_borrador','enviar_req'],['enviar_req','valida_presupuesto'],
      ['valida_presupuesto','pendiente'],['pendiente','autorizacion_jefe'],
      ['autorizacion_jefe','decision_auth'],['decision_auth','almacen'],
      ['almacen','surtir'],['surtir','surtido_final'],
      ['surtido_final','activo_responsiva'],['activo_responsiva','cxp_recepcion_xml'],
      ['cxp_recepcion_xml','cxp_validacion_sat'],['cxp_validacion_sat','cxp_provision'],
      ['cxp_provision','tesoreria_programacion'],['tesoreria_programacion','tesoreria_vobo'],
      ['tesoreria_vobo','tesoreria_auth'],['tesoreria_auth','tesoreria_emision'],
      ['tesoreria_emision','tesoreria_conciliacion'],['tesoreria_conciliacion','fin']
    ]
  },
  no_presupuesto: {
    name:'Sin Presupuesto',
    steps:[
      'login','empresa','modulo_req','nueva_req','config_campos',
      'insertar_insumos','activo_check','guardar_borrador',
      'enviar_req','valida_presupuesto','bloqueo_presupuesto'
    ],
    edges:[
      ['login','empresa'],['empresa','modulo_req'],['modulo_req','nueva_req'],
      ['nueva_req','config_campos'],['config_campos','insertar_insumos'],
      ['insertar_insumos','activo_check'],['activo_check','guardar_borrador'],
      ['guardar_borrador','enviar_req'],['enviar_req','valida_presupuesto'],
      ['valida_presupuesto','bloqueo_presupuesto']
    ]
  },
  rechazo: {
    name:'Rechazo del Jefe',
    steps:[
      'login','empresa','modulo_req','nueva_req','config_campos',
      'insertar_insumos','activo_check','guardar_borrador',
      'enviar_req','valida_presupuesto','pendiente',
      'autorizacion_jefe','rechazada'
    ],
    edges:[
      ['login','empresa'],['empresa','modulo_req'],['modulo_req','nueva_req'],
      ['nueva_req','config_campos'],['config_campos','insertar_insumos'],
      ['insertar_insumos','activo_check'],['activo_check','guardar_borrador'],
      ['guardar_borrador','enviar_req'],['enviar_req','valida_presupuesto'],
      ['valida_presupuesto','pendiente'],['pendiente','autorizacion_jefe'],
      ['autorizacion_jefe','rechazada']
    ]
  },
  devolucion: {
    name:'Devolución al Borrador',
    steps:[
      'login','empresa','modulo_req','nueva_req','config_campos',
      'insertar_insumos','activo_check','guardar_borrador',
      'enviar_req','valida_presupuesto','pendiente',
      'autorizacion_jefe','devolucion_borrador','enviar_req','valida_presupuesto','pendiente'
    ],
    edges:[
      ['login','empresa'],['empresa','modulo_req'],['modulo_req','nueva_req'],
      ['nueva_req','config_campos'],['config_campos','insertar_insumos'],
      ['insertar_insumos','activo_check'],['activo_check','guardar_borrador'],
      ['guardar_borrador','enviar_req'],['enviar_req','valida_presupuesto'],
      ['valida_presupuesto','pendiente'],['pendiente','autorizacion_jefe'],
      ['autorizacion_jefe','devolucion_borrador'],['devolucion_borrador','enviar_req'],
      ['enviar_req','valida_presupuesto'],['valida_presupuesto','pendiente']
    ]
  },
  sin_stock: {
    name:'Sin Stock → Compras',
    steps:[
      'login','empresa','modulo_req','nueva_req','config_campos',
      'insertar_insumos','activo_check','guardar_borrador',
      'enviar_req','valida_presupuesto','pendiente',
      'autorizacion_jefe','decision_auth','almacen',
      'compras_sc','compras_cotizacion','compras_comparativo',
      'compras_oc','compras_auth','compras_recepcion',
      'surtido_final','activo_responsiva','cxp_recepcion_xml',
      'cxp_validacion_sat','cxp_provision','tesoreria_programacion',
      'tesoreria_vobo','tesoreria_auth','tesoreria_emision',
      'tesoreria_conciliacion','fin'
    ],
    edges:[
      ['login','empresa'],['empresa','modulo_req'],['modulo_req','nueva_req'],
      ['nueva_req','config_campos'],['config_campos','insertar_insumos'],
      ['insertar_insumos','activo_check'],['activo_check','guardar_borrador'],
      ['guardar_borrador','enviar_req'],['enviar_req','valida_presupuesto'],
      ['valida_presupuesto','pendiente'],['pendiente','autorizacion_jefe'],
      ['autorizacion_jefe','decision_auth'],['decision_auth','almacen'],
      ['almacen','compras_sc'],['compras_sc','compras_cotizacion'],
      ['compras_cotizacion','compras_comparativo'],['compras_comparativo','compras_oc'],
      ['compras_oc','compras_auth'],['compras_auth','compras_recepcion'],
      ['compras_recepcion','surtido_final'],['surtido_final','activo_responsiva'],
      ['activo_responsiva','cxp_recepcion_xml'],['cxp_recepcion_xml','cxp_validacion_sat'],
      ['cxp_validacion_sat','cxp_provision'],['cxp_provision','tesoreria_programacion'],
      ['tesoreria_programacion','tesoreria_vobo'],['tesoreria_vobo','tesoreria_auth'],
      ['tesoreria_auth','tesoreria_emision'],['tesoreria_emision','tesoreria_conciliacion'],
      ['tesoreria_conciliacion','fin']
    ]
  },
  activo_fijo: {
    name:'Activo Fijo — Campos Técnicos',
    steps:[
      'login','empresa','modulo_req','nueva_req','config_campos',
      'insertar_insumos','activo_check','activo_fijo_campos','guardar_borrador',
      'enviar_req','valida_presupuesto','pendiente',
      'autorizacion_jefe','decision_auth','almacen',
      'compras_sc','compras_cotizacion','compras_comparativo',
      'compras_oc','compras_auth','compras_recepcion',
      'surtido_final','activo_responsiva','cxp_recepcion_xml',
      'cxp_validacion_sat','cxp_provision','tesoreria_programacion',
      'tesoreria_vobo','tesoreria_auth','tesoreria_emision',
      'tesoreria_conciliacion','fin'
    ],
    edges:[
      ['login','empresa'],['empresa','modulo_req'],['modulo_req','nueva_req'],
      ['nueva_req','config_campos'],['config_campos','insertar_insumos'],
      ['insertar_insumos','activo_check'],['activo_check','activo_fijo_campos'],
      ['activo_fijo_campos','guardar_borrador'],
      ['guardar_borrador','enviar_req'],['enviar_req','valida_presupuesto'],
      ['valida_presupuesto','pendiente'],['pendiente','autorizacion_jefe'],
      ['autorizacion_jefe','decision_auth'],['decision_auth','almacen'],
      ['almacen','compras_sc'],['compras_sc','compras_cotizacion'],
      ['compras_cotizacion','compras_comparativo'],['compras_comparativo','compras_oc'],
      ['compras_oc','compras_auth'],['compras_auth','compras_recepcion'],
      ['compras_recepcion','surtido_final'],['surtido_final','activo_responsiva'],
      ['activo_responsiva','cxp_recepcion_xml'],['cxp_recepcion_xml','cxp_validacion_sat'],
      ['cxp_validacion_sat','cxp_provision'],['cxp_provision','tesoreria_programacion'],
      ['tesoreria_programacion','tesoreria_vobo'],['tesoreria_vobo','tesoreria_auth'],
      ['tesoreria_auth','tesoreria_emision'],['tesoreria_emision','tesoreria_conciliacion'],
      ['tesoreria_conciliacion','fin']
    ]
  },
  ampliacion: {
    name:'Ampliación de Presupuesto',
    steps:[
      'login','empresa','modulo_req','nueva_req','config_campos',
      'insertar_insumos','activo_check','guardar_borrador',
      'enviar_req','valida_presupuesto','bloqueo_presupuesto',
      'ampliacion_presupuesto','enviar_req','valida_presupuesto','pendiente'
    ],
    edges:[
      ['login','empresa'],['empresa','modulo_req'],['modulo_req','nueva_req'],
      ['nueva_req','config_campos'],['config_campos','insertar_insumos'],
      ['insertar_insumos','activo_check'],['activo_check','guardar_borrador'],
      ['guardar_borrador','enviar_req'],['enviar_req','valida_presupuesto'],
      ['valida_presupuesto','bloqueo_presupuesto'],
      ['bloqueo_presupuesto','ampliacion_presupuesto'],
      ['ampliacion_presupuesto','enviar_req'],
      ['enviar_req','valida_presupuesto'],['valida_presupuesto','pendiente']
    ]
  }
};
"""

new_content = content[:prefix_end_idx] + replacement + "\n" + content[postfix_start_idx:]

with open('sipp-flujo-interactivo.html', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("Patch applied successfully.")
