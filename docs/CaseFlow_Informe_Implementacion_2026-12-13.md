# CaseFlow — Informe de reanudación

Fecha: 13 de diciembre de 2026. **Resultado: bloqueado antes de cualquier escritura en Dataverse.** La autorización del usuario continúa vigente; no se solicita una nueva aprobación del alcance.

## Destino y conexión

| Comprobación | Resultado |
|---|---|
| URL autorizada | `https://org63c8a319.crm4.dynamics.com` |
| Perfil local activo | `DEV`, organización `DEV` |
| Identidad guardada en el perfil | `admin@732n9k2d.onmicrosoft.com` |
| Tenant guardado | `9f171a6a-593e-4f05-a9b8-159fdb666084` |
| Conexión MCP | Lecturas reales de esquemas y registros satisfactorias mediante `mcp__dataverse_org63c8a319` |
| Organización consultada mediante MCP | `org63c8a319` |
| GUID de organización | `415e70d7-c1f4-f111-a5e0-000d3a3a0271` |
| Estado / idioma base | Active (`3`) / inglés (`1033`) |
| Identidad efectiva de ejecución | No verificada: la petición `WhoAmI` falló antes de obtener respuesta de Dataverse |
| Privilegios efectivos | No verificados; no se infieren del nombre del usuario ni de roles |

El perfil guardado coincide con el destino autorizado, pero no demuestra por sí solo la identidad efectiva de una llamada ni sus permisos. La lectura MCP confirma conectividad con la organización; no sustituye la comprobación de personalización.

## Bloqueo

La llamada de solo lectura de Dataverse CLI a `/api/data/v9.2/WhoAmI`, dirigida explícitamente a DEV, terminó con código `1`:

```text
Could not get access to the shared lock file.
UnauthorizedAccessException: Access to the path
C:\Users\User\AppData\Local\Microsoft\DataverseCli\tokencache_msalv3.dat.lockfile
is denied.
```

Por ello no se pudo ejecutar con garantías la comprobación efectiva mediante `RetrieveUserSetOfPrivilegesByNames`. **No hay evidencia de que al usuario le falten privilegios de Dataverse:** el fallo observado corresponde al acceso local a la caché de autenticación.

Se detuvieron las operaciones remotas tras este fallo, conforme a la restricción del usuario. No se modificaron credenciales, permisos, roles ni configuración de seguridad; no se intentó sortear la restricción local.

Las herramientas MCP disponibles no exponen una operación general de Web API para este preflight ni las capacidades completas necesarias para Global Choices, Alternate Keys y autonumber. El catálogo de APIs públicas consultado no ofreció una API adecuada para completar este trabajo. PAC no se encontró en PATH y el Python activo no tiene `azure`, `msal`, `requests` ni `PowerPlatform`. El directorio de trabajo no es un repositorio Git.

## Componentes existentes comprobados

| Componente | Nombre real | GUID | Validación |
|---|---|---|---|
| Solución | `CaseFlow` | `0bc6ef74-5af6-f111-a2ce-6045bd8c2903` | Unmanaged; versión `1.0.0.0` |
| Publisher | `Allsetic` | `e39d0e59-5af6-f111-a2ce-6045bd8c2903` | Prefijo `al`; prefijo numérico de opciones `12091`; vinculado a CaseFlow |
| Canvas App preexistente | Nombre no consultado | `ff6f2be3-c71b-4378-aab2-dd87135c0da5` | Único componente devuelto por la consulta de CaseFlow; tipo `300`; no modificado |
| Pertenencia de esa app a la solución | `solutioncomponent` | `6df2ffd4-5af6-f111-a2ce-6045bd8c2903` | `rootcomponentbehavior = 0` |

La consulta de componentes devolvió una fila, con un límite de 100; no evidenció tablas, columnas, relaciones, claves o Choices incorporados a CaseFlow. Esto no descarta componentes sueltos o metadatos sin publicar fuera de esa solución.

## Comprobación de creaciones parciales

| Tabla objetivo | Resultado de `describe` | GUID |
|---|---|---|
| `al_requesttype` | Entidad no encontrada | No disponible |
| `al_request` | Entidad no encontrada | No disponible |

Correlaciones de las respuestas: `698f7d47-5e9e-4ea1-a342-89f9f29bbae3` y `ae311f08-b84b-4e10-a098-9c8fec02981b`, respectivamente. La ausencia en este mecanismo de lectura no sustituye una inspección completa de metadatos publicados y no publicados antes de crear.

## Operaciones realizadas

1. Lectura de la especificación local y de las instrucciones Dataverse de conexión, metadatos y soluciones.
2. Descubrimiento MCP de CaseFlow y del catálogo de APIs públicas.
3. Lectura de esquemas de organización, usuario, solución, publisher y componentes de solución.
4. Consulta de la organización, CaseFlow, Allsetic y los componentes de CaseFlow.
5. Inspección directa de las dos tablas autorizadas: no encontradas mediante MCP.
6. Lectura del perfil local DEV e intento de `WhoAmI`: bloqueado por acceso local al archivo de bloqueo.
7. Creación de este informe y actualización del estado documental de conexión en el workspace.

**Escrituras remotas realizadas: cero.** No se crearon tablas, columnas, Choices, relaciones, claves, formularios, aplicaciones, flujos ni registros de demostración. No se modificaron soluciones ni componentes existentes.

## Inventario pendiente de implementación

Los nombres siguientes proceden del diseño local, no de metadatos creados. **No tienen GUID verificado.** Los identificadores primarios de sistema `al_requesttypeid` y `al_requestid` no se cuentan entre las 31 columnas personalizadas previstas.

| Tabla | Columna prevista | Tipo previsto | GUID |
|---|---|---|---|
| `al_requesttype` | `al_name` | Text (100), nombre principal | Pendiente |
| `al_requesttype` | `al_code` | Text (50) | Pendiente |
| `al_requesttype` | `al_description` | Multiple lines of text | Pendiente |
| `al_requesttype` | `al_isactive` | Yes/No | Pendiente |
| `al_requesttype` | `al_portalenabled` | Yes/No | Pendiente |
| `al_requesttype` | `al_requirestechnicalwork` | Yes/No | Pendiente |
| `al_requesttype` | `al_requiresfinaldecision` | Yes/No | Pendiente |
| `al_requesttype` | `al_allowsadditionalinfo` | Yes/No | Pendiente |
| `al_requesttype` | `al_offlineeligible` | Yes/No | Pendiente |
| `al_requesttype` | `al_defaultpriority` | Choice compartido de prioridad | Pendiente |
| `al_requesttype` | `al_defaultofficerteamid` | Lookup → `team` | Pendiente |
| `al_requesttype` | `al_defaultapproverteamid` | Lookup → `team` | Pendiente |
| `al_requesttype` | `al_sortorder` | Whole Number | Pendiente |
| `al_requesttype` | `al_validfrom` | Date Only | Pendiente |
| `al_requesttype` | `al_validto` | Date Only | Pendiente |
| `al_request` | `al_requestnumber` | Text / autonumber `REQ-{SEQNUM:6}` | Pendiente |
| `al_request` | `al_name` | Text (150), nombre principal | Pendiente |
| `al_request` | `al_requesttypeid` | Lookup → `al_requesttype` | Pendiente |
| `al_request` | `al_applicantcontactid` | Lookup → `contact` | Pendiente |
| `al_request` | `al_applicantaccountid` | Lookup → `account` | Pendiente |
| `al_request` | `al_description` | Multiple lines of text | Pendiente |
| `al_request` | `al_requeststatus` | Global Choice | Pendiente |
| `al_request` | `al_priority` | Global Choice | Pendiente |
| `al_request` | `al_sourcechannel` | Global Choice | Pendiente |
| `al_request` | `al_routingkey` | Text (100) | Pendiente |
| `al_request` | `al_receivedon` | Date and Time | Pendiente |
| `al_request` | `al_submittedon` | Date and Time | Pendiente |
| `al_request` | `al_laststatuschangedon` | Date and Time | Pendiente |
| `al_request` | `al_resolvedon` | Date and Time | Pendiente |
| `al_request` | `al_closedon` | Date and Time | Pendiente |
| `al_request` | `al_externalreference` | Text (100) | Pendiente |

| Componente previsto | Definición | Validación / GUID |
|---|---|---|
| Global Choice `al_requeststatus` | Draft; Submitted; Assigned to Officer; In Review; More Information Required; Assigned to Technician; In Progress; Work Completed; Returned to Technician; Pending Final Decision; Approved; Rejected; Closed | Pendiente |
| Global Choice `al_priority` | Low; Normal; High; Urgent | Pendiente |
| Global Choice `al_sourcechannel` | Power Pages; Model-driven App; Canvas App; Power Automate; Integration; Administration | Pendiente |
| Lookup 1 | `al_requesttype.al_defaultofficerteamid` → `team` | Nombre de relación y GUID pendientes |
| Lookup 2 | `al_requesttype.al_defaultapproverteamid` → `team` | Nombre de relación y GUID pendientes |
| Lookup 3 | `al_request.al_requesttypeid` → `al_requesttype` | Nombre de relación y GUID pendientes |
| Lookup 4 | `al_request.al_applicantcontactid` → `contact` | Nombre de relación y GUID pendientes |
| Lookup 5 | `al_request.al_applicantaccountid` → `account` | Nombre de relación y GUID pendientes |
| Alternate Key 1 | `al_requesttype`: `al_code` | Nombre, GUID y estado del índice pendientes |
| Alternate Key 2 | `al_request`: `al_requestnumber` | Nombre, GUID y estado del índice pendientes |

La especificación local permite reconstruir las 31 columnas (15 + 16), pero no contiene una matriz explícita con los valores predeterminados aprobados. No se han inventado ni aplicado valores. Es necesario recuperar esa matriz de la aprobación previa antes de escribir los defaults.

## Validaciones y continuación

| Validación requerida | Estado |
|---|---|
| Destino y conectividad de lectura | Verificados con las limitaciones de identidad indicadas |
| Identidad efectiva y privilegios de personalización | Bloqueados |
| Solución unmanaged, publisher y prefijo | Verificados |
| Inventario parcial de tablas y componentes | Realizado mediante MCP; falta inspección completa de metadatos |
| Comparación de metadatos existentes antes de escribir | Pendiente |
| Idempotencia de escrituras | No ejecutada; no hubo escrituras ni reintentos de creación |
| Tipos, longitudes, obligatoriedad y defaults | Pendientes de implementación y lectura posterior |
| Relaciones, destinos y cascadas | Pendientes |
| Choices compartidos y valores numéricos reales | Pendientes |
| Claves activas y autonumber | Pendientes |
| Inclusión de todos los componentes autorizados en CaseFlow | Pendiente |
| Exportación unmanaged y extracción de fuentes | No realizadas tras el bloqueo |

Para continuar se necesita ejecutar la comprobación de identidad y privilegios en una sesión que pueda acceder normalmente a la caché de Dataverse CLI, o disponer de una herramienta autorizada equivalente. No se necesita renovar la autorización funcional. Tras resolver ese acceso deben repetirse las lecturas de integridad, recuperar los defaults aprobados y comparar cada componente antes de crearlo o incorporarlo a CaseFlow. La Canvas App preexistente debe conservarse sin modificaciones.

No se generó XML de solución manualmente, no se presentó una exportación vacía como implementación y no se realizó commit ni push. La actualización local se limita a este informe y al estado de conexión.
