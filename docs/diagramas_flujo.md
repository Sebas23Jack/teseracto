# Diagramas de Flujo - Sistema Teseracto

## 1. Flujo de Autenticacion y Redireccion por Rol

```mermaid
flowchart TD
    A([Usuario ingresa a /login/]) --> B{Metodo?}
    B -->|GET| C[Renderiza login.html con LoginForm]
    B -->|POST| D[Autenticar credenciales]
    D --> E{Validas?}
    E -->|No| F[Mensaje error] --> C
    E -->|Si| G[login request, user]
    G --> H{Remember Me?}
    H -->|No| I[session set_expiry 0]
    H -->|Si| J[session set_expiry 1209600]
    I --> K{password_changed is None?}
    J --> K
    K -->|Si - 1ra vez| L[Redirect a cambiar_clave con warning]
    K -->|No| M{dias >= 60?}
    M -->|Si| L
    M -->|No| N{Es empleado?}
    N -->|Si| O{Superuser o Admin?}
    O -->|Si| P[Redirect a dashboard_admin]
    O -->|No| Q{Grupo contiene 'compra'?}
    Q -->|Si| R[Redirect a compras_dashboard]
    Q -->|No| S[Redirect a employee_dashboard]
    N -->|No| T{Es cliente?}
    T -->|Si| U[Redirect a cliente_home]
    T -->|No| P
```

## 2. Flujo de Venta - Contado

```mermaid
flowchart TD
    A([/ventas/nueva/]) --> B{Usuario tiene caja abierta?}
    B -->|No| C[Mensaje: Debe abrir caja] --> D[Redirect a caja_list]
    B -->|Si| E[GET: Renderiza venta_form.html]
    E --> F[Carga config: ENTRADA, INTERES, CUOTAS]
    F --> G[Select2 cliente / Select2 producto]
    G --> H[Usuario: POST formulario]
    H --> I[Validar datos]
    I --> J{Valido?}
    J -->|No| E
    J -->|Si| K[Iniciar transaction.atomic]
    K --> L[Calcular subtotal de productos]
    L --> M[Validar stock en BodegaProducto]
    M --> N{Stock suficiente?}
    N -->|No| O[Error: stock insuficiente por producto] --> E
    N -->|Si| P[Crear Venta estado=REGISTRADA]
    P --> Q[Generar numero_comprobante FAC-YYYYMMDD-NNNNNN]
    Q --> R[Crear VentaDetalle por cada producto]
    R --> S[Deducir stock BodegaProducto]
    S --> T[Crear Kardex Salida]
    T --> U[Actualizar Producto.stock global]
    U --> V{Es CONTADO?}
    V -->|Si| W[monto_pagado >= total?]
    W -->|No| O
    W -->|Si| X[Crear CajaMovimiento tipo=VENTA]
    X --> Y[Actualizar caja.efectivo += total]
    Y --> Z[Generar factura_pdf]
    Z --> AA[Guardar factura_pdf en Venta]
    AA --> AB[Auditoria CREATE]
    AB --> AC[Redirect a venta_detail]
```

## 3. Flujo de Venta - Credito

```mermaid
flowchart TD
    A([/ventas/nueva/ tipo=CREDITO]) --> B[Usuario tiene caja abierta?]
    B -->|No| C[Mensaje error] --> D[Redirect caja_list]
    B -->|Si| E[Render venta_form + seccion credito visible]
    E --> F[Config: %entrada, %interes, #cuotas]
    F --> G[POST formulario]
    G --> H[Validar: total >= $100, cliente != Publico General]
    H -->|Invalido| I[Mensaje error] --> E
    H -->|Valido| J[transaction.atomic]
    J --> K[Crear Venta, VentaDetalle, deducir stock, Kardex]
    K --> L[Calcular entrada = total * entrada%]
    L --> M[saldo_financiado = total - entrada]
    M --> N[Aplicar formula francesa: cuota = P*i*(1+i)^n/((1+i)^n-1)]
    N --> O[Crear Pago estado=PENDIENTE]
    O --> P[Crear N DetallePago cuotas]
    P --> Q[entrada > 0?]
    Q -->|Si| R[CajaMovimiento VENTA + caja.efectivo += entrada]
    Q -->|No| S[Generar contrato_pdf via xhtml2pdf]
    R --> S
    S --> T[Guardar contrato_pdf en Pago]
    T --> U[Generar factura_pdf]
    U --> V[Redirect a venta_detail]
    V --> W[Ver contrato y cronograma en detalle]
```

## 4. Flujo de Proforma

```mermaid
flowchart TD
    A([/ventas/proforma/]) --> B[SIN validacion de caja]
    B --> C[Render venta_form.html con es_proforma=True]
    C --> D[POST formulario]
    D --> E[transaction.atomic]
    E --> F[Crear Venta con caja=None, estado=PROFORMA]
    F --> G[Generar numero_comprobante PRO-YYYYMMDD-NNNNNN]
    G --> H[Crear VentaDetalle]
    H --> I[SIN descuento de stock]
    I --> J[SIN movimiento de caja]
    J --> K[SIN Kardex]
    K --> L[Generar factura_pdf]
    L --> M[Redirect a venta_detail]
```

## 5. Flujo de Compra

```mermaid
flowchart TD
    A([/nueva/]) --> B[GET: form con Select2 proveedor + productos]
    B --> C[JSON: productos por proveedor, impuestos por empresa]
    C --> D[POST: crear CompraDetalle]
    D --> E[Crear Compra estado=PENDIENTE, codigo COMP-NNNNN]

    E --> F{Accion siguiente?}
    
    F -->|Autorizar| G[/<pk>/autorizar/]
    G --> H{Solo si estado=PENDIENTE}
    H --> I[Cambia estado a AUTORIZADA]
    
    I --> J{Accion siguiente?}
    J -->|Pagar| K[/<pk>/pagar/]
    K --> L{Solo si AUTORIZADA}
    L --> M[Verificar presupuesto inventario]
    M --> N{Monto <= presupuesto?}
    N -->|No| O[Error: presupuesto insuficiente]
    N -->|Si| P[Crear DetallePagoCompra]
    P --> Q[Deducir presupuesto]
    Q --> R{Total pagado >= total compra?}
    R -->|Si| S[Estado = PAGADA]
    R -->|No| T[Estado = AUTORIZADA + parcial]
    
    S --> U{Accion siguiente?}
    U -->|Recibir| V[/<pk>/recibir/]
    V --> W{Solo si AUTORIZADA o PAGADA}
    W --> X[Seleccionar bodega por cada linea]
    X --> Y[transaction.atomic]
    Y --> Z[Crear Kardex Entrada]
    Z --> AA[Actualizar/Crear BodegaProducto + precio promedio]
    AA --> AB[Actualizar Producto.stock + precio_compra promedio]
    AB --> AC{Estado actual?}
    AC -->|PAGADA| AD[Estado = COMPLETA]
    AC -->|AUTORIZADA| AE[Estado = RECIBIDA]
```

## 6. Flujo de Caja

```mermaid
flowchart TD
    subgraph ABRIR
        A1[/cajas/<pk>/abrir/] --> A2[estado_caja=False?]
        A2 -->|Si| A3[Confirmar apertura]
        A3 --> A4[estado_caja=True]
        A4 --> A5[CajaMovimiento APERTURA]
    end

    subgraph OPERACIONES
        B1[Caja abierta] --> B2[Venta: CajaMovimiento VENTA + efectivo]
        B1 --> B3[Movimiento manual: /cajas/<pk>/movimiento/]
        B3 --> B4[Tipo: RETIRO/DEPOSITO/COMPRA/OTRO]
        B4 --> B5[Valida saldo suficiente si egreso]
        B5 --> B6[Actualiza efectivo/transferencia/cheque]
        B6 --> B7[CajaMovimiento]
    end

    subgraph ARQUEO
        C1[/cajas/<pk>/arqueo/] --> C2[estado_caja=True]
        C2 --> C3[Ingresar monto_fisico contado]
        C3 --> C4[Guardar caja.monto_fisico_arqueo]
        C4 --> C5[CajaMovimiento ARQUEO]
    end

    subgraph CERRAR
        D1[/cajas/<pk>/cerrar/] --> D2[estado_caja=True y arqueo != 0]
        D2 --> D3[Mostrar resumen: saldo sistema vs fisico]
        D3 --> D4[Calcular diferencia/faltante/sobrante]
        D4 --> D5[Confirmar cierre]
        D5 --> D6[CajaMovimiento CIERRE con diferencias]
        D6 --> D7[Reset: efectivo=10, transferencia=0, cheque=0]
        D7 --> D8[estado_caja=False, monto_fisico_arqueo=0]
        D8 --> D9[Auditoria]
    end

    ABRIR --> OPERACIONES
    OPERACIONES --> ARQUEO
    ARQUEO --> CERRAR
```

## 7. Flujo de Pago de Cuotas (Credito)

```mermaid
flowchart TD
    A([Click en cuota desde venta_detail]) --> B[Muestra form de pago]
    B --> C[Ingresar monto a pagar]
    C --> D[AJAX POST a api_registrar_pago_cuota]
    D --> E{Cuota existe y no pagada?}
    E -->|No| F[Error JSON]
    E -->|Si| G[Clamp monto <= restante]
    G --> H[transaction.atomic]
    H --> I[Actualizar DetallePago.monto_pagado]
    I --> J{monto_pagado >= monto_cuota?}
    J -->|Si| K[Estado cuota = PAGADO, fecha_pago=now]
    J -->|No| L[Estado cuota = PENDIENTE]
    K --> M{Evaluar Pago.estado}
    L --> M
    M --> N[Todas pagadas?]
    N -->|Si| O[Pago.estado = CANCELADO]
    N -->|No| P[Alguna con pago parcial?]
    P -->|Si| Q[Pago.estado = PAGANDO]
    P -->|No| R[Pago.estado = PENDIENTE]
    O --> S[Crear CajaMovimiento VENTA]
    Q --> S
    R --> S
    S --> T[caja.efectivo += monto_pagado]
    T --> U[Generar pagare_pdf]
    U --> V[Guardar en cuota.comprobante]
    V --> W[Auditoria]
    W --> X[Response JSON success]
```

## 8. Flujo de Gestion de Empleados

```mermaid
flowchart TD
    subgraph CREAR
        A[/empleados/crear/] --> B[Formulario con datos personales]
        B --> C[Seleccionar empresa -> sucursal]
        C --> D[POST: crear Persona + Empleado]
        D --> E[Generar username automatico]
        E --> F[Generar password aleatorio]
        F --> G[Enviar credenciales por email]
        G --> H[Auditoria CREATE]
        H --> I[Redirect a lista]
    end

    subgraph ASIGNAR_ROL
        J[/empleados/asignar_roles/<pk>/] --> K[Mostrar todos los grupos]
        K --> L[Seleccionar con checkboxes]
        L --> M[POST: empleado.groups.set(grupos)]
        M --> N[Auditoria]
        N --> O[Redirect]
    end

    subgraph ASIGNAR_CAJA
        P[/empleados/asignar-caja/<pk>/] --> Q{Empleado tiene sucursal?}
        Q -->|No| R[Mensaje error]
        Q -->|Si| S{Es Vendedor?}
        S -->|No| T[Mensaje error]
        S -->|Si| U[Mostrar cajas disponibles de su sucursal]
        U --> V[POST: asignar caja.empleado = empleado]
        V --> W[Desasignar caja anterior si existe]
        W --> X[Auditoria]
    end

    subgraph EDITAR
        Y[/empleados/editar/<pk>/] --> Z[Formulario prellenado]
        Z --> AA[POST: actualizar datos]
        AA --> AB[Auditoria UPDATE]
    end

    CREAR --> ASIGNAR_ROL
    ASIGNAR_ROL --> ASIGNAR_CAJA
```

## 9. Flujo de Generacion de PDFs

```mermaid
flowchart TD
    subgraph FACTURA
        A1[Trigger: venta_create o boton en detalle] --> A2[generar_factura_pdf]
        A2 --> A3[Render factura_pdf.html con contexto]
        A3 --> A4[xhtml2pdf.pisaDocument]
        A4 --> A5{Error?}
        A5 -->|Si| A6[Return None]
        A5 -->|No| A7[Return ContentFile]
        A7 --> A8[Guardar en venta.factura_pdf]
        A8 --> A9[Redirect a URL del archivo]
    end

    subgraph CONTRATO
        B1[Trigger: venta_create CREDITO o boton] --> B2[generar_contrato_pdf]
        B2 --> B3[Render contrato_pdf.html]
        B3 --> B4[Comparecientes, Clausulas, Firma]
        B4 --> B5[xhtml2pdf]
        B5 --> B6[Guardar en pago.contrato_pdf]
    end

    subgraph PAGARE
        C1[Trigger: api_registrar_pago_cuota] --> C2[generar_pagare_pdf]
        C2 --> C3[Render pagare_pdf.html]
        C3 --> C4[Monto, cuota, deudor, acreedor]
        C4 --> C5[xhtml2pdf]
        C5 --> C6[Guardar en cuota.comprobante]
    end
```

## 10. Flujo de Dashboards y KPIs

```mermaid
flowchart TD
    A([Login exitoso]) --> B{Redireccion por rol}
    B -->|Admin / Superuser| C[/dashboard_admin/]
    B -->|Compras| D[/dashboard/compras/]
    B -->|Empleado/Vendedor| E[/dashboard/employee/]

    subgraph ADMIN
        C --> C1[KPI: Ventas mes/hoy]
        C1 --> C2[KPI: Compras mes]
        C2 --> C3[KPI: Utilidad mes]
        C3 --> C4[KPI: Ticket promedio]
        C4 --> C5[KPI: Stock bajo]
        C5 --> C6[KPI: Creditos pendientes]
        C6 --> C7[Chart: Ventas mensuales bar]
        C7 --> C8[Chart: Top productos]
        C8 --> C9[Chart: Forma pago dona]
        C9 --> C10[Chart: Por sucursal]
        C10 --> C11[Tabla: Ultimas 10 ventas]
    end

    subgraph COMPRAS
        D --> D1[KPI: Pendientes]
        D1 --> D2[KPI: Autorizadas]
        D2 --> D3[KPI: Pagadas]
        D3 --> D4[KPI: Recibidas]
        D4 --> D5[KPI: Gasto del mes]
        D5 --> D6[KPI: Stock bajo]
        D6 --> D7[Chart: Compras por mes]
        D7 --> D8[Chart: Estado compras dona]
        D8 --> D9[Chart: Top proveedores bar]
        D9 --> D10[Chart: Radar resumen]
        D10 --> D11[Tabla: Compras recientes]
    end

    subgraph EMPLEADO
        E --> E1[Info: Sucursal + Caja actual]
        E1 --> E2[KPI: Ventas hoy]
        E2 --> E3[KPI: Total hoy]
        E3 --> E4[KPI: Ventas mes]
        E4 --> E5[KPI: Total mes]
        E5 --> E6[KPI: Ticket promedio]
        E6 --> E7[KPI: Credito/Contado]
        E7 --> E8[Acciones rapidas]
        E8 --> E9[Chart: Ventas por dia]
        E9 --> E10[Chart: Metodo pago dona]
        E10 --> E11[Tabla: Mis ultimas ventas]
    end
```

## 11. Diagrama de Base de Datos (Relaciones Principales)

```mermaid
erDiagram
    Persona ||--o{ Cliente : "hereda"
    Persona ||--o{ Proveedor : "hereda"
    Persona ||--o{ Empleado : "hereda"
    
    Empresa ||--o{ Sucursal : tiene
    Sucursal ||--o{ Empleado : tiene
    Sucursal ||--o{ Caja : contiene
    Empleado ||--o{ Caja : opera
    Empleado ||--o{ Venta : registra
    
    Caja ||--o{ CajaMovimiento : registra
    Caja ||--o{ Venta : genera
    
    Cliente ||--o{ Venta : compra
    Venta ||--o| Pago : "tiene credito"
    Venta ||--o{ VentaDetalle : contiene
    Venta ||--o{ Kardex : genera
    
    Pago ||--o{ DetallePago : "se divide en cuotas"
    
    Producto ||--o{ VentaDetalle : vendido
    Producto ||--o{ BodegaProducto : almacenado
    BodegaProducto ||--o{ Bodega : pertenece
    
    Producto ||--o{ CompraDetalle : comprado
    Compra ||--o{ CompraDetalle : contiene
    Compra ||--o{ DetallePagoCompra : pagos
    Compra ||--o{ Kardex : genera
    
    Proveedor ||--o{ Compra : provee
    Producto ||--o{ Kardex : movimientos
    
    Empresa ||--o{ ConfiguracionEmpresa : config
    ConfiguracionEmpresa }o--|| Configuracion : define
    
    Menu ||--o{ Menu : "padre-hijo"
    Menu ||--o{ AccesoMenu : restringe
```

## 12. Mapa de Navegacion del Sistema

```mermaid
flowchart LR
    subgraph Login
        L[/login/]
    end

    subgraph Dashboard
        DA[/dashboard_admin/]
        DC[/dashboard/compras/]
        DE[/dashboard/employee/]
    end

    subgraph Empresa
        EM[/empresas/]
        SU[/sucursales/]
        CF[/configuraciones/]
    end

    subgraph Usuarios
        EP[/empleados/]
        GR[/grupos/]
        CL[/clientes/]
        PV[/proveedores/]
    end

    subgraph Inventario
        PR[/productos/]
        CA[/categorias/]
        MA[/marcas/]
        UN[/unidades/]
        BO[/bodegas/]
    end

    subgraph Compras
        CM[/compras/]
        NV[/nueva/]
    end

    subgraph Ventas
        VT[/ventas/]
        VP[/ventas/proforma/]
        VN[/ventas/nueva/]
    end

    subgraph Caja
        CJ[/cajas/]
        NA[/cajas/nueva/]
    end

    L --> DA
    L --> DC
    L --> DE
    DA --> EM & EP & PR & VT & CJ
    DC --> CM & NV
    DE --> VN & VT & PR
    EM --> SU --> CF
    EP --> GR & CL & PV
    PR --> CA & MA & UN & BO
    VT --> VN & VP
    CJ --> NA
```

## 13. Flujo del Kardex (Inventario)

```mermaid
flowchart TD
    subgraph ENTRADA [Entrada - Compra]
        A1[/recibir_compra/] --> A2[Seleccionar bodega por linea]
        A2 --> A3[transaction.atomic por cada linea]
        A3 --> A4{BodegaProducto existe?}
        A4 -->|No| A5[Crear BodegaProducto]
        A4 -->|Si| A6[Cargar BodegaProducto existente]
        A5 --> A7[Calcular costo promedio ponderado]
        A6 --> A7
        A7 --> A8{nuevo_precio_compra != actual?}
        A8 -->|Si| A9[Actualizar precio_compra en BodegaProducto]
        A8 -->|No| A10[Mantener precio actual]
        A9 --> A11[Actualizar Producto.precio_compra = promedio]
        A10 --> A11
        A11 --> A12[Calcular: nuevo_stock = stock + cantidad entrada]
        A12 --> A13[Calcular: nuevo_costo_total = costo_total_actual + (cantidad * precio_compra)]
        A13 --> A14[nuevo_costo_promedio = nuevo_costo_total / nuevo_stock]
        A14 --> A15[Actualizar BodegaProducto.stock y precio_compra]
        A15 --> A16[Actualizar Producto.stock += cantidad]
        A16 --> A17[Crear Kardex: tipo_movimiento='E', cantidad_entrada, costo_unitario_entrada, costo_total_entrada]
        A17 --> A18{Kardex error?}
        A18 -->|Si| A19[ROLLBACK todo]
        A18 -->|No| A20[Commit transaccion]
    end

    subgraph SALIDA [Salida - Venta]
        S1[/venta_create/] --> S2[Deducir stock de BodegaProducto]
        S2 --> S3[Ordenar bodegas por stock descendente]
        S3 --> S4[Por cada producto en la venta:]
        S4 --> S5{Stock en bodega actual >= cantidad?}
        S5 -->|Si| S6[Deducir toda la cantidad de esta bodega]
        S5 -->|No| S7[Deducir parcial, pasar a siguiente bodega]
        S6 --> S8[cantidad_restante = 0]
        S7 --> S9[cantidad_restante -= stock_bodega]
        S9 --> S5
        S8 --> S10[Actualizar Producto.stock -= cantidad total]
        S10 --> S11[Crear Kardex: tipo_movimiento='S', cantidad_salida, costo_unitario_salida, costo_total_salida]
    end

    subgraph KARDEX_TABLE [Estructura del Kardex]
        K1[Registro por cada movimiento]
        K2[Campos: tipo_movimiento E/S]
        K3[cantidad_entrada / cantidad_salida]
        K4[costo_unitario_entrada/salida]
        K5[costo_total_entrada/salida]
        K6[detalle: 'Venta FAC-...' o 'Compra COMP-...']
        K7[bodega_codigo, compra_codigo, venta_codigo]
        K8[estado: REGISTRADA / ANULADA]
    end

    ENTRADA --> KARDEX_TABLE
    SALIDA --> KARDEX_TABLE
```

## 14. Flujo de Caja - Completo (Apertura, Operaciones, Arqueo, Cierre)

```mermaid
flowchart TD
    subgraph APERTURA
        A1[/cajas/<pk>/abrir/] --> A2{estado_caja=False?}
        A2 -->|No| A3[Mensaje: Ya esta abierta]
        A2 -->|Si| A4[Formulario confirmacion]
        A4 --> A5[POST]
        A5 --> A6[estado_caja = True]
        A6 --> A7[CajaMovimiento: tipo='APERTURA', monto=0]
        A7 --> A8[Auditoria]
    end

    subgraph MOVIMIENTO_MANUAL
        M1[/cajas/<pk>/movimiento/] --> M2{estado_caja=True?}
        M2 -->|No| M3[Error: Caja cerrada]
        M2 -->|Si| M4[Form: tipo, forma_pago, monto, motivo, institucion]
        M4 --> M5{Es RETIRO/COMPRA/OTRO egreso?}
        M5 -->|Si| M6{saldo_forma_pago >= monto?}
        M6 -->|No| M7[Error: Saldo insuficiente]
        M6 -->|Si| M8[Deducir saldo forma_pago]
        M5 -->|No es egreso| M9[Es DEPOSITO ingreso]
        M9 --> M10[Incrementar saldo forma_pago]
        M8 --> M11[Actualizar monto_total]
        M10 --> M11
        M11 --> M12[CajaMovimiento con saldos anteriores]
        M12 --> M13[Auditoria]
    end

    subgraph VENTA_AUTO [Movimiento Automatico por Venta]
        V1[Venta Contado/Credito con entrada] --> V2[CajaMovimiento: tipo='VENTA']
        V2 --> V3[forma_pago = metodo_pago de la venta]
        V3 --> V4[monto = total de la venta o entrada]
        V4 --> V5[Incrementar caja.efectivo/transferencia/cheque]
        V5 --> V6[Guardar saldos anteriores en CajaMovimiento]
    end

    subgraph PAGO_CUOTA [Movimiento por Pago de Cuota]
        P1[api_registrar_pago_cuota] --> P2[CajaMovimiento: tipo='VENTA']
        P2 --> P3[forma_pago='EFECTIVO']
        P3 --> P4[monto = monto_pagado]
        P4 --> P5[caja.efectivo += monto_pagado]
    end

    subgraph ARQUEO
        R1[/cajas/<pk>/arqueo/] --> R2{estado_caja=True?}
        R2 -->|No| R3[Error: Caja cerrada]
        R2 -->|Si| R4[Form: monto_fisico (dinero contado fisico)]
        R4 --> R5[POST]
        R5 --> R6[caja.monto_fisico_arqueo = monto_fisico]
        R6 --> R7[CajaMovimiento: tipo='ARQUEO']
    end

    subgraph CIERRE
        C1[/cajas/<pk>/cerrar/] --> C2{estado_caja=True?}
        C2 -->|No| C3[Error]
        C2 -->|Si| C4{monto_fisico_arqueo != 0?}
        C4 -->|No| C5[Error: Debe hacer arqueo primero]
        C4 -->|Si| C6[CalcularTotales]
        C6 --> C7[sistema = caja.efectivo + transferencia + cheque]
        C7 --> C8[fisico = caja.monto_fisico_arqueo]
        C8 --> C9[diferencia = fisico - sistema]
        C9 --> C10{diferencia > 0?}
        C10 -->|Si| C11[sobrante = diferencia, faltante = 0]
        C10 -->|No| C12[faltante = |diferencia|, sobrante = 0]
        C11 --> C13[Calcular total_ingresos (DEPOSITOS)]
        C12 --> C13
        C13 --> C14[Calcular total_egresos (RETIROS+COMPRAS)]
        C14 --> C15[Mostrar resumen en pantalla]
        C15 --> C16{Confirmar cierre?}
        C16 -->|No| C17[Cancelar]
        C16 -->|Si| C18[Crear CajaMovimiento: tipo='CIERRE']
        C18 --> C19[caja.efectivo = 10]
        C19 --> C20[caja.transferencia = 0]
        C20 --> C21[caja.cheque = 0]
        C21 --> C22[caja.monto_total = 10]
        C22 --> C23[caja.estado_caja = False]
        C23 --> C24[caja.monto_fisico_arqueo = 0]
        C24 --> C25[Auditoria]
    end

    APERTURA --> MOVIMIENTO_MANUAL
    APERTURA --> VENTA_AUTO
    APERTURA --> PAGO_CUOTA
    MOVIMIENTO_MANUAL --> ARQUEO
    VENTA_AUTO --> ARQUEO
    PAGO_CUOTA --> ARQUEO
    ARQUEO --> CIERRE
```

## 15. Flujo del Sistema de Configuraciones

```mermaid
flowchart TD
    subgraph MODELO [Modelo de Datos]
        M1[Configuracion: define nombre + descripcion + id_auxiliar]
        M2[ConfiguracionEmpresa: relaciona Configuracion + Empresa + valor concreto]
        M1 --> M2
    end

    subgraph ADMIN_CRUD [Administracion de Configuraciones]
        C1[/configuraciones/] --> C2[Lista de todas las configuraciones]
        C2 --> C3[/configuraciones/crear/]
        C3 --> C4[Crear: nombre, descripcion, id_auxiliar]
        C2 --> C5[/configuraciones/editar/<pk>/]
        C5 --> C6[Editar configuracion]
        C2 --> C7[/configuraciones/toggle-estado/<pk>/]
    end

    subgraph ASIGNACION [Asignacion a Empresas]
        A1[/empresas/<empresa_pk>/configuraciones/asignar/] --> A2[Lista asignaciones actuales]
        A2 --> A3[/asignar/crear]
        A3 --> A4[Seleccionar configuracion + empresa + valor]
        A2 --> A5[/asignar/editar/<pk>/]
        A2 --> A6[/asignar/toggle_estado/<pk>/]
    end

    subgraph USO_EN_SISTEMA [Como se usan en el sistema]
        U1[compra_create carga impuestos]
        U1 --> U2[_obtener_impuestos_por_empresa]
        U2 --> U3[ConfiguracionEmpresa.objects.filter empresa=actual]
        U3 --> U4[Filtra por descripcion: IVA, IMPUESTO_1, IMPUESTO_2]
        U4 --> U5[Retorna dict con nombre, valor, id]

        U6[venta_create carga config credito]
        U6 --> U7[_obtener_config_credito]
        U7 --> U8[ConfiguracionEmpresa: ENTRADA_CREDITO, INTERES_CREDITO, CUOTAS_CREDITO]
        U8 --> U9[Retorna %entrada, %interes, #cuotas]

        U10[pagar_compra verifica presupuesto]
        U10 --> U11[obtener_presupuesto_inventario]
        U11 --> U12[ConfiguracionEmpresa: PRESUPUESTO INVENTARIO]
        U12 --> U13[Valida que monto <= presupuesto]
        U13 --> U14[actualizar_presupuesto_inventario: descuenta del presupuesto]

        U15[producto_create carga precios]
        U15 --> U16[obtener_configuraciones_precio]
        U16 --> U17[ConfiguracionEmpresa: PORCENTAJE_CLIENTE, PORCENTAJE_DISTRIBUIDOR, PORCENTAJE_PROMOCION]
    end

    MODELO --> ADMIN_CRUD
    ADMIN_CRUD --> ASIGNACION
    ASIGNACION --> USO_EN_SISTEMA
```

## 16. Flujo de Creacion de Producto y Calculo de Precios

```mermaid
flowchart TD
    A([/productos/crear/]) --> B[Formulario con datos]
    B --> C[Campos basicos: codigo, nombre, descripcion, modelo]
    C --> D[Categoria, Marca, UnidadMedida]
    D --> E[stock_minimo, stock_maximo]
    E --> F[tipo: Producto / Servicio]
    F --> G[precio_compra = costo del producto]
    G --> H[Obtener porcentajes de ConfiguracionEmpresa]
    H --> I[%cliente, %distribuidor, %promocion]
    I --> J[Calcular precios de venta:]
    J --> K[precio_venta_cliente = precio_compra * (1 + %cliente/100)]
    K --> L[precio_venta_distribuidor = precio_compra * (1 + %distribuidor/100)]
    L --> M[precio_venta_promocion = precio_compra * (1 + %promocion/100)]
    M --> N[POST: guardar en DB]
    N --> O[Auditoria CREATE]
    O --> P[Redirect a producto_list]
```

## 17. Flujo de Asignacion de Producto a Bodega

```mermaid
flowchart TD
    A([/bodegas/asignar_producto/<bodega_id>/]) --> B[Formulario]
    B --> C[Seleccionar producto de la empresa]
    C --> D[stock inicial en esta bodega]
    D --> E[precio_compra inicial (desde Producto)]
    E --> F[%cliente, %distribuidor, %promocion (desde Producto)]
    F --> G[Se calculan precios de venta en bodega]
    G --> H[POST: crear BodegaProducto]
    H --> I[Actualizar Producto.stock += stock_asignado]
    I --> J[Auditoria]

    subgraph ACTUALIZAR_PORCENTAJES
        K[/bodegas/asignacion/<pk>/actualizar_porcentajes/] --> L[API: sincroniza porcentajes desde Producto]
        L --> M[BodegaProducto.porcentaje_cliente = Producto.porcentaje_cliente]
        M --> N[BodegaProducto.precio_venta_cliente = Producto.precio_venta_cliente]
        N --> O[Igual para distribuidor y promocion]
        O --> P[Response JSON success]
    end
```

## 18. Flujo del Sistema de Menu y Acceso por Rol

```mermaid
flowchart TD
    subgraph ADMINISTRACION [Admin - Configuracion de Menus]
        A1[/admin/menu/menu/] --> A2[CRUD de entradas Menu]
        A2 --> A3[Campos: nombre, url, icono, orden, estado, padre, permiso]
        A3 --> A4[/admin/menu/accesomenu/]
        A4 --> A5[Asignar: menu + grupo]
        A5 --> A6[Un menu puede tener multiples grupos]
        A6 --> A7[Un grupo puede tener multiples menus]
    end

    subgraph RENDERIZACION [Renderizado del Menu]
        R1[Request a cualquier pagina] --> R2[context_processors.menus_context]
        R2 --> R3{Usuario autenticado?}
        R3 -->|No| R4[menus = lista vacia]
        R3 -->|Si| R5{Superuser?}
        R5 -->|Si| R6[Cargar TODOS los menus activos]
        R5 -->|No| R7[Obtener grupos del usuario]
        R7 --> R8[Obtener permisos del usuario]
        R8 --> R9[Filtrar menus por:]
        R9 --> R10[AccesoMenu.grupo IN grupos_usuario]
        R10 --> R11[Menu.permission_required IN permisos_usuario]
        R11 --> R12[Menus visibles = union de ambos filtros]
        R12 --> R13[Construir arbol: padres con hijos]
        R13 --> R14[Para cada padre:]
        R14 --> R15{hijos_visibles?}
        R15 -->|Si| R16[Agregar como seccion con hijos]
        R15 -->|No| R17{padre visible?}
        R17 -->|Si| R18[Agregar como item individual]
    end

    subgraph PLANTILLA [Render en Plantilla.html]
        T1[Sidebar: recorrer menus]
        T1 --> T2{menu.children?}
        T2 -->|Si| T3[Renderizar como seccion]
        T3 --> T4[nav-section-title + submenu-items]
        T2 -->|No| T5[Renderizar como nav-item individual]
        T5 --> T6[icono + nombre + clase active]
        T4 --> T7[Para cada hijo: submenu-item]
        T7 --> T8[icono + nombre + clase active]
    end

    subgraph GRUPOS_ACTUALES [Grupos y Accesos Configurados]
        G1[Administrador: TODOS los menus]
        G2[Vendedor: Cajas, Clientes, Productos, Ventas]
        G3[Compras: Compras, Proveedores, Productos, Categorias, Unidades, Clientes]
    end

    ADMINISTRACION --> RENDERIZACION
    RENDERIZACION --> PLANTILLA
    PLANTILLA --> G1
    PLANTILLA --> G2
    PLANTILLA --> G3
```

## 19. Flujo de Envio de Credenciales y Cambio de Contrasena

```mermaid
flowchart TD
    subgraph CREAR_EMPLEADO [Creacion de Empleado]
        A1[/empleados/crear/] --> A2[Formulario empleado]
        A2 --> A3[POST: guardar]
        A3 --> A4[username = nombre.apellido]
        A4 --> A5[password = generar_password()]
        A5 --> A6[set_password + save]
        A6 --> A7[enviar_credenciales por email]
        A7 --> A8{Email enviado?}
        A8 -->|Si| A9[Success: credenciales enviadas]
        A8 -->|No| A10[Warning: mostrar username y password en pantalla]
        A9 --> A11[Auditoria CREATE]
        A10 --> A11
    end

    subgraph REENVIAR [Reenvio de Credenciales]
        B1[/empleados/reenviar_credenciales/<pk>/] --> B2{empleado.email existe?}
        B2 -->|No| B3[Error: sin email registrado]
        B2 -->|Si| B4[generar nuevo password]
        B4 --> B5[set_password + save]
        B5 --> B6[enviar_credenciales]
        B6 --> B7{Exito?}
        B7 -->|Si| B8[Mensaje success]
        B7 -->|No| B9[Mostrar nueva password en pantalla]
    end

    subgraph CAMBIO_CLAVE [Cambio de Contrasena]
        C1[Login detecta password_changed is None] --> C2[Redirect a cambiar_clave]
        C1 --> C3[Login detecta >= 60 dias sin cambio] --> C2
        C2 --> C4[/cambiar-clave/]
        C4 --> C5[PasswordChangeForm]
        C5 --> C6[POST: form.save()]
        C6 --> C7[password_changed = timezone.now()]
        C7 --> C8[update_session_auth_hash]
        C8 --> C9[Redirect a dashboard]
    end

    subgraph CORREO [Plantilla de Correo]
        D1[credenciales_empleado.html]
        D1 --> D2[Renderiza con: nombre_completo, username, password]
        D2 --> D3[Envia via Django EmailMessage]
    end

    CREAR_EMPLEADO --> REENVIAR
    REENVIAR --> CAMBIO_CLAVE
    CAMBIO_CLAVE --> CORREO
```

## 20. Flujo de Auditoria (Registro de Todos los Cambios)

```mermaid
flowchart TD
    subgraph EVENTOS_AUDITADOS [Operaciones que generan Auditoria]
        A1[CREATE: empleado, cliente, proveedor, venta, compra, empresa, sucursal, config, grupo, producto, caja, bodega, marca, categoria]
        A2[UPDATE: editar empleado, toggle estado, asignar roles, asignar caja, pago cuota, cierre caja, editar perfil, cambiar clave]
        A3[Operaciones especiales: reenviar credenciales, autorizar/pagar/recibir compra]
    end

    subgraph ESTRUCTURA [Campos del registro]
        B1[tabla_afectada: nombre de la tabla]
        B2[operacion: CREATE / UPDATE]
        B3[registro_id: PK del registro]
        B4[datos_anteriores: JSON con valores viejos]
        B5[datos_nuevos: JSON con valores nuevos]
        B6[estado: Boolean (activo/anulado)]
        B7[descripcion: texto legible]
        B8[fecha_crea: auto_now_add]
        B9[usuario_crea: ID del usuario]
    end

    subgraph CONSULTA [Como se consulta]
        C1[Admin: /admin/auditoria/auditoria/]
        C2[Filtros: por tabla, operacion, usuario, fecha]
        C3[Indices: (tabla_afectada, fecha_crea)]
    end

    EVENTOS_AUDITADOS --> ESTRUCTURA
    ESTRUCTURA --> CONSULTA
```

## Resumen de Estados por Proceso

```mermaid
stateDiagram-v2
    state "Venta" as V
    [*] --> PROFORMA: Crear proforma
    [*] --> REGISTRADA: Crear venta
    REGISTRADA --> FACTURADA: Generar factura
    REGISTRADA --> ANULADA: Anular
    PROFORMA --> REGISTRADA: Convertir

    state "Compra" as C
    [*] --> PENDIENTE: Crear
    PENDIENTE --> AUTORIZADA: Autorizar
    AUTORIZADA --> PAGADA: Pagar total
    AUTORIZADA --> RECIBIDA: Recibir sin pagar
    PAGADA --> COMPLETA: Recibir
    RECIBIDA --> COMPLETA: Pagar
    PENDIENTE --> ANULADA: Anular

    state "Credito (Pago)" as P
    [*] --> PENDIENTE: Venta credito
    PENDIENTE --> PAGANDO: Pago parcial
    PENDIENTE --> VENCIDO: Vence
    PAGANDO --> CANCELADO: Cancelar todas
    PAGANDO --> VENCIDO: Vence resto

    state "Cuota (DetallePago)" as D
    [*] --> PENDIENTE: Crear
    PENDIENTE --> PAGADO: Pagar
    PENDIENTE --> VENCIDO: Vence

    state "Caja" as J
    [*] --> CLOSED: Crear
    CLOSED --> OPEN: Abrir
    OPEN --> ARQUEO: Arqueo fisico
    ARQUEO --> CLOSED: Cerrar
    OPEN --> CLOSED: Cerrar directo
```
